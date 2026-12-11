"""Service for bounded style adaptation, feedback, history, and reset.

Implements feature 005 style profile lifecycle:
- default profile bootstrap per character;
- corridor-clamped feedback and explicit-request updates;
- auditable StyleChangeEvent records (what/why/old/new/trigger/message_id);
- immutable baseline identity (B_i is never touched);
- bounded s_i/h_i overlay normalization.
"""

from __future__ import annotations

import logging
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.character import DEFAULT_CHARACTER_ID
from app.models.message import Message, MessageRole, MessageStatus
from app.models.style import StyleChangeEvent, StyleProfile

logger = logging.getLogger(__name__)

STYLE_PARAMETER_NAMES: tuple[str, ...] = (
    "initiative",
    "verbosity",
    "formality",
    "humor",
    "topic_focus",
)

# Default corridors and initial values (contracts/style-api.md).
STYLE_DEFAULTS: dict[str, dict[str, float]] = {
    "initiative": {"value": 50.0, "min": 20.0, "max": 90.0},
    "verbosity": {"value": 50.0, "min": 20.0, "max": 90.0},
    "formality": {"value": 30.0, "min": 10.0, "max": 80.0},
    "humor": {"value": 50.0, "min": 10.0, "max": 90.0},
    "topic_focus": {"value": 50.0, "min": 20.0, "max": 90.0},
}

# Small bounded feedback deltas (applied per feedback event).
FEEDBACK_DELTAS: dict[str, dict[str, float]] = {
    "up": {
        "initiative": 5.0,
        "verbosity": 0.0,
        "formality": 0.0,
        "humor": 5.0,
        "topic_focus": 5.0,
    },
    "down": {
        "initiative": -5.0,
        "verbosity": 0.0,
        "formality": 0.0,
        "humor": -5.0,
        "topic_focus": -5.0,
    },
}

FEEDBACK_TRIGGERS: dict[str, str] = {
    "up": "feedback_positive",
    "down": "feedback_negative",
}

FEEDBACK_REASONS: dict[str, str] = {
    "up": "Положительная оценка ответа",
    "down": "Отрицательная оценка ответа",
}

EXPLICIT_REQUEST_STEP = 10.0

EMOTION_AXES: tuple[str, ...] = (
    "joy",
    "anger",
    "sadness",
    "fear",
    "interest",
    "trust",
)

DEFAULT_SENSITIVITY_MIN_MAX: dict[str, dict[str, float]] = {
    axis: {"min": 0.2, "max": 2.0} for axis in EMOTION_AXES
}
DEFAULT_HALF_LIFE_MIN_MAX: dict[str, dict[str, float]] = {
    axis: {"min": 1.0, "max": 168.0} for axis in EMOTION_AXES
}


class StyleServiceError(ValueError):
    """Base error for style service operations."""


class StyleMessageNotFoundError(StyleServiceError):
    """Raised when feedback targets a missing message."""


class StyleMessageNotCharacterError(StyleServiceError):
    """Raised when feedback targets a non-character/non-completed message."""


class StyleInvalidFeedbackValueError(StyleServiceError):
    """Raised when feedback value is not supported."""


@dataclass(slots=True, frozen=True)
class StyleAppliedChange:
    """A single applied or attempted style parameter change."""

    parameter: str
    old_value: float | int | str | None
    new_value: float | int | str | None
    reason: str
    applied: bool = True


@dataclass(slots=True)
class StyleMutationResult:
    """Result of a style mutation (feedback/request/reset)."""

    applied_changes: list[StyleAppliedChange]
    profile: StyleProfile


def _utcnow() -> datetime:
    """Return current UTC time."""
    return datetime.now(UTC)


def _clamp(value: float, min_value: float, max_value: float) -> float:
    """Clamp value to [min_value, max_value]."""
    if value < min_value:
        return min_value
    if value > max_value:
        return max_value
    return value


def _coerce_float(value: Any) -> float | None:
    """Convert a value to float when possible."""
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value.strip())
        except ValueError:
            return None
    return None


def _normalize_text(value: str) -> str:
    """Normalize user text for rule matching."""
    return " ".join(value.casefold().strip().split())


