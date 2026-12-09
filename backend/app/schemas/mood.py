"""Pydantic schemas for the read-only mood API (GET /api/mood)."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

MoodAxisValue = Annotated[float, Field(ge=0.0, le=1.0)]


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
