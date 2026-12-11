"""Integration tests for chat news-card contract extension (feature 006 / T016)."""

from __future__ import annotations

import json
from typing import Any

from app.models.message import (
    Message,
    MessageRole,
    MessageStatus,
    MessageType,
)
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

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
        body = ""
        async for text in stream_response.aiter_text():
            body += text
    return body


async def _insert_news_card(
    session_factory: async_sessionmaker[AsyncSession],
    *,
    conversation_id: str,
    **overrides: Any,
) -> Message:
    """Persist a real news-card timeline item directly in the test DB."""
    data: dict[str, Any] = {
        "role": MessageRole.CHARACTER,
        "content": "В городе открылся новый парк.",
        "status": MessageStatus.COMPLETED,
        "message_type": MessageType.NEWS_CARD,
        "conversation_id": conversation_id,
        "source_name": "Калининград.Ru",
        "original_url": "https://example.test/news/park-opening",
        "title": "Новый парк",
        "summary": "В центре города открыли парк.",
        "is_fiction": False,
    }
    data.update(overrides)
    async with session_factory() as session:
        message = Message(**data)
        session.add(message)
        await session.commit()
        await session.refresh(message)
        return message


async def test_chat_history_lists_news_card_as_distinct_type_with_source_url(
    client: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
    fake_llm: FakeLLMClient,
) -> None:
    """News card is listed as a distinct timeline type with a real source URL."""
    conversation_id = await _bootstrap_conversation(client)
    news_card = await _insert_news_card(
        session_factory,
        conversation_id=conversation_id,
    )

    fake_llm.chunks = ["Привет!"]
    create_response = await client.post(
        f"/api/conversations/{conversation_id}/messages",
        json={"content": "Что нового?"},
    )
    assert create_response.status_code == 201
    user_message_id = create_response.json()["message"]["id"]

    body = await _read_sse_body(client, conversation_id, user_message_id)
    events = _parse_sse_events(body)
    assert events[-1][0] == "reply_completed"
    reply_message_id = events[-1][1]["reply_message_id"]

    response = await client.get(f"/api/conversations/{conversation_id}/messages")
    assert response.status_code == 200
    messages = response.json()["messages"]

    by_id = {item["id"]: item for item in messages}
    assert news_card.id in by_id
    assert user_message_id in by_id
    assert reply_message_id in by_id

    card = by_id[news_card.id]
    assert card["type"] == "news_card"
    assert card["role"] == "character"
    assert card["status"] == "completed"
    assert card["source_name"] == "Калининград.Ru"
    assert card["original_url"] == "https://example.test/news/park-opening"
    assert card["title"] == "Новый парк"
    assert card["summary"] == "В центре города открыли парк."
    assert card["is_fiction"] is False
    assert card["reply_to_message_id"] is None
    assert card.get("error") is None

    user_item = by_id[user_message_id]
    assert user_item["type"] == "message"
    assert user_item["role"] == "user"
    assert user_item["original_url"] is None

    reply_item = by_id[reply_message_id]
    assert reply_item["type"] == "message"
    assert reply_item["role"] == "character"
    assert reply_item["reply_to_message_id"] == user_message_id
    assert reply_item["original_url"] is None

    # Distinct type is preserved (news card is not rendered as a plain message).
    types_by_id = {item["id"]: item["type"] for item in messages}
    assert types_by_id[news_card.id] == "news_card"
    assert types_by_id[user_message_id] == "message"
    assert types_by_id[reply_message_id] == "message"


async def test_user_character_retry_flow_unchanged_with_news_card_present(
    client: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
    fake_llm: FakeLLMClient,
) -> None:
    """Retry flow remains unchanged when a news-card timeline item exists."""
    conversation_id = await _bootstrap_conversation(client)
    await _insert_news_card(
        session_factory,
        conversation_id=conversation_id,
        source_name="Городской портал",
        original_url="https://example.test/news/weather",
        title="Погода",
        summary="Солнечно и тепло.",
        content="Сегодня солнечно.",
    )

    fake_llm.chunks = ["Обрыв "]
    fake_llm.fail_after = 1

    create_response = await client.post(
        f"/api/conversations/{conversation_id}/messages",
        json={"content": "Повтори ответ"},
    )
    assert create_response.status_code == 201
    message_id = create_response.json()["message"]["id"]

    failed_body = await _read_sse_body(client, conversation_id, message_id)
    failed_events = _parse_sse_events(failed_body)
    assert failed_events[0][0] == "reply_started"
    assert failed_events[-1][0] == "reply_failed"
    assert failed_events[-1][1]["error"]["code"] == "reply_generation_failed"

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
    assert "reply_completed" in [name for name, _ in success_events]
    assert success_events[-1][0] == "reply_completed"
    assert success_events[-1][1]["message_id"] == message_id
    assert success_events[-1][1]["content"] == expected

    history_response = await client.get(
        f"/api/conversations/{conversation_id}/messages"
    )
    assert history_response.status_code == 200
    messages = history_response.json()["messages"]

    user_messages = [item for item in messages if item["role"] == "user"]
    assert len(user_messages) == 1
    assert user_messages[0]["id"] == message_id
    assert user_messages[0]["content"] == "Повтори ответ"
    assert user_messages[0]["type"] == "message"

    completed_replies = [
        item
        for item in messages
        if item["role"] == "character"
        and item["type"] == "message"
        and item["status"] == "completed"
    ]
    assert len(completed_replies) == 1
    assert completed_replies[0]["content"] == expected
    assert completed_replies[0]["reply_to_message_id"] == message_id

    # Retry reuses the same reply attempt; no duplicate user message is created.
    failed_replies = [
        item
        for item in messages
        if item["role"] == "character"
        and item["type"] == "message"
        and item["status"] == "failed"
    ]
    assert failed_replies == []
    assert len([item for item in messages if item["role"] == "user"]) == 1

    news_cards = [item for item in messages if item["type"] == "news_card"]
    assert len(news_cards) == 1
    assert news_cards[0]["source_name"] == "Городской портал"
    assert news_cards[0]["original_url"] == "https://example.test/news/weather"
    assert news_cards[0]["is_fiction"] is False
