"""Story timeline service: gap detection, idempotency guards, and timeline reads.

This module owns feature-004 story-gap primitives. Later tasks extend generation,
consistency checks, and mood impact on top of these safe/no-op foundations.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any, Protocol

from sqlalchemy import exists, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.llm.prompts import build_story_generation_messages
from app.models.character import DEFAULT_CHARACTER_ID, CharacterProfile
from app.models.memory import MemoryFact, MemorySubjectType
from app.models.message import DEFAULT_CONVERSATION_ID, Message, MessageRole
from app.models.mood import MoodState
from app.models.story import StoryEvent

logger = logging.getLogger(__name__)

DEFAULT_MEANINGFUL_GAP_MINUTES = 30
DEFAULT_MEANINGFUL_GAP = timedelta(minutes=DEFAULT_MEANINGFUL_GAP_MINUTES)
DEFAULT_STORY_LIST_LIMIT = 50
MAX_STORY_LIST_LIMIT = 200
DEFAULT_GENERATION_MAX_EVENTS = 3
DEFAULT_TRUST_LEVEL = 0.5
DEFAULT_INTEREST_LEVEL = 0.5
# Allowed leeway when accepting/clamping model-provided happened_at values.
HAPPENED_AT_WINDOW_LEEWAY = timedelta(minutes=5)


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


def _coerce_json_object(payload: str | Mapping[str, Any]) -> dict[str, Any]:
    """Parse a strict-JSON payload into a dict.

    Accepts a mapping directly (for tests/callers) or a JSON string. Raises
    ValueError for invalid JSON or non-object top-level shapes.
    """
    if isinstance(payload, Mapping):
        data = dict(payload)
    else:
        text = payload.strip()
        if not text:
            raise ValueError("empty JSON payload")
        # Tolerate accidental fenced JSON without logging raw content.
        if text.startswith("```"):
            lines = text.splitlines()
            if lines and lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip().startswith("```"):
                lines = lines[:-1]
            text = "\n".join(lines).strip()
        data = json.loads(text)
    if not isinstance(data, dict):
        raise ValueError("JSON payload must be an object")
    return data


def _normalize_text(value: Any) -> str:
    """Normalize arbitrary input to a trimmed string."""
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    return str(value).strip()


def _parse_iso_datetime(value: Any) -> datetime | None:
    """Parse an ISO-8601 datetime into a UTC-aware datetime.

    Returns None for invalid/empty values. This never raises.
    """
    text = _normalize_text(value)
    if not text:
        return None
    if text.endswith("Z"):
        text = f"{text[:-1]}+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if not isinstance(parsed, datetime):
        return None
    return _ensure_utc(parsed)


def _clamp_happened_at(
    happened_at: datetime,
    *,
    gap_start_at: datetime,
    gap_end_at: datetime,
) -> datetime | None:
    """Clamp a candidate event time to the gap window when plausibly within it.

    Returns None when the timestamp is far outside the gap window and cannot be
    trusted as a gap event.
    """
    candidate = _ensure_utc(happened_at)
    start = _ensure_utc(gap_start_at)
    end = _ensure_utc(gap_end_at)
    lower = start - HAPPENED_AT_WINDOW_LEEWAY
    upper = end + HAPPENED_AT_WINDOW_LEEWAY
    if candidate < lower or candidate > upper:
        return None
    if candidate < start:
        return start
    if candidate > end:
        return end
    return candidate


def _normalize_participants(value: Any) -> list[str]:
    """Normalize participant names into a clean string list."""
    if value is None:
        return []
    if isinstance(value, str):
        name = _normalize_text(value)
        return [name] if name else []
    if isinstance(value, (list, tuple, set)):
        names: list[str] = []
        seen: set[str] = set()
        for item in value:
            name = _normalize_text(item)
            if not name:
                continue
            key = name.casefold()
            if key in seen:
                continue
            seen.add(key)
            names.append(name)
        return names
    return []

def _build_traits_summary(profile: CharacterProfile) -> str:
    """Build a compact stable-traits summary for story generation grounding.

    Uses only fields available on the profile model. Missing optional fields are
    ignored so generation remains fail-safe.
    """
    parts: list[str] = []
    name = _normalize_text(getattr(profile, "name", ""))
    if name:
        parts.append(f"Name: {name}")
    # Optional descriptive fields may exist on future/extended profile models.
    for attr, label in (
        ("traits", "Traits"),
        ("habits", "Habits"),
        ("biography", "Biography"),
        ("description", "Description"),
    ):
        value = _normalize_text(getattr(profile, attr, ""))
        if value:
            parts.append(f"{label}: {value}")
    if not parts:
        return "(no structured traits available)"
    return "\n".join(parts)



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
        """Detect a meaningful unprocessed gap and generate timeline events.

        This method is fail-safe: normal no-op conditions return a skipped
        outcome, and generation/parse failures do not persist broken entries.
        Idempotency is enforced by checking for an already-processed gap before
        calling the LLM.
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
                items=[],
            )

        gap_window = self.compute_gap_window(anchor=anchor, now=moment)
        if not self.is_meaningful_gap(gap_window, min_gap=min_gap):
            return StoryGenerationResult(
                created=0,
                skipped_reason="gap_too_small",
                items=[],
            )

        already_processed = await self.has_processed_gap(
            character_id=character_id,
            conversation_id=conversation_id,
            gap_start_at=gap_window.gap_start_at,
            gap_end_at=gap_window.gap_end_at,
        )
        if already_processed:
            return StoryGenerationResult(
                created=0,
                skipped_reason="already_processed",
                items=[],
            )

        profile = await self._session.get(CharacterProfile, character_id)
        if profile is None:
            logger.warning(
                "Story generation skipped: character profile not found "
                "(character_id=%s)",
                character_id,
            )
            return StoryGenerationResult(
                created=0,
                skipped_reason="generation_failed",
                items=[],
            )

        try:
            messages = await self._load_generation_context(
                character_id=character_id,
                conversation_id=conversation_id,
                gap_window=gap_window,
                profile=profile,
            )
            raw = await self._llm_client.generate_chat(messages)
        except Exception:
            logger.warning(
                "Story generation LLM call failed "
                "(character_id=%s, conversation_id=%s)",
                character_id,
                conversation_id,
                exc_info=True,
            )
            return StoryGenerationResult(
                created=0,
                skipped_reason="generation_failed",
                items=[],
            )

        try:
            candidates = self._parse_generation_payload(raw)
        except ValueError:
            logger.warning(
                "Story generation returned invalid JSON payload "
                "(character_id=%s, conversation_id=%s)",
                character_id,
                conversation_id,
            )
            return StoryGenerationResult(
                created=0,
                skipped_reason="generation_failed",
                items=[],
            )

        valid_items = self._build_story_events(
            candidates,
            character_id=character_id,
            conversation_id=conversation_id,
            gap_window=gap_window,
        )

        if not valid_items:
            # No valid events were produced. We do not persist broken entries.
            # Because no StoryEvent row is stored for this gap, a future retry may
            # call the LLM again; this creates no duplicates (the key T012 safety
            # requirement) but is not a "processed gap" marker.
            return StoryGenerationResult(
                created=0,
                skipped_reason="no_valid_events",
                items=[],
            )

        # Re-check idempotency before persisting to reduce duplicate risk when
        # the same gap is triggered concurrently.
        already_processed = await self.has_processed_gap(
            character_id=character_id,
            conversation_id=conversation_id,
            gap_start_at=gap_window.gap_start_at,
            gap_end_at=gap_window.gap_end_at,
        )
        if already_processed:
            return StoryGenerationResult(
                created=0,
                skipped_reason="already_processed",
                items=[],
            )

        for item in valid_items:
            self._session.add(item)
        await self._session.commit()
        for item in valid_items:
            await self._session.refresh(item)

        return StoryGenerationResult(
            created=len(valid_items),
            skipped_reason=None,
            items=valid_items,
        )


    async def _load_generation_context(
        self,
        *,
        character_id: str,
        conversation_id: str,
        gap_window: StoryGapWindow,
        profile: CharacterProfile,
    ) -> list[dict[str, str]]:
        """Load DB context and build generation messages (async)."""
        trust_level, interest_level = await self._read_trust_interest(character_id)
        friends = await self._list_known_friends(
            character_id=character_id,
            conversation_id=conversation_id,
        )
        timeline = await self.list_timeline(
            character_id=character_id,
            conversation_id=conversation_id,
            limit=20,
        )
        timeline_entries: list[dict[str, Any]] = [
            {
                "happened_at": _ensure_utc(item.happened_at).isoformat(),
                "title": item.title,
                "content": item.content,
                "participants": item.participants or [],
            }
            for item in timeline
        ]
        persona = _normalize_text(profile.system_prompt) or profile.name
        return build_story_generation_messages(
            character_name=profile.name,
            persona=persona,
            traits_summary=_build_traits_summary(profile),
            friends=friends,
            timeline_entries=timeline_entries,
            gap_start=gap_window.gap_start_at.isoformat(),
            gap_end=gap_window.gap_end_at.isoformat(),
            trust_level=trust_level,
            interest_level=interest_level,
            max_events=DEFAULT_GENERATION_MAX_EVENTS,
        )

    async def _read_trust_interest(self, character_id: str) -> tuple[float, float]:
        """Read trust/interest without mutating mood state.

        Uses a direct DB read to avoid side effects (decay writes) from
        MoodService.read_state(). Missing state falls back to neutral defaults.
        """
        state = await self._session.get(MoodState, character_id)
        if state is None:
            return (DEFAULT_TRUST_LEVEL, DEFAULT_INTEREST_LEVEL)
        return (float(state.trust), float(state.interest))

    async def _list_known_friends(
        self,
        *,
        character_id: str,
        conversation_id: str,
    ) -> list[str]:
        """Return active friend names from memory facts for prompt grounding."""
        stmt = (
            select(MemoryFact.subject_name)
            .where(
                MemoryFact.character_id == character_id,
                MemoryFact.conversation_id == conversation_id,
                MemoryFact.subject_type == MemorySubjectType.FRIEND,
                MemoryFact.is_active.is_(True),
            )
            .order_by(MemoryFact.last_seen_at.desc(), MemoryFact.updated_at.desc())
            .limit(50)
        )
        result = await self._session.scalars(stmt)
        names: list[str] = []
        seen: set[str] = set()
        for raw in result.all():
            name = _normalize_text(raw)
            if not name:
                continue
            key = name.casefold()
            if key in seen:
                continue
            seen.add(key)
            names.append(name)
        return names

    def _parse_generation_payload(
        self,
        payload: str | Mapping[str, Any],
    ) -> list[dict[str, Any]]:
        """Parse strict JSON generation payload and return raw event dicts.

        Raises ValueError when the payload is invalid JSON or has invalid shape.
        """
        data = _coerce_json_object(payload)
        raw_events = data.get("events")
        if not isinstance(raw_events, list):
            raise ValueError("generation payload missing 'events' list")
        items: list[dict[str, Any]] = []
        for item in raw_events:
            if isinstance(item, Mapping):
                items.append(dict(item))
        return items

    def _build_story_events(
        self,
        candidates: Sequence[Mapping[str, Any]],
        *,
        character_id: str,
        conversation_id: str,
        gap_window: StoryGapWindow,
    ) -> list[StoryEvent]:
        """Validate generation candidates and build StoryEvent rows.

        Invalid candidates are skipped. Only valid rows are returned; callers
        persist the returned rows.
        """
        valid: list[StoryEvent] = []
        for candidate in candidates:
            event = self._candidate_to_story_event(
                candidate,
                character_id=character_id,
                conversation_id=conversation_id,
                gap_window=gap_window,
            )
            if event is not None:
                valid.append(event)
        return valid

    def _candidate_to_story_event(
        self,
        candidate: Mapping[str, Any],
        *,
        character_id: str,
        conversation_id: str,
        gap_window: StoryGapWindow,
    ) -> StoryEvent | None:
        """Convert one candidate dict into a valid StoryEvent or None."""
        happened_at = _parse_iso_datetime(candidate.get("happened_at"))
        title = _normalize_text(candidate.get("title"))
        content = _normalize_text(candidate.get("content"))
        if happened_at is None or not title or not content:
            return None

        clamped = _clamp_happened_at(
            happened_at,
            gap_start_at=gap_window.gap_start_at,
            gap_end_at=gap_window.gap_end_at,
        )
        if clamped is None:
            return None

        participants = _normalize_participants(candidate.get("participants"))
        is_intimate = bool(candidate.get("is_intimate", False))
        mood_hint = _normalize_text(candidate.get("mood_hint"))
        mood_effect_summary = mood_hint or None

        return StoryEvent(
            character_id=character_id,
            conversation_id=conversation_id,
            happened_at=clamped,
            gap_start_at=_ensure_utc(gap_window.gap_start_at),
            gap_end_at=_ensure_utc(gap_window.gap_end_at),
            title=title,
            content=content,
            is_fiction=True,
            participants=participants or None,
            mood_effect_summary=mood_effect_summary,
            contradiction_note=None,
            is_intimate=is_intimate,
            source_kind="generated_gap_event",
        )

    @staticmethod
    def _clamp_limit(limit: int) -> int:
        """Clamp list limit to a safe range."""
        if limit < 1:
            return 1
        if limit > MAX_STORY_LIST_LIMIT:
            return MAX_STORY_LIST_LIMIT
        return limit
