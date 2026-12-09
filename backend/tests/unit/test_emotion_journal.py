"""Unit tests for EmotionLog journaling via MoodService (Feature 002 / T041).

Engine returns ``AxisChange`` records; ``MoodService.record_evaluation``
persists one ``EmotionLog`` row per changed axis with cause metadata.
"""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from app.emotions.types import (
    DEFAULT_BASELINE,
    DEFAULT_HALF_LIFE_HOURS,
    DEFAULT_SENSITIVITY,
    EmotionAxis,
)
from app.evaluator.base import EvaluationResult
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
from app.services.mood_service import SUPPRESSION_REASON, MoodService
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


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
) -> MoodState:
    """Build a MoodState with equal axis values."""
    return MoodState(
        character_id=character_id,
        joy=value,
        anger=value,
        sadness=value,
        fear=value,
        interest=value,
        trust=value,
        updated_at=updated_at if updated_at is not None else datetime.now(UTC),
    )


async def _seed(
    session: AsyncSession,
    *,
    mood_value: float = 0.5,
) -> tuple[CharacterProfile, MoodState, Message]:
    """Persist profile, mood, and a user message for journal FK."""
    profile = _make_profile()
    mood = _make_mood(value=mood_value)
    message = Message(
        conversation_id=DEFAULT_CONVERSATION_ID,
        role=MessageRole.USER,
        content="Ты сегодня молодец",
        status=MessageStatus.COMPLETED,
    )
    session.add_all([profile, mood, message])
    await session.commit()
    await session.refresh(mood)
    await session.refresh(message)
    return profile, mood, message


async def _load_logs(
    session: AsyncSession,
    *,
    character_id: str = DEFAULT_CHARACTER_ID,
) -> list[EmotionLog]:
    result = await session.execute(
        select(EmotionLog)
        .where(EmotionLog.character_id == character_id)
        .order_by(EmotionLog.axis)
    )
    return list(result.scalars().all())


async def test_record_evaluation_writes_one_log_per_changed_axis(
    db_session: AsyncSession,
) -> None:
    """Each engine change becomes one EmotionLog with full cause metadata."""
    profile, mood, message = await _seed(db_session, mood_value=0.5)
    confidence = 0.92
    provider = "fake-jev"
    reason = "compliment raised interest and trust"
    # interest/trust have no opposite pairs → only these two axes change.
    evaluation = EvaluationResult(
        deltas={
            EmotionAxis.INTEREST: 0.4,
            EmotionAxis.TRUST: 0.3,
        },
        confidence=confidence,
        raw={"interest": 0.4, "trust": 0.3},
        provider=provider,
    )

    service = MoodService(session=db_session)
    apply_result = await service.record_evaluation(
        state=mood,
        profile=profile,
        evaluation=evaluation,
        message_id=message.id,
        reason=reason,
        source_type=EmotionSourceType.USER_MESSAGE,
    )

    assert len(apply_result.changes) >= 1
    logs = await _load_logs(db_session)
    assert len(logs) == len(apply_result.changes)

    expected_axes = {change.axis.value for change in apply_result.changes}
    logged_axes = {entry.axis.value for entry in logs}
    assert logged_axes == expected_axes

    changes_by_axis = {change.axis.value: change for change in apply_result.changes}
    for entry in logs:
        assert entry.source_type == EmotionSourceType.USER_MESSAGE
        assert entry.message_id == message.id
        assert entry.confidence == pytest.approx(confidence)
        assert entry.evaluator_provider == provider
        assert entry.reason  # populated
        assert entry.reason == reason
        assert entry.character_id == DEFAULT_CHARACTER_ID
        change = changes_by_axis[entry.axis.value]
        assert entry.delta_applied == pytest.approx(change.delta_applied)
        assert entry.axis == LogEmotionAxis(change.axis.value)


async def test_record_evaluation_empty_changes_writes_no_journal_rows(
    db_session: AsyncSession,
) -> None:
    """Low confidence (c <= c0) yields no changes and no EmotionLog rows."""
    profile, mood, message = await _seed(db_session)
    evaluation = EvaluationResult(
        deltas={EmotionAxis.JOY: 0.9},
        confidence=0.0,
        raw=None,
        provider="fake-jev",
    )

    service = MoodService(session=db_session)
    apply_result = await service.record_evaluation(
        state=mood,
        profile=profile,
        evaluation=evaluation,
        message_id=message.id,
        reason="should not journal",
    )

    assert apply_result.changes == []
    assert await _load_logs(db_session) == []


async def test_suppression_changes_use_suppression_reason(
    db_session: AsyncSession,
) -> None:
    """Opposite-pair suppression journal rows use reason ``suppression``."""
    # Start with elevated sadness so joy↑ can suppress sadness (kind=suppression).
    profile, mood, message = await _seed(db_session, mood_value=0.5)
    mood.sadness = 0.8
    await db_session.commit()
    await db_session.refresh(mood)

    evaluation = EvaluationResult(
        deltas={EmotionAxis.JOY: 0.6},
        confidence=1.0,
        raw=None,
        provider="fake-jev",
    )
    caller_reason = "user praise"

    service = MoodService(session=db_session)
    apply_result = await service.record_evaluation(
        state=mood,
        profile=profile,
        evaluation=evaluation,
        message_id=message.id,
        reason=caller_reason,
    )

    logs = await _load_logs(db_session)
    assert len(logs) == len(apply_result.changes)
    assert len(logs) >= 1

    kind_by_axis = {change.axis.value: change.kind for change in apply_result.changes}
    for entry in logs:
        assert entry.source_type == EmotionSourceType.USER_MESSAGE
        assert entry.message_id == message.id
        assert entry.confidence == pytest.approx(1.0)
        assert entry.evaluator_provider == "fake-jev"
        assert entry.reason
        kind = kind_by_axis[entry.axis.value]
        if kind == "suppression":
            assert entry.reason == SUPPRESSION_REASON
        else:
            assert entry.reason == caller_reason
