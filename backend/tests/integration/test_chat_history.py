"""Integration tests: history persistence and chronological order (US3 / T051)."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tests.conftest import FakeLLMClient


async def _bootstrap_conversation(client: AsyncClient) -> str:
    """Create a character + conversation and return conversation_id."""
    char_resp = await client.post(
        "/api/characters",
        json={"name": "Тест", "city": "Калининград", "country": "Россия"},
    )
    assert char_resp.status_code == 201
    character_id = char_resp.json()["character"]["id"]
    conv_resp = await client.post(
        f"/api/characters/{character_id}/conversations",
        json={"title": "Тестовый чат"},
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


async def _complete_turn(
    client: AsyncClient,
    conversation_id: str,
    content: str,
    *,
    fake_llm: FakeLLMClient,
    reply_chunks: list[str],
) -> tuple[str, str]:
    """POST a user message, stream a completed reply; return (user_id, reply_id)."""
    fake_llm.chunks = reply_chunks
    fake_llm.fail_after = None

    create_response = await client.post(
        f"/api/conversations/{conversation_id}/messages",
        json={"content": content},
    )
    assert create_response.status_code == 201
    user_id = create_response.json()["message"]["id"]

    body = await _read_sse_body(client, conversation_id, user_id)
    events = _parse_sse_events(body)
    assert events[0][0] == "reply_started"
    assert events[-1][0] == "reply_completed"
    reply_id = events[-1][1]["reply_message_id"]
    return user_id, reply_id


@asynccontextmanager
async def _make_client(
    session_factory: async_sessionmaker[AsyncSession],
    fake_llm: FakeLLMClient,
) -> AsyncIterator[AsyncClient]:
    """Build an ASGI client bound to the given DB factory (simulates app start)."""
    from app.dependencies import get_db, get_llm_client
    from app.main import create_app

    application = create_app()

    async def override_get_db() -> AsyncIterator[AsyncSession]:
        async with session_factory() as session:
            yield session

    def override_get_llm_client() -> FakeLLMClient:
        return fake_llm

    application.dependency_overrides[get_db] = override_get_db
    application.dependency_overrides[get_llm_client] = override_get_llm_client

    transport = ASGITransport(app=application)
    try:
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            yield ac
    finally:
        application.dependency_overrides.clear()


async def test_empty_history_returns_empty_list(client: AsyncClient) -> None:
    """GET conversation messages on a fresh conversation returns an empty list."""
    conversation_id = await _bootstrap_conversation(client)
    response = await client.get(f"/api/conversations/{conversation_id}/messages")
    assert response.status_code == 200
    payload = response.json()
    assert payload == {"messages": []}
    assert payload["messages"] == []


async def test_history_returns_messages_in_chronological_order(
    client: AsyncClient,
    fake_llm: FakeLLMClient,
) -> None:
    """GET conversation messages returns turns in original chronological order."""
    conversation_id = await _bootstrap_conversation(client)
    user1_id, reply1_id = await _complete_turn(
        client,
        conversation_id,
        "Первое сообщение",
        fake_llm=fake_llm,
        reply_chunks=["Ответ ", "один"],
    )
    user2_id, reply2_id = await _complete_turn(
        client,
        conversation_id,
        "Второе сообщение",
        fake_llm=fake_llm,
        reply_chunks=["Ответ ", "два"],
    )

    response = await client.get(f"/api/conversations/{conversation_id}/messages")
    assert response.status_code == 200
    messages = response.json()["messages"]
    assert len(messages) == 4

    ids = [item["id"] for item in messages]
    assert ids == [user1_id, reply1_id, user2_id, reply2_id]

    assert messages[0]["role"] == "user"
    assert messages[0]["content"] == "Первое сообщение"
    assert messages[0]["status"] == "completed"

    assert messages[1]["role"] == "character"
    assert messages[1]["content"] == "Ответ один"
    assert messages[1]["status"] == "completed"
    assert messages[1]["reply_to_message_id"] == user1_id

    assert messages[2]["role"] == "user"
    assert messages[2]["content"] == "Второе сообщение"

    assert messages[3]["role"] == "character"
    assert messages[3]["content"] == "Ответ два"
    assert messages[3]["reply_to_message_id"] == user2_id

    created_ats = [item["created_at"] for item in messages]
    assert created_ats == sorted(created_ats)


async def test_messages_persist_across_app_restart(
    session_factory: async_sessionmaker[AsyncSession],
    fake_llm: FakeLLMClient,
) -> None:
    """Messages remain after disposing the app and opening a new one on same DB."""
    expected_pairs: list[tuple[str, str, str, str]]
    conversation_id: str

    async with _make_client(session_factory, fake_llm) as client:
        conversation_id = await _bootstrap_conversation(client)
        user1_id, reply1_id = await _complete_turn(
            client,
            conversation_id,
            "До перезапуска",
            fake_llm=fake_llm,
            reply_chunks=["Сохранённый ", "ответ"],
        )
        user2_id, reply2_id = await _complete_turn(
            client,
            conversation_id,
            "Ещё одно до рестарта",
            fake_llm=fake_llm,
            reply_chunks=["Второй ", "сохранённый"],
        )
        expected_pairs = [
            (user1_id, "До перезапуска", reply1_id, "Сохранённый ответ"),
            (user2_id, "Ещё одно до рестарта", reply2_id, "Второй сохранённый"),
        ]

        before = await client.get(f"/api/conversations/{conversation_id}/messages")
        assert before.status_code == 200
        assert len(before.json()["messages"]) == 4

    # New app instance against the same persisted SQLite file.
    async with _make_client(session_factory, fake_llm) as client2:
        after = await client2.get(f"/api/conversations/{conversation_id}/messages")
        assert after.status_code == 200
        messages = after.json()["messages"]
        assert len(messages) == 4

        assert messages[0]["id"] == expected_pairs[0][0]
        assert messages[0]["content"] == expected_pairs[0][1]
        assert messages[0]["role"] == "user"
        assert messages[0]["status"] == "completed"

        assert messages[1]["id"] == expected_pairs[0][2]
        assert messages[1]["content"] == expected_pairs[0][3]
        assert messages[1]["role"] == "character"
        assert messages[1]["status"] == "completed"

        assert messages[2]["id"] == expected_pairs[1][0]
        assert messages[2]["content"] == expected_pairs[1][1]
        assert messages[3]["id"] == expected_pairs[1][2]
        assert messages[3]["content"] == expected_pairs[1][3]

        ids = [item["id"] for item in messages]
        assert ids == [
            expected_pairs[0][0],
            expected_pairs[0][2],
            expected_pairs[1][0],
            expected_pairs[1][2],
        ]
