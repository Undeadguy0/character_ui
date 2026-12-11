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

from app.evaluator.base import EvaluationInput
from app.llm.prompts import (
    build_story_contradiction_check_messages,
    build_story_generation_messages,
)
from app.models.character import CharacterProfile
from app.models.conversation import Conversation
from app.models.emotion_log import EmotionSourceType
from app.models.memory import MemoryFact, MemorySubjectType
from app.models.message import Message, MessageRole
from app.models.mood import MoodState
from app.models.story import StoryEvent
from app.services.mood_service import mood_vector_from_state

logger = logging.getLogger(__name__)

DEFAULT_MEANINGFUL_GAP_MINUTES = 30
DEFAULT_MEANINGFUL_GAP = timedelta(minutes=DEFAULT_MEANINGFUL_GAP_MINUTES)
DEFAULT_STORY_LIST_LIMIT = 50
MAX_STORY_LIST_LIMIT = 200
DEFAULT_GENERATION_MAX_EVENTS = 3
DEFAULT_TRUST_LEVEL = 0.5
DEFAULT_INTEREST_LEVEL = 0.5
LOW_TRUST_DISCLOSURE_THRESHOLD = 0.40
HIGH_TRUST_DISCLOSURE_THRESHOLD = 0.70
LOW_INTEREST_INITIATIVE_THRESHOLD = 0.40
HIGH_INTEREST_INITIATIVE_THRESHOLD = 0.70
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


def _normalize_participant_names_against_known(
    participants: Sequence[str],
    *,
    known_friends: Sequence[str],
) -> list[str]:
    """Normalize participant names against known relationships.

    Known friends are canonicalized by case-insensitive match so the same person
    does not appear under drifted spelling/case. Unknown names are preserved as
    non-conflicting mentions (they may be generic or newly introduced safely), but
    duplicates are removed.
    """
    canonical_by_key: dict[str, str] = {}
    for friend in known_friends:
        name = _normalize_text(friend)
        if not name:
            continue
        canonical_by_key.setdefault(name.casefold(), name)

    normalized: list[str] = []
    seen: set[str] = set()
    for raw in participants:
        name = _normalize_text(raw)
        if not name:
            continue
        canonical = canonical_by_key.get(name.casefold(), name)
        key = canonical.casefold()
        if key in seen:
            continue
        seen.add(key)
        normalized.append(canonical)
    return normalized


def _build_story_disclosure_instruction(
    *,
    trust_level: float,
    interest_level: float,
    has_shareable_events: bool,
) -> str:
    """Build a short Russian instruction for prompt rendering (T021)."""
    if not has_shareable_events:
        if trust_level < LOW_TRUST_DISCLOSURE_THRESHOLD:
            return (
                "Личных историй для раскрытия сейчас нет. Не выдумывай личные "
                "подробности и не поднимай интимные темы."
            )
        if interest_level < LOW_INTEREST_INITIATIVE_THRESHOLD:
            return (
                "Подходящих личных историй для упоминания сейчас нет. Не поднимай "
                "личные темы первым без прямого вопроса пользователя."
            )
        return "Подходящих личных историй для упоминания сейчас нет."

    if trust_level < LOW_TRUST_DISCLOSURE_THRESHOLD:
        trust_part = (
            "Доверие низкое: не делись интимными или слишком личными подробностями, "
            "даже если они есть в контексте."
        )
    elif trust_level >= HIGH_TRUST_DISCLOSURE_THRESHOLD:
        trust_part = (
            "Доверие высокое: можно естественно делиться личными подробностями, "
            "если это уместно."
        )
    else:
        trust_part = (
            "Доверие среднее: можно делиться только нейтральными личными деталями "
            "без интимных подробностей."
        )

    if interest_level < LOW_INTEREST_INITIATIVE_THRESHOLD:
        interest_part = (
            "Интерес низкий: не поднимай темы из своей жизни первым, только если "
            "пользователь спросит."
        )
    elif interest_level >= HIGH_INTEREST_INITIATIVE_THRESHOLD:
        interest_part = (
            "Интерес высокий: можно мягко первым упомянуть недавнее событие из "
            "своей жизни, если это к месту."
        )
    else:
        interest_part = (
            "Интерес средний: упоминай события из своей жизни только когда это "
            "естественно поддерживает разговор."
        )

    return f"{trust_part} {interest_part}"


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


