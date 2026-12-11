"""Mood orchestration: load/recover state, decay-on-read, evaluate, journal."""

from __future__ import annotations

import logging
import math
from datetime import UTC, datetime

from sqlalchemy import exists, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.emotions.engine import MoodApplyResult, ProfileTraits, apply_evaluation
from app.emotions.formulas import clamp, decay
from app.emotions.types import EmotionAxis
from app.evaluator.base import EvaluationResult
from app.models.character import CharacterProfile
from app.models.emotion_log import EmotionAxis as LogAxis
from app.models.emotion_log import EmotionLog, EmotionSourceType
from app.models.mood import MoodState

logger = logging.getLogger(__name__)

SUPPRESSION_REASON = "suppression"


def traits_from_profile(profile: CharacterProfile) -> ProfileTraits:
    """Map ORM profile columns to engine ``ProfileTraits`` (B_i, s_i, h_i)."""
    return ProfileTraits(
        baseline={
            axis: float(getattr(profile, f"baseline_{axis.value}"))
            for axis in EmotionAxis
        },
        sensitivity={
            axis: float(getattr(profile, f"sensitivity_{axis.value}"))
            for axis in EmotionAxis
        },
        half_life_hours={
            axis: float(getattr(profile, f"decay_half_life_{axis.value}_hours"))
            for axis in EmotionAxis
        },
    )


def mood_vector_from_state(state: MoodState) -> dict[EmotionAxis, float]:
    """Read the six axis values from a ``MoodState`` row."""
    return {axis: float(getattr(state, axis.value)) for axis in EmotionAxis}


def _ensure_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def _is_valid_mood_value(value: float) -> bool:
    return math.isfinite(value) and 0.0 <= value <= 1.0


def _state_is_valid(state: MoodState) -> bool:
    return all(
        _is_valid_mood_value(float(getattr(state, axis.value))) for axis in EmotionAxis
    )


def _apply_baselines(
    state: MoodState,
    profile: CharacterProfile,
    *,
    now: datetime,
) -> None:
    for axis in EmotionAxis:
        setattr(
            state,
            axis.value,
            clamp(float(getattr(profile, f"baseline_{axis.value}"))),
        )
    state.updated_at = now


def _write_mood_vector(state: MoodState, mood: dict[EmotionAxis, float]) -> None:
    for axis in EmotionAxis:
        setattr(state, axis.value, clamp(float(mood[axis])))


