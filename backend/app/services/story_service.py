"""Story timeline service: gap detection, idempotency guards, and timeline reads.

This module owns feature-004 story-gap primitives. Later tasks extend generation,
consistency checks, and mood impact on top of these safe/no-op foundations.
"""

from __future__ import annotations

import logging
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any, Protocol

from sqlalchemy import exists, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.character import DEFAULT_CHARACTER_ID
from app.models.message import DEFAULT_CONVERSATION_ID, Message, MessageRole
from app.models.story import StoryEvent

logger = logging.getLogger(__name__)

DEFAULT_MEANINGFUL_GAP_MINUTES = 30
DEFAULT_MEANINGFUL_GAP = timedelta(minutes=DEFAULT_MEANINGFUL_GAP_MINUTES)
DEFAULT_STORY_LIST_LIMIT = 50
MAX_STORY_LIST_LIMIT = 200


class SupportsGenerateChat(Protocol):
    """LLM client surface used by future story generation/check steps."""

    async def generate_chat(
        self,
        messages: Sequence[Mapping[str, Any]],
        *,
        model: str | None = None,
    ) -> str: ...


def _ensure_utc(value: datetime) -> datetime:
    """Return a UTC-aware datetime, assuming UTC for naive values."""
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


@dataclass(slots=True, frozen=True)
class StoryGapWindow:
    """A processed interaction gap candidate."""

    gap_start_at: datetime
    gap_end_at: datetime

    @property
    def duration(self) -> timedelta:
        """Elapsed time between the previous interaction and current one."""
        return self.gap_end_at - self.gap_start_at


@dataclass(slots=True)
class StoryGenerationResult:
    """Outcome of a story-generation attempt for one gap.

    The generation LLM flow is added by later tasks; this result shape is stable
    so API/chat callers can depend on it now.
    """

    created: int = 0
    skipped_reason: str | None = None
    items: list[StoryEvent] = field(default_factory=list)


