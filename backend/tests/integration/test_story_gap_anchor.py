"""Integration: story generation anchors from the character's chats (regression).

Before this fix, ``POST /api/characters/{id}/stories/generate`` called the
service without any conversation/character scope, so ``get_gap_anchor`` always
returned ``None`` and the endpoint *always* answered
``no_previous_interaction`` — even for characters with real chat history.

These tests pin the corrected behaviour:

- a character with prior user messages yields a real gap (story created, or
  ``gap_too_small`` for a short window) instead of ``no_previous_interaction``;
- an explicit ``conversation_id`` still narrows the anchor to that chat;
- a character with no messages at all keeps the ``no_previous_interaction``
  outcome.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta

import pytest
from app.models.message import Message, MessageRole, MessageStatus
from app.models.story import StoryEvent
from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tests.conftest import (
    FakeLLMClient,
    make_story_contradiction_payload,
    make_story_generation_payload,
)


def _install_story_sequence(fake_llm: FakeLLMClient) -> None:
    """Answer generation, then the consistency check, in that order.

    ``FakeLLMClient`` returns one fixed ``generate_response``; story generation
    needs two different JSON payloads, so this replaces ``generate_chat`` with a
    sequenced stub that falls back to an empty facts payload afterwards.
    """
    outcomes = [
        json.dumps(make_story_generation_payload(), ensure_ascii=False),
        json.dumps(make_story_contradiction_payload(), ensure_ascii=False),
    ]

    async def generate_chat(messages, *, model=None):  # type: ignore[no-untyped-def]
        del model
        fake_llm.generate_calls.append([dict(item) for item in messages])
        if outcomes:
            return outcomes.pop(0)
        return json.dumps({"facts": []}, ensure_ascii=False)

    fake_llm.generate_chat = generate_chat  # type: ignore[method-assign]


async def _create_character(client: AsyncClient, *, name: str = "Вера") -> str:
    """Create a character through the public API and return its id."""
    response = await client.post(
        "/api/characters", json={"name": name, "system_prompt": f"Ты {name}."}
    )
    assert response.status_code == 201, response.text
    character_id: str = response.json()["character"]["id"]
    return character_id


async def _create_chat_with_history(
    client: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
    *,
    message_at: datetime,
) -> tuple[str, str]:
    """Create a character and one chat holding a single earlier user message."""
    character_id = await _create_character(client)
    conversation = await client.post(
        f"/api/characters/{character_id}/conversations", json={"title": "Чат"}
    )
    assert conversation.status_code == 201, conversation.text
    conversation_id = conversation.json()["conversation"]["id"]

    async with session_factory() as session:
        session.add(
            Message(
                role=MessageRole.USER,
                content="Я уезжал на пару часов.",
                status=MessageStatus.COMPLETED,
                conversation_id=conversation_id,
                created_at=message_at,
            )
        )
        await session.commit()
    return character_id, conversation_id


async def _story_count(
    session_factory: async_sessionmaker[AsyncSession], *, character_id: str
) -> int:
    """Count persisted story events for a character."""
    async with session_factory() as session:
        result = await session.execute(
            select(func.count())
            .select_from(StoryEvent)
            .where(StoryEvent.character_id == character_id)
        )
        return int(result.scalar_one())


async def test_generate_anchors_from_character_history(
    client: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
    fake_llm: FakeLLMClient,
) -> None:
    """A character with chat history no longer reports 'no interaction'."""
    now = datetime(2026, 12, 10, 12, 0, 0, tzinfo=UTC)
    character_id, _ = await _create_chat_with_history(
        client, session_factory, message_at=now - timedelta(hours=3)
    )
    _install_story_sequence(fake_llm)

    response = await client.post(
        f"/api/characters/{character_id}/stories/generate",
        json={"now": now.isoformat()},
    )

    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["skipped_reason"] != "no_previous_interaction"
    assert payload["created"] == 1
    assert await _story_count(session_factory, character_id=character_id) == 1


async def test_generate_with_short_gap_reports_gap_too_small(
    client: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
    fake_llm: FakeLLMClient,
) -> None:
    """A real but short gap is reported as too small, not as missing history."""
    now = datetime(2026, 12, 10, 12, 0, 0, tzinfo=UTC)
    character_id, _ = await _create_chat_with_history(
        client, session_factory, message_at=now - timedelta(minutes=1)
    )
    _install_story_sequence(fake_llm)

    response = await client.post(
        f"/api/characters/{character_id}/stories/generate",
        json={"now": now.isoformat()},
    )

    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["created"] == 0
    assert payload["skipped_reason"] == "gap_too_small"
    assert await _story_count(session_factory, character_id=character_id) == 0


async def test_generate_without_any_messages_keeps_no_interaction(
    client: AsyncClient,
) -> None:
    """A character with no messages at all still has no anchor."""
    character_id = await _create_character(client, name="Без истории")

    response = await client.post(f"/api/characters/{character_id}/stories/generate")

    assert response.status_code == 200, response.text
    assert response.json()["skipped_reason"] == "no_previous_interaction"


@pytest.mark.parametrize("include_conversation_id", [True, False])
async def test_optional_conversation_id_scopes_the_anchor(
    client: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
    fake_llm: FakeLLMClient,
    include_conversation_id: bool,
) -> None:
    """The optional conversation_id narrows the anchor but is not required."""
    now = datetime(2026, 12, 10, 12, 0, 0, tzinfo=UTC)
    character_id, conversation_id = await _create_chat_with_history(
        client, session_factory, message_at=now - timedelta(hours=3)
    )
    _install_story_sequence(fake_llm)

    body: dict[str, object] = {"now": now.isoformat()}
    if include_conversation_id:
        body["conversation_id"] = conversation_id

    response = await client.post(
        f"/api/characters/{character_id}/stories/generate", json=body
    )

    assert response.status_code == 200, response.text
    assert response.json()["created"] == 1


async def test_anchor_uses_latest_message_across_character_chats(
    client: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
    fake_llm: FakeLLMClient,
) -> None:
    """Without a conversation id, the anchor spans all chats of the character."""
    now = datetime(2026, 12, 10, 12, 0, 0, tzinfo=UTC)
    character_id, first_chat = await _create_chat_with_history(
        client, session_factory, message_at=now - timedelta(hours=6)
    )
    second_chat = await client.post(
        f"/api/characters/{character_id}/conversations", json={"title": "Второй"}
    )
    assert second_chat.status_code == 201
    second_chat_id = second_chat.json()["conversation"]["id"]

    async with session_factory() as session:
        session.add(
            Message(
                role=MessageRole.USER,
                content="Недавняя реплика во втором чате.",
                status=MessageStatus.COMPLETED,
                conversation_id=second_chat_id,
                created_at=now - timedelta(hours=2),
            )
        )
        await session.commit()

    _install_story_sequence(fake_llm)
    response = await client.post(
        f"/api/characters/{character_id}/stories/generate",
        json={"now": now.isoformat()},
    )

    assert response.status_code == 200, response.text
    assert response.json()["created"] == 1

    async with session_factory() as session:
        events = list(
            (
                await session.execute(
                    select(StoryEvent).where(StoryEvent.character_id == character_id)
                )
            )
            .scalars()
            .all()
        )
    assert len(events) == 1
    # The gap starts at the newest message (second chat), not the older one.
    assert events[0].gap_start_at.replace(tzinfo=UTC) == now - timedelta(hours=2)
    assert first_chat != second_chat_id
