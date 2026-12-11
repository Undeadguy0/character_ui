"""Integration tests for style/news prompt context injection (feature 005 / T019)."""

from __future__ import annotations

import json
from typing import Any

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


def _system_messages(calls: list[list[dict[str, Any]]]) -> list[str]:
    """Return system message contents from the first captured LLM call."""
    assert calls, "expected at least one LLM call"
    return [
        str(message.get("content", ""))
        for message in calls[0]
        if message.get("role") == "system"
    ]


async def test_chat_reply_includes_default_style_block_in_prompt(
    client: AsyncClient,
    fake_llm: FakeLLMClient,
) -> None:
    """Default style profile is injected into prompt context and chat still replies.

    Covers feature 005 / T019: the style adaptation block is present in the LLM
    prompt messages (default profile when no explicit style was set), and the
    normal send+SSE reply flow still completes successfully.
    """
    fake_llm.chunks = ["Привет! ", "Отвечаю со стилем."]
    expected_content = "".join(fake_llm.chunks)
    conversation_id = await _bootstrap_conversation(client)

    create_response = await client.post(
        f"/api/conversations/{conversation_id}/messages",
        json={"content": "Привет"},
    )
    assert create_response.status_code == 201
    message_id = create_response.json()["message"]["id"]

    body = await _read_sse_body(client, conversation_id, message_id)
    events = _parse_sse_events(body)
    event_names = [name for name, _ in events]

    assert event_names[0] == "reply_started"
    assert event_names[-1] == "reply_completed"
    completed = events[-1][1]
    assert completed["message_id"] == message_id
    assert completed["content"] == expected_content
    assert completed["reply_message_id"]

    # Prompt context must include the stable style adaptation block.
    system_contents = _system_messages(fake_llm.calls)
    style_blocks = [
        content
        for content in system_contents
        if "Стиль общения (адаптация):" in content
    ]
    assert len(style_blocks) == 1
    style_block = style_blocks[0]

    # Default profile values/corridors per prompt-context contract.
    assert "- инициатива: 50/100 (коридор 20..90)" in style_block
    assert "- длина ответов: 50/100 (коридор 20..90)" in style_block
    assert "- формальность: 30/100 (коридор 10..80)" in style_block
    assert "- юмор: 50/100 (коридор 10..90)" in style_block
    assert "- важность тем: 50/100 (коридор 20..90)" in style_block
    assert (
        "Инструкция: соблюдай эти параметры в ответе, "
        "но не ломай базовую личность персонажа."
    ) in style_block

    # Reply is persisted as completed.
    history_response = await client.get(
        f"/api/conversations/{conversation_id}/messages"
    )
    assert history_response.status_code == 200
    messages = history_response.json()["messages"]
    assert len(messages) == 2
    assert messages[0]["role"] == "user"
    assert messages[0]["content"] == "Привет"
    assert messages[1]["role"] == "character"
    assert messages[1]["status"] == "completed"
    assert messages[1]["content"] == expected_content
    assert messages[1]["reply_to_message_id"] == message_id
