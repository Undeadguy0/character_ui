"""Integration: mood persists across sessions and decays toward baseline (US2).

T036: saved mood reloads via a new session/session factory; decay matches
``B + (E0 - B) * e^(-ln2/h * Δt)`` within rounding tolerance.

T037: repeated reads at the same instant do not drift; a very long elapsed
time leaves values near baseline and within ``[0, 1]``.

Calls ``MoodService.read_state`` / ``apply_decay`` directly (mood HTTP API is
T038 and not required here).
"""

from __future__ import annotations

import math
from datetime import UTC, datetime, timedelta

import pytest
from app.emotions.types import (
    DEFAULT_BASELINE,
    DEFAULT_HALF_LIFE_HOURS,
    DEFAULT_SENSITIVITY,
    EmotionAxis,
)
from app.models.character import DEFAULT_CHARACTER_ID, CharacterProfile
from app.models.mood import MoodState
from app.services.mood_service import MoodService
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

MOOD_AXES = tuple(axis.value for axis in EmotionAxis)


def _aware(dt: datetime) -> datetime:
    """Normalize SQLite-naive timestamps to UTC-aware for comparisons."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def _expected_decay(
    current: float,
    baseline: float,
    half_life_hours: float,
    elapsed_hours: float,
) -> float:
    """``E(t) = B + (E0 - B) * exp(-ln2 / h * Δt)``, clamped to ``[0, 1]``."""
    dt = max(0.0, elapsed_hours)
    if dt == 0.0:
        return max(0.0, min(1.0, current))
    k = math.log(2) / half_life_hours
    result = baseline + (current - baseline) * math.exp(-k * dt)
    return max(0.0, min(1.0, result))


def _make_profile(
    *,
    character_id: str = DEFAULT_CHARACTER_ID,
    baseline: float = DEFAULT_BASELINE,
) -> CharacterProfile:
    """Build a CharacterProfile with DECISIONS #7 defaults."""
    return CharacterProfile(
        id=character_id,
        name="Test Character",
        system_prompt="test persona",
        baseline_joy=baseline,
        baseline_anger=baseline,
        baseline_sadness=baseline,
        baseline_fear=baseline,
        baseline_interest=baseline,
        baseline_trust=baseline,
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
    )


def _make_mood(
    *,
    character_id: str = DEFAULT_CHARACTER_ID,
    updated_at: datetime,
    values: dict[str, float],
) -> MoodState:
    """Build a MoodState from an axis-name → value mapping."""
    return MoodState(
        character_id=character_id,
        joy=values["joy"],
        anger=values["anger"],
        sadness=values["sadness"],
        fear=values["fear"],
        interest=values["interest"],
        trust=values["trust"],
        updated_at=updated_at,
    )


async def _seed_profile_and_mood(
    session: AsyncSession,
    *,
    updated_at: datetime,
    values: dict[str, float],
    baseline: float = DEFAULT_BASELINE,
) -> None:
    session.add(_make_profile(baseline=baseline))
    session.add(_make_mood(updated_at=updated_at, values=values))
    await session.commit()


# Elevated / depressed axes so each half-life is exercised away from baseline.
_START_VALUES: dict[str, float] = {
    "joy": 1.0,
    "anger": 0.9,
    "sadness": 0.15,
    "fear": 0.1,
    "interest": 0.95,
    "trust": 0.8,
}


async def test_saved_mood_loaded_after_new_session_decay_matches_formula(
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """T036: new session loads saved mood; decay matches the ТЗ formula."""
    now = datetime(2026, 6, 1, 12, 0, 0, tzinfo=UTC)
    elapsed_hours = 3.0
    past = now - timedelta(hours=elapsed_hours)
    baseline = DEFAULT_BASELINE

    async with session_factory() as seed_session:
        await _seed_profile_and_mood(
            seed_session,
            updated_at=past,
            values=_START_VALUES,
            baseline=baseline,
        )

    # New session / factory usage — no shared ORM identity from the seed session.
    async with session_factory() as session:
        service = MoodService(session=session)
        state = await service.read_state(DEFAULT_CHARACTER_ID, now=now)

        for axis in EmotionAxis:
            expected = _expected_decay(
                _START_VALUES[axis.value],
                baseline,
                float(DEFAULT_HALF_LIFE_HOURS[axis]),
                elapsed_hours,
            )
            actual = float(getattr(state, axis.value))
            assert actual == pytest.approx(expected), (
                f"{axis.value}: got {actual}, expected {expected}"
            )
            assert 0.0 <= actual <= 1.0

        assert _aware(state.updated_at) == now

        # apply_decay path on an already-decayed row at the same instant is a no-op.
        profile = await session.get(CharacterProfile, DEFAULT_CHARACTER_ID)
        assert profile is not None
        after_apply = await service.apply_decay(state, profile, now)
        for axis_name in MOOD_AXES:
            assert float(getattr(after_apply, axis_name)) == pytest.approx(
                float(getattr(state, axis_name))
            )


async def test_repeated_reads_same_instant_no_drift_long_elapsed_near_baseline(
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """T037: same-instant re-reads do not drift; long Δt → near baseline in [0, 1]."""
    saved_at = datetime(2026, 6, 1, 8, 0, 0, tzinfo=UTC)
    now = datetime(2026, 6, 1, 12, 0, 0, tzinfo=UTC)
    baseline = DEFAULT_BASELINE

    async with session_factory() as seed_session:
        await _seed_profile_and_mood(
            seed_session,
            updated_at=saved_at,
            values=_START_VALUES,
            baseline=baseline,
        )

    async with session_factory() as session:
        service = MoodService(session=session)

        first = await service.read_state(DEFAULT_CHARACTER_ID, now=now)
        second = await service.read_state(DEFAULT_CHARACTER_ID, now=now)
        third = await service.read_state(DEFAULT_CHARACTER_ID, now=now)

        for axis_name in MOOD_AXES:
            v1 = float(getattr(first, axis_name))
            v2 = float(getattr(second, axis_name))
            v3 = float(getattr(third, axis_name))
            assert v2 == v1
            assert v3 == v1
            assert 0.0 <= v1 <= 1.0

        assert _aware(first.updated_at) == now
        assert _aware(second.updated_at) == now
        assert _aware(third.updated_at) == now

    # Fresh DB row with a very long gap since last update.
    long_now = saved_at + timedelta(hours=100.0 * 36.0)
    async with session_factory() as long_session:
        # Reset mood to the original elevated snapshot and past timestamp.
        mood = await long_session.get(MoodState, DEFAULT_CHARACTER_ID)
        assert mood is not None
        for axis_name, value in _START_VALUES.items():
            setattr(mood, axis_name, value)
        mood.updated_at = saved_at
        await long_session.commit()

        service = MoodService(session=long_session)
        settled = await service.read_state(DEFAULT_CHARACTER_ID, now=long_now)

        for axis in EmotionAxis:
            actual = float(getattr(settled, axis.value))
            assert 0.0 <= actual <= 1.0
            assert actual == pytest.approx(baseline, abs=1e-6), (
                f"{axis.value} after long Δt: {actual}, baseline={baseline}"
            )
        assert _aware(settled.updated_at) == long_now
