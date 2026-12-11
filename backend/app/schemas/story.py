"""Pydantic schemas for the character-scoped life stories timeline API."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class StoryEvent(BaseModel):
    """A fictional life-story timeline entry for a character."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(description="Story event identifier (UUID).")
    character_id: str = Field(description="Character the story belongs to.")
    happened_at: datetime = Field(description="When the fictional event happened.")
    gap_start_at: datetime | None = Field(
        default=None,
        description="Start of the processed interaction gap, when available.",
    )
    gap_end_at: datetime | None = Field(
        default=None,
        description="End of the processed interaction gap, when available.",
    )
    title: str = Field(description="Short human-readable story title.")
    content: str = Field(description="Fictional story text.")
    is_fiction: Literal[True] = Field(
        default=True,
        description="Always true. Timeline stories are fictional, not news.",
    )
    participants: list[str] = Field(
        default_factory=list,
        description="Friends or subjects mentioned in the story.",
    )
    contradiction_note: str | None = Field(
        default=None,
        description=(
            "Present when an intentional contradiction was explained in-story."
        ),
    )
    mood_effect_summary: str | None = Field(
        default=None,
        description="Optional summary of the story's mood effect.",
    )
    created_at: datetime = Field(description="When the timeline entry was stored.")


class StoryTimelineResponse(BaseModel):
    """Wrapper returned by the character stories timeline endpoint."""

    model_config = ConfigDict(extra="forbid")

    items: list[StoryEvent]


class StoryGenerateRequest(BaseModel):
    """Optional request body for character story generation."""

    model_config = ConfigDict(extra="forbid")

    now: datetime | None = Field(
        default=None,
        description=(
            "Optional test/debug override for current time (UTC ISO-8601). "
            "Production clients normally omit it."
        ),
    )
    conversation_id: str | None = Field(
        default=None,
        description=(
            "Optional conversation to anchor the gap from. When omitted, the "
            "anchor is the character's latest user message across all chats."
        ),
    )


class StoryGenerateResponse(BaseModel):
    """Result returned by character story generation."""

    model_config = ConfigDict(extra="forbid")

    created: int = Field(
        ge=0,
        description="Number of newly stored timeline entries.",
    )
    skipped_reason: str | None = Field(
        default=None,
        description=(
            "Reason generation was skipped (e.g. no_previous_interaction, "
            "gap_too_small, already_processed). Null when generation ran."
        ),
    )
    items: list[StoryEvent] = Field(
        description="Newly created timeline entries (empty when skipped/none).",
    )
