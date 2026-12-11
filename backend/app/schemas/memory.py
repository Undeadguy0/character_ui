"""Pydantic schemas for character-scoped memory facts API."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

MemorySubjectType = Literal["user", "character", "friend"]
ImportanceValue = Annotated[float, Field(ge=0.0, le=1.0)]


class MemoryFact(BaseModel):
    """Active character-scoped memory fact returned by the memory API."""

    model_config = ConfigDict(extra="forbid")

    id: str
    character_id: str = Field(
        description="Character that owns this memory fact.",
    )
    subject_type: MemorySubjectType
    subject_name: str = Field(
        description="Name/label of the subject (user, character, or friend).",
    )
    content: str = Field(description="The remembered fact text.")
    importance: ImportanceValue
    source_message_id: str | None = Field(
        default=None,
        description=(
            "User message id of the exchange that produced/last confirmed the fact."
        ),
    )
    created_at: datetime
    updated_at: datetime
    last_seen_at: datetime


class MemoryListResponse(BaseModel):
    """Wrapper returned by GET /api/memory."""

    model_config = ConfigDict(extra="forbid")

    items: list[MemoryFact]
