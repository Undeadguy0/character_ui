"""Unit tests for MoodService orchestration (Feature 002 / T022).

Covers T018 surface used by chat/mood APIs:

- ``get_or_create_state`` / ``read_state`` recover missing state to baseline
- ``apply_decay`` / decay-on-read move values toward baseline and bump ``updated_at``
- decay never writes ``EmotionLog`` rows
- negative elapsed time is a no-op
- ``has_applied_evaluation`` is true only for ``source_type=user_message``

MoodService (T018) is not required to exist yet; collection fails until it lands.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from app.emotions.formulas import decay
from app.emotions.types import (
    DEFAULT_BASELINE,
    DEFAULT_HALF_LIFE_HOURS,
    DEFAULT_SENSITIVITY,
    EmotionAxis,
)
from app.models.character import DEFAULT_CHARACTER_ID, CharacterProfile
from app.models.emotion_log import EmotionAxis as LogEmotionAxis
from app.models.emotion_log import EmotionLog, EmotionSourceType
from app.models.message import (
    DEFAULT_CONVERSATION_ID,
    Message,
    MessageRole,
    MessageStatus,
)
from app.models.mood import MoodState
from app.services.mood_service import MoodService
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession


def _aware(dt: datetime) -> datetime:
    """Normalize SQLite-naive timestamps to UTC-aware for comparisons."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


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
    value: float = DEFAULT_BASELINE,
    updated_at: datetime | None = None,
    **overrides: float,
) -> MoodState:
    """Build a MoodState; axis overrides use EmotionAxis value names."""
    axes = {axis.value: value for axis in EmotionAxis}
    axes.update(overrides)
    return MoodState(
        character_id=character_id,
        joy=axes["joy"],
        anger=axes["anger"],
        sadness=axes["sadness"],
        fear=axes["fear"],
        interest=axes["interest"],
        trust=axes["trust"],
        updated_at=updated_at if updated_at is not None else datetime.now(UTC),
    )


async def _journal_count(
    session: AsyncSession,
    *,
    character_id: str = DEFAULT_CHARACTER_ID,
) -> int:
    result = await session.execute(
        select(func.count())
        .select_from(EmotionLog)
        .where(EmotionLog.character_id == character_id)
    )
    return int(result.scalar_one())


async def _seed_profile_and_mood(
    session: AsyncSession,
    *,
    mood_value: float = 1.0,
    updated_at: datetime | None = None,
    baseline: float = DEFAULT_BASELINE,
) -> tuple[CharacterProfile, MoodState]:
    profile = _make_profile(baseline=baseline)
    mood = _make_mood(value=mood_value, updated_at=updated_at, joy=mood_value)
    session.add(profile)
    session.add(mood)
    await session.commit()
    await session.refresh(mood)
    return profile, mood


async def test_decay_on_read_moves_toward_baseline_and_updates_updated_at(
    db_session: AsyncSession,
) -> None:
    """read_state applies decay: values move toward B_i and updated_at advances."""
    now = datetime(2026, 6, 1, 12, 0, 0, tzinfo=UTC)
    half_life_joy = float(DEFAULT_HALF_LIFE_HOURS[EmotionAxis.JOY])
    past = now - timedelta(hours=half_life_joy)
    baseline = DEFAULT_BASELINE
    start_joy = 1.0

    await _seed_profile_and_mood(
        db_session,
        mood_value=start_joy,
        updated_at=past,
        baseline=baseline,
    )

    service = MoodService(session=db_session)
    state = await service.read_state(DEFAULT_CHARACTER_ID, now=now)

    expected_joy = decay(
        start_joy,
        baseline,
        half_life_hours=half_life_joy,
        elapsed_hours=half_life_joy,
    )
    assert state.joy == pytest.approx(expected_joy)
    assert state.joy < start_joy
    assert state.joy > baseline
    assert _aware(state.updated_at) == now

    # Persist check: re-load from DB matches decayed values / timestamp.
    reloaded = await db_session.get(MoodState, DEFAULT_CHARACTER_ID)
    assert reloaded is not None
    assert reloaded.joy == pytest.approx(expected_joy)
    assert _aware(reloaded.updated_at) == now


async def test_decay_writes_no_journal_rows(db_session: AsyncSession) -> None:
    """apply_decay / decay-on-read must never insert EmotionLog rows."""
    now = datetime(2026, 6, 1, 15, 0, 0, tzinfo=UTC)
    past = now - timedelta(hours=3.0)

    profile, mood = await _seed_profile_and_mood(
        db_session,
        mood_value=0.9,
        updated_at=past,
    )
    assert await _journal_count(db_session) == 0

    service = MoodService(session=db_session)
    await service.apply_decay(mood, profile, now)
    assert await _journal_count(db_session) == 0

    await service.read_state(DEFAULT_CHARACTER_ID, now=now + timedelta(hours=1))
    assert await _journal_count(db_session) == 0


