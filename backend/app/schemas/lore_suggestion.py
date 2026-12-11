"""Pydantic schemas for lore suggestion generation and review API."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.character import Character

LoreSuggestionStatus = Literal["pending", "accepted", "rejected"]
LoreSuggestionErrorCode = Literal["no_suggestions", "generation_failed"]

LORE_SUGGESTION_NO_SUGGESTIONS: Literal["no_suggestions"] = "no_suggestions"
LORE_SUGGESTION_GENERATION_FAILED: Literal["generation_failed"] = "generation_failed"

LORE_SUGGESTION_WHITELIST_FIELDS = (
    "name",
    "system_prompt",
    "backstory",
    "lore",
    "city",
    "country",
)


class LoreSuggestionFields(BaseModel):
    """Whitelisted character fields that a lore suggestion may propose."""

    model_config = ConfigDict(extra="forbid")

    name: str | None = None
    system_prompt: str | None = None
    backstory: str | None = None
    lore: str | None = None
    city: str | None = None
    country: str | None = None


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
    """Request body for POST /api/characters/{character_id}/lore-suggestions.

    The generate endpoint accepts no required body per contract; this schema is
    kept for optional generation hints and backward-compatible parsing.
    """

    model_config = ConfigDict(extra="forbid")

    source_message_id: str | None = None
    focus: str | None = Field(
        default=None,
        description="Optional short user instruction for suggestion focus.",
    )


class LoreSuggestionResponse(BaseModel):
    """Wrapper returned for a single lore suggestion (create/get)."""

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


class LoreSuggestionErrorDetail(BaseModel):
    """Error detail payload for lore suggestion generation failures."""

    model_config = ConfigDict(extra="forbid")

    code: LoreSuggestionErrorCode
    message: str
