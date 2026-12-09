"""Unit tests for emotion engine apply path (Feature 002 / T020).

Exercises ``app.emotions.engine.apply_evaluation`` (T019):

- Confident evaluation changes only provided axes (plus DECISIONS #6 opposites)
- One change record per changed axis; none for unchanged
- ``c <= c0`` → zero changes
- Out-of-range input clamped to ``[0, 1]``
- Missing axes treated as no change
- Opposite suppression (α=0.3, joy↔sadness / anger↔fear) after saturate
"""

from __future__ import annotations

from collections.abc import Mapping

import pytest
from app.emotions.engine import (
    AxisChange,
    MoodApplyResult,
    ProfileTraits,
    apply_evaluation,
)
from app.emotions.formulas import confidence_weight, effective_delta, saturate
from app.emotions.types import (
    ALPHA,
    C0,
    DEFAULT_BASELINE,
    DEFAULT_HALF_LIFE_HOURS,
    DEFAULT_SENSITIVITY,
    EmotionAxis,
)
from app.evaluator.base import EvaluationResult


def _traits(
    sensitivity: float = DEFAULT_SENSITIVITY,
    **sensitivity_overrides: float,
) -> ProfileTraits:
    """Build profile traits with default baselines/half-lives."""
    sens = {axis: sensitivity for axis in EmotionAxis}
    for name, amount in sensitivity_overrides.items():
        sens[EmotionAxis(name)] = amount
    return ProfileTraits(
        baseline={axis: DEFAULT_BASELINE for axis in EmotionAxis},
        sensitivity=sens,
        half_life_hours=dict(DEFAULT_HALF_LIFE_HOURS),
    )


def _full_mood(value: float = 0.5, **overrides: float) -> dict[EmotionAxis, float]:
    """Build a complete six-axis mood vector."""
    mood = {axis: value for axis in EmotionAxis}
    for name, amount in overrides.items():
        mood[EmotionAxis(name)] = amount
    return mood


def _evaluation(
    deltas: Mapping[EmotionAxis, float],
    confidence: float,
    *,
    provider: str = "test",
) -> EvaluationResult:
    return EvaluationResult(
        deltas=dict(deltas),
        confidence=confidence,
        raw=None,
        provider=provider,
    )


def _changes_by_axis(
    changes: list[AxisChange],
) -> dict[EmotionAxis, list[AxisChange]]:
    grouped: dict[EmotionAxis, list[AxisChange]] = {}
    for change in changes:
        grouped.setdefault(change.axis, []).append(change)
    return grouped


def test_confident_evaluation_changes_only_provided_axes() -> None:
    """With c > c0, only axes present in deltas move (interest has no opposite)."""
    mood = _full_mood(0.5)
    evaluation = _evaluation({EmotionAxis.INTEREST: 0.4}, confidence=1.0)

    result = apply_evaluation(_traits(), mood, evaluation)

    assert isinstance(result, MoodApplyResult)
    weight = confidence_weight(1.0, c0=C0)
    d_eff = effective_delta(1.0, weight, 0.4)
    expected_interest = saturate(0.5, d_eff)
    assert result.mood[EmotionAxis.INTEREST] == pytest.approx(expected_interest)
    for axis in EmotionAxis:
        if axis is EmotionAxis.INTEREST:
            continue
        assert result.mood[axis] == pytest.approx(mood[axis])

    assert len(result.changes) == 1
    change = result.changes[0]
    assert change.axis is EmotionAxis.INTEREST
    assert change.previous == pytest.approx(0.5)
    assert change.next == pytest.approx(expected_interest)
    assert change.delta_applied == pytest.approx(expected_interest - 0.5)
    assert change.kind == "evaluation"


