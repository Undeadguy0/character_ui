"""Unit tests for ТЗ §3 emotion formulas (Feature 002 / T006).

Exact numeric cases for confidence weight, effective delta, saturation,
exponential decay, clamping, and default C0. Formulas are not implemented yet
(T005); these tests are expected to fail until then.
"""

from __future__ import annotations

import math

import pytest
from app.emotions.formulas import (
    clamp,
    confidence_weight,
    decay,
    effective_delta,
    saturate,
)
from app.emotions.types import C0, GAMMA


def test_confidence_weight_at_or_below_c0_is_zero() -> None:
    """c <= c0 yields weight 0."""
    assert confidence_weight(0.5, c0=0.5, gamma=1) == 0.0
    assert confidence_weight(0.4, c0=0.5, gamma=1) == 0.0
    assert confidence_weight(0.0, c0=0.5, gamma=2) == 0.0


def test_confidence_weight_at_one_is_one() -> None:
    """c == 1.0 yields weight 1.0 for any valid gamma."""
    assert confidence_weight(1.0, c0=0.5, gamma=1) == 1.0
    assert confidence_weight(1.0, c0=0.5, gamma=2) == 1.0


def test_confidence_weight_midpoint_gamma_one() -> None:
    """c=0.75, c0=0.5, gamma=1 → weight 0.5."""
    assert confidence_weight(0.75, c0=0.5, gamma=1) == 0.5


def test_confidence_weight_midpoint_gamma_two() -> None:
    """Same inputs with gamma=2 → weight 0.25."""
    assert confidence_weight(0.75, c0=0.5, gamma=2) == 0.25


def test_default_c0_is_half() -> None:
    """Default C0 constant is 0.5 (DECISIONS #3); weight uses it when omitted."""
    assert C0 == 0.5
    assert confidence_weight(0.75, gamma=1) == 0.5
    assert confidence_weight(0.75, gamma=GAMMA) == confidence_weight(
        0.75, c0=C0, gamma=GAMMA
    )


def test_effective_delta_is_sensitivity_times_weight_times_delta() -> None:
    """d_eff = s_i * w * d_i."""
    assert effective_delta(1.0, 0.5, 0.4) == 0.2
    assert effective_delta(2.0, 0.5, 0.3) == 0.3
    assert effective_delta(1.0, 0.0, 1.0) == 0.0
    assert effective_delta(1.0, 1.0, -0.5) == -0.5


def test_saturate_positive_delta() -> None:
    """E=0.5, d_eff=0.4 → 0.7 (E + d*(1-E))."""
    assert saturate(0.5, 0.4) == 0.7


def test_saturate_negative_delta() -> None:
    """E=0.5, d_eff=-0.4 → 0.3 (E + d*E)."""
    assert saturate(0.5, -0.4) == 0.3


def test_decay_zero_elapsed_leaves_current_unchanged() -> None:
    """Δt = 0 → E(t) = current (no movement toward baseline)."""
    current = 0.8
    baseline = 0.4
    assert decay(current, baseline, half_life_hours=3.0, elapsed_hours=0.0) == current


def test_decay_one_half_life_is_halfway_to_baseline() -> None:
    """Δt == h → halfway between current and baseline."""
    current = 0.8
    baseline = 0.4
    half_life = 3.0
    expected = baseline + (current - baseline) * 0.5
    assert decay(
        current, baseline, half_life_hours=half_life, elapsed_hours=half_life
    ) == pytest.approx(expected)


def test_decay_large_elapsed_approaches_baseline() -> None:
    """Large Δt → value approaches baseline."""
    current = 0.9
    baseline = 0.3
    half_life = 3.0
    result = decay(
        current,
        baseline,
        half_life_hours=half_life,
        elapsed_hours=half_life * 100,
    )
    assert result == pytest.approx(baseline, abs=1e-9)


def test_decay_negative_elapsed_treated_as_zero() -> None:
    """Negative Δt is treated as 0 (same as no elapsed time)."""
    current = 0.75
    baseline = 0.5
    assert decay(current, baseline, half_life_hours=3.0, elapsed_hours=-5.0) == decay(
        current, baseline, half_life_hours=3.0, elapsed_hours=0.0
    )
    assert decay(current, baseline, half_life_hours=3.0, elapsed_hours=-1.0) == current


def test_saturate_and_decay_results_stay_in_unit_interval() -> None:
    """Saturate, decay, and clamp outputs always stay in [0, 1]."""
    samples = [
        saturate(0.99, 5.0),
        saturate(0.01, -5.0),
        saturate(0.0, 1.0),
        saturate(1.0, -1.0),
        decay(1.0, 0.0, half_life_hours=1.0, elapsed_hours=0.0),
        decay(0.0, 1.0, half_life_hours=1.0, elapsed_hours=10.0),
        decay(0.2, 0.8, half_life_hours=2.0, elapsed_hours=-3.0),
        clamp(-0.5),
        clamp(1.5),
        clamp(0.3),
    ]
    for value in samples:
        assert 0.0 <= value <= 1.0


def test_clamp_bounds_to_unit_interval() -> None:
    """clamp maps values into [0, 1]."""
    assert clamp(-1.0) == 0.0
    assert clamp(0.0) == 0.0
    assert clamp(0.5) == 0.5
    assert clamp(1.0) == 1.0
    assert clamp(2.0) == 1.0


def test_decay_matches_closed_form() -> None:
    """Decay matches B + (E0 - B) * exp(-ln2/h * Δt)."""
    current = 0.85
    baseline = 0.45
    half_life = 4.0
    elapsed = 2.0
    expected = baseline + (current - baseline) * math.exp(
        -math.log(2) / half_life * elapsed
    )
    assert decay(
        current, baseline, half_life_hours=half_life, elapsed_hours=elapsed
    ) == pytest.approx(expected)