def _normalize_override_bounds(
    min_max: Mapping[str, Any] | None,
    *,
    defaults: Mapping[str, Mapping[str, float]],
) -> dict[str, dict[str, float]]:
    """Normalize per-axis min/max bounds mapping."""
    normalized: dict[str, dict[str, float]] = {
        axis: {"min": bounds["min"], "max": bounds["max"]}
        for axis, bounds in defaults.items()
    }
    if not min_max:
        return normalized
    for axis, raw_bounds in min_max.items():
        if axis not in normalized or not isinstance(raw_bounds, Mapping):
            continue
        min_value = _coerce_float(raw_bounds.get("min"))
        max_value = _coerce_float(raw_bounds.get("max"))
        if min_value is None or max_value is None:
            continue
        if min_value > max_value:
            continue
        normalized[axis] = {"min": min_value, "max": max_value}
    return normalized


def _normalize_axis_overrides(
    overrides: Mapping[str, Any] | None,
    min_max: Mapping[str, Any] | None,
    *,
    defaults: Mapping[str, Mapping[str, float]],
) -> dict[str, float]:
    """Clamp and filter per-axis overrides to known axes and bounds.

    Unknown axes are ignored. Values outside bounds are clamped.
    Non-numeric values are ignored.
    """
    if not overrides:
        return {}
    bounds = _normalize_override_bounds(min_max, defaults=defaults)
    normalized: dict[str, float] = {}
    for axis, raw_value in overrides.items():
        if axis not in bounds:
            continue
        value = _coerce_float(raw_value)
        if value is None:
            continue
        axis_bounds = bounds[axis]
        normalized[axis] = _clamp(value, axis_bounds["min"], axis_bounds["max"])
    return normalized


def _build_default_style_profile(character_id: str) -> StyleProfile:
    """Create a StyleProfile with contract defaults and empty overlays."""
    return StyleProfile(
        character_id=character_id,
        initiative=STYLE_DEFAULTS["initiative"]["value"],
        initiative_min=STYLE_DEFAULTS["initiative"]["min"],
        initiative_max=STYLE_DEFAULTS["initiative"]["max"],
        verbosity=STYLE_DEFAULTS["verbosity"]["value"],
        verbosity_min=STYLE_DEFAULTS["verbosity"]["min"],
        verbosity_max=STYLE_DEFAULTS["verbosity"]["max"],
        formality=STYLE_DEFAULTS["formality"]["value"],
        formality_min=STYLE_DEFAULTS["formality"]["min"],
        formality_max=STYLE_DEFAULTS["formality"]["max"],
        humor=STYLE_DEFAULTS["humor"]["value"],
        humor_min=STYLE_DEFAULTS["humor"]["min"],
        humor_max=STYLE_DEFAULTS["humor"]["max"],
        topic_focus=STYLE_DEFAULTS["topic_focus"]["value"],
        topic_focus_min=STYLE_DEFAULTS["topic_focus"]["min"],
        topic_focus_max=STYLE_DEFAULTS["topic_focus"]["max"],
        sensitivity_overrides={},
        half_life_overrides={},
        sensitivity_min_max={
            axis: dict(bounds) for axis, bounds in DEFAULT_SENSITIVITY_MIN_MAX.items()
        },
        half_life_min_max={
            axis: dict(bounds) for axis, bounds in DEFAULT_HALF_LIFE_MIN_MAX.items()
        },
    )


def _explicit_request_rules() -> list[tuple[tuple[str, ...], str, float, str]]:
    """Return ordered phrase rules for explicit Russian style requests.

    Each rule: (phrases, parameter, delta, reason).
    More specific phrases come first to avoid accidental mismatches.
    """
    step = EXPLICIT_REQUEST_STEP
    return [
        (
            ("без шуток", "меньше юмора", "не шути"),
            "humor",
            -step,
            "Явная просьба пользователя: без шуток",
        ),
        (
            ("больше юмора", "пошути", "шути"),
            "humor",
            step,
            "Явная просьба пользователя: больше юмора",
        ),
        (
            ("менее формально", "неформальнее", "неформально"),
            "formality",
            -step,
            "Явная просьба пользователя: менее формально",
        ),
        (
            ("более формально", "формальнее", "формально"),
            "formality",
            step,
            "Явная просьба пользователя: более формально",
        ),
        (
            ("меньше инициативы",),
            "initiative",
            -step,
            "Явная просьба пользователя: меньше инициативы",
        ),
        (
            ("больше инициативы", "проявляй инициативу", "прояви инициативу"),
            "initiative",
            step,
            "Явная просьба пользователя: больше инициативы",
        ),
        (
            ("короче", "покороче", "кратче"),
            "verbosity",
            -step,
            "Явная просьба пользователя: отвечай короче",
        ),
        (
            ("подробнее", "длиннее", "развернутее", "развёрнутее"),
            "verbosity",
            step,
            "Явная просьба пользователя: отвечай подробнее",
        ),
        (
            ("важные темы", "фокус на теме", "больше о теме", "держи фокус"),
            "topic_focus",
            step,
            "Явная просьба пользователя: больше фокуса на теме",
        ),
    ]


