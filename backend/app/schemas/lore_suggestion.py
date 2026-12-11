"""Pydantic schemas for lore suggestion generation and review API."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.character import Character

LoreSuggestionStatus = Literal["pending", "accepted", "rejected"]


class LoreSuggestion(BaseModel):
    """A lore/profile suggestion as returned by the API."""

    model_config = ConfigDict(extra="forbid")

    id: str
    character_id: str
    status: LoreSuggestionStatus
    reason: str | None = None
    proposed_fields: dict[str, Any] = Field(default_factory=dict)
    current_fields: dict[str, Any] | None = None
    source_message_id: str | None = None
    created_at: datetime
    decided_at: datetime | None = None
    applied_by: str | None = None


class CreateLoreSuggestionRequest(BaseModel):
    """Request body for POST /api/characters/{character_id}/lore-suggestions."""

    model_config = ConfigDict(extra="forbid")

    source_message_id: str | None = None
    focus: str | None = Field(
        default=None,
        description="Optional short user instruction for suggestion focus.",
    )


class LoreSuggestionResponse(BaseModel):
    """Wrapper returned for a single lore suggestion."""

    model_config = ConfigDict(extra="forbid")

    suggestion: LoreSuggestion


class LoreSuggestionDecisionResponse(BaseModel):
    """Wrapper returned when a suggestion is accepted or rejected."""

    model_config = ConfigDict(extra="forbid")

    suggestion: LoreSuggestion
    character: Character | None = None


class LoreSuggestionListResponse(BaseModel):
    """Wrapper returned by GET /api/characters/{character_id}/lore-suggestions."""

    model_config = ConfigDict(extra="forbid")

    items: list[LoreSuggestion]
