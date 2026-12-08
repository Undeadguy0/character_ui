"""Minimal shared fixtures for chat service and SSE integration tests."""

from __future__ import annotations

from collections.abc import AsyncIterator, Mapping, Sequence
from pathlib import Path
from typing import Any

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)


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
    ) -> None:
        self.chunks: list[str] = (
            list(chunks) if chunks is not None else ["Привет! ", "Как дела?"]
        )
        self.fail_after: int | None = fail_after
        self.error: BaseException | None = error
        self.calls: list[list[Mapping[str, Any]]] = []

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


@pytest.fixture
def fake_llm() -> FakeLLMClient:
    """Fresh fake LLM client with a short multi-chunk reply."""
    return FakeLLMClient()


@pytest.fixture
async def db_engine(tmp_path: Path) -> AsyncIterator[AsyncEngine]:
    """Async SQLAlchemy engine backed by a per-test SQLite file."""
    # Import models so Base.metadata is populated (T026).
    import app.models.message  # noqa: F401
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
) -> AsyncIterator[AsyncClient]:
    """HTTPX ASGI client with test DB and fake LLM dependency overrides."""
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
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    application.dependency_overrides.clear()
