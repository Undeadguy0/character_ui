"""Pure emotion formulas from ТЗ §3 (confidence weight, delta, saturation, decay)."""

from __future__ import annotations

import math

from app.emotions.types import C0, GAMMA


def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    """Clamp ``value`` into ``[low, high]`` (default unit interval)."""
    return max(low, min(high, value))


def confidence_weight(c: float, c0: float = C0, gamma: float = GAMMA) -> float:
    """Confidence weight ``w = max(0, (c - c0) / (1 - c0)) ** gamma``."""
    base = max(0.0, (c - c0) / (1.0 - c0))
    return float(base**gamma)


def effective_delta(sensitivity: float, weight: float, delta: float) -> float:
    """Effective delta ``d_eff = sensitivity * weight * delta``."""
    return sensitivity * weight * delta


def saturate(current: float, effective_delta: float) -> float:
    """Apply saturated update toward 0 or 1, then clamp to ``[0, 1]``.

    If ``d > 0``: ``current + d * (1 - current)``.
    If ``d < 0``: ``current + d * current``.
    If ``d == 0``: ``current``.
    """
    d = effective_delta
    if d > 0.0:
        result = current + d * (1.0 - current)
    elif d < 0.0:
        result = current + d * current
    else:
        result = current
    return clamp(result)


def decay(
    current: float,
    baseline: float,
    half_life_hours: float,
    elapsed_hours: float,
) -> float:
    """Exponential relaxation toward baseline, clamped to ``[0, 1]``.

    ``E(t) = B + (E0 - B) * exp(-ln2 / h * Δt)``.
    Negative ``elapsed_hours`` is treated as 0 (no change from ``current``).
    """
    dt = max(0.0, elapsed_hours)
    if dt == 0.0:
        return clamp(current)
    k = math.log(2) / half_life_hours
    result = baseline + (current - baseline) * math.exp(-k * dt)
    return clamp(result)
