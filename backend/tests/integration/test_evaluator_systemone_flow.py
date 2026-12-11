"""Integration: Jev System One evaluator end-to-end flow (Feature 007 / US1).

Uses ``respx`` to stub the System One endpoint (no real HTTP). Verifies that a
successful evaluation moves mood and writes the journal, while failures leave
mood/journal untouched and emit exactly one ``evaluation_unavailable`` event.
"""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import Any

import httpx
import pytest
import respx
from app.config import Settings
from app.dependencies import get_db, get_llm_client, get_settings
from app.evaluator.fallback import SafeEmotionEvaluator
from app.evaluator.systemone import JevSystemOneEvaluator
from app.main import create_app
from app.models.emotion_log import EmotionLog
from app.models.mood import MoodState
from httpx import ASGITransport, AsyncClient
from pydantic import SecretStr
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tests.conftest import FakeLLMClient

SYSTEMONE_URL = "https://opencode.test.local/inference/go/systemone/v1/systemone"
MOOD_AXES = ("joy", "anger", "sadness", "fear", "interest", "trust")


def _answers(**scores: float) -> dict[str, Any]:
    """Build a System One payload with a score answer per provided axis."""
    return {
        "model": "jev-1.14",
        "answers": {
            axis: {
                "type": "score",
                "score": score,
                "confidence": 1.0,
                "legend": {"0": "strongly lower", "4": "strongly higher"},
                "probabilities": {},
            }
            for axis, score in scores.items()
        },
    }


def _parse_sse_events(body: str) -> list[tuple[str, dict[str, Any]]]:
    """Parse named SSE events with JSON payloads."""
    events: list[tuple[str, dict[str, Any]]] = []
    for block in body.split("\n\n"):
        block = block.strip()
        if not block:
            continue
        name: str | None = None
        data_lines: list[str] = []
        for line in block.splitlines():
            if line.startswith("event:"):
                name = line.removeprefix("event:").strip()
            elif line.startswith("data:"):
                data_lines.append(line.removeprefix("data:").strip())
        if name is None:
            continue
        events.append((name, json.loads("\n".join(data_lines)) if data_lines else {}))
    return events


async def _bootstrap(client: AsyncClient) -> tuple[str, str]:
    """Create a character and a conversation; return their ids."""
    char = await client.post("/api/characters", json={"name": "Мира"})
    assert char.status_code == 201, char.text
    character_id = char.json()["character"]["id"]
    conv = await client.post(
        f"/api/characters/{character_id}/conversations", json={"title": "Чат"}
    )
    assert conv.status_code == 201, conv.text
    return character_id, conv.json()["conversation"]["id"]


async def _send_and_stream(
    client: AsyncClient, conversation_id: str, text: str
) -> tuple[str, str]:
    """Post a user message and consume its reply SSE stream."""
    posted = await client.post(
        f"/api/conversations/{conversation_id}/messages", json={"content": text}
    )
    assert posted.status_code == 201, posted.text
    message_id = posted.json()["message"]["id"]
    async with client.stream(
        "GET",
        f"/api/conversations/{conversation_id}/messages/{message_id}/reply/stream",
    ) as response:
        assert response.status_code == 200
        body = ""
        async for chunk in response.aiter_text():
            body += chunk
    return message_id, body


async def _journal_count(session: AsyncSession, *, character_id: str) -> int:
    result = await session.execute(
        select(func.count())
        .select_from(EmotionLog)
        .where(EmotionLog.character_id == character_id)
    )
    return int(result.scalar_one())


def _make_client(
    session_factory: async_sessionmaker[AsyncSession],
    fake_llm: FakeLLMClient,
    settings: Settings,
) -> AsyncClient:
    """Build an ASGI client wiring the real System One evaluator over respx."""
    application = create_app()
    evaluator = SafeEmotionEvaluator(
        JevSystemOneEvaluator(
            url=SYSTEMONE_URL,
            api_key=SecretStr("sk-test"),
            timeout_sec=settings.evaluator_timeout_sec,
        )
    )

    async def override_get_db() -> AsyncIterator[AsyncSession]:
        async with session_factory() as session:
            yield session

    def override_get_llm_client() -> FakeLLMClient:
        return fake_llm

    def override_get_settings() -> Settings:
        return settings

    from app.dependencies import get_safe_evaluator

    application.dependency_overrides[get_db] = override_get_db
    application.dependency_overrides[get_llm_client] = override_get_llm_client
    application.dependency_overrides[get_settings] = override_get_settings
    application.dependency_overrides[get_safe_evaluator] = lambda: evaluator
    return AsyncClient(transport=ASGITransport(app=application), base_url="http://test")


@pytest.mark.asyncio
@respx.mock
async def test_successful_evaluation_moves_mood_and_writes_journal(
    session_factory: async_sessionmaker[AsyncSession],
    fake_llm: FakeLLMClient,
    test_settings: Settings,
) -> None:
    """A valid System One answer changes mood and records journal rows."""
    respx.post(SYSTEMONE_URL).mock(
        return_value=httpx.Response(200, json=_answers(joy=4, trust=4))
    )

    async with _make_client(session_factory, fake_llm, test_settings) as client:
        character_id, conversation_id = await _bootstrap(client)

        async with session_factory() as session:
            before_state = await session.get(MoodState, character_id)
            assert before_state is not None
            before_joy = float(before_state.joy)
            assert await _journal_count(session, character_id=character_id) == 0

        _, body = await _send_and_stream(
            client, conversation_id, "Я так рад тебя видеть!"
        )

        events = _parse_sse_events(body)
        names = [name for name, _ in events]
        assert "reply_completed" in names
        assert "evaluation_unavailable" not in names

        async with session_factory() as session:
            after_state = await session.get(MoodState, character_id)
            assert after_state is not None
            assert float(after_state.joy) > before_joy
            assert 0.0 <= float(after_state.joy) <= 1.0

            result = await session.execute(
                select(EmotionLog).where(EmotionLog.character_id == character_id)
            )
            entries = list(result.scalars().all())
            assert entries, "expected journal rows after a successful evaluation"
            assert all(entry.source_type.value == "user_message" for entry in entries)
            assert all(entry.evaluator_provider == "jev" for entry in entries)


