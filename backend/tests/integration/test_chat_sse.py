"""Integration tests for send message + SSE reply (US1 / T024, US2 / T041)."""

from __future__ import annotations

import asyncio
import json
from typing import Any

import pytest
from app.services.chat_service import ChatService
from httpx import AsyncClient

from tests.conftest import FakeLLMClient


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


async def _read_sse_body(
    client: AsyncClient,
    conversation_id: str,
    message_id: str,
) -> str:
    """Consume the reply SSE stream and return the raw body text."""
    async with client.stream(
        "GET",
        f"/api/conversations/{conversation_id}/messages/{message_id}/reply/stream",
    ) as stream_response:
        assert stream_response.status_code == 200
        content_type = stream_response.headers.get("content-type", "")
        assert "text/event-stream" in content_type
        body = ""
        async for text in stream_response.aiter_text():
            body += text
    return body


async def test_send_message_and_sse_reply_happy_path(
    client: AsyncClient,
    fake_llm: FakeLLMClient,
) -> None:
    """POST persists the user message; SSE streams start/chunks/done; reply stored."""
    fake_llm.chunks = ["Привет! ", "Как дела?"]
    expected_content = "".join(fake_llm.chunks)
    conversation_id = await _bootstrap_conversation(client)

    create_response = await client.post(
        f"/api/conversations/{conversation_id}/messages",
        json={"content": "Здравствуй"},
    )
    assert create_response.status_code == 201
    created = create_response.json()
    user_message = created["message"]
    assert user_message["role"] == "user"
    assert user_message["status"] == "completed"
    assert user_message["content"] == "Здравствуй"
    message_id = user_message["id"]
    assert message_id

    body = await _read_sse_body(client, conversation_id, message_id)

    events = _parse_sse_events(body)
    event_names = [name for name, _ in events]
    assert event_names[0] == "reply_started"
    assert "reply_chunk" in event_names
    assert event_names[-1] == "reply_completed"

    started = events[0][1]
    assert started["message_id"] == message_id
    reply_message_id = started["reply_message_id"]
    assert reply_message_id

    chunk_deltas = [
        payload["delta"] for name, payload in events if name == "reply_chunk"
    ]
    assert chunk_deltas
    assert "".join(chunk_deltas) == expected_content
    for _, payload in events:
        if "reply_message_id" in payload:
            assert payload["reply_message_id"] == reply_message_id
        if "message_id" in payload:
            assert payload["message_id"] == message_id

    completed = events[-1][1]
    assert completed["content"] == expected_content
    assert completed["message_id"] == message_id
    assert completed["reply_message_id"] == reply_message_id

    history_response = await client.get(
        f"/api/conversations/{conversation_id}/messages"
    )
    assert history_response.status_code == 200
    messages = history_response.json()["messages"]
    assert len(messages) == 2
    assert messages[0]["id"] == message_id
    assert messages[0]["role"] == "user"
    assert messages[0]["status"] == "completed"

    character = messages[1]
    assert character["id"] == reply_message_id
    assert character["role"] == "character"
    assert character["status"] == "completed"
    assert character["content"] == expected_content
    assert character["reply_to_message_id"] == message_id
    assert character.get("error") is None

    assert len(fake_llm.calls) == 1


async def test_failed_stream_emits_reply_failed_and_hides_partial(
    client: AsyncClient,
    fake_llm: FakeLLMClient,
) -> None:
    """Mid-stream LLM failure emits reply_failed; partial is not stored as completed."""
    partial = "Частичный текст"
    fake_llm.chunks = [partial]
    fake_llm.fail_after = 1
    conversation_id = await _bootstrap_conversation(client)

    create_response = await client.post(
        f"/api/conversations/{conversation_id}/messages",
        json={"content": "Вызови ошибку"},
    )
    assert create_response.status_code == 201
    message_id = create_response.json()["message"]["id"]

    body = await _read_sse_body(client, conversation_id, message_id)
    events = _parse_sse_events(body)
    event_names = [name for name, _ in events]

    assert event_names[0] == "reply_started"
    assert "reply_failed" in event_names
    assert "reply_completed" not in event_names
    assert event_names[-1] == "reply_failed"

    failed_payload = events[-1][1]
    assert failed_payload["message_id"] == message_id
    reply_message_id = failed_payload["reply_message_id"]
    assert reply_message_id
    error = failed_payload["error"]
    assert error["code"] == "reply_generation_failed"
    assert error["message"]
    assert "api_key" not in error["message"].lower()

    history_response = await client.get(
        f"/api/conversations/{conversation_id}/messages"
    )
    assert history_response.status_code == 200
    messages = history_response.json()["messages"]
    user_messages = [item for item in messages if item["role"] == "user"]
    character_messages = [item for item in messages if item["role"] == "character"]

    assert len(user_messages) == 1
    assert user_messages[0]["id"] == message_id

    assert len(character_messages) == 1
    character = character_messages[0]
    assert character["id"] == reply_message_id
    assert character["status"] == "failed"
    assert character["reply_to_message_id"] == message_id
    assert character["content"] != partial
    assert character["content"] == ""
    assert character["error"] is not None
    assert character["error"]["code"] == "reply_generation_failed"


