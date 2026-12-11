"""Integration: evaluator failure leaves chat and mood intact (US4 / T030–T031).

Cases (T030): inner evaluator raises, times out, or returns malformed JSON.
In each case the reply still completes, MoodState is unchanged apart from any
decay already due, and no EmotionLog mood-change rows are written.

T031: the informational SSE event ``evaluation_unavailable`` is emitted exactly
once per message and does not abort the reply stream (DECISIONS #5 / FR-011).

May fail on the notice assertion until T032–T033 wire the SSE event — expected
for TDD. Mood/journal/reply assertions should hold once SafeEmotionEvaluator
failure outcomes are honoured in ChatService (T027).
"""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import Any, Literal

import pytest
from app.config import Settings
from app.emotions.types import DEFAULT_BASELINE
from app.evaluator.base import EvaluationInput, EvaluationResult
from app.evaluator.fallback import SafeEmotionEvaluator, wrap_evaluator
from app.evaluator.http_json import EvaluatorMappingError
from app.models.emotion_log import EmotionLog
from app.models.mood import MoodState
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tests.conftest import FakeLLMClient

MOOD_AXES = ("joy", "anger", "sadness", "fear", "interest", "trust")
FailureKind = Literal["raises", "timeout", "malformed_json"]
FAILURE_KINDS: tuple[FailureKind, ...] = ("raises", "timeout", "malformed_json")


class RaisingEmotionEvaluator:
    """Inner evaluator that always raises (unexpected failure)."""

    async def evaluate(self, input: EvaluationInput) -> EvaluationResult:
        del input
        raise RuntimeError("simulated evaluator crash")


class TimeoutEmotionEvaluator:
    """Inner evaluator that surfaces a timeout."""

    async def evaluate(self, input: EvaluationInput) -> EvaluationResult:
        del input
        raise TimeoutError("simulated evaluator timeout")


class MalformedJsonEmotionEvaluator:
    """Inner evaluator that fails as if the HTTP JSON body were unusable."""

    async def evaluate(self, input: EvaluationInput) -> EvaluationResult:
        del input
        raise EvaluatorMappingError("Response body is not valid JSON")


def _make_failing_safe_evaluator(kind: FailureKind) -> SafeEmotionEvaluator:
    """Wrap a failing inner evaluator the same way production DI does."""
    if kind == "raises":
        inner: Any = RaisingEmotionEvaluator()
    elif kind == "timeout":
        inner = TimeoutEmotionEvaluator()
    else:
        inner = MalformedJsonEmotionEvaluator()
    return wrap_evaluator(inner)


def _mood_snapshot(state: MoodState) -> dict[str, float]:
    return {axis: float(getattr(state, axis)) for axis in MOOD_AXES}


async def _bootstrap_conversation(client: AsyncClient) -> tuple[str, str]:
    """Create character+conversation; return (character_id, conversation_id)."""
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


async def _journal_count(
    session: AsyncSession,
    *,
    character_id: str,
) -> int:
    result = await session.execute(
        select(func.count())
        .select_from(EmotionLog)
        .where(EmotionLog.character_id == character_id)
    )
    return int(result.scalar_one())


@pytest.fixture(params=FAILURE_KINDS, ids=list(FAILURE_KINDS))
def failing_safe_evaluator(request: pytest.FixtureRequest) -> SafeEmotionEvaluator:
    """SafeEmotionEvaluator whose inner call fails per parametrized kind."""
    kind: FailureKind = request.param
    return _make_failing_safe_evaluator(kind)


@pytest.fixture
async def client_with_failing_evaluator(
    session_factory: async_sessionmaker[AsyncSession],
    fake_llm: FakeLLMClient,
    test_settings: Settings,
    failing_safe_evaluator: SafeEmotionEvaluator,
) -> AsyncIterator[AsyncClient]:
    """ASGI client with test DB, fake LLM, and failing safe evaluator override."""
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
        return failing_safe_evaluator

    application.dependency_overrides[get_db] = override_get_db
    application.dependency_overrides[get_llm_client] = override_get_llm_client
    application.dependency_overrides[get_settings] = override_get_settings
    application.dependency_overrides[get_safe_evaluator] = override_get_safe_evaluator

    transport = ASGITransport(app=application)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    application.dependency_overrides.clear()


