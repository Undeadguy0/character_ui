"""FastAPI dependency injection hooks for settings, DB, LLM, and mood.

Emotion engine note: ``apply_evaluation`` in ``app.emotions.engine`` is a pure
function with no request state. Services should import it directly; a thin
``get_apply_evaluation`` provider exists only for call sites that prefer Deps.
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Callable
from typing import TYPE_CHECKING, Annotated

from fastapi import Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

if TYPE_CHECKING:
    from app.services.news_service import NewsService  # type: ignore[import-not-found]
    from app.services.story_service import (
        StoryService,  # type: ignore[import-not-found]
    )
    from app.services.style_service import (
        StyleService,  # type: ignore[import-not-found]
    )
else:
    # Runtime placeholders so module-level Annotated aliases remain evaluable
    # before the service modules define these classes.
    NewsService = object  # type: ignore[assignment,misc]
    StoryService = object  # type: ignore[assignment,misc]
    StyleService = object  # type: ignore[assignment,misc]

from app.config import Settings, get_settings
from app.db import async_session_factory
from app.emotions.engine import MoodApplyResult, ProfileTraits, apply_evaluation
from app.emotions.types import EmotionVector
from app.evaluator.base import EvaluationResult
from app.evaluator.factory import build_evaluator
from app.evaluator.fallback import SafeEmotionEvaluator, wrap_evaluator
from app.llm.client import LLMClient
from app.models.character import CharacterProfile
from app.services.character_service import CharacterNotFoundError, CharacterService
from app.services.chat_service import ChatService
from app.services.conversation_service import ConversationService
from app.services.lore_suggestion_service import LoreSuggestionService
from app.services.memory_service import MemoryService
from app.services.mood_service import MoodService
from app.services.settings_service import SettingsService

ApplyEvaluationFn = Callable[
    [ProfileTraits, EmotionVector, EvaluationResult],
    MoodApplyResult,
]

__all__ = [
    "ApplyEvaluationDep",
    "ApplyEvaluationFn",
    "CharacterByIdDep",
    "CharacterServiceDep",
    "ChatServiceDep",
    "ConversationServiceDep",
    "DbSession",
    "LLMClientDep",
    "LoreSuggestionServiceDep",
    "MemoryServiceDep",
    "MoodServiceDep",
    "NewsServiceDep",
    "SafeEvaluatorDep",
    "SettingsDep",
    "SettingsServiceDep",
    "StoryServiceDep",
    "StyleServiceDep",
    "get_apply_evaluation",
    "get_character_or_404",
    "get_character_service",
    "get_chat_service",
    "get_conversation_service",
    "get_db",
    "get_llm_client",
    "get_lore_suggestion_service",
    "get_memory_service",
    "get_mood_service",
    "get_news_service",
    "get_safe_evaluator",
    "get_settings",
    "get_settings_service",
    "get_story_service",
    "get_style_service",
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
    mood_service: Annotated[MoodService, Depends(get_mood_service)],
    safe_evaluator: Annotated[SafeEmotionEvaluator, Depends(get_safe_evaluator)],
) -> ChatService:
    """Build a chat service with DB, LLM, mood orchestration, and safe evaluator."""
    return ChatService(
        session=session,
        llm_client=llm_client,
        mood_service=mood_service,
        safe_evaluator=safe_evaluator,
    )


def get_safe_evaluator(
    settings: Annotated[Settings, Depends(get_settings)],
) -> SafeEmotionEvaluator:
    """Build the Settings-configured evaluator wrapped for chat failure signals."""
    inner = build_evaluator(settings)
    return wrap_evaluator(inner, timeout_sec=settings.evaluator_timeout_sec)


def get_mood_service(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> MoodService:
    """Build a mood service bound to the request DB session."""
    return MoodService(session=session)


def get_memory_service() -> MemoryService:
    """Build a memory service (stateless; DB session passed per call)."""
    return MemoryService()


def get_news_service(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> NewsService:
    """Build a news service bound to the request DB session.

    The NewsService import is local to avoid import-time failure while the
    news_service module does not yet define the class.
    """
    from app.services.news_service import NewsService  # type: ignore[import-not-found]

    return NewsService(session=session)


def get_style_service(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> StyleService:
    """Build a style service bound to the request DB session.

    The StyleService import is local to avoid import-time failure while the
    style_service module does not yet define the class.
    """
    from app.services.style_service import (
        StyleService,  # type: ignore[import-not-found]
    )

    return StyleService(session=session)


def get_settings_service(
    session: Annotated[AsyncSession, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> SettingsService:
    """Build a settings service bound to the request DB session and app settings."""
    return SettingsService(session=session, settings=settings)


def get_character_service(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> CharacterService:
    """Build a character service bound to the request DB session."""
    return CharacterService(session=session)


async def get_character_or_404(
    character_id: str,
    character_service: Annotated[CharacterService, Depends(get_character_service)],
) -> CharacterProfile:
    """Load a character by id or fail with 404.

    Intended for character-scoped routers. This never creates a default
    character and does not fall back to any implicit context.
    """
    try:
        return await character_service.get_character(character_id)
    except CharacterNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Character not found",
        ) from exc


def get_conversation_service(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ConversationService:
    """Build a conversation service bound to the request DB session."""
    return ConversationService(session=session)


def get_lore_suggestion_service(
    session: Annotated[AsyncSession, Depends(get_db)],
    llm_client: Annotated[LLMClient, Depends(get_llm_client)],
) -> LoreSuggestionService:
    """Build a lore suggestion service bound to DB session and LLM client."""
    return LoreSuggestionService(session=session, llm_client=llm_client)


def get_story_service(
    session: Annotated[AsyncSession, Depends(get_db)],
    llm_client: Annotated[LLMClient, Depends(get_llm_client)],
    mood_service: Annotated[MoodService, Depends(get_mood_service)],
    safe_evaluator: Annotated[SafeEmotionEvaluator, Depends(get_safe_evaluator)],
) -> StoryService:
    """Build a story service with DB, LLM, mood, and safe evaluator dependencies.

    The StoryService import is local to avoid import-time failure while the
    story_service module is not yet implemented.
    """
    from app.services.story_service import (
        StoryService,  # type: ignore[import-not-found]
    )

    return StoryService(
        session=session,
        llm_client=llm_client,
        mood_service=mood_service,
        safe_evaluator=safe_evaluator,
    )


def get_apply_evaluation() -> ApplyEvaluationFn:
    """Return the pure emotion-engine apply function (no request state)."""
    return apply_evaluation


SettingsDep = Annotated[Settings, Depends(get_settings)]
DbSession = Annotated[AsyncSession, Depends(get_db)]
LLMClientDep = Annotated[LLMClient, Depends(get_llm_client)]
ChatServiceDep = Annotated[ChatService, Depends(get_chat_service)]
SafeEvaluatorDep = Annotated[SafeEmotionEvaluator, Depends(get_safe_evaluator)]
MoodServiceDep = Annotated[MoodService, Depends(get_mood_service)]
MemoryServiceDep = Annotated[MemoryService, Depends(get_memory_service)]
NewsServiceDep = Annotated[NewsService, Depends(get_news_service)]
StoryServiceDep = Annotated[StoryService, Depends(get_story_service)]
StyleServiceDep = Annotated[StyleService, Depends(get_style_service)]
SettingsServiceDep = Annotated[SettingsService, Depends(get_settings_service)]
CharacterServiceDep = Annotated[CharacterService, Depends(get_character_service)]
CharacterByIdDep = Annotated[CharacterProfile, Depends(get_character_or_404)]
ConversationServiceDep = Annotated[
    ConversationService, Depends(get_conversation_service)
]
LoreSuggestionServiceDep = Annotated[
    LoreSuggestionService, Depends(get_lore_suggestion_service)
]
ApplyEvaluationDep = Annotated[ApplyEvaluationFn, Depends(get_apply_evaluation)]