def test_one_change_record_per_changed_axis_none_for_unchanged() -> None:
    """One change per moved axis; untouched axes omit records."""
    mood = _full_mood(0.5)
    # trust/interest have no opposite suppression.
    evaluation = _evaluation(
        {
            EmotionAxis.TRUST: 0.5,
            EmotionAxis.INTEREST: -0.5,
            EmotionAxis.JOY: 0.0,  # explicit zero must not produce a change
        },
        confidence=1.0,
    )

    result = apply_evaluation(_traits(), mood, evaluation)
    by_axis = _changes_by_axis(result.changes)

    assert set(by_axis) == {EmotionAxis.TRUST, EmotionAxis.INTEREST}
    assert EmotionAxis.JOY not in by_axis
    assert EmotionAxis.ANGER not in by_axis
    assert EmotionAxis.SADNESS not in by_axis
    assert EmotionAxis.FEAR not in by_axis

    for axis, records in by_axis.items():
        assert len(records) == 1
        change = records[0]
        assert change.previous == pytest.approx(mood[axis])
        assert change.next == pytest.approx(result.mood[axis])
        assert change.delta_applied == pytest.approx(change.next - change.previous)
        assert change.next != pytest.approx(change.previous)
        assert change.kind == "evaluation"


def test_confidence_at_or_below_c0_produces_zero_changes() -> None:
    """c <= c0 → weight 0 → mood unchanged and empty change list."""
    mood = _full_mood(0.6)
    for confidence in (C0, C0 - 0.1, 0.0):
        evaluation = _evaluation(
            {EmotionAxis.JOY: 0.9, EmotionAxis.ANGER: -0.5},
            confidence,
        )
        result = apply_evaluation(_traits(), mood, evaluation)
        assert result.changes == []
        for axis in EmotionAxis:
            assert result.mood[axis] == pytest.approx(mood[axis])


def test_out_of_range_input_is_clamped() -> None:
    """Mood/delta extremes still yield values in [0, 1] after apply."""
    mood = _full_mood(0.5, joy=1.5, sadness=-0.25)
    evaluation = _evaluation(
        {EmotionAxis.JOY: 5.0, EmotionAxis.TRUST: -5.0},
        confidence=1.0,
    )

    result = apply_evaluation(_traits(), mood, evaluation)

    for axis in EmotionAxis:
        assert 0.0 <= result.mood[axis] <= 1.0
    for change in result.changes:
        assert 0.0 <= change.previous <= 1.0
        assert 0.0 <= change.next <= 1.0
        assert change.delta_applied == pytest.approx(change.next - change.previous)


def test_missing_axes_treated_as_no_change() -> None:
    """Partial deltas dict leaves omitted non-opposite axes at prior values."""
    mood = _full_mood(0.4, anger=0.7)
    evaluation = _evaluation({EmotionAxis.FEAR: 0.3}, confidence=1.0)

    result = apply_evaluation(_traits(), mood, evaluation)

    weight = confidence_weight(1.0, c0=C0)
    d_eff_fear = effective_delta(1.0, weight, 0.3)
    expected_fear = saturate(mood[EmotionAxis.FEAR], d_eff_fear)
    assert result.mood[EmotionAxis.FEAR] == pytest.approx(expected_fear)

    for axis in (
        EmotionAxis.JOY,
        EmotionAxis.SADNESS,
        EmotionAxis.INTEREST,
        EmotionAxis.TRUST,
    ):
        assert result.mood[axis] == pytest.approx(mood[axis])
        assert all(change.axis is not axis for change in result.changes)

    # anger is opposite of fear: changes only via suppression
    anger_records = [c for c in result.changes if c.axis is EmotionAxis.ANGER]
    assert anger_records
    for record in anger_records:
        assert record.kind == "suppression"


def test_joy_positive_suppresses_sadness_after_saturate() -> None:
    """Positive d_eff on joy multiplies sadness by (1 - α * d_eff) after saturate."""
    mood = _full_mood(0.5)
    delta_joy = 0.4
    evaluation = _evaluation({EmotionAxis.JOY: delta_joy}, confidence=1.0)

    result = apply_evaluation(_traits(), mood, evaluation)

    weight = confidence_weight(1.0, c0=C0)
    d_eff_joy = effective_delta(1.0, weight, delta_joy)
    joy_after_sat = saturate(0.5, d_eff_joy)
    sadness_after_suppress = 0.5 * (1.0 - ALPHA * max(0.0, d_eff_joy))

    assert ALPHA == pytest.approx(0.3)
    assert result.mood[EmotionAxis.JOY] == pytest.approx(joy_after_sat)
    assert result.mood[EmotionAxis.SADNESS] == pytest.approx(sadness_after_suppress)

    by_axis = _changes_by_axis(result.changes)
    assert EmotionAxis.JOY in by_axis
    assert EmotionAxis.SADNESS in by_axis
    assert all(c.kind == "evaluation" for c in by_axis[EmotionAxis.JOY])
    for change in by_axis[EmotionAxis.SADNESS]:
        assert change.kind == "suppression"
        assert change.previous == pytest.approx(0.5)
        assert change.next == pytest.approx(sadness_after_suppress)
        assert change.delta_applied == pytest.approx(sadness_after_suppress - 0.5)


