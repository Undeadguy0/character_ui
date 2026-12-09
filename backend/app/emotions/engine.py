"""Pure emotion engine: apply evaluation deltas with saturation and suppression."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal

from app.emotions.formulas import clamp, confidence_weight, effective_delta, saturate
from app.emotions.types import (
    ALPHA,
    C0,
    DEFAULT_BASELINE,
    DEFAULT_SENSITIVITY,
    GAMMA,
    OPPOSITE_PAIRS,
    EmotionAxis,
    EmotionVector,
)
from app.evaluator.base import EvaluationResult

ChangeKind = Literal["evaluation", "suppression"]


@dataclass(frozen=True, slots=True)
class ProfileTraits:
    """Per-axis stable traits (B_i, s_i, h_i) for the mood pipeline.

    The engine uses ``sensitivity`` when applying deltas. ``baseline`` and
    ``half_life_hours`` are carried so mood_service can share one traits object
    for decay and evaluation apply.
    """

    baseline: Mapping[EmotionAxis, float]
    sensitivity: Mapping[EmotionAxis, float]
    half_life_hours: Mapping[EmotionAxis, float]


@dataclass(frozen=True, slots=True)
class AxisChange:
    """One axis that moved relative to the decayed input snapshot."""

    axis: EmotionAxis
    previous: float
    next: float
    delta_applied: float
    kind: ChangeKind = "evaluation"


@dataclass(frozen=True, slots=True)
class MoodApplyResult:
    """New mood vector plus per-axis change records for journaling."""

    mood: dict[EmotionAxis, float]
    changes: list[AxisChange]


def _snapshot_mood(decayed_mood: EmotionVector) -> dict[EmotionAxis, float]:
    """Full per-axis mood, missing axes filled from default baseline, clamped."""
    return {
        axis: clamp(float(decayed_mood.get(axis, DEFAULT_BASELINE)))
        for axis in EmotionAxis
    }


def apply_evaluation(
    traits: ProfileTraits,
    decayed_mood: EmotionVector,
    evaluation: EvaluationResult,
    *,
    c0: float = C0,
    gamma: float = GAMMA,
    alpha: float = ALPHA,
) -> MoodApplyResult:
    """Apply evaluator deltas to a decayed mood snapshot (no DB / HTTP).

    Steps (DECISIONS #6): confidence weight → saturate with ``d_eff`` →
    simultaneous opposite suppression → clamp. Low confidence (``w == 0``)
    returns the unchanged mood and an empty change list.
    """
    previous = _snapshot_mood(decayed_mood)
    weight = confidence_weight(float(evaluation.confidence), c0=c0, gamma=gamma)
    if weight == 0.0:
        return MoodApplyResult(mood=dict(previous), changes=[])

    d_effs: dict[EmotionAxis, float] = {}
    post_sat: dict[EmotionAxis, float] = {}
    eval_moved: set[EmotionAxis] = set()

    for axis in EmotionAxis:
        prev = previous[axis]
        raw_delta = evaluation.deltas.get(axis)
        if raw_delta is None:
            d_eff = 0.0
        else:
            sensitivity = float(traits.sensitivity.get(axis, DEFAULT_SENSITIVITY))
            d_eff = effective_delta(sensitivity, weight, float(raw_delta))
        d_effs[axis] = d_eff
        next_sat = saturate(prev, d_eff)
        post_sat[axis] = next_sat
        if next_sat != prev:
            eval_moved.add(axis)

    # Simultaneous opposite suppression on post-saturate values (DECISIONS #6).
    suppressed = dict(post_sat)
    for pair in OPPOSITE_PAIRS:
        axis_i, axis_j = tuple(pair)
        e_i = post_sat[axis_i]
        e_j = post_sat[axis_j]
        d_i = d_effs[axis_i]
        d_j = d_effs[axis_j]
        suppressed[axis_i] = e_i * (1.0 - alpha * max(0.0, d_j))
        suppressed[axis_j] = e_j * (1.0 - alpha * max(0.0, d_i))

    final = {axis: clamp(suppressed[axis]) for axis in EmotionAxis}

    changes: list[AxisChange] = []
    for axis in EmotionAxis:
        prev = previous[axis]
        nxt = final[axis]
        if nxt == prev:
            continue
        kind: ChangeKind = "evaluation" if axis in eval_moved else "suppression"
        changes.append(
            AxisChange(
                axis=axis,
                previous=prev,
                next=nxt,
                delta_applied=nxt - prev,
                kind=kind,
            )
        )

    return MoodApplyResult(mood=final, changes=changes)
