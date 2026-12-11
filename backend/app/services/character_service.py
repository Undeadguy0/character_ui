"""Character CRUD service with explicit cascade delete helpers.

This service owns character-profile persistence boundaries used by API routers:
- lookup/list/create/update/delete for ``CharacterProfile``;
- default mood/style bootstrap for newly created characters;
- declarative friend-list replacement;
- explicit transactional cascade delete in the order required by data-model.md.
"""

from __future__ import annotations

import logging
import uuid
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.emotions.types import EmotionAxis
from app.models.character import CharacterProfile
from app.models.character_friend import CharacterFriend
from app.models.conversation import Conversation
from app.models.emotion_log import EmotionLog
from app.models.lore_suggestion import LoreSuggestion
from app.models.memory import ConversationSummary, MemoryFact
from app.models.message import Message
from app.models.mood import MoodState
from app.models.news import NewsItem, NewsSource
from app.models.story import StoryEvent
from app.models.style import StyleChangeEvent, StyleProfile
from app.services.style_service import _build_default_style_profile

logger = logging.getLogger(__name__)


class CharacterServiceError(Exception):
    """Base error for character service operations."""


class CharacterNotFoundError(CharacterServiceError):
    """Raised when a requested character profile does not exist."""

    def __init__(self, character_id: str) -> None:
        self.character_id = character_id
        super().__init__(f"Character profile {character_id!r} not found")


@dataclass(slots=True, frozen=True)
class CharacterFriendInput:
    """Declarative friend payload used when creating/updating a character."""

    name: str
    relationship: str | None = None
    notes: str | None = None


def _utcnow() -> datetime:
    """Return the current UTC timestamp."""
    return datetime.now(UTC)


def _normalize_optional_text(value: str | None) -> str | None:
    """Normalize optional text by trimming whitespace and mapping empty to None."""
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned or None


def _normalize_required_name(value: str) -> str:
    """Validate and normalize a required character name."""
    cleaned = value.strip()
    if not cleaned:
        raise ValueError("Character name must not be empty")
    return cleaned


def _build_initial_mood_state(profile: CharacterProfile, *, now: datetime) -> MoodState:
    """Create an initial mood state from character baseline values."""
    return MoodState(
        character_id=profile.id,
        joy=float(profile.baseline_joy),
        anger=float(profile.baseline_anger),
        sadness=float(profile.baseline_sadness),
        fear=float(profile.baseline_fear),
        interest=float(profile.baseline_interest),
        trust=float(profile.baseline_trust),
        updated_at=now,
    )


def _build_default_profile(
    *,
    character_id: str,
    name: str,
    system_prompt: str,
    backstory: str | None,
    lore: str | None,
    city: str | None,
    country: str | None,
    now: datetime,
) -> CharacterProfile:
    """Build a new character profile with neutral/default emotion traits.

    New characters start from the same neutral baseline/sensitivity/half-life
    defaults as the seeded default character. Persona text is stored as provided
    (empty string is allowed and means "use default prompt seed at build time").
    """
    # Local import keeps service import lightweight and avoids circular imports.
    from app.emotions.types import (
        DEFAULT_BASELINE,
        DEFAULT_HALF_LIFE_HOURS,
        DEFAULT_SENSITIVITY,
    )

    return CharacterProfile(
        id=character_id,
        name=name,
        system_prompt=system_prompt,
        backstory=backstory,
        lore=lore,
        city=city,
        country=country,
        baseline_joy=DEFAULT_BASELINE,
        baseline_anger=DEFAULT_BASELINE,
        baseline_sadness=DEFAULT_BASELINE,
        baseline_fear=DEFAULT_BASELINE,
        baseline_interest=DEFAULT_BASELINE,
        baseline_trust=DEFAULT_BASELINE,
        sensitivity_joy=DEFAULT_SENSITIVITY,
        sensitivity_anger=DEFAULT_SENSITIVITY,
        sensitivity_sadness=DEFAULT_SENSITIVITY,
        sensitivity_fear=DEFAULT_SENSITIVITY,
        sensitivity_interest=DEFAULT_SENSITIVITY,
        sensitivity_trust=DEFAULT_SENSITIVITY,
        decay_half_life_joy_hours=float(DEFAULT_HALF_LIFE_HOURS[EmotionAxis.JOY]),
        decay_half_life_anger_hours=float(DEFAULT_HALF_LIFE_HOURS[EmotionAxis.ANGER]),
        decay_half_life_sadness_hours=float(
            DEFAULT_HALF_LIFE_HOURS[EmotionAxis.SADNESS]
        ),
        decay_half_life_fear_hours=float(DEFAULT_HALF_LIFE_HOURS[EmotionAxis.FEAR]),
        decay_half_life_interest_hours=float(
            DEFAULT_HALF_LIFE_HOURS[EmotionAxis.INTEREST]
        ),
        decay_half_life_trust_hours=float(DEFAULT_HALF_LIFE_HOURS[EmotionAxis.TRUST]),
        created_at=now,
        updated_at=now,
    )


