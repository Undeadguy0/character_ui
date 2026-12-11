"""Conversation CRUD service with character ownership checks.

Routers use this service to manage character-scoped chat threads. The service
enforces that a conversation belongs to the expected character before returning
or mutating it.
"""

from __future__ import annotations

import logging
import uuid
from datetime import UTC, datetime

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.character import CharacterProfile
from app.models.conversation import Conversation
from app.models.message import Message
from app.services.character_service import CharacterNotFoundError

logger = logging.getLogger(__name__)


class ConversationServiceError(Exception):
    """Base error for conversation service operations."""


class ConversationNotFoundError(ConversationServiceError):
    """Raised when a requested conversation does not exist."""

    def __init__(self, conversation_id: str) -> None:
        self.conversation_id = conversation_id
        super().__init__(f"Conversation {conversation_id!r} not found")


class ConversationOwnershipError(ConversationServiceError):
    """Raised when a conversation does not belong to the expected character."""

    def __init__(self, *, conversation_id: str, character_id: str) -> None:
        self.conversation_id = conversation_id
        self.character_id = character_id
        super().__init__(
            "Conversation "
            f"{conversation_id!r} does not belong to character {character_id!r}"
        )


def _utcnow() -> datetime:
    """Return the current UTC timestamp."""
    return datetime.now(UTC)


def _normalize_title(value: str | None) -> str | None:
    """Normalize an optional conversation title."""
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned or None


class ConversationService:
    """Conversation operations scoped to character ownership."""

    def __init__(self, *, session: AsyncSession) -> None:
        self._session = session

    async def get_conversation(self, conversation_id: str) -> Conversation:
        """Return a conversation by id or raise ``ConversationNotFoundError``."""
        conversation = await self._session.get(Conversation, conversation_id)
        if conversation is None:
            raise ConversationNotFoundError(conversation_id)
        return conversation

    async def get_conversation_for_character(
        self,
        *,
        character_id: str,
        conversation_id: str,
    ) -> Conversation:
        """Return a conversation after enforcing character ownership.

        Raises ``ConversationNotFoundError`` when the conversation does not exist
        and ``ConversationOwnershipError`` when it belongs to another character.
        """
        conversation = await self.get_conversation(conversation_id)
        self.assert_conversation_belongs_to_character(
            conversation=conversation,
            character_id=character_id,
        )
        return conversation

    def assert_conversation_belongs_to_character(
        self,
        *,
        conversation: Conversation,
        character_id: str,
    ) -> None:
        """Raise when ``conversation`` is not owned by ``character_id``."""
        if conversation.character_id != character_id:
            raise ConversationOwnershipError(
                conversation_id=conversation.id,
                character_id=character_id,
            )

    async def list_conversations(self, character_id: str) -> list[Conversation]:
        """List conversations for a character, newest updated first."""
        await self._require_character(character_id)
        stmt = (
            select(Conversation)
            .where(Conversation.character_id == character_id)
            .order_by(Conversation.updated_at.desc(), Conversation.created_at.desc())
        )
        result = await self._session.scalars(stmt)
        return list(result.all())

    async def create_conversation(
        self,
        *,
        character_id: str,
        title: str | None = None,
        now: datetime | None = None,
    ) -> Conversation:
        """Create a new conversation for an existing character."""
        await self._require_character(character_id)
        moment = now or _utcnow()
        conversation = Conversation(
            id=str(uuid.uuid4()),
            character_id=character_id,
            title=_normalize_title(title),
            created_at=moment,
            updated_at=moment,
        )
        self._session.add(conversation)
        await self._session.commit()
        await self._session.refresh(conversation)
        logger.info(
            "Created conversation id=%s character_id=%s",
            conversation.id,
            character_id,
        )
        return conversation

    async def update_conversation(
        self,
        conversation_id: str,
        *,
        title: str | None = None,
        now: datetime | None = None,
    ) -> Conversation:
        """Update mutable conversation fields (currently title only)."""
        conversation = await self.get_conversation(conversation_id)
        moment = now or _utcnow()
        if title is not None:
            conversation.title = _normalize_title(title)
        conversation.updated_at = moment
        await self._session.commit()
        await self._session.refresh(conversation)
        return conversation

    async def touch_conversation(
        self,
        conversation_id: str,
        *,
        now: datetime | None = None,
    ) -> None:
        """Update ``updated_at`` for a conversation after message activity."""
        conversation = await self.get_conversation(conversation_id)
        conversation.updated_at = now or _utcnow()
        await self._session.flush()

    async def delete_conversation(self, conversation_id: str) -> None:
        """Delete a conversation and its messages only.

        Character-level data (memory/stories/mood/style/news) is intentionally
        not affected.
        """
        conversation = await self.get_conversation(conversation_id)
        await self._session.execute(
            delete(Message).where(Message.conversation_id == conversation.id)
        )
        await self._session.delete(conversation)
        await self._session.commit()
        logger.info("Deleted conversation id=%s", conversation_id)

    async def _require_character(self, character_id: str) -> CharacterProfile:
        """Return character or raise ``CharacterNotFoundError``."""
        character = await self._session.get(CharacterProfile, character_id)
        if character is None:
            raise CharacterNotFoundError(character_id)
        return character


__all__ = [
    "CharacterNotFoundError",
    "ConversationNotFoundError",
    "ConversationOwnershipError",
    "ConversationService",
    "ConversationServiceError",
]
