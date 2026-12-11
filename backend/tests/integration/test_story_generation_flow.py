"""Integration: meaningful gap generates story, stored, visible in prompt/API.

Covers feature 004 / US1 / T028 (updated for character-scoped stories API):
- A meaningful interaction gap (>30 min) triggers story generation.
- Generated story is persisted to the timeline.
- Story is available via prompt timeline context and GET
  /api/characters/{id}/stories API.
- Retry/same-gap generation does not create duplicates (idempotency).
"""

from __future__ import annotations

import json
from collections.abc import AsyncIterator, Mapping, Sequence
from contextlib import asynccontextmanager
from datetime import timedelta
from typing import Any

import pytest
from app.dependencies import get_db, get_llm_client, get_settings
from app.evaluator.fallback import SafeEmotionEvaluator, wrap_evaluator
from app.main import create_app
from app.models.character import CharacterProfile
from app.models.conversation import Conversation
from app.models.message import Message, MessageRole, MessageStatus
from app.models.story import StoryEvent
from app.services.mood_service import MoodService
from app.services.story_service import StoryService
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tests.conftest import (
    FakeLLMClient,
    make_story_contradiction_payload,
    make_story_generation_payload,
    open_db_session,
    utc_dt,
)

CHARACTER_ID = "char-story-flow-1"
CONVERSATION_ID = "conv-story-flow-1"


def _as_utc(value: Any) -> Any:
    """Normalize datetime to UTC for timezone-tolerant DB comparisons."""
    from datetime import UTC, datetime

    if isinstance(value, datetime):
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value.astimezone(UTC)
    return value


class SequencedLLMClient(FakeLLMClient):
    """Fake LLM with sequenced generate_chat outcomes for story flow tests.

    Each outcome may be a string, a Mapping (JSON-dumped), or an Exception.
    When outcomes are exhausted it returns safe no-op payloads so unrelated
    background memory processing cannot break the test.
    """

    def __init__(
        self,
        *,
        generate_outcomes: Sequence[object] | None = None,
    ) -> None:
        super().__init__(chunks=["ok"])
        self.generate_outcomes: list[object] = list(generate_outcomes or [])
        self.generate_calls: list[list[dict[str, Any]]] = []

    async def generate_chat(
        self,
        messages: Sequence[Mapping[str, Any]],
        *,
        model: str | None = None,
    ) -> str:
        del model
        recorded = [dict(item) for item in messages]
        self.generate_calls.append(recorded)
        if not self.generate_outcomes:
            joined = "\n".join(
                str(item.get("content", "")) for item in recorded
            ).lower()
            if "summary_text" in joined or "свод" in joined or "summary" in joined:
                return json.dumps({"summary_text": ""}, ensure_ascii=False)
            return json.dumps({"facts": []}, ensure_ascii=False)
        outcome = self.generate_outcomes.pop(0)
        if isinstance(outcome, BaseException):
            raise outcome
        if isinstance(outcome, str):
            return outcome
        if isinstance(outcome, Mapping):
            return json.dumps(dict(outcome), ensure_ascii=False)
        raise TypeError(f"Unsupported generate_chat outcome: {type(outcome)!r}")


class NoopEmotionEvaluator:
    """Evaluator that reports no mood deltas (keeps story flow deterministic)."""

    async def evaluate(self, input: object) -> object:
        del input
        from app.evaluator.base import EvaluationResult

        return EvaluationResult(
            deltas={},
            confidence=0.0,
            raw={"ok": True},
            provider="test-noop",
        )


@asynccontextmanager
async def _make_client(
    *,
    session_factory: async_sessionmaker[AsyncSession],
    llm: FakeLLMClient,
    settings: Any,
) -> AsyncIterator[AsyncClient]:
    """Build an ASGI client wired to test DB/settings/LLM overrides."""
    application = create_app()

    async def override_get_db() -> AsyncIterator[AsyncSession]:
        async with session_factory() as session:
            yield session

    def override_get_llm_client() -> FakeLLMClient:
        return llm

    def override_get_settings() -> Any:
        return settings

    application.dependency_overrides[get_db] = override_get_db
    application.dependency_overrides[get_llm_client] = override_get_llm_client
    application.dependency_overrides[get_settings] = override_get_settings

    transport = ASGITransport(app=application)
    try:
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            yield ac
    finally:
        application.dependency_overrides.clear()


