"""Pydantic schemas for the read-only mood API (GET /api/mood, /api/mood/journal)."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

MoodAxisValue = Annotated[float, Field(ge=0.0, le=1.0)]
ConfidenceValue = Annotated[float, Field(ge=0.0, le=1.0)]

MoodAxis = Literal["joy", "anger", "sadness", "fear", "interest", "trust"]
# Canonical cause set from DECISIONS.md #8 / mood-api.yaml.
EmotionLogSourceType = Literal[
    "user_message",
    "character_message",
    "life_event",
    "news_reaction",
    "system",
]


class MoodValues(BaseModel):
    """Current mood vector (E_i) for the six emotion axes, each in [0, 1]."""

    model_config = ConfigDict(extra="forbid")

    joy: MoodAxisValue
    anger: MoodAxisValue
    sadness: MoodAxisValue
    fear: MoodAxisValue
    interest: MoodAxisValue
    trust: MoodAxisValue


class MoodState(BaseModel):
    """Current character mood after time-based settling toward baseline."""

    model_config = ConfigDict(extra="forbid")

    character_id: str
    values: MoodValues
    updated_at: datetime = Field(
        description="Time of last decay/update application.",
    )


class MoodStateResponse(BaseModel):
    """Wrapper returned by GET /api/mood."""

    model_config = ConfigDict(extra="forbid")

    mood: MoodState


class EmotionLogEntry(BaseModel):
    """One journal row for a single axis change (GET /api/mood/journal item)."""

    model_config = ConfigDict(extra="forbid")

    id: str
    character_id: str
    message_id: str | None = Field(
        default=None,
        description="User message that caused the change, when applicable.",
    )
    source_type: EmotionLogSourceType = Field(
        description="Canonical change-cause set (DECISIONS.md #8).",
    )
    axis: MoodAxis
    delta_applied: float = Field(
        description="Actual applied change (after weighting/sensitivity/saturation).",
    )
    confidence: ConfidenceValue
    reason: str = Field(description="Human-readable cause of the change.")
    evaluator_provider: str | None = None
    created_at: datetime


class MoodJournalResponse(BaseModel):
    """Wrapper returned by GET /api/mood/journal (newest-first items)."""

    model_config = ConfigDict(extra="forbid")

    items: list[EmotionLogEntry]