def _normalize_friend_inputs(
    friends: Sequence[CharacterFriendInput | Mapping[str, Any]],
) -> list[CharacterFriendInput]:
    """Normalize and validate declarative friend payload items."""
    normalized: list[CharacterFriendInput] = []
    for item in friends:
        if isinstance(item, CharacterFriendInput):
            raw_name = item.name
            relationship = item.relationship
            notes = item.notes
        else:
            raw_name = str(item.get("name", ""))
            relationship_raw = item.get("relationship")
            notes_raw = item.get("notes")
            relationship = (
                str(relationship_raw) if relationship_raw is not None else None
            )
            notes = str(notes_raw) if notes_raw is not None else None
        name = raw_name.strip()
        if not name:
            raise ValueError("Friend name must not be empty")
        normalized.append(
            CharacterFriendInput(
                name=name,
                relationship=_normalize_optional_text(relationship),
                notes=_normalize_optional_text(notes),
            )
        )
    return normalized


class CharacterService:
    """Character profile operations and explicit cascade delete helpers."""

    def __init__(self, *, session: AsyncSession) -> None:
        self._session = session

    async def list_characters(self) -> list[CharacterProfile]:
        """Return all characters ordered by creation time (stable)."""
        stmt = select(CharacterProfile).order_by(
            CharacterProfile.created_at.asc(), CharacterProfile.id.asc()
        )
        result = await self._session.scalars(stmt)
        return list(result.all())

    async def get_character(self, character_id: str) -> CharacterProfile:
        """Return a character by id or raise ``CharacterNotFoundError``."""
        character = await self._session.get(CharacterProfile, character_id)
        if character is None:
            raise CharacterNotFoundError(character_id)
        return character

    async def get_character_or_none(self, character_id: str) -> CharacterProfile | None:
        """Return a character by id, or ``None`` when it does not exist."""
        return await self._session.get(CharacterProfile, character_id)

    async def create_character(
        self,
        *,
        name: str,
        system_prompt: str = "",
        backstory: str | None = None,
        lore: str | None = None,
        city: str | None = None,
        country: str | None = None,
        friends: Sequence[CharacterFriendInput | Mapping[str, Any]] | None = None,
        now: datetime | None = None,
    ) -> CharacterProfile:
        """Create a character with initial mood state and default style profile.

        The operation commits atomically so a partially initialized character is
        not left behind.
        """
        moment = now or _utcnow()
        profile = _build_default_profile(
            character_id=str(uuid.uuid4()),
            name=_normalize_required_name(name),
            system_prompt=system_prompt or "",
            backstory=_normalize_optional_text(backstory),
            lore=_normalize_optional_text(lore),
            city=_normalize_optional_text(city),
            country=_normalize_optional_text(country),
            now=moment,
        )
        self._session.add(profile)
        await self._session.flush()

        # Initial mood state at profile baselines.
        self._session.add(_build_initial_mood_state(profile, now=moment))

        # Default style profile/corridors (same defaults as style service bootstrap).
        self._session.add(_build_default_style_profile(profile.id))

        if friends:
            await self._replace_friends(profile.id, friends, now=moment)

        await self._session.commit()
        await self._session.refresh(profile)
        logger.info("Created character id=%s name=%r", profile.id, profile.name)
        return profile

    async def update_character(
        self,
        character_id: str,
        *,
        name: str | None = None,
        system_prompt: str | None = None,
        backstory: str | None = None,
        lore: str | None = None,
        city: str | None = None,
        country: str | None = None,
        friends: Sequence[CharacterFriendInput | Mapping[str, Any]] | None = None,
        now: datetime | None = None,
    ) -> CharacterProfile:
        """Apply a partial character update.

        When ``friends`` is provided, the friend list is replaced declaratively.
        When ``friends`` is ``None``, existing friends are left unchanged.
        """
        profile = await self.get_character(character_id)
        moment = now or _utcnow()

        if name is not None:
            profile.name = _normalize_required_name(name)
        if system_prompt is not None:
            profile.system_prompt = system_prompt
        if backstory is not None:
            profile.backstory = _normalize_optional_text(backstory)
        if lore is not None:
            profile.lore = _normalize_optional_text(lore)
        if city is not None:
            profile.city = _normalize_optional_text(city)
        if country is not None:
            profile.country = _normalize_optional_text(country)

        if friends is not None:
            await self._replace_friends(profile.id, friends, now=moment)

        profile.updated_at = moment
        await self._session.commit()
        await self._session.refresh(profile)
        return profile

    async def delete_character(self, character_id: str) -> None:
        """Delete a character and all related data in explicit cascade order.

        The order follows ``specs/008-multi-character-and-conversations/data-model.md``
        so deletion is predictable even when SQLite FK enforcement/cascade behavior
        differs by runtime configuration.
        """
        profile = await self.get_character(character_id)
        await self._cascade_delete_character_data(profile.id)
        await self._session.delete(profile)
        await self._session.commit()
        logger.info("Deleted character id=%s and related data", character_id)

    async def _replace_friends(
        self,
        character_id: str,
        friends: Sequence[CharacterFriendInput | Mapping[str, Any]],
        *,
        now: datetime,
    ) -> None:
        """Replace all friends for a character with a declarative payload."""
        normalized = _normalize_friend_inputs(friends)
        await self._session.execute(
            delete(CharacterFriend).where(CharacterFriend.character_id == character_id)
        )
        for item in normalized:
            self._session.add(
                CharacterFriend(
                    character_id=character_id,
                    name=item.name,
                    relationship=item.relationship,
                    notes=item.notes,
                    created_at=now,
                    updated_at=now,
                )
            )
        await self._session.flush()

    async def list_friends(self, character_id: str) -> list[CharacterFriend]:
        """Return friends for a character ordered by name then id."""
        await self.get_character(character_id)
        stmt = (
            select(CharacterFriend)
            .where(CharacterFriend.character_id == character_id)
            .order_by(CharacterFriend.name.asc(), CharacterFriend.id.asc())
        )
        result = await self._session.scalars(stmt)
        return list(result.all())

    async def _cascade_delete_character_data(self, character_id: str) -> None:
        """Delete character-owned rows in data-model cascade order."""
        # 1. lore_suggestions
        await self._session.execute(
            delete(LoreSuggestion).where(LoreSuggestion.character_id == character_id)
        )
        # 2. style_change_events
        await self._session.execute(
            delete(StyleChangeEvent).where(
                StyleChangeEvent.character_id == character_id
            )
        )
        # 3. style_profiles
        await self._session.execute(
            delete(StyleProfile).where(StyleProfile.character_id == character_id)
        )
        # 4. news_items
        await self._session.execute(
            delete(NewsItem).where(NewsItem.character_id == character_id)
        )
        # 5. news_sources
        await self._session.execute(
            delete(NewsSource).where(NewsSource.character_id == character_id)
        )
        # 6. story_events
        await self._session.execute(
            delete(StoryEvent).where(StoryEvent.character_id == character_id)
        )
        # 7. emotion_log
        await self._session.execute(
            delete(EmotionLog).where(EmotionLog.character_id == character_id)
        )
        # 8. memory_facts
        await self._session.execute(
            delete(MemoryFact).where(MemoryFact.character_id == character_id)
        )
        # 9. conversation_summaries
        await self._session.execute(
            delete(ConversationSummary).where(
                ConversationSummary.character_id == character_id
            )
        )

        conversation_ids = list(
            await self._session.scalars(
                select(Conversation.id).where(Conversation.character_id == character_id)
            )
        )
        if conversation_ids:
            # 10. messages (by character conversations)
            await self._session.execute(
                delete(Message).where(Message.conversation_id.in_(conversation_ids))
            )
            # 11. conversations
            await self._session.execute(
                delete(Conversation).where(Conversation.id.in_(conversation_ids))
            )
        else:
            # No conversations; still run defensive delete by character for safety.
            await self._session.execute(
                delete(Conversation).where(Conversation.character_id == character_id)
            )

        # 12. mood_states
        await self._session.execute(
            delete(MoodState).where(MoodState.character_id == character_id)
        )
        # 13. character_friends
        await self._session.execute(
            delete(CharacterFriend).where(CharacterFriend.character_id == character_id)
        )
        # 14. character_profiles row is deleted by caller after this helper.

        await self._session.flush()


__all__ = [
    "CharacterFriendInput",
    "CharacterNotFoundError",
    "CharacterService",
    "CharacterServiceError",
]
