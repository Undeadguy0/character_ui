"""FastAPI dependency injection hooks for settings, DB, and LLM client."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.db import async_session_factory
from app.llm.client import LLMClient

__all__ = [
    "DbSession",
    "LLMClientDep",
    "SettingsDep",
    "get_db",
    "get_llm_client",
    "get_settings",
]


async def get_db() -> AsyncIterator[AsyncSession]:
    """Yield a request-scoped async database session."""
    async with async_session_factory() as session:
        yield session


def get_llm_client(
    settings: Annotated[Settings, Depends(get_settings)],
) -> LLMClient:
    """Build an OpenAI-compatible LLM client from application settings."""
    return LLMClient.from_settings(settings)


SettingsDep = Annotated[Settings, Depends(get_settings)]
DbSession = Annotated[AsyncSession, Depends(get_db)]
LLMClientDep = Annotated[LLMClient, Depends(get_llm_client)]
