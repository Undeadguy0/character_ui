"""Emotion axes, vector type, and formula constants from DECISIONS."""

from __future__ import annotations

import enum
from collections.abc import Mapping
from typing import Final


class EmotionAxis(enum.StrEnum):
    """Six emotion axes used by mood state and the evaluator."""

    JOY = "joy"
    ANGER = "anger"
    SADNESS = "sadness"
    FEAR = "fear"
    INTEREST = "interest"
    TRUST = "trust"


type EmotionVector = Mapping[EmotionAxis, float]

# Confidence threshold (DECISIONS #3).
C0: Final[float] = 0.5

# Confidence-weight exponent (DECISIONS #7).
GAMMA: Final[float] = 1.0

# Opposite-emotion suppression strength (DECISIONS #6).
ALPHA: Final[float] = 0.3

# Pairs for suppression: joy↔sadness, anger↔fear (interest/trust have none).
OPPOSITE_PAIRS: Final[frozenset[frozenset[EmotionAxis]]] = frozenset(
    {
        frozenset({EmotionAxis.JOY, EmotionAxis.SADNESS}),
        frozenset({EmotionAxis.ANGER, EmotionAxis.FEAR}),
    }
)

# Lookup: axis → opposite axis (axes without a pair are absent).
OPPOSITE_OF: Final[Mapping[EmotionAxis, EmotionAxis]] = {
    EmotionAxis.JOY: EmotionAxis.SADNESS,
    EmotionAxis.SADNESS: EmotionAxis.JOY,
    EmotionAxis.ANGER: EmotionAxis.FEAR,
    EmotionAxis.FEAR: EmotionAxis.ANGER,
}

# Default baselines B_i for all axes (DECISIONS #7).
DEFAULT_BASELINE: Final[float] = 0.5

# Default sensitivities s_i for all axes (DECISIONS #7).
DEFAULT_SENSITIVITY: Final[float] = 1.0

# Default half-lives h_i in hours (DECISIONS #7).
DEFAULT_HALF_LIFE_HOURS: Final[Mapping[EmotionAxis, float]] = {
    EmotionAxis.JOY: 3.0,
    EmotionAxis.ANGER: 3.0,
    EmotionAxis.SADNESS: 3.0,
    EmotionAxis.FEAR: 3.0,
    EmotionAxis.INTEREST: 6.0,
    EmotionAxis.TRUST: 36.0,
}