async def _seed_character_and_previous_user_message(
    session_factory: async_sessionmaker[AsyncSession],
    *,
    created_at: Any,
    content: str = "Привет, давно не виделись!",
    character_id: str = CHARACTER_ID,
    conversation_id: str = CONVERSATION_ID,
) -> str:
    """Insert a character, conversation, and a completed past user message anchor."""
    async with open_db_session(session_factory) as session:
        now = utc_dt(2026, 12, 10, 8, 0, 0)
        session.add(
            CharacterProfile(
                id=character_id,
                name="Мира",
                system_prompt="Ты Мира.",
                baseline_joy=0.5,
                baseline_anger=0.1,
                baseline_sadness=0.1,
                baseline_fear=0.1,
                baseline_interest=0.5,
                baseline_trust=0.5,
                sensitivity_joy=1.0,
                sensitivity_anger=1.0,
                sensitivity_sadness=1.0,
                sensitivity_fear=1.0,
                sensitivity_interest=1.0,
                sensitivity_trust=1.0,
                decay_half_life_joy_hours=24.0,
                decay_half_life_anger_hours=24.0,
                decay_half_life_sadness_hours=24.0,
                decay_half_life_fear_hours=24.0,
                decay_half_life_interest_hours=24.0,
                decay_half_life_trust_hours=24.0,
                created_at=now,
                updated_at=now,
            )
        )
        session.add(
            Conversation(
                id=conversation_id,
                character_id=character_id,
                title="Чат",
                created_at=now,
                updated_at=now,
            )
        )
        message = Message(
            role=MessageRole.USER,
            content=content,
            status=MessageStatus.COMPLETED,
            conversation_id=conversation_id,
            created_at=created_at,
        )
        session.add(message)
        await session.commit()
        await session.refresh(message)
        return message.id


async def _count_story_events(
    session_factory: async_sessionmaker[AsyncSession],
    *,
    character_id: str = CHARACTER_ID,
) -> int:
    async with open_db_session(session_factory) as session:
        result = await session.execute(
            select(StoryEvent).where(StoryEvent.character_id == character_id)
        )
        return len(list(result.scalars().all()))


