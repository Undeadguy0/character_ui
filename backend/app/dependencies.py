"""FastAPI dependency injection hooks for settings, DB, and LLM client."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.db import async_session_factory
from app.llm.client import LLMClient
from app.services.chat_service import ChatService

__all__ = [
    "ChatServiceDep",
    "DbSession",
    "LLMClientDep",
    "SettingsDep",
    "get_chat_service",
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


def get_chat_service(
    session: Annotated[AsyncSession, Depends(get_db)],
    llm_client: Annotated[LLMClient, Depends(get_llm_client)],
) -> ChatService:
    """Build a chat service with the request DB session and LLM client."""
    return ChatService(session=session, llm_client=llm_client)


SettingsDep = Annotated[Settings, Depends(get_settings)]
DbSession = Annotated[AsyncSession, Depends(get_db)]
LLMClientDep = Annotated[LLMClient, Depends(get_llm_client)]
ChatServiceDep = Annotated[ChatService, Depends(get_chat_service)]
