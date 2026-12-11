"""Async SQLAlchemy engine, session factory, and metadata base."""

from __future__ import annotations

from collections.abc import AsyncIterator
from pathlib import Path

from sqlalchemy import event
from sqlalchemy.engine.url import make_url
from sqlalchemy.ext.asyncio import (
    AsyncAttrs,
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.config import get_settings


class Base(AsyncAttrs, DeclarativeBase):
    """Declarative base for ORM models."""


def ensure_sqlite_parent_dir(database_url: str) -> None:
    """Create the parent directory for a SQLite file URL if it is missing."""
    url = make_url(database_url)
    if url.get_backend_name() != "sqlite":
        return
    database = url.database
    if not database or database == ":memory:":
        return
    parent = Path(database).expanduser().resolve().parent
    parent.mkdir(parents=True, exist_ok=True)


def create_engine() -> AsyncEngine:
    """Create an async engine from application settings."""
    settings = get_settings()
    ensure_sqlite_parent_dir(settings.database_url)
    return create_async_engine(settings.database_url, echo=False)


engine: AsyncEngine = create_engine()


@event.listens_for(engine.sync_engine, "connect")
def _set_sqlite_pragma(dbapi_connection: object, _connection_record: object) -> None:
    """Enable SQLite foreign key enforcement for each connection."""
    cursor = dbapi_connection.cursor()  # type: ignore[attr-defined]
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


async_session_factory: async_sessionmaker[AsyncSession] = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def init_db() -> None:
    """Initialize database schema for local runtime.

    Feature 008 uses Alembic as the source of truth for schema evolution.
    This startup helper keeps ``create_all()`` as a pragmatic fallback for fresh
    local databases and for tests that build schema directly, so the app remains
    runnable before/without applying migrations manually. It does not seed
    domain data and must not recreate deleted characters.

    For an existing database with Alembic revisions, apply migrations with
    ``alembic upgrade head`` (from ``backend/``) before relying on new schema.
    """
    # Import models so all ORM tables are registered on Base.metadata.
    import app.models  # noqa: F401

    ensure_sqlite_parent_dir(get_settings().database_url)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def get_session() -> AsyncIterator[AsyncSession]:
    """Yield an async session and close it afterward."""
    async with async_session_factory() as session:
        yield session