@pytest.mark.asyncio
async def test_meaningful_gap_generates_story_available_in_api_and_prompt_context(
    session_factory: async_sessionmaker[AsyncSession],
    test_settings: Any,
) -> None:
    """Meaningful gap -> story stored -> visible in prompt context and API.

    Also verifies retry/same-gap generation is idempotent (no duplicates).
    """
    anchor_at = utc_dt(2026, 12, 10, 9, 0, 0)
    now = anchor_at + timedelta(hours=2)  # meaningful gap (> 30 min)
    happened_at = anchor_at + timedelta(minutes=45)

    await _seed_character_and_previous_user_message(
        session_factory,
        created_at=anchor_at,
        character_id=CHARACTER_ID,
        conversation_id=CONVERSATION_ID,
    )

    generation_payload = make_story_generation_payload(
        event_overrides={
            "happened_at": happened_at.isoformat().replace("+00:00", "Z"),
            "title": "Утренний кофе",
            "content": "Сходила за кофе и немного проветрилась перед делами.",
            "participants": ["бариста"],
            "is_intimate": False,
            "mood_hint": "calm_positive",
        }
    )
    consistency_payload = make_story_contradiction_payload(
        is_consistent=True,
        safe_to_store=True,
        needs_explanation=False,
    )
    llm = SequencedLLMClient(
        generate_outcomes=[generation_payload, consistency_payload],
    )
    safe_evaluator: SafeEmotionEvaluator = wrap_evaluator(NoopEmotionEvaluator())

    # --- Service-level generation (core flow) ---
    async with open_db_session(session_factory) as session:
        mood_service = MoodService(session=session)
        story_service = StoryService(
            session=session,
            llm_client=llm,
            mood_service=mood_service,
            safe_evaluator=safe_evaluator,
        )

        result = await story_service.generate_for_gap(
            character_id=CHARACTER_ID,
            conversation_id=CONVERSATION_ID,
            now=now,
        )

        assert result.created == 1
        assert result.skipped_reason is None
        assert len(result.items) == 1

        created = result.items[0]
        assert created.character_id == CHARACTER_ID
        assert created.title == "Утренний кофе"
        assert "кофе" in created.content.lower()
        assert created.participants == ["бариста"]
        assert _as_utc(created.gap_start_at) == anchor_at
        assert _as_utc(created.gap_end_at) == now

    # Story is persisted in DB.
    assert await _count_story_events(session_factory, character_id=CHARACTER_ID) == 1
    async with open_db_session(session_factory) as session:
        stored = list(
            (
                await session.execute(
                    select(StoryEvent).where(StoryEvent.character_id == CHARACTER_ID)
                )
            )
            .scalars()
            .all()
        )
        assert len(stored) == 1
        assert stored[0].title == "Утренний кофе"
        assert stored[0].is_fiction is True

    # Story is available in prompt timeline context.
    async with open_db_session(session_factory) as session:
        mood_service = MoodService(session=session)
        prompt_story_service = StoryService(
            session=session,
            llm_client=llm,
            mood_service=mood_service,
            safe_evaluator=safe_evaluator,
        )
        context = await prompt_story_service.get_prompt_timeline_context(
            character_id=CHARACTER_ID,
            conversation_id=CONVERSATION_ID,
            now=now,
        )

    assert isinstance(context, dict)
    assert context["items"]
    titles = [item["title"] for item in context["items"]]
    assert "Утренний кофе" in titles
    matching = [item for item in context["items"] if item["title"] == "Утренний кофе"][
        0
    ]
    assert "кофе" in matching["content"].lower()
    assert matching["participants"] == ["бариста"]
    assert matching["is_intimate"] is False
    assert isinstance(context.get("instruction"), str)
    assert context["instruction"]

    # Retry/same-gap: no duplicate (service-level).
    async with open_db_session(session_factory) as session:
        mood_service = MoodService(session=session)
        retry_story_service = StoryService(
            session=session,
            llm_client=llm,
            mood_service=mood_service,
            safe_evaluator=safe_evaluator,
        )
        retry_result = await retry_story_service.generate_for_gap(
            character_id=CHARACTER_ID,
            conversation_id=CONVERSATION_ID,
            now=now,
        )

    assert retry_result.created == 0
    assert retry_result.skipped_reason == "already_processed"
    assert retry_result.items == []
    assert await _count_story_events(session_factory, character_id=CHARACTER_ID) == 1
    # Generation+consistency were consumed only by the first successful call.
    assert len(llm.generate_calls) == 2

    # Story is available via API and retry via API also creates no duplicate.
    async with _make_client(
        session_factory=session_factory,
        llm=llm,
        settings=test_settings,
    ) as client:
        list_response = await client.get(f"/api/characters/{CHARACTER_ID}/stories")
        assert list_response.status_code == 200
        list_payload = list_response.json()
        assert "items" in list_payload
        assert len(list_payload["items"]) == 1
        api_item = list_payload["items"][0]
        assert api_item["title"] == "Утренний кофе"
        assert api_item["character_id"] == CHARACTER_ID
        assert api_item["is_fiction"] is True
        assert api_item["participants"] == ["бариста"]

        generate_response = await client.post(
            f"/api/characters/{CHARACTER_ID}/stories/generate",
            json={"now": now.isoformat()},
        )
        assert generate_response.status_code == 200
        generate_payload_resp = generate_response.json()
        assert generate_payload_resp["created"] == 0
        # Same gap already produced a story, so the API retry is idempotent.
        assert generate_payload_resp["skipped_reason"] == "already_processed"
        assert generate_payload_resp["items"] == []

    # Still exactly one row after API retry.
    assert await _count_story_events(session_factory, character_id=CHARACTER_ID) == 1