class MoodService:
    """Persist mood state, time decay, evaluation apply, and emotion journal."""

    def __init__(self, *, session: AsyncSession) -> None:
        self._session = session

    async def get_or_create_state(
        self,
        character_id: str,
        *,
        now: datetime | None = None,
    ) -> MoodState:
        """Load mood for ``character_id``, creating or repairing from baseline.

        The character profile must already exist; missing characters raise
        ``LookupError`` so API dependencies can map the error to 404.

        Missing or invalid axis values recover to profile baselines (FR-012).
        """
        profile = await self._require_profile(character_id)
        moment = _ensure_utc(now or datetime.now(UTC))
        state = await self._session.get(MoodState, character_id)

        if state is None:
            state = MoodState(character_id=character_id)
            _apply_baselines(state, profile, now=moment)
            self._session.add(state)
            await self._session.commit()
            await self._session.refresh(state)
            logger.info(
                "Created mood state for character_id=%s from baseline",
                character_id,
            )
            return state

        if not _state_is_valid(state):
            _apply_baselines(state, profile, now=moment)
            await self._session.commit()
            await self._session.refresh(state)
            logger.warning(
                "Recovered invalid mood state for character_id=%s to baseline",
                character_id,
            )
            return state

        return state

    async def apply_decay(
        self,
        state: MoodState,
        profile: CharacterProfile,
        now: datetime,
    ) -> MoodState:
        """Relax each axis toward baseline and persist ``updated_at``.

        Never writes ``EmotionLog`` rows. When elapsed hours are <= 0
        (``now`` before or equal to ``updated_at``), leave values and
        ``updated_at`` unchanged and skip persistence.
        """
        moment = _ensure_utc(now)
        updated_at = _ensure_utc(state.updated_at)
        elapsed_hours = (moment - updated_at).total_seconds() / 3600.0
        if elapsed_hours <= 0.0:
            return state

        traits = traits_from_profile(profile)
        for axis in EmotionAxis:
            current = float(getattr(state, axis.value))
            setattr(
                state,
                axis.value,
                decay(
                    current,
                    float(traits.baseline[axis]),
                    float(traits.half_life_hours[axis]),
                    elapsed_hours,
                ),
            )

        state.updated_at = moment
        await self._session.commit()
        await self._session.refresh(state)
        return state

    async def has_applied_evaluation(self, message_id: str) -> bool:
        """Return True if a user-message evaluation was already journaled."""
        stmt = select(
            exists().where(
                EmotionLog.message_id == message_id,
                EmotionLog.source_type == EmotionSourceType.USER_MESSAGE,
            )
        )
        return bool(await self._session.scalar(stmt))

    async def record_evaluation(
        self,
        *,
        state: MoodState,
        profile: CharacterProfile,
        evaluation: EvaluationResult,
        message_id: str | None,
        reason: str,
        source_type: EmotionSourceType = EmotionSourceType.USER_MESSAGE,
        now: datetime | None = None,
    ) -> MoodApplyResult:
        """Apply evaluation deltas and persist mood plus one log row per change.

        Evaluation-kind changes use ``reason`` from the caller; suppression-kind
        changes use ``suppression``. Empty change lists write no journal rows.
        """
        traits = traits_from_profile(profile)
        result = apply_evaluation(traits, mood_vector_from_state(state), evaluation)

        moment = _ensure_utc(now or datetime.now(UTC))
        _write_mood_vector(state, result.mood)
        state.updated_at = moment

        for change in result.changes:
            entry_reason = (
                SUPPRESSION_REASON if change.kind == "suppression" else reason
            )
            self._session.add(
                EmotionLog(
                    character_id=state.character_id,
                    message_id=message_id,
                    source_type=source_type,
                    axis=LogAxis(change.axis.value),
                    delta_applied=float(change.delta_applied),
                    confidence=float(evaluation.confidence),
                    reason=entry_reason,
                    evaluator_provider=evaluation.provider,
                    created_at=moment,
                )
            )

        await self._session.commit()
        await self._session.refresh(state)
        return result

    async def read_state(
        self,
        character_id: str,
        *,
        now: datetime | None = None,
    ) -> MoodState:
        """Return mood after missing/invalid recovery and time decay.

        Requires an explicit ``character_id``. Missing characters raise
        ``LookupError`` instead of creating a default character.
        """
        profile = await self._require_profile(character_id)
        state = await self.get_or_create_state(character_id, now=now)
        return await self.apply_decay(
            state,
            profile,
            now or datetime.now(UTC),
        )

    async def list_journal(
        self,
        character_id: str,
        *,
        limit: int = 50,
    ) -> list[EmotionLog]:
        """Return journal rows newest-first (``created_at`` desc, ``id`` tie-break).

        Requires an explicit ``character_id`` so journal reads stay scoped to a
        selected character. ``limit`` is applied in the SQL query. Callers (API)
        enforce allowed bounds; this helper does not re-validate.
        """
        stmt = (
            select(EmotionLog)
            .where(EmotionLog.character_id == character_id)
            .order_by(EmotionLog.created_at.desc(), EmotionLog.id.desc())
            .limit(limit)
        )
        result = await self._session.scalars(stmt)
        return list(result.all())

    async def _require_profile(self, character_id: str) -> CharacterProfile:
        profile = await self._session.get(CharacterProfile, character_id)
        if profile is None:
            msg = f"Character profile {character_id!r} not found"
            raise LookupError(msg)
        return profile
