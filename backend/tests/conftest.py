"""Shared fixtures for chat service and SSE integration tests.

Provides an isolated async SQLite DB, ASGI test client, FakeLLMClient, and
optional respx helpers. Test settings use placeholder API keys only.
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Mapping, Sequence
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx
import pytest
import respx
from app.config import Settings
from httpx import ASGITransport, AsyncClient
from pydantic import SecretStr
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

# Placeholder credentials for tests — never real provider secrets.
TEST_API_KEY = "sk-test-placeholder-not-a-real-key"
TEST_LLM_BASE_URL = "https://llm.test.local/v1"
TEST_LLM_MODEL = "test-model"


def assert_settings_secrets_masked(settings: Settings) -> None:
    """Fail if Settings repr/safe_repr expose the raw API key."""
    raw = settings.openai_api_key.get_secret_value()
    if not raw:
        return
    rendered = repr(settings)
    safe = settings.safe_repr()
    assert raw not in rendered, "Settings.__repr__ leaked the API key"
    assert raw not in str(safe), "Settings.safe_repr leaked the API key"
    assert safe.get("openai_api_key") != raw


class FakeLLMClient:
    """LLM test double that yields predetermined text chunks via ``stream_chat``.

    Failure modes (for US2 TDD):
    - ``fail_after=N``: yield N chunks, then raise ``error`` (or a default
      ``RuntimeError``). ``fail_after=0`` fails before any chunk.
    - ``fail_after=None`` (default): never raises from this mechanism.
    """

    def __init__(
        self,
        chunks: Sequence[str] | None = None,
        *,
        fail_after: int | None = None,
        error: BaseException | None = None,
        generate_response: str | None = None,
        generate_error: BaseException | None = None,
    ) -> None:
        self.chunks: list[str] = (
            list(chunks) if chunks is not None else ["Привет! ", "Как дела?"]
        )
        self.fail_after: int | None = fail_after
        self.error: BaseException | None = error
        self.calls: list[list[Mapping[str, Any]]] = []
        # Non-streaming surface used by the lore suggestion service.
        self.generate_response: str = (
            generate_response
            if generate_response is not None
            else (
                '{"proposed_fields": {"lore": "Новая деталь лора."},'
                ' "reason": "Тестовая правка лора."}'
            )
        )
        self.generate_error: BaseException | None = generate_error
        self.generate_calls: list[list[Mapping[str, Any]]] = []

    async def generate_chat(
        self,
        messages: Sequence[Mapping[str, Any]],
        *,
        model: str | None = None,
    ) -> str:
        """Record the prompt and return a configured non-streaming response."""
        del model
        self.generate_calls.append([dict(item) for item in messages])
        if self.generate_error is not None:
            raise self.generate_error
        return self.generate_response

    def _failure(self) -> BaseException:
        if self.error is not None:
            return self.error
        return RuntimeError("simulated LLM failure")

    async def stream_chat(
        self,
        messages: Sequence[Mapping[str, Any]],
        *,
        model: str | None = None,
    ) -> AsyncIterator[str]:
        """Record the prompt and yield configured text deltas (or fail)."""
        del model
        self.calls.append([dict(item) for item in messages])
        for index, chunk in enumerate(self.chunks):
            if self.fail_after is not None and index >= self.fail_after:
                raise self._failure()
            yield chunk
        if self.fail_after is not None and self.fail_after >= len(self.chunks):
            raise self._failure()


def mock_llm_chat_completion_error(
    respx_mock: respx.MockRouter,
    *,
    base_url: str = TEST_LLM_BASE_URL,
    status_code: int = 401,
    message: str = "Invalid API key",
) -> respx.Route:
    """Stub ``POST …/chat/completions`` with a provider-style error body.

    For HTTP-level LLMClient tests (FakeLLMClient covers service/API paths).
    """
    url = f"{base_url.rstrip('/')}/chat/completions"
    return respx_mock.post(url).mock(
        return_value=httpx.Response(
            status_code,
            json={
                "error": {
                    "message": message,
                    "type": "invalid_request_error",
                    "code": "invalid_api_key",
                }
            },
        )
    )


def mock_llm_chat_completion_unreachable(
    respx_mock: respx.MockRouter,
    *,
    base_url: str = TEST_LLM_BASE_URL,
) -> respx.Route:
    """Stub ``POST …/chat/completions`` as a connection failure."""
    url = f"{base_url.rstrip('/')}/chat/completions"
    return respx_mock.post(url).mock(
        side_effect=httpx.ConnectError("connection refused"),
    )


def make_memory_fact_item(**overrides: Any) -> dict[str, Any]:
    """Build a valid extracted-fact item for feature 003 memory tests.

    The shape matches research Decision 2: ``subject_type`` is one of
    ``user|character|friend`` and the item includes ``subject_name``,
    ``fact_key``, ``content``, ``importance``, and ``confidence``.
    """
    item: dict[str, Any] = {
        "subject_type": "user",
        "subject_name": "Алексей",
        "fact_key": "favorite_color",
        "content": "Любит синий цвет",
        "importance": 0.8,
        "confidence": 0.95,
    }
    item.update(overrides)
    return item


def make_fact_extraction_payload(
    *,
    facts: Sequence[Mapping[str, Any]] | None = None,
    fact_overrides: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Build a valid fact-extraction LLM JSON payload for feature 003 tests.

    Matches research Decision 2 contract: top-level ``facts`` list where each
    item contains ``subject_type``, ``subject_name``, ``fact_key``,
    ``content``, ``importance``, and ``confidence``.

    Args:
        facts: Full facts list to use. When provided, items are copied as dicts.
        fact_overrides: Field overrides applied to the default generated fact
            when ``facts`` is not provided.

    Returns:
        JSON-serializable payload dictionary.
    """
    if facts is not None:
        return {"facts": [dict(item) for item in facts]}

    return {"facts": [make_memory_fact_item(**(fact_overrides or {}))]}