class StoryService:
    """Persisted story timeline operations for the default character.

    The service is intentionally fail-safe for callers: generation entry points
    report skipped outcomes instead of raising on normal no-op conditions.
    """

    def __init__(
        self,
        *,
        session: AsyncSession,
        llm_client: SupportsGenerateChat,
        mood_service: Any,
        safe_evaluator: Any,
    ) -> None:
        self._session = session
        self._llm_client = llm_client
        # Stored for upcoming generation/mood-impact tasks (T011/T013).
        self._mood_service = mood_service
        self._safe_evaluator = safe_evaluator

    async def get_gap_anchor(
        self,
        *,
        conversation_id: str = DEFAULT_CONVERSATION_ID,
        exclude_message_id: str | None = None,
    ) -> datetime | None:
        """Return the latest previous user-message timestamp for a conversation.

        The anchor is the ``created_at`` of the most recent persisted user message
        in ``conversation_id``. When ``exclude_message_id`` is provided, that
        message is ignored so callers can anchor from the message *before* the
        currently triggering user message.

        Returns ``None`` when there is no previous user interaction.
        """
        conditions = [
            Message.conversation_id == conversation_id,
            Message.role == MessageRole.USER,
        ]
        if exclude_message_id is not None:
            conditions.append(Message.id != exclude_message_id)

        stmt = (
            select(Message.created_at)
            .where(*conditions)
            .order_by(Message.created_at.desc(), Message.id.desc())
            .limit(1)
        )
        anchor = await self._session.scalar(stmt)
        if anchor is None:
            return None
        return _ensure_utc(anchor)

    def compute_gap_window(
        self,
        *,
        anchor: datetime,
        now: datetime,
    ) -> StoryGapWindow:
        """Compute a UTC-normalized gap window from anchor to current time."""
        anchor_at = _ensure_utc(anchor)
        now_at = _ensure_utc(now)
        if now_at < anchor_at:
            # Defensive clamp: clock skew or test override should not produce a
            # negative window. Treat as a zero-length gap (not meaningful).
            now_at = anchor_at
        return StoryGapWindow(gap_start_at=anchor_at, gap_end_at=now_at)

    def is_meaningful_gap(
        self,
        gap_window: StoryGapWindow,
        *,
        min_gap: timedelta = DEFAULT_MEANINGFUL_GAP,
    ) -> bool:
        """Return True when the gap is long enough to generate life events."""
        if min_gap <= timedelta(0):
            return gap_window.gap_end_at >= gap_window.gap_start_at
        return gap_window.duration >= min_gap

    async def has_processed_gap(
        self,
        *,
        character_id: str = DEFAULT_CHARACTER_ID,
        conversation_id: str = DEFAULT_CONVERSATION_ID,
        gap_end_at: datetime,
        gap_start_at: datetime | None = None,
    ) -> bool:
        """Return True when this gap was already processed for the character.

        Idempotency guard for story generation. A gap is considered processed when
        a ``StoryEvent`` already exists for the same character/conversation and
        ``gap_end_at`` (and ``gap_start_at`` when provided).
        """
        conditions = [
            StoryEvent.character_id == character_id,
            StoryEvent.conversation_id == conversation_id,
            StoryEvent.gap_end_at == _ensure_utc(gap_end_at),
        ]
        if gap_start_at is not None:
            conditions.append(StoryEvent.gap_start_at == _ensure_utc(gap_start_at))

        stmt = select(exists().where(*conditions))
        return bool(await self._session.scalar(stmt))

    async def list_timeline(
        self,
        *,
        character_id: str = DEFAULT_CHARACTER_ID,
        conversation_id: str = DEFAULT_CONVERSATION_ID,
        limit: int = DEFAULT_STORY_LIST_LIMIT,
    ) -> list[StoryEvent]:
        """Return stored story events in chronological timeline order.

        Ordering is ``happened_at ASC, created_at ASC`` as required by the
        stories timeline contract. ``limit`` is clamped to
        ``[1, MAX_STORY_LIST_LIMIT]``.
        """
        safe_limit = self._clamp_limit(limit)
        stmt = (
            select(StoryEvent)
            .where(
                StoryEvent.character_id == character_id,
                StoryEvent.conversation_id == conversation_id,
            )
            .order_by(StoryEvent.happened_at.asc(), StoryEvent.created_at.asc())
            .limit(safe_limit)
        )
        result = await self._session.scalars(stmt)
        return list(result.all())

    async def list_stories(
        self,
        *,
        character_id: str = DEFAULT_CHARACTER_ID,
        conversation_id: str = DEFAULT_CONVERSATION_ID,
        limit: int = DEFAULT_STORY_LIST_LIMIT,
    ) -> list[StoryEvent]:
        """Alias for :meth:`list_timeline` for API-facing naming."""
        return await self.list_timeline(
            character_id=character_id,
            conversation_id=conversation_id,
            limit=limit,
        )

    async def generate_for_gap(
        self,
        *,
        character_id: str = DEFAULT_CHARACTER_ID,
        conversation_id: str = DEFAULT_CONVERSATION_ID,
        now: datetime | None = None,
        exclude_message_id: str | None = None,
        min_gap: timedelta = DEFAULT_MEANINGFUL_GAP,
    ) -> StoryGenerationResult:
        """Detect a meaningful unprocessed gap and return a generation outcome.

        This T006 foundation performs only anchor/gap/idempotency checks and never
        calls the LLM or mutates mood. Later tasks extend this method with
        generation, consistency validation, persistence, and mood impact.
        """
        moment = _ensure_utc(now or datetime.now(UTC))
        anchor = await self.get_gap_anchor(
            conversation_id=conversation_id,
            exclude_message_id=exclude_message_id,
        )
        if anchor is None:
            return StoryGenerationResult(
                created=0,
                skipped_reason="no_previous_interaction",
            )

        gap_window = self.compute_gap_window(anchor=anchor, now=moment)
        if not self.is_meaningful_gap(gap_window, min_gap=min_gap):
            return StoryGenerationResult(created=0, skipped_reason="gap_too_small")

        if await self.has_processed_gap(
            character_id=character_id,
            conversation_id=conversation_id,
            gap_end_at=gap_window.gap_end_at,
            gap_start_at=gap_window.gap_start_at,
        ):
            return StoryGenerationResult(
                created=0,
                skipped_reason="already_processed",
            )

        logger.info(
            "Story gap ready for generation "
            "(character_id=%s conversation_id=%s gap_start_at=%s gap_end_at=%s)",
            character_id,
            conversation_id,
            gap_window.gap_start_at.isoformat(),
            gap_window.gap_end_at.isoformat(),
        )
        # T011/T019/T013 will generate, validate, persist events, and apply mood.
        return StoryGenerationResult(
            created=0,
            skipped_reason="generation_not_implemented",
        )

    @staticmethod
    def _clamp_limit(limit: int) -> int:
        """Clamp timeline query limit to supported bounds."""
        if limit < 1:
            return 1
        return min(limit, MAX_STORY_LIST_LIMIT)
