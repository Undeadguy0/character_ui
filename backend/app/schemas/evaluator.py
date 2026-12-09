"""Pydantic schemas for emotion evaluator I/O and http_json response mapping."""

from __future__ import annotations

from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.emotions.types import EmotionAxis

EvaluationSource = Literal[
    "user_message",
    "character_message",
    "life_event",
    "news_reaction",
    "system",
]

MoodValue = Annotated[float, Field(ge=0.0, le=1.0)]
DeltaValue = Annotated[float, Field(ge=-1.0, le=1.0)]
ConfidenceValue = Annotated[float, Field(ge=0.0, le=1.0)]


def _default_axis_map() -> dict[str, str]:
    """Identity map from provider axis names to the six internal emotion axes."""
    return {
        "joy": "joy",
        "anger": "anger",
        "sadness": "sadness",
        "fear": "fear",
        "interest": "interest",
        "trust": "trust",
    }


class MoodSnapshot(BaseModel):
    """Current mood vector (E_i) supplied with an evaluation request."""

    model_config = ConfigDict(extra="forbid")

    joy: MoodValue
    anger: MoodValue
    sadness: MoodValue
    fear: MoodValue
    interest: MoodValue
    trust: MoodValue


class EvaluationInput(BaseModel):
    """Normalized input for ``EmotionEvaluator.evaluate``."""

    model_config = ConfigDict(extra="forbid")

    text: str = Field(description="Primary text to evaluate (e.g. user message).")
    source: EvaluationSource = Field(
        description="Canonical cause label; matches EmotionLog.source_type.",
    )
    context: str = Field(
        default="",
        description="Optional surrounding context for the evaluator request.",
    )
    mood_snapshot: MoodSnapshot = Field(
        description="Decayed current mood at evaluation time.",
    )


class EvaluationResult(BaseModel):
    """Normalized evaluator output after mapping, scale, and range checks."""

    model_config = ConfigDict(extra="forbid")

    deltas: dict[EmotionAxis, DeltaValue] = Field(
        default_factory=dict,
        description="Proposed raw deltas d_i per internal axis; may be partial.",
    )
    confidence: ConfidenceValue = Field(
        description="Evaluator confidence in [0, 1].",
    )
    provider: str = Field(
        description="Evaluator identity (e.g. jev, http_json, none).",
    )
    raw: Any | None = Field(
        default=None,
        description="Diagnostic payload; must not contain secrets.",
    )


class EvaluatorResponseMapping(BaseModel):
    """http_json response-mapping config (aligned with Settings evaluator_* fields)."""

    model_config = ConfigDict(extra="forbid")

    confidence_path: str = Field(
        default="confidence",
        min_length=1,
        description="JSON path to confidence in the evaluator response.",
    )
    deltas_path: str = Field(
        default="deltas",
        min_length=1,
        description="JSON path to per-axis deltas in the evaluator response.",
    )
    delta_scale: float = Field(
        default=1.0,
        description="Multiplier applied to mapped evaluator deltas.",
    )
    axis_map: dict[str, str] = Field(
        default_factory=_default_axis_map,
        description=(
            "Provider axis name -> internal axis "
            "(joy, anger, sadness, fear, interest, trust)."
        ),
    )