async def test_missing_state_recovers_to_baseline(
    db_session: AsyncSession,
) -> None:
    """Missing MoodState is created from profile baselines (FR-012)."""
    baseline = 0.4
    profile = _make_profile(baseline=baseline)
    db_session.add(profile)
    await db_session.commit()

    assert await db_session.get(MoodState, DEFAULT_CHARACTER_ID) is None

    service = MoodService(session=db_session)
    state = await service.get_or_create_state(DEFAULT_CHARACTER_ID)

    assert state.character_id == DEFAULT_CHARACTER_ID
    assert state.joy == pytest.approx(baseline)
    assert state.anger == pytest.approx(baseline)
    assert state.sadness == pytest.approx(baseline)
    assert state.fear == pytest.approx(baseline)
    assert state.interest == pytest.approx(baseline)
    assert state.trust == pytest.approx(baseline)

    persisted = await db_session.get(MoodState, DEFAULT_CHARACTER_ID)
    assert persisted is not None
    assert persisted.joy == pytest.approx(baseline)


async def test_negative_elapsed_time_is_noop(db_session: AsyncSession) -> None:
    """When now < updated_at, apply_decay leaves values (and timestamp) unchanged."""
    updated_at = datetime(2026, 6, 1, 12, 0, 0, tzinfo=UTC)
    now = updated_at - timedelta(hours=2)
    start_joy = 0.85

    profile, mood = await _seed_profile_and_mood(
        db_session,
        mood_value=start_joy,
        updated_at=updated_at,
    )

    service = MoodService(session=db_session)
    result = await service.apply_decay(mood, profile, now)

    assert result.joy == pytest.approx(start_joy)
    assert result.anger == pytest.approx(start_joy)
    assert _aware(result.updated_at) == updated_at


async def test_has_applied_evaluation_true_only_for_user_message(
    db_session: AsyncSession,
) -> None:
    """has_applied_evaluation is true only when a user_message journal row exists."""
    profile = _make_profile()
    db_session.add(profile)

    user_message = Message(
        conversation_id=DEFAULT_CONVERSATION_ID,
        role=MessageRole.USER,
        content="Привет",
        status=MessageStatus.COMPLETED,
    )
    other_message = Message(
        conversation_id=DEFAULT_CONVERSATION_ID,
        role=MessageRole.USER,
        content="Другое",
        status=MessageStatus.COMPLETED,
    )
    db_session.add_all([user_message, other_message])
    await db_session.commit()
    await db_session.refresh(user_message)
    await db_session.refresh(other_message)

    service = MoodService(session=db_session)
    assert await service.has_applied_evaluation(user_message.id) is False

    # Non-user_message sources for the same message_id must not count.
    for source in (
        EmotionSourceType.CHARACTER_MESSAGE,
        EmotionSourceType.LIFE_EVENT,
        EmotionSourceType.NEWS_REACTION,
        EmotionSourceType.SYSTEM,
    ):
        db_session.add(
            EmotionLog(
                character_id=DEFAULT_CHARACTER_ID,
                message_id=user_message.id,
                source_type=source,
                axis=LogEmotionAxis.JOY,
                delta_applied=0.1,
                confidence=0.9,
                reason="non-user source",
                evaluator_provider="test",
            )
        )
    await db_session.commit()
    assert await service.has_applied_evaluation(user_message.id) is False

    # user_message on a different message_id must not count.
    db_session.add(
        EmotionLog(
            character_id=DEFAULT_CHARACTER_ID,
            message_id=other_message.id,
            source_type=EmotionSourceType.USER_MESSAGE,
            axis=LogEmotionAxis.JOY,
            delta_applied=0.2,
            confidence=0.95,
            reason="other message",
            evaluator_provider="test",
        )
    )
    await db_session.commit()
    assert await service.has_applied_evaluation(user_message.id) is False

    # Matching user_message row → true.
    db_session.add(
        EmotionLog(
            character_id=DEFAULT_CHARACTER_ID,
            message_id=user_message.id,
            source_type=EmotionSourceType.USER_MESSAGE,
            axis=LogEmotionAxis.ANGER,
            delta_applied=-0.1,
            confidence=0.8,
            reason="target message",
            evaluator_provider="test",
        )
    )
    await db_session.commit()
    assert await service.has_applied_evaluation(user_message.id) is True