def make_conversation_summary_payload(**overrides: Any) -> dict[str, Any]:
    """Build a valid conversation-summary LLM JSON payload for feature 003 tests.

    Test-contract shape used by feature 003 tests: a JSON object with
    ``summary_text`` containing compact summary text. This aligns with the
    plan/research summary-refresh contract (summary text / covered info).

    Args:
        **overrides: Field overrides merged into the default payload.

    Returns:
        JSON-serializable payload dictionary.
    """
    payload: dict[str, Any] = {
        "summary_text": (
            "Пользователь представился как Алексей и сказал, что любит синий цвет."
        ),
    }
    payload.update(overrides)
    return payload


def utc_dt(
    year: int,
    month: int,
    day: int,
    hour: int = 0,
    minute: int = 0,
    second: int = 0,
) -> datetime:
    """Build a deterministic UTC datetime for gap/idempotency tests."""
    return datetime(year, month, day, hour, minute, second, tzinfo=UTC)


def make_story_event_item(**overrides: Any) -> dict[str, Any]:
    """Build a valid story-event item for feature 004 LLM payload tests."""
    item: dict[str, Any] = {
        "happened_at": "2026-12-10T10:00:00Z",
        "title": "Прогулка у моря",
        "content": "Вышла прогуляться к морю и встретила знакомого.",
        "participants": ["знакомый"],
        "is_intimate": False,
        "mood_hint": "calm_positive",
    }
    item.update(overrides)
    return item