@pytest.fixture
async def client_with_raising_evaluator(
    session_factory: async_sessionmaker[AsyncSession],
    fake_llm: FakeLLMClient,
    test_settings: Settings,
) -> AsyncIterator[AsyncClient]:
    """ASGI client whose safe evaluator always fails with an unexpected raise."""
    from app.dependencies import (
        get_db,
        get_llm_client,
        get_safe_evaluator,
        get_settings,
    )
    from app.main import create_app

    application = create_app()
    safe_evaluator = _make_failing_safe_evaluator("raises")

    async def override_get_db() -> AsyncIterator[AsyncSession]:
        async with session_factory() as session:
            yield session

    def override_get_llm_client() -> FakeLLMClient:
        return fake_llm

    def override_get_settings() -> Settings:
        return test_settings

    def override_get_safe_evaluator() -> SafeEmotionEvaluator:
        return safe_evaluator

    application.dependency_overrides[get_db] = override_get_db
    application.dependency_overrides[get_llm_client] = override_get_llm_client
    application.dependency_overrides[get_settings] = override_get_settings
    application.dependency_overrides[get_safe_evaluator] = override_get_safe_evaluator

    transport = ASGITransport(app=application)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    application.dependency_overrides.clear()


async def test_evaluator_failure_reply_completes_mood_unchanged_no_journal(
    client_with_failing_evaluator: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
    fake_llm: FakeLLMClient,
    failing_safe_evaluator: SafeEmotionEvaluator,
) -> None:
    """T030: raise / timeout / malformed JSON → reply OK, mood + journal intact."""
    del failing_safe_evaluator  # parametrize id only; client already wired

    character_id, conversation_id = await _bootstrap_conversation(
        client_with_failing_evaluator
    )

    async with session_factory() as session:
        before_state = await session.get(MoodState, character_id)
        assert before_state is not None
        before = _mood_snapshot(before_state)
        assert before["joy"] == pytest.approx(DEFAULT_BASELINE)
        assert await _journal_count(session, character_id=character_id) == 0

    fake_llm.chunks = ["Ответ ", "несмотря на сбой."]
    fake_llm.fail_after = None
    expected_content = "".join(fake_llm.chunks)

    create_response = await client_with_failing_evaluator.post(
        f"/api/conversations/{conversation_id}/messages",
        json={"content": "Проверь оценку эмоций"},
    )
    assert create_response.status_code == 201
    message_id = create_response.json()["message"]["id"]
    assert message_id

    body = await _read_sse_body(
        client_with_failing_evaluator,
        conversation_id,
        message_id,
    )
    events = _parse_sse_events(body)
    event_names = [name for name, _ in events]

    assert event_names[0] == "reply_started"
    assert event_names[-1] == "reply_completed"
    assert "reply_failed" not in event_names
    assert events[-1][1]["content"] == expected_content

    async with session_factory() as session:
        after_state = await session.get(MoodState, character_id)
        assert after_state is not None
        after = _mood_snapshot(after_state)
        # Fresh baseline seed ⇒ no decay due; failed eval must not mutate axes.
        assert after == before
        assert await _journal_count(session, character_id=character_id) == 0


async def test_evaluation_unavailable_emitted_once_stream_continues(
    client_with_raising_evaluator: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
    fake_llm: FakeLLMClient,
) -> None:
    """T031: ``evaluation_unavailable`` once per message; SSE still completes."""
    _character_id, conversation_id = await _bootstrap_conversation(
        client_with_raising_evaluator
    )

    fake_llm.chunks = ["Диалог ", "идёт дальше."]
    fake_llm.fail_after = None
    expected_content = "".join(fake_llm.chunks)

    create_response = await client_with_raising_evaluator.post(
        f"/api/conversations/{conversation_id}/messages",
        json={"content": "Сообщение при недоступной оценке"},
    )
    assert create_response.status_code == 201
    message_id = create_response.json()["message"]["id"]

    body = await _read_sse_body(
        client_with_raising_evaluator,
        conversation_id,
        message_id,
    )
    events = _parse_sse_events(body)
    event_names = [name for name, _ in events]

    notice_events = [
        (name, payload) for name, payload in events if name == "evaluation_unavailable"
    ]
    assert len(notice_events) == 1, (
        "expected exactly one evaluation_unavailable SSE event per message"
    )
    notice_payload = notice_events[0][1]
    assert isinstance(notice_payload.get("message"), str)
    assert notice_payload["message"].strip()
    # Optional machine token from SafeEvaluationOutcome.reason_code (T032 schema).
    if "reason_code" in notice_payload and notice_payload["reason_code"] is not None:
        assert isinstance(notice_payload["reason_code"], str)
        assert notice_payload["reason_code"]

    assert event_names[0] == "reply_started"
    assert "reply_chunk" in event_names
    assert event_names[-1] == "reply_completed"
    assert "reply_failed" not in event_names
    assert events[-1][1]["content"] == expected_content
