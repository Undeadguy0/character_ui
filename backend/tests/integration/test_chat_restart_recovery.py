"""Integration tests: orphaned pending reply auto-restart (US2 / T042)."""

from __future__ import annotations

import json
from typing import Any

from app.models.message import Message, MessageRole, MessageStatus
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tests.conftest import FakeLLMClient


def _parse_sse_events(body: str) -> list[tuple[str, dict[str, Any]]]:
    """Parse named SSE events with JSON data payloads from a response body."""
    events: list[tuple[str, dict[str, Any]]] = []
    for block in body.split("\n\n"):
        block = block.strip()
        if not block:
            continue
        event_name: str | None = None
        data_lines: list[str] = []
        for line in block.splitlines():
            if line.startswith("event:"):
                event_name = line.removeprefix("event:").strip()
            elif line.startswith("data:"):
                data_lines.append(line.removeprefix("data:").strip())
        if event_name is None:
            continue
        payload = json.loads("\n".join(data_lines)) if data_lines else {}
        events.append((event_name, payload))
    return events


async def _insert_orphaned_pending_reply(
    session_factory: async_sessionmaker[AsyncSession],
    *,
    conversation_id: str,
    user_message_id: str,
    partial_content: str = "обрыв потока",
) -> str:
    """Persist a character reply left in pending state (interrupted generation)."""
    async with session_factory() as session:
        reply = Message(
            role=MessageRole.CHARACTER,
            content=partial_content,
            status=MessageStatus.PENDING,
            reply_to_message_id=user_message_id,
            conversation_id=conversation_id,
        )
        session.add(reply)
        await session.commit()
        await session.refresh(reply)
        return reply.id


async def _bootstrap_conversation(client: AsyncClient) -> str:
    char_resp = await client.post(
        "/api/characters",
        json={"name": "Тест", "city": "Калининград", "country": "Россия"},
    )
    assert char_resp.status_code == 201
    character_id = char_resp.json()["character"]["id"]
    conv_resp = await client.post(
        f"/api/characters/{character_id}/conversations",
        json={"title": "Тест"},
    )
    assert conv_resp.status_code == 201
    return conv_resp.json()["conversation"]["id"]


async def test_orphaned_pending_reply_auto_restarted_on_stream(
    client: AsyncClient,
    fake_llm: FakeLLMClient,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """Load+stream restarts an orphaned pending reply without POST /retry."""
    fake_llm.chunks = ["Восстановленный ", "ответ"]
    expected = "".join(fake_llm.chunks)

    conversation_id = await _bootstrap_conversation(client)

    create_response = await client.post(
        f"/api/conversations/{conversation_id}/messages",
        json={"content": "Перезапусти ответ"},
    )
    assert create_response.status_code == 201
    message_id = create_response.json()["message"]["id"]

    orphan_id = await _insert_orphaned_pending_reply(
        session_factory,
        conversation_id=conversation_id,
        user_message_id=message_id,
        partial_content="недописанный фрагмент",
    )

    history_before = await client.get(f"/api/conversations/{conversation_id}/messages")
    assert history_before.status_code == 200
    before_messages = history_before.json()["messages"]
    pending = [
        item
        for item in before_messages
        if item["role"] == "character" and item["status"] == "pending"
    ]
    assert len(pending) == 1
    assert pending[0]["id"] == orphan_id

    # Auto-restart via stream only — no manual Retry endpoint call.
    async with client.stream(
        "GET",
        f"/api/conversations/{conversation_id}/messages/{message_id}/reply/stream",
    ) as stream_response:
        assert stream_response.status_code == 200
        body = ""
        async for text in stream_response.aiter_text():
            body += text

    events = _parse_sse_events(body)
    event_names = [name for name, _ in events]
    assert event_names[0] == "reply_started"
    assert "reply_chunk" in event_names
    assert event_names[-1] == "reply_completed"
    assert events[-1][1]["message_id"] == message_id
    assert events[-1][1]["content"] == expected

    history_after = await client.get(f"/api/conversations/{conversation_id}/messages")
    assert history_after.status_code == 200
    after_messages = history_after.json()["messages"]

    user_messages = [item for item in after_messages if item["role"] == "user"]
    assert len(user_messages) == 1
    assert user_messages[0]["id"] == message_id

    completed = [
        item
        for item in after_messages
        if item["role"] == "character" and item["status"] == "completed"
    ]
    assert len(completed) == 1
    assert completed[0]["content"] == expected
    assert completed[0]["reply_to_message_id"] == message_id
    assert completed[0]["content"] != "недописанный фрагмент"

    still_pending = [
        item
        for item in after_messages
        if item["role"] == "character" and item["status"] == "pending"
    ]
    assert still_pending == []
    assert len(fake_llm.calls) == 1


async def test_orphaned_pending_restart_failure_becomes_failed(
    client: AsyncClient,
    fake_llm: FakeLLMClient,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """If auto-restart generation fails, the reply ends in failed + retryable state."""
    fake_llm.chunks = ["Снова ", "обрыв"]
    fake_llm.fail_after = 1

    conversation_id = await _bootstrap_conversation(client)

    create_response = await client.post(
        f"/api/conversations/{conversation_id}/messages",
        json={"content": "Рестарт тоже упадёт"},
    )
    assert create_response.status_code == 201
    message_id = create_response.json()["message"]["id"]

    await _insert_orphaned_pending_reply(
        session_factory,
        conversation_id=conversation_id,
        user_message_id=message_id,
    )

    async with client.stream(
        "GET",
        f"/api/conversations/{conversation_id}/messages/{message_id}/reply/stream",
    ) as stream_response:
        assert stream_response.status_code == 200
        body = ""
        async for text in stream_response.aiter_text():
            body += text

    events = _parse_sse_events(body)
    assert events[-1][0] == "reply_failed"
    failed_payload = events[-1][1]
    assert failed_payload["message_id"] == message_id
    assert failed_payload["error"]["code"] == "reply_generation_failed"

    history_response = await client.get(
        f"/api/conversations/{conversation_id}/messages"
    )
    assert history_response.status_code == 200
    messages = history_response.json()["messages"]

    user_messages = [item for item in messages if item["role"] == "user"]
    assert len(user_messages) == 1
    assert user_messages[0]["id"] == message_id

    character_messages = [item for item in messages if item["role"] == "character"]
    assert character_messages
    latest = character_messages[-1]
    assert latest["status"] == "failed"
    assert latest["reply_to_message_id"] == message_id
    assert latest["error"] is not None
    assert latest["error"]["code"] == "reply_generation_failed"
    assert latest["content"] == ""