def make_story_generation_payload(
    *,
    events: Sequence[Mapping[str, Any]] | None = None,
    event_overrides: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Build a valid story-generation LLM JSON payload for feature 004 tests.

    Matches the generation contract: top-level ``events`` list with items that
    contain ``happened_at``, ``title``, ``content``, ``participants``,
    ``is_intimate``, and ``mood_hint``.

    Args:
        events: Full events list to use. When provided, items are copied as dicts.
        event_overrides: Field overrides applied to the default generated event
            when ``events`` is not provided.

    Returns:
        JSON-serializable payload dictionary.
    """
    if events is not None:
        return {"events": [dict(item) for item in events]}
    return {"events": [make_story_event_item(**(event_overrides or {}))]}


def make_story_contradiction_payload(**overrides: Any) -> dict[str, Any]:
    """Build a valid story consistency-check LLM JSON payload for feature 004 tests.

    Matches the consistency-check contract: ``is_consistent``,
    ``contradiction``, ``needs_explanation``, ``explanation``, and
    ``safe_to_store``.

    Args:
        **overrides: Field overrides merged into the default payload.

    Returns:
        JSON-serializable payload dictionary.
    """
    payload: dict[str, Any] = {
        "is_consistent": True,
        "contradiction": "",
        "needs_explanation": False,
        "explanation": "",
        "safe_to_store": True,
    }
    payload.update(overrides)
    return payload


async def wait_for_background_tasks(*, timeout: float = 2.0) -> None:
    """Wait for pending background asyncio tasks, excluding the current task.

    Intended for integration tests that schedule post-reply memory processing via
    ``asyncio.create_task`` and need deterministic side-effect observation.

    The helper polls until no other pending tasks remain or ``timeout`` elapses.
    It raises exceptions from completed background tasks so failures are visible
    in tests. If unrelated long-lived tasks are still pending at timeout, it
    returns without hanging.
    """
    loop = asyncio.get_running_loop()
    deadline = loop.time() + timeout
    while True:
        current = asyncio.current_task()
        pending = [
            task
            for task in asyncio.all_tasks()
            if task is not current and not task.done()
        ]
        if not pending:
            return

        remaining = deadline - loop.time()
        if remaining <= 0:
            return

        done, _ = await asyncio.wait(
            pending,
            timeout=remaining,
            return_when=asyncio.ALL_COMPLETED,
        )
        if not done:
            return

        for task in done:
            if task.cancelled():
                continue
            exc = task.exception()
            if exc is not None:
                raise exc


@asynccontextmanager
async def open_db_session(
    session_factory: async_sessionmaker[AsyncSession],
) -> AsyncIterator[AsyncSession]:
    """Open an extra async DB session from a test session factory.

    Useful for verifying background-task side effects that committed using a
    separate session from the request-scoped test session.
    """
    async with session_factory() as session:
        yield session


@pytest.fixture
def test_settings() -> Settings:
    """Isolated settings with placeholder secrets (no real provider keys)."""
    settings = Settings(
        openai_base_url=TEST_LLM_BASE_URL,
        openai_model=TEST_LLM_MODEL,
        openai_api_key=SecretStr(TEST_API_KEY),
        database_url="sqlite+aiosqlite:///:memory:",
    )
    assert_settings_secrets_masked(settings)
    return settings


@pytest.fixture
def fake_llm() -> FakeLLMClient:
    """Fresh fake LLM client with a short multi-chunk reply."""
    return FakeLLMClient()


@pytest.fixture
async def db_engine(tmp_path: Path) -> AsyncIterator[AsyncEngine]:
    """Async SQLAlchemy engine backed by a per-test SQLite file."""
    # Import models so Base.metadata is populated (including feature-003 memory).
    import app.models  # noqa: F401
    from app.db import Base

    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'test.db'}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest.fixture
def session_factory(
    db_engine: AsyncEngine,
) -> async_sessionmaker[AsyncSession]:
    """Session factory bound to the per-test engine."""
    return async_sessionmaker(
        db_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )


@pytest.fixture
async def db_session(
    session_factory: async_sessionmaker[AsyncSession],
) -> AsyncIterator[AsyncSession]:
    """Request-scoped-style async session for unit tests."""
    async with session_factory() as session:
        yield session


@pytest.fixture
async def client(
    session_factory: async_sessionmaker[AsyncSession],
    fake_llm: FakeLLMClient,
    test_settings: Settings,
) -> AsyncIterator[AsyncClient]:
    """HTTPX ASGI client with test DB, settings, and fake LLM overrides."""
    from app.dependencies import get_db, get_llm_client, get_settings
    from app.main import create_app

    application = create_app()

    async def override_get_db() -> AsyncIterator[AsyncSession]:
        async with session_factory() as session:
            yield session

    def override_get_llm_client() -> FakeLLMClient:
        return fake_llm

    def override_get_settings() -> Settings:
        return test_settings

    application.dependency_overrides[get_db] = override_get_db
    application.dependency_overrides[get_llm_client] = override_get_llm_client
    application.dependency_overrides[get_settings] = override_get_settings

    transport = ASGITransport(app=application)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    application.dependency_overrides.clear()