@dataclass(slots=True, frozen=True)
class _GenerationContext:
    """Grounding context used for generation and consistency checks."""

    persona: str
    traits_summary: str
    friends: list[str]
    timeline_entries: list[dict[str, Any]]


class StoryService:
    """Persisted story timeline operations for an explicit character.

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
        character_id: str | None = None,
        conversation_id: str | None = None,
        exclude_message_id: str | None = None,
    ) -> datetime | None:
        """Return the latest previous user-message timestamp for a scope.

        The anchor is the ``created_at`` of the most recent persisted user message
        in ``conversation_id``, or — when only ``character_id`` is given — across
        all of that character's conversations. When ``exclude_message_id`` is
        provided, that message is ignored so callers can anchor from the message
        *before* the currently triggering user message.

        Returns ``None`` when there is no previous user interaction.
        """
        conditions = [Message.role == MessageRole.USER]
        if conversation_id is not None:
            conditions.append(Message.conversation_id == conversation_id)
        elif character_id is not None:
            conditions.append(
                Message.conversation_id.in_(
                    select(Conversation.id).where(
                        Conversation.character_id == character_id
                    )
                )
            )
        else:
            return None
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
        character_id: str,
        conversation_id: str | None = None,
        gap_end_at: datetime,
        gap_start_at: datetime | None = None,
    ) -> bool:
        """Return True when this gap was already processed for the character.

        Idempotency guard for story generation. A gap is considered processed when
        a ``StoryEvent`` already exists for the same character and ``gap_end_at``
        (and ``gap_start_at`` when provided). ``conversation_id`` is accepted but
        ignored because stories are character-scoped.
        """
        _ = conversation_id
        conditions = [
            StoryEvent.character_id == character_id,
            StoryEvent.gap_end_at == _ensure_utc(gap_end_at),
        ]
        if gap_start_at is not None:
            conditions.append(StoryEvent.gap_start_at == _ensure_utc(gap_start_at))

        stmt = select(exists().where(*conditions))
        return bool(await self._session.scalar(stmt))

    async def list_timeline(
        self,
        *,
        character_id: str,
        conversation_id: str | None = None,
        limit: int = DEFAULT_STORY_LIST_LIMIT,
    ) -> list[StoryEvent]:
        """Return stored story events in chronological timeline order.

        Ordering is ``happened_at ASC, created_at ASC`` as required by the
        stories timeline contract. ``limit`` is clamped to
        ``[1, MAX_STORY_LIST_LIMIT]``. ``conversation_id`` is accepted but
        ignored because stories are character-scoped.
        """
        _ = conversation_id
        safe_limit = self._clamp_limit(limit)
        stmt = (
            select(StoryEvent)
            .where(StoryEvent.character_id == character_id)
            .order_by(StoryEvent.happened_at.asc(), StoryEvent.created_at.asc())
            .limit(safe_limit)
        )
        result = await self._session.scalars(stmt)
        return list(result.all())

    async def list_stories(
        self,
        *,
        character_id: str,
        conversation_id: str | None = None,
        limit: int = DEFAULT_STORY_LIST_LIMIT,
    ) -> list[StoryEvent]:
        """Alias for :meth:`list_timeline` for API-facing naming."""
        return await self.list_timeline(
            character_id=character_id,
            conversation_id=conversation_id,
            limit=limit,
        )

    async def get_prompt_timeline_context(
        self,
        *,
        character_id: str,
        conversation_id: str | None = None,
        limit: int = DEFAULT_STORY_LIST_LIMIT,
        now: datetime | None = None,
    ) -> dict[str, Any]:
        """Return timeline context shaped for prompt rendering (T021).

        Applies trust/interest disclosure rules:
        - trust < 0.40 excludes intimate stories (``is_intimate=true``) from items;
        - trust >= 0.70 allows intimate/personal stories when available;
        - middle trust excludes intimate stories as a conservative default.
        Interest controls proactive life-topic instruction metadata.
        """
        _ = now  # Reserved for future recency/decay-aware selection.
        trust_level, interest_level = await self._read_trust_interest(character_id)
        timeline = await self.list_timeline(
            character_id=character_id,
            conversation_id=conversation_id,
            limit=limit,
        )

        allow_intimate = trust_level >= HIGH_TRUST_DISCLOSURE_THRESHOLD
        items: list[dict[str, Any]] = []
        for item in timeline:
            if item.is_intimate and not allow_intimate:
                continue
            items.append(
                {
                    "happened_at": _ensure_utc(item.happened_at).isoformat(),
                    "title": item.title,
                    "content": item.content,
                    "participants": item.participants or [],
                    "is_intimate": bool(item.is_intimate),
                }
            )

        instruction = _build_story_disclosure_instruction(
            trust_level=trust_level,
            interest_level=interest_level,
            has_shareable_events=bool(items),
        )
        return {
            "items": items,
            "instruction": instruction,
            "trust_level": trust_level,
            "interest_level": interest_level,
        }

    async def generate_for_gap(
        self,
        *,
        character_id: str,
        conversation_id: str | None = None,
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
        try:
            return await self._generate_for_gap_impl(
                character_id=character_id,
                conversation_id=conversation_id,
                now=now,
                exclude_message_id=exclude_message_id,
                min_gap=min_gap,
            )
        except Exception:
            # T016: unexpected errors must not leak broken state or exceptions.
            logger.warning(
                "Story generation step failed safely "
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

    async def _generate_for_gap_impl(
        self,
        *,
        character_id: str,
        conversation_id: str | None,
        now: datetime | None,
        exclude_message_id: str | None,
        min_gap: timedelta,
    ) -> StoryGenerationResult:
        """Internal gap-generation flow. Callers wrap this for fail-safe."""
        moment = _ensure_utc(now or datetime.now(UTC))
        anchor = await self.get_gap_anchor(
            character_id=character_id,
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
            trust_level, interest_level = await self._read_trust_interest(character_id)
            context = await self._collect_generation_context(
                character_id=character_id,
                conversation_id=conversation_id,
                profile=profile,
                trust_level=trust_level,
            )
            messages = build_story_generation_messages(
                character_name=profile.name,
                persona=context.persona,
                traits_summary=context.traits_summary,
                friends=context.friends,
                timeline_entries=context.timeline_entries,
                gap_start=gap_window.gap_start_at.isoformat(),
                gap_end=gap_window.gap_end_at.isoformat(),
                trust_level=trust_level,
                interest_level=interest_level,
                max_events=DEFAULT_GENERATION_MAX_EVENTS,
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

        valid_items = await self._validate_and_check_candidates(
            candidates,
            character_id=character_id,
            conversation_id=conversation_id,
            gap_window=gap_window,
            profile=profile,
            context=context,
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

        # T015: evaluate mood impact per stored event. Failures are isolated so a
        # valid timeline entry is never rolled back and no mood is invented.
        await self._apply_mood_impact_for_events(
            valid_items,
            profile=profile,
            character_id=character_id,
            gap_window=gap_window,
            now=moment,
        )

        return StoryGenerationResult(
            created=len(valid_items),
            skipped_reason=None,
            items=valid_items,
        )

    async def _apply_mood_impact_for_events(
        self,
        events: Sequence[StoryEvent],
        *,
        profile: CharacterProfile,
        character_id: str,
        gap_window: StoryGapWindow,
        now: datetime,
    ) -> None:
        """Evaluate and apply mood impact for stored life events (T015).

        Evaluator failure is fail-safe: no mood change, no journal row, event kept.
        Any unexpected per-event error is logged and skipped so other events can
        still be evaluated and the stored timeline remains intact.
        """
        if not events:
            return

        try:
            state = await self._mood_service.get_or_create_state(
                character_id,
                now=now,
            )
        except Exception:
            logger.warning(
                "Story mood impact skipped: could not load mood state "
                "(character_id=%s)",
                character_id,
                exc_info=True,
            )
            return

        for event in events:
            try:
                await self._apply_mood_impact_for_event(
                    event,
                    state=state,
                    profile=profile,
                    gap_window=gap_window,
                    now=now,
                )
            except Exception:
                logger.warning(
                    "Story mood impact failed for event; event kept without mood "
                    "change (character_id=%s, event_id=%s)",
                    character_id,
                    getattr(event, "id", None),
                    exc_info=True,
                )

    async def _apply_mood_impact_for_event(
        self,
        event: StoryEvent,
        *,
        state: MoodState,
        profile: CharacterProfile,
        gap_window: StoryGapWindow,
        now: datetime,
    ) -> None:
        """Evaluate one stored event and apply mood change when safe."""
        context = self._build_life_event_context(event=event, gap_window=gap_window)
        mood_snapshot = mood_vector_from_state(state)
        evaluation_input = EvaluationInput(
            text=event.content,
            source="life_event",
            context=context,
            mood_snapshot=mood_snapshot,
        )

        outcome = await self._safe_evaluator.evaluate(evaluation_input)
        if outcome.failed:
            # T015/T016: evaluator failure means no invented mood change.
            logger.warning(
                "Story mood evaluation unavailable; keeping event without mood "
                "change (event_id=%s, reason_code=%s)",
                getattr(event, "id", None),
                getattr(outcome, "reason_code", None),
            )
            return

        result = outcome.result
        if result is None:
            logger.warning(
                "Story mood evaluation returned no result; keeping event without "
                "mood change (event_id=%s)",
                getattr(event, "id", None),
            )
            return

        await self._mood_service.record_evaluation(
            state=state,
            profile=profile,
            evaluation=result,
            message_id=None,
            reason=f"Событие: {event.title}",
            source_type=EmotionSourceType.LIFE_EVENT,
            now=now,
        )

    def _build_life_event_context(
        self,
        *,
        event: StoryEvent,
        gap_window: StoryGapWindow,
    ) -> list[str]:
        """Build compact context for life-event mood evaluation.

        Context is limited to non-secret timeline/gap hints; no prompts/keys.
        """
        context: list[str] = [
            f"gap_start={_ensure_utc(gap_window.gap_start_at).isoformat()}",
            f"gap_end={_ensure_utc(gap_window.gap_end_at).isoformat()}",
            f"title={event.title}",
        ]
        participants = _normalize_participants(event.participants)
        if participants:
            context.append(f"participants={', '.join(participants)}")
        return context

    def _consistency_check_rejects_on_failure(
        self,
        *,
        raw_payload: str | Mapping[str, Any] | None = None,
        error: Exception | None = None,
    ) -> bool:
        """Fail-safe consistency-check boundary.

        Rejects the candidate when checker execution/parsing fails or when the
        verdict is missing/uncertain. Unknown outcomes never default to accept.
        """
        if error is not None:
            logger.warning(
                "Story consistency check failed; candidate rejected",
                exc_info=error,
            )
            return True
        if raw_payload is None:
            return False
        try:
            data = _coerce_json_object(raw_payload)
        except Exception as exc:
            logger.warning(
                "Story consistency check returned invalid JSON; candidate rejected",
                exc_info=exc,
            )
            return True
        return not self._consistency_verdict_allows_storage(data)

    def _consistency_verdict_allows_storage(
        self,
        verdict: Mapping[str, Any],
    ) -> bool:
        """Compatibility wrapper; prefer ``_evaluate_consistency_verdict``.

        Kept as a defensive fail-safe helper: returns False for unknown/missing
        verdicts. Real flow uses ``_evaluate_consistency_verdict``.
        """
        accepted, _note = self._evaluate_consistency_verdict(verdict)
        return accepted

    def _evaluate_consistency_verdict(
        self,
        verdict: Mapping[str, Any],
    ) -> tuple[bool, str | None]:
        """Evaluate a consistency-check verdict.

        Returns ``(accepted, contradiction_note)``. Fail-safe default is reject.
        """
        is_consistent = verdict.get("is_consistent")
        safe_to_store = verdict.get("safe_to_store")
        needs_explanation = verdict.get("needs_explanation")
        explanation = _normalize_text(verdict.get("explanation"))
        contradiction = _normalize_text(verdict.get("contradiction"))

        # Uncertain/invalid verdict shape => reject.
        if not isinstance(is_consistent, bool) or not isinstance(safe_to_store, bool):
            logger.warning(
                "Story consistency check verdict missing/invalid; candidate rejected"
            )
            return (False, None)

        if is_consistent:
            # Consistent events are accepted. Contradictory safe_to_store=false is
            # treated as uncertain and rejected fail-safe.
            if safe_to_store is False:
                logger.warning(
                    "Story consistency check inconsistent flags; candidate rejected"
                )
                return (False, None)
            return (True, None)

        # Contradiction path: accept only when explicitly explainable and clear.
        # safe_to_store must be true only when an explanation is present/clear.
        explanation_text = explanation or contradiction
        has_clear_explanation = len(explanation_text) >= 3
        intentionally_explainable = needs_explanation is True or has_clear_explanation
        if (
            intentionally_explainable
            and safe_to_store is True
            and has_clear_explanation
        ):
            return (True, explanation_text)

        logger.info(
            "Story consistency check rejected candidate "
            "(is_consistent=%s, needs_explanation=%s, safe_to_store=%s, "
            "has_explanation=%s)",
            is_consistent,
            needs_explanation,
            safe_to_store,
            bool(explanation_text),
        )
        return (False, None)

    async def _check_candidate_consistency(
        self,
        *,
        candidate: Mapping[str, Any],
        profile: CharacterProfile,
        context: _GenerationContext,
    ) -> tuple[bool, str | None]:
        """Run contradiction check for one candidate before persistence.

        Fail-safe: any checker failure/invalid JSON/uncertain verdict rejects the
        candidate. Never raises.
        """
        try:
            messages = build_story_contradiction_check_messages(
                character_name=profile.name,
                persona=context.persona,
                traits_summary=context.traits_summary,
                friends=context.friends,
                timeline_entries=context.timeline_entries,
                candidate_event=dict(candidate),
            )
            raw = await self._llm_client.generate_chat(messages)
        except Exception as exc:
            logger.warning(
                "Story consistency check call failed; candidate rejected",
                exc_info=exc,
            )
            return (False, None)

        try:
            verdict = _coerce_json_object(raw)
        except Exception as exc:
            logger.warning(
                "Story consistency check returned invalid JSON; candidate rejected",
                exc_info=exc,
            )
            return (False, None)

        return self._evaluate_consistency_verdict(verdict)

    async def _collect_generation_context(
        self,
        *,
        character_id: str,
        conversation_id: str | None,
        profile: CharacterProfile,
        trust_level: float = DEFAULT_TRUST_LEVEL,
    ) -> _GenerationContext:
        """Load persisted grounding context for generation/consistency checks."""
        friends = await self._list_known_friends(
            character_id=character_id,
            conversation_id=conversation_id,
        )
        timeline = await self.list_timeline(
            character_id=character_id,
            conversation_id=conversation_id,
            limit=20,
        )
        allow_intimate = trust_level >= HIGH_TRUST_DISCLOSURE_THRESHOLD
        timeline_entries: list[dict[str, Any]] = []
        for item in timeline:
            if item.is_intimate and not allow_intimate:
                # T021: low/medium trust excludes intimate stories from prompt context.
                continue
            timeline_entries.append(
                {
                    "happened_at": _ensure_utc(item.happened_at).isoformat(),
                    "title": item.title,
                    "content": item.content,
                    "participants": _normalize_participant_names_against_known(
                        _normalize_participants(item.participants),
                        known_friends=friends,
                    ),
                    "is_intimate": bool(item.is_intimate),
                }
            )
        persona = _normalize_text(profile.system_prompt) or profile.name
        return _GenerationContext(
            persona=persona,
            traits_summary=_build_traits_summary(profile),
            friends=friends,
            timeline_entries=timeline_entries,
        )

    async def _load_generation_context(
        self,
        *,
        character_id: str,
        conversation_id: str | None,
        gap_window: StoryGapWindow,
        profile: CharacterProfile,
    ) -> list[dict[str, str]]:
        """Load DB context and build generation messages (async)."""
        trust_level, interest_level = await self._read_trust_interest(character_id)
        context = await self._collect_generation_context(
            character_id=character_id,
            conversation_id=conversation_id,
            profile=profile,
            trust_level=trust_level,
        )
        return build_story_generation_messages(
            character_name=profile.name,
            persona=context.persona,
            traits_summary=context.traits_summary,
            friends=context.friends,
            timeline_entries=context.timeline_entries,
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
        conversation_id: str | None = None,
    ) -> list[str]:
        """Return active friend names from memory facts for prompt grounding.

        ``conversation_id`` is accepted but ignored because stories are
        character-scoped.
        """
        _ = conversation_id
        stmt = (
            select(MemoryFact.subject_name)
            .where(
                MemoryFact.character_id == character_id,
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
        conversation_id: str | None,
        gap_window: StoryGapWindow,
        known_friends: Sequence[str] = (),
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
                known_friends=known_friends,
            )
            if event is not None:
                valid.append(event)
        return valid

    async def _validate_and_check_candidates(
        self,
        candidates: Sequence[Mapping[str, Any]],
        *,
        character_id: str,
        conversation_id: str | None,
        gap_window: StoryGapWindow,
        profile: CharacterProfile,
        context: _GenerationContext,
    ) -> list[StoryEvent]:
        """Validate candidates and apply consistency check before persistence.

        A candidate is persisted only when it passes structural validation and the
        contradiction-check flow accepts it. Checker failures/invalid verdicts are
        treated as rejection (fail-safe).
        """
        accepted: list[StoryEvent] = []
        for candidate in candidates:
            event = self._candidate_to_story_event(
                candidate,
                character_id=character_id,
                conversation_id=conversation_id,
                gap_window=gap_window,
                known_friends=context.friends,
            )
            if event is None:
                continue

            is_accepted, contradiction_note = await self._check_candidate_consistency(
                candidate=candidate,
                profile=profile,
                context=context,
            )
            if not is_accepted:
                continue

            if contradiction_note:
                note = _normalize_text(contradiction_note)
                event.contradiction_note = note or None
                # Keep content as-is; explanation is stored in contradiction_note.

            accepted.append(event)
        return accepted

    def _candidate_to_story_event(
        self,
        candidate: Mapping[str, Any],
        *,
        character_id: str,
        conversation_id: str | None = None,
        gap_window: StoryGapWindow,
        known_friends: Sequence[str] = (),
    ) -> StoryEvent | None:
        """Convert one candidate dict into a valid StoryEvent or None.

        ``conversation_id`` is accepted but ignored because stories are
        character-scoped.
        """
        _ = conversation_id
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

        participants = _normalize_participant_names_against_known(
            _normalize_participants(candidate.get("participants")),
            known_friends=known_friends,
        )
        is_intimate = bool(candidate.get("is_intimate", False))
        mood_hint = _normalize_text(candidate.get("mood_hint"))
        mood_effect_summary = mood_hint or None

        return StoryEvent(
            character_id=character_id,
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