class StyleService:
    """Style operations bound to a request-scoped database session."""

    def __init__(self, *, session: AsyncSession) -> None:
        self._session = session

    # ------------------------------------------------------------------
    # Profile access / bootstrap
    # ------------------------------------------------------------------

    async def get_or_create_profile(
        self,
        character_id: str = DEFAULT_CHARACTER_ID,
    ) -> StyleProfile:
        """Return existing style profile or create a default one."""
        profile = await self._get_profile(character_id)
        if profile is not None:
            return profile

        profile = _build_default_style_profile(character_id)
        self._session.add(profile)
        await self._session.flush()
        await self._session.refresh(profile)
        return profile

    async def get_profile(
        self,
        character_id: str = DEFAULT_CHARACTER_ID,
    ) -> StyleProfile | None:
        """Return style profile when it exists."""
        return await self._get_profile(character_id)

    async def _get_profile(self, character_id: str) -> StyleProfile | None:
        stmt = select(StyleProfile).where(StyleProfile.character_id == character_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    # ------------------------------------------------------------------
    # Feedback
    # ------------------------------------------------------------------

    async def apply_feedback(
        self,
        *,
        character_id: str = DEFAULT_CHARACTER_ID,
        message_id: str,
        value: str,
    ) -> StyleMutationResult:
        """Apply bounded style adaptation from thumbs feedback.

        Raises:
            StyleInvalidFeedbackValueError: unsupported feedback value.
            StyleMessageNotFoundError: target message does not exist.
            StyleMessageNotCharacterError: target is not a completed character message.
        """
        normalized_value = value.strip().lower()
        if normalized_value not in FEEDBACK_DELTAS:
            raise StyleInvalidFeedbackValueError(
                f"Unsupported feedback value: {value!r}"
            )

        message = await self._get_message(message_id)
        if message is None:
            raise StyleMessageNotFoundError(f"Message not found: {message_id}")
        if (
            message.role != MessageRole.CHARACTER
            or message.status != MessageStatus.COMPLETED
        ):
            raise StyleMessageNotCharacterError(
                f"Feedback target is not a completed character message: {message_id}"
            )

        profile = await self.get_or_create_profile(character_id)
        trigger = FEEDBACK_TRIGGERS[normalized_value]
        reason = FEEDBACK_REASONS[normalized_value]
        deltas = FEEDBACK_DELTAS[normalized_value]

        applied_changes: list[StyleAppliedChange] = []
        for parameter in STYLE_PARAMETER_NAMES:
            delta = float(deltas.get(parameter, 0.0))
            if delta == 0.0:
                continue
            change = self._apply_parameter_delta(
                profile=profile,
                parameter=parameter,
                delta=delta,
                trigger=trigger,
                reason=reason,
                message_id=message_id,
            )
            if change is not None and change.applied:
                applied_changes.append(change)

        if applied_changes:
            profile.updated_at = _utcnow()

        await self._session.flush()
        return StyleMutationResult(applied_changes=applied_changes, profile=profile)

    # ------------------------------------------------------------------
    # Explicit requests
    # ------------------------------------------------------------------

    async def apply_explicit_request(
        self,
        *,
        character_id: str = DEFAULT_CHARACTER_ID,
        text: str,
    ) -> StyleMutationResult:
        """Apply an explicit Russian style request within corridors.

        Unsupported/unknown requests are a no-op and return no applied changes.
        Corridor-limit hits are recorded as auditable no-op events but are not
        returned as applied changes.
        """
        profile = await self.get_or_create_profile(character_id)
        normalized = _normalize_text(text)
        if not normalized:
            return StyleMutationResult(applied_changes=[], profile=profile)

        matched = self._match_explicit_request_rules(normalized)
        if not matched:
            return StyleMutationResult(applied_changes=[], profile=profile)

        applied_changes: list[StyleAppliedChange] = []
        for parameter, delta, reason in matched:
            change = self._apply_parameter_delta(
                profile=profile,
                parameter=parameter,
                delta=delta,
                trigger="explicit_request",
                reason=reason,
                message_id=None,
            )
            if change is not None and change.applied:
                applied_changes.append(change)

        if applied_changes:
            profile.updated_at = _utcnow()

        await self._session.flush()
        return StyleMutationResult(applied_changes=applied_changes, profile=profile)

    def _match_explicit_request_rules(
        self,
        normalized_text: str,
    ) -> list[tuple[str, float, str]]:
        """Match explicit-request phrases to parameter deltas.

        Returns unique parameter changes in rule order. If both increase and
        decrease are requested for the same parameter, the first match wins.
        """
        matches: list[tuple[str, float, str]] = []
        seen_parameters: set[str] = set()
        for phrases, parameter, delta, reason in _explicit_request_rules():
            if parameter in seen_parameters:
                continue
            if any(phrase in normalized_text for phrase in phrases):
                matches.append((parameter, delta, reason))
                seen_parameters.add(parameter)
        return matches

    # ------------------------------------------------------------------
    # History / reset (minimal for T020; expanded by T026)
    # ------------------------------------------------------------------

    async def list_history(
        self,
        *,
        character_id: str = DEFAULT_CHARACTER_ID,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[StyleChangeEvent], int]:
        """Return style change history newest-first with total count.

        This is a minimal implementation; T026 will harden pagination/contract.
        """
        safe_limit = max(0, min(int(limit), 200))
        safe_offset = max(0, int(offset))

        base_stmt = select(StyleChangeEvent).where(
            StyleChangeEvent.character_id == character_id
        )
        total_result = await self._session.execute(
            select(StyleChangeEvent.id).where(
                StyleChangeEvent.character_id == character_id
            )
        )
        total = len(total_result.scalars().all())

        stmt = (
            base_stmt.order_by(
                StyleChangeEvent.created_at.desc(),
                StyleChangeEvent.id.desc(),
            )
            .offset(safe_offset)
            .limit(safe_limit)
        )
        result = await self._session.execute(stmt)
        items = list(result.scalars().all())
        return items, total

    async def reset(
        self,
        *,
        character_id: str = DEFAULT_CHARACTER_ID,
    ) -> StyleMutationResult:
        """Reset style profile to defaults and clear s_i/h_i overrides.

        B_i (character baselines) is not touched.
        """
        profile = await self.get_or_create_profile(character_id)
        applied_changes: list[StyleAppliedChange] = []

        for parameter in STYLE_PARAMETER_NAMES:
            default = STYLE_DEFAULTS[parameter]
            old_value = float(getattr(profile, parameter))
            new_value = float(default["value"])
            min_value = float(default["min"])
            max_value = float(default["max"])

            setattr(profile, f"{parameter}_min", min_value)
            setattr(profile, f"{parameter}_max", max_value)

            if old_value != new_value:
                setattr(profile, parameter, new_value)
                change = StyleAppliedChange(
                    parameter=parameter,
                    old_value=old_value,
                    new_value=new_value,
                    reason="Сброс адаптации пользователем",
                    applied=True,
                )
                applied_changes.append(change)
                self._session.add(
                    self._make_event(
                        character_id=character_id,
                        trigger="reset",
                        reason="Сброс адаптации пользователем",
                        message_id=None,
                        parameter=parameter,
                        old_value=old_value,
                        new_value=new_value,
                        applied=True,
                    )
                )

        old_sensitivity = profile.sensitivity_overrides or {}
        old_half_life = profile.half_life_overrides or {}
        if old_sensitivity:
            self._session.add(
                self._make_event(
                    character_id=character_id,
                    trigger="reset",
                    reason="Сброс адаптации пользователем",
                    message_id=None,
                    parameter="s_i.*",
                    old_value=dict(old_sensitivity),
                    new_value={},
                    applied=True,
                )
            )
        if old_half_life:
            self._session.add(
                self._make_event(
                    character_id=character_id,
                    trigger="reset",
                    reason="Сброс адаптации пользователем",
                    message_id=None,
                    parameter="h_i.*",
                    old_value=dict(old_half_life),
                    new_value={},
                    applied=True,
                )
            )

        profile.sensitivity_overrides = {}
        profile.half_life_overrides = {}
        profile.sensitivity_min_max = {
            axis: dict(bounds) for axis, bounds in DEFAULT_SENSITIVITY_MIN_MAX.items()
        }
        profile.half_life_min_max = {
            axis: dict(bounds) for axis, bounds in DEFAULT_HALF_LIFE_MIN_MAX.items()
        }
        profile.updated_at = _utcnow()

        # Always record a reset marker event for auditability.
        self._session.add(
            self._make_event(
                character_id=character_id,
                trigger="reset",
                reason="Сброс адаптации пользователем",
                message_id=None,
                parameter="*",
                old_value=None,
                new_value=None,
                applied=True,
                meta={"defaults_restored": True},
            )
        )

        await self._session.flush()
        return StyleMutationResult(applied_changes=applied_changes, profile=profile)

    # ------------------------------------------------------------------
    # Overlay normalization (s_i / h_i) - bounded, B_i untouched
    # ------------------------------------------------------------------

    def normalize_sensitivity_overrides(
        self,
        overrides: Mapping[str, Any] | None,
        min_max: Mapping[str, Any] | None = None,
    ) -> dict[str, float]:
        """Normalize sensitivity (s_i) overrides to known axes and bounds."""
        return _normalize_axis_overrides(
            overrides,
            min_max,
            defaults=DEFAULT_SENSITIVITY_MIN_MAX,
        )

    def clamp_sensitivity_overrides(
        self,
        overrides: Mapping[str, Any] | None,
        min_max: Mapping[str, Any] | None = None,
    ) -> dict[str, float]:
        """Alias for normalize_sensitivity_overrides (test compatibility)."""
        return self.normalize_sensitivity_overrides(overrides, min_max)

    def normalize_half_life_overrides(
        self,
        overrides: Mapping[str, Any] | None,
        min_max: Mapping[str, Any] | None = None,
    ) -> dict[str, float]:
        """Normalize half-life (h_i) overrides to known axes and bounds."""
        return _normalize_axis_overrides(
            overrides,
            min_max,
            defaults=DEFAULT_HALF_LIFE_MIN_MAX,
        )

    def clamp_half_life_overrides(
        self,
        overrides: Mapping[str, Any] | None,
        min_max: Mapping[str, Any] | None = None,
    ) -> dict[str, float]:
        """Alias for normalize_half_life_overrides (test compatibility)."""
        return self.normalize_half_life_overrides(overrides, min_max)

    def _normalize_sensitivity_overrides(
        self,
        overrides: Mapping[str, Any] | None,
        min_max: Mapping[str, Any] | None = None,
    ) -> dict[str, float]:
        return self.normalize_sensitivity_overrides(overrides, min_max)

    def _normalize_half_life_overrides(
        self,
        overrides: Mapping[str, Any] | None,
        min_max: Mapping[str, Any] | None = None,
    ) -> dict[str, float]:
        return self.normalize_half_life_overrides(overrides, min_max)

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    async def _get_message(self, message_id: str) -> Message | None:
        stmt = select(Message).where(Message.id == message_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    def _apply_parameter_delta(
        self,
        *,
        profile: StyleProfile,
        parameter: str,
        delta: float,
        trigger: str,
        reason: str,
        message_id: str | None,
    ) -> StyleAppliedChange | None:
        """Apply a delta to one style parameter within its corridor.

        Records an auditable StyleChangeEvent for both applied and no-op
        corridor-limit cases. Returns None only for unknown parameters.
        """
        if parameter not in STYLE_PARAMETER_NAMES:
            return None

        min_value = float(getattr(profile, f"{parameter}_min"))
        max_value = float(getattr(profile, f"{parameter}_max"))
        old_value = float(getattr(profile, parameter))
        target = old_value + float(delta)
        new_value = _clamp(target, min_value, max_value)
        applied = new_value != old_value

        event = self._make_event(
            character_id=profile.character_id,
            trigger=trigger,
            reason=reason,
            message_id=message_id,
            parameter=parameter,
            old_value=old_value,
            new_value=new_value,
            applied=applied,
            meta={
                "delta": float(delta),
                "min": min_value,
                "max": max_value,
            },
        )
        self._session.add(event)

        if applied:
            setattr(profile, parameter, new_value)

        return StyleAppliedChange(
            parameter=parameter,
            old_value=old_value,
            new_value=new_value,
            reason=reason,
            applied=applied,
        )

    def _make_event(
        self,
        *,
        character_id: str,
        trigger: str,
        reason: str,
        message_id: str | None,
        parameter: str,
        old_value: Any,
        new_value: Any,
        applied: bool,
        meta: dict[str, Any] | None = None,
    ) -> StyleChangeEvent:
        """Create a StyleChangeEvent (not yet added/flushed)."""
        return StyleChangeEvent(
            character_id=character_id,
            trigger=trigger,
            reason=reason,
            message_id=message_id,
            parameter=parameter,
            old_value=old_value,
            new_value=new_value,
            applied=applied,
            meta=meta,
        )


__all__ = [
    "FEEDBACK_DELTAS",
    "STYLE_DEFAULTS",
    "STYLE_PARAMETER_NAMES",
    "StyleAppliedChange",
    "StyleInvalidFeedbackValueError",
    "StyleMessageNotCharacterError",
    "StyleMessageNotFoundError",
    "StyleMutationResult",
    "StyleService",
    "StyleServiceError",
]
