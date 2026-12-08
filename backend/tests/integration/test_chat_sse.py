"""Integration tests for send message + SSE reply happy path (US1 / T024)."""

from __future__ import annotations

import json
from typing import Any

from httpx import AsyncClient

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


async def test_send_message_and_sse_reply_happy_path(
    client: AsyncClient,
    fake_llm: FakeLLMClient,
) -> None:
    """POST persists the user message; SSE streams start/chunks/done; reply stored."""
    fake_llm.chunks = ["Привет! ", "Как дела?"]
    expected_content = "".join(fake_llm.chunks)

    create_response = await client.post(
        "/api/chat/messages",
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

    async with client.stream(
        "GET",
        f"/api/chat/messages/{message_id}/reply/stream",
    ) as stream_response:
        assert stream_response.status_code == 200
        content_type = stream_response.headers.get("content-type", "")
        assert "text/event-stream" in content_type
        body = ""
        async for text in stream_response.aiter_text():
            body += text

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

    history_response = await client.get("/api/chat/messages")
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