@pytest.mark.asyncio
@respx.mock
async def test_http_failure_keeps_mood_and_emits_one_notice(
    session_factory: async_sessionmaker[AsyncSession],
    fake_llm: FakeLLMClient,
    test_settings: Settings,
) -> None:
    """A 500 from System One leaves mood/journal untouched; one notice only."""
    respx.post(SYSTEMONE_URL).mock(return_value=httpx.Response(500))

    async with _make_client(session_factory, fake_llm, test_settings) as client:
        character_id, conversation_id = await _bootstrap(client)
        async with session_factory() as session:
            before_state = await session.get(MoodState, character_id)
            assert before_state is not None
            before = {axis: float(getattr(before_state, axis)) for axis in MOOD_AXES}

        _, body = await _send_and_stream(client, conversation_id, "Привет!")

        events = _parse_sse_events(body)
        names = [name for name, _ in events]
        assert "reply_completed" in names
        assert names.count("evaluation_unavailable") == 1
        notice = next(data for name, data in events if name == "evaluation_unavailable")
        assert notice["reason_code"] == "http_error"

        async with session_factory() as session:
            after_state = await session.get(MoodState, character_id)
            assert after_state is not None
            for axis in MOOD_AXES:
                assert float(getattr(after_state, axis)) == pytest.approx(
                    before[axis], abs=0.05
                )
            assert await _journal_count(session, character_id=character_id) == 0


@pytest.mark.asyncio
@respx.mock
async def test_invalid_payload_keeps_mood_and_emits_one_notice(
    session_factory: async_sessionmaker[AsyncSession],
    fake_llm: FakeLLMClient,
    test_settings: Settings,
) -> None:
    """A malformed answer is treated as an unavailable evaluation."""
    respx.post(SYSTEMONE_URL).mock(
        return_value=httpx.Response(200, json={"answers": {"joy": {"type": "score"}}})
    )

    async with _make_client(session_factory, fake_llm, test_settings) as client:
        character_id, conversation_id = await _bootstrap(client)

        _, body = await _send_and_stream(client, conversation_id, "Тест")

        names = [name for name, _ in _parse_sse_events(body)]
        assert names.count("evaluation_unavailable") == 1

        async with session_factory() as session:
            assert await _journal_count(session, character_id=character_id) == 0


@pytest.mark.asyncio
@respx.mock
async def test_retry_does_not_apply_evaluation_twice(
    session_factory: async_sessionmaker[AsyncSession],
    fake_llm: FakeLLMClient,
    test_settings: Settings,
) -> None:
    """Reusing the same message id must not duplicate journal rows (feature 002)."""
    respx.post(SYSTEMONE_URL).mock(
        return_value=httpx.Response(200, json=_answers(joy=4))
    )

    async with _make_client(session_factory, fake_llm, test_settings) as client:
        character_id, conversation_id = await _bootstrap(client)
        message_id, _ = await _send_and_stream(client, conversation_id, "Раз")

        async with session_factory() as session:
            first_count = await _journal_count(session, character_id=character_id)
        assert first_count > 0

        async with client.stream(
            "GET",
            f"/api/conversations/{conversation_id}/messages/{message_id}/reply/stream",
        ) as response:
            assert response.status_code == 200
            async for _ in response.aiter_text():
                pass

        async with session_factory() as session:
            second_count = await _journal_count(session, character_id=character_id)
        assert second_count == first_count


@pytest.mark.asyncio
@respx.mock
async def test_previous_scary_context_does_not_turn_happy_message_fearful(
    session_factory: async_sessionmaker[AsyncSession],
    fake_llm: FakeLLMClient,
    test_settings: Settings,
) -> None:
    """History is background, not the scored turn (regression for context bleed).

    A happy message sent after a scary exchange must raise joy rather than fear.
    The stub returns a payload keyed off what the request actually claims to
    assess: if the state leaks the background into the scored slot, the model
    call is malformed and this test fails.
    """
    captured: dict[str, str] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        state = json.loads(request.content)["state"]
        captured["state"] = state
        message_block = state.split("<message>", 1)[1].split("</message>", 1)[0]
        assert "страшно" not in message_block, "context leaked into <message>"
        return httpx.Response(200, json=_answers(joy=4, fear=0, sadness=0))

    respx.post(SYSTEMONE_URL).mock(side_effect=handler)

    async with _make_client(session_factory, fake_llm, test_settings) as client:
        character_id, conversation_id = await _bootstrap(client)

        await _send_and_stream(client, conversation_id, "Мне очень страшно и тревожно.")
        async with session_factory() as session:
            before = await session.get(MoodState, character_id)
            assert before is not None
            joy_before = float(before.joy)
            fear_before = float(before.fear)

        await _send_and_stream(
            client, conversation_id, "Я так счастлив, это лучший день!"
        )

        async with session_factory() as session:
            after = await session.get(MoodState, character_id)
            assert after is not None
            assert float(after.joy) > joy_before
            assert float(after.fear) < fear_before

    assert "<background>" in captured.get("state", "")