async def test_retry_same_message_no_duplicate_user_message(
    client: AsyncClient,
    fake_llm: FakeLLMClient,
) -> None:
    """Retry uses the same user message id and never creates a duplicate user row."""
    fake_llm.chunks = ["Обрыв "]
    fake_llm.fail_after = 1
    conversation_id = await _bootstrap_conversation(client)

    create_response = await client.post(
        f"/api/conversations/{conversation_id}/messages",
        json={"content": "Повтори ответ"},
    )
    assert create_response.status_code == 201
    message_id = create_response.json()["message"]["id"]

    failed_body = await _read_sse_body(client, conversation_id, message_id)
    failed_events = _parse_sse_events(failed_body)
    assert failed_events[-1][0] == "reply_failed"

    retry_response = await client.post(
        f"/api/conversations/{conversation_id}/messages/{message_id}/retry"
    )
    assert retry_response.status_code == 202
    retry_payload = retry_response.json()
    assert retry_payload["message_id"] == message_id
    assert retry_payload["status"] == "pending"
    assert retry_payload["stream_url"] == (
        f"/api/conversations/{conversation_id}/messages/{message_id}/reply/stream"
    )

    fake_llm.fail_after = None
    fake_llm.chunks = ["Успешный ", "ответ"]
    expected = "".join(fake_llm.chunks)

    success_body = await _read_sse_body(client, conversation_id, message_id)
    success_events = _parse_sse_events(success_body)
    assert success_events[0][0] == "reply_started"
    assert success_events[-1][0] == "reply_completed"
    assert success_events[-1][1]["content"] == expected
    assert success_events[-1][1]["message_id"] == message_id

    history_response = await client.get(
        f"/api/conversations/{conversation_id}/messages"
    )
    assert history_response.status_code == 200
    messages = history_response.json()["messages"]
    user_messages = [item for item in messages if item["role"] == "user"]
    assert len(user_messages) == 1
    assert user_messages[0]["id"] == message_id
    assert user_messages[0]["content"] == "Повтори ответ"

    completed_replies = [
        item
        for item in messages
        if item["role"] == "character" and item["status"] == "completed"
    ]
    assert len(completed_replies) == 1
    assert completed_replies[0]["content"] == expected
    assert completed_replies[0]["reply_to_message_id"] == message_id


async def test_memory_background_processing_does_not_delay_reply_stream(
    client: AsyncClient,
    fake_llm: FakeLLMClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Memory post-processing must not block visible SSE reply (FR-011/T021)."""
    fake_llm.chunks = ["Ответ ", "готов"]
    expected_content = "".join(fake_llm.chunks)

    memory_started = asyncio.Event()
    allow_memory_finish = asyncio.Event()
    memory_finished = asyncio.Event()
    call_count = 0
    captured: dict[str, Any] = {}

    async def slow_memory_processing(self: ChatService, **kwargs: Any) -> None:
        nonlocal call_count
        call_count += 1
        captured.update(kwargs)
        memory_started.set()
        await allow_memory_finish.wait()
        memory_finished.set()

    monkeypatch.setattr(
        ChatService,
        "_run_memory_processing_task",
        slow_memory_processing,
    )

    conversation_id = await _bootstrap_conversation(client)

    create_response = await client.post(
        f"/api/conversations/{conversation_id}/messages",
        json={"content": "Привет, запомни меня"},
    )
    assert create_response.status_code == 201
    message_id = create_response.json()["message"]["id"]

    body = await _read_sse_body(client, conversation_id, message_id)
    events = _parse_sse_events(body)
    event_names = [name for name, _ in events]

    # The visible reply path completed before slow memory processing finished.
    assert event_names[0] == "reply_started"
    assert event_names[-1] == "reply_completed"
    assert events[-1][1]["content"] == expected_content
    assert events[-1][1]["message_id"] == message_id

    # The post-reply hook was scheduled, but it is still blocked off-path.
    await asyncio.wait_for(memory_started.wait(), timeout=1.0)
    assert call_count == 1
    assert not memory_finished.is_set()
    assert captured["user_message_id"] == message_id
    assert captured["user_message"] == "Привет, запомни меня"
    assert captured["character_reply"] == expected_content

    # Unblock background task so the test leaves no pending work behind.
    allow_memory_finish.set()
    await asyncio.wait_for(memory_finished.wait(), timeout=1.0)