def test_suppression_applied_simultaneously_on_pair() -> None:
    """Both pair sides suppress from post-saturate values using pre-suppress d_eff."""
    mood = _full_mood(0.5)
    delta = 0.4
    evaluation = _evaluation(
        {EmotionAxis.JOY: delta, EmotionAxis.SADNESS: delta},
        confidence=1.0,
    )

    result = apply_evaluation(_traits(), mood, evaluation)

    weight = confidence_weight(1.0, c0=C0)
    d_eff = effective_delta(1.0, weight, delta)
    after_sat = saturate(0.5, d_eff)
    factor = 1.0 - ALPHA * max(0.0, d_eff)
    expected = after_sat * factor

    assert result.mood[EmotionAxis.JOY] == pytest.approx(expected)
    assert result.mood[EmotionAxis.SADNESS] == pytest.approx(expected)

    evaluation_af = _evaluation(
        {EmotionAxis.ANGER: delta, EmotionAxis.FEAR: delta},
        confidence=1.0,
    )
    result_af = apply_evaluation(_traits(), mood, evaluation_af)
    assert result_af.mood[EmotionAxis.ANGER] == pytest.approx(expected)
    assert result_af.mood[EmotionAxis.FEAR] == pytest.approx(expected)


def test_suppression_driven_changes_appear_in_change_list() -> None:
    """Opposite-only suppression rows appear with kind == suppression."""
    mood = _full_mood(0.8)
    evaluation = _evaluation({EmotionAxis.ANGER: 0.5}, confidence=1.0)

    result = apply_evaluation(_traits(), mood, evaluation)

    weight = confidence_weight(1.0, c0=C0)
    d_eff_anger = effective_delta(1.0, weight, 0.5)
    fear_expected = 0.8 * (1.0 - ALPHA * max(0.0, d_eff_anger))

    suppression_changes = [c for c in result.changes if c.kind == "suppression"]
    assert suppression_changes, "expected at least one suppression change record"
    fear_suppress = [c for c in suppression_changes if c.axis is EmotionAxis.FEAR]
    assert len(fear_suppress) == 1
    assert fear_suppress[0].next == pytest.approx(fear_expected)
    assert fear_suppress[0].previous == pytest.approx(0.8)
    assert result.mood[EmotionAxis.FEAR] == pytest.approx(fear_expected)


def test_negative_d_eff_does_not_suppress_opposite() -> None:
    """Only max(0, d_eff) drives suppression; negative effective deltas do not."""
    mood = _full_mood(0.5)
    evaluation = _evaluation({EmotionAxis.JOY: -0.4}, confidence=1.0)

    result = apply_evaluation(_traits(), mood, evaluation)

    weight = confidence_weight(1.0, c0=C0)
    d_eff_joy = effective_delta(1.0, weight, -0.4)
    assert d_eff_joy < 0.0
    expected_joy = saturate(0.5, d_eff_joy)
    assert result.mood[EmotionAxis.JOY] == pytest.approx(expected_joy)
    assert result.mood[EmotionAxis.SADNESS] == pytest.approx(0.5)
    assert all(c.axis is not EmotionAxis.SADNESS for c in result.changes)


def test_interest_and_trust_have_no_opposite_suppression() -> None:
    """Positive interest/trust deltas do not create suppression change rows."""
    mood = _full_mood(0.5)
    evaluation = _evaluation(
        {EmotionAxis.INTEREST: 0.6, EmotionAxis.TRUST: 0.6},
        confidence=1.0,
    )

    result = apply_evaluation(_traits(), mood, evaluation)

    changed_axes = {c.axis for c in result.changes}
    assert changed_axes <= {EmotionAxis.INTEREST, EmotionAxis.TRUST}
    assert all(c.kind != "suppression" for c in result.changes)
    for axis in (
        EmotionAxis.JOY,
        EmotionAxis.SADNESS,
        EmotionAxis.ANGER,
        EmotionAxis.FEAR,
    ):
        assert result.mood[axis] == pytest.approx(0.5)
