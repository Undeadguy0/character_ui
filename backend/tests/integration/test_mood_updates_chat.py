"""Integration: mood rises after chat with high-confidence joy (US1 / T025).

Intended flow (T027): POST user message → SSE reply stream runs decay/evaluate/
apply before LLM → joy increases and all axes stay in [0, 1].

Uses a fake SafeEmotionEvaluator via DI override (get_safe_evaluator) and reads
MoodState from the test DB (mood HTTP API is US2/T038, not required here).
May fail until T026–T028 wire evaluation into ChatService — expected for TDD.
"""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import Any

import pytest
from app.config import Settings
from app.emotions.types import DEFAULT_BASELINE, EmotionAxis
from app.evaluator.base import EvaluationInput, EvaluationResult
from app.evaluator.fallback import SafeEmotionEvaluator, wrap_evaluator
from app.models.mood import MoodState
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tests.conftest import FakeLLMClient

# High confidence (above c0=0.5) and a clear positive joy delta for US1.
FAKE_JOY_DELTA = 0.8
FAKE_CONFIDENCE = 0.95
MOOD_AXES = ("joy", "anger", "sadness", "fear", "interest", "trust")


class FakeEmotionEvaluator:
    """Deterministic evaluator double returning a fixed EvaluationResult."""

    def __init__(self, result: EvaluationResult) -> None:
        self.result = result
        self.calls: list[EvaluationInput] = []

    async def evaluate(self, input: EvaluationInput) -> EvaluationResult:
        self.calls.append(input)
        return self.result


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


async def _bootstrap_conversation(client: AsyncClient) -> tuple[str, str]:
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
    return character_id, conv_resp.json()["conversation"]["id"]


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


@pytest.fixture
def fake_emotion_evaluator() -> FakeEmotionEvaluator:
    """Deterministic high-confidence positive joy evaluation."""
    return FakeEmotionEvaluator(
        EvaluationResult(
            deltas={EmotionAxis.JOY: FAKE_JOY_DELTA},
            confidence=FAKE_CONFIDENCE,
            raw={"joy": FAKE_JOY_DELTA, "confidence": FAKE_CONFIDENCE},
            provider="fake",
        )
    )


@pytest.fixture
def fake_safe_evaluator(
    fake_emotion_evaluator: FakeEmotionEvaluator,
) -> SafeEmotionEvaluator:
    """Safe wrapper around the fake evaluator (chat DI surface)."""
    return wrap_evaluator(fake_emotion_evaluator)


@pytest.fixture
async def client_with_fake_evaluator(
    session_factory: async_sessionmaker[AsyncSession],
    fake_llm: FakeLLMClient,
    test_settings: Settings,
    fake_safe_evaluator: SafeEmotionEvaluator,
) -> AsyncIterator[AsyncClient]:
    """ASGI client with test DB, fake LLM, and fake safe evaluator overrides."""
    from app.dependencies import (
        get_db,
        get_llm_client,
        get_safe_evaluator,
        get_settings,
    )
    from app.main import create_app

    application = create_app()

    async def override_get_db() -> AsyncIterator[AsyncSession]:
        async with session_factory() as session:
            yield session

    def override_get_llm_client() -> FakeLLMClient:
        return fake_llm

    def override_get_settings() -> Settings:
        return test_settings

    def override_get_safe_evaluator() -> SafeEmotionEvaluator:
        return fake_safe_evaluator

    application.dependency_overrides[get_db] = override_get_db
    application.dependency_overrides[get_llm_client] = override_get_llm_client
    application.dependency_overrides[get_settings] = override_get_settings
    application.dependency_overrides[get_safe_evaluator] = override_get_safe_evaluator

    transport = ASGITransport(app=application)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    application.dependency_overrides.clear()


async def test_positive_joy_evaluation_increases_mood_within_bounds(
    client_with_fake_evaluator: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
    fake_llm: FakeLLMClient,
    fake_emotion_evaluator: FakeEmotionEvaluator,
) -> None:
    """POST + SSE with high-confidence joy delta raises joy; axes stay in [0, 1]."""
    character_id, conversation_id = await _bootstrap_conversation(
        client_with_fake_evaluator
    )

    async with session_factory() as session:
        before = await session.get(MoodState, character_id)
        assert before is not None
        joy_before = float(before.joy)
        assert joy_before == pytest.approx(DEFAULT_BASELINE)

    fake_llm.chunks = ["Рада ", "слышать!"]
    fake_llm.fail_after = None

    create_response = await client_with_fake_evaluator.post(
        f"/api/conversations/{conversation_id}/messages",
        json={"content": "Мне сегодня очень радостно!"},
    )
    assert create_response.status_code == 201
    message_id = create_response.json()["message"]["id"]
    assert message_id

    body = await _read_sse_body(client_with_fake_evaluator, conversation_id, message_id)
    events = _parse_sse_events(body)
    event_names = [name for name, _ in events]
    assert event_names[0] == "reply_started"
    assert event_names[-1] == "reply_completed"

    # Evaluator must have been consulted during the reply stream (T027 wiring).
    assert fake_emotion_evaluator.calls

    async with session_factory() as session:
        after = await session.get(MoodState, character_id)
        assert after is not None
        joy_after = float(after.joy)
        assert joy_after > joy_before
        for axis in MOOD_AXES:
            value = float(getattr(after, axis))
            assert 0.0 <= value <= 1.0, f"{axis}={value} out of [0, 1]"
