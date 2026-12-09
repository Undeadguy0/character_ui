"""Replaceable emotion evaluator contract: input, result, and protocol."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Literal, Protocol

from app.emotions.types import EmotionAxis, EmotionVector

EvaluationSource = Literal[
    "user_message",
    "character_message",
    "life_event",
    "news_reaction",
    "system",
]


@dataclass(frozen=True, slots=True)
class EvaluationInput:
    """Normalized input for an emotion evaluator call."""

    text: str
    source: EvaluationSource
    context: Sequence[str]
    mood_snapshot: EmotionVector | None


@dataclass(frozen=True, slots=True)
class EvaluationResult:
    """Normalized evaluator output consumed by the emotion engine."""

    deltas: Mapping[EmotionAxis, float]
    confidence: float
    raw: object | None
    provider: str


class EmotionEvaluator(Protocol):
    """Replaceable async evaluator: text + context -> deltas + confidence."""

    async def evaluate(self, input: EvaluationInput) -> EvaluationResult:
        """Assess emotional impact and return per-axis deltas with confidence."""
        ...
