"""Pydantic schemas for character-scoped style profile and adaptation APIs."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

FeedbackValue = Literal["up", "down"]
StyleTrigger = Literal[
    "feedback_positive",
    "feedback_negative",
    "explicit_request",
    "reset",
    "system_rule",
]
StyleParameterName = Literal[
    "initiative",
    "verbosity",
    "formality",
    "humor",
    "topic_focus",
]


class StyleParameter(BaseModel):
    """Current value and corridor metadata for one style parameter."""

    model_config = ConfigDict(extra="forbid")

    value: float = Field(description="Current effective parameter value.")
    min: float = Field(description="Minimum allowed value (corridor lower bound).")
    max: float = Field(description="Maximum allowed value (corridor upper bound).")
    default: float = Field(description="Default value restored by reset.")


class StyleProfile(BaseModel):
    """Current style profile with bounded parameters and adaptation overrides."""

    model_config = ConfigDict(extra="forbid")

    character_id: str = Field(description="Character the style profile belongs to.")
    parameters: dict[StyleParameterName, StyleParameter] = Field(
        description=(
            "Style parameters keyed by name. Each entry includes value, corridor "
            "bounds, and default."
        ),
    )
    sensitivity_overrides: dict[str, float] = Field(
        default_factory=dict,
        description=(
            "Per-axis sensitivity (s_i) overrides. Empty means profile defaults apply."
        ),
    )
    half_life_overrides: dict[str, float] = Field(
        default_factory=dict,
        description=(
            "Per-axis half-life (h_i) overrides in hours. Empty means profile "
            "defaults apply."
        ),
    )
    updated_at: datetime = Field(description="When the style profile was last updated.")


class StyleProfileResponse(BaseModel):
    """Wrapper returned by the character style profile endpoint."""

    model_config = ConfigDict(extra="forbid")

    character_id: str = Field(description="Character the style profile belongs to.")
    parameters: dict[StyleParameterName, StyleParameter] = Field(
        description=(
            "Style parameters keyed by name. Each entry includes value, corridor "
            "bounds, and default."
        ),
    )
    sensitivity_overrides: dict[str, float] = Field(
        default_factory=dict,
        description=(
            "Per-axis sensitivity (s_i) overrides. Empty means profile defaults apply."
        ),
    )
    half_life_overrides: dict[str, float] = Field(
        default_factory=dict,
        description=(
            "Per-axis half-life (h_i) overrides in hours. Empty means profile "
            "defaults apply."
        ),
    )
    updated_at: datetime = Field(description="When the style profile was last updated.")


class StyleChangeEvent(BaseModel):
    """Auditable history entry for a style adaptation change."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(description="Style change event identifier (UUID).")
    character_id: str = Field(description="Character the style change belongs to.")
    created_at: datetime = Field(description="When the change event was recorded.")
    trigger: StyleTrigger = Field(description="What caused the style change.")
    reason: str = Field(description="Human-readable reason for the change.")
    message_id: str | None = Field(
        default=None,
        description="Target character message ID for feedback-triggered changes.",
    )
    parameter: str = Field(
        description=(
            "Affected parameter name (e.g. humor, verbosity) or a synthetic key "
            "such as s_i.* / h_i.* / * for reset."
        ),
    )
    old_value: float | int | str | None = Field(
        default=None,
        description="Previous value before the change, when available.",
    )
    new_value: float | int | str | None = Field(
        default=None,
        description="New value after the change, when available.",
    )
    applied: bool = Field(
        description=(
            "Whether the change was actually applied (false for no-op/blocked)."
        ),
    )


class StyleHistoryResponse(BaseModel):
    """Wrapper returned by the character style history endpoint (newest first)."""

    model_config = ConfigDict(extra="forbid")

    items: list[StyleChangeEvent] = Field(
        description="Style change events ordered newest first.",
    )
    total: int = Field(ge=0, description="Total number of matching history events.")


class StyleFeedbackRequest(BaseModel):
    """Request body for character style feedback."""

    model_config = ConfigDict(extra="forbid")

    message_id: str = Field(description="Character message receiving feedback.")
    value: FeedbackValue = Field(description="Feedback value: 'up' or 'down'.")


class StyleAppliedChange(BaseModel):
    """One applied (or attempted) parameter change returned by style mutations."""

    model_config = ConfigDict(extra="forbid")

    parameter: str = Field(description="Name of the affected style parameter.")
    old_value: float | int | str | None = Field(
        default=None,
        description="Previous parameter value.",
    )
    new_value: float | int | str | None = Field(
        default=None,
        description="New parameter value after the change.",
    )
    reason: str = Field(description="Human-readable reason for this change.")


class StyleFeedbackResponse(BaseModel):
    """Response returned by character style feedback."""

    model_config = ConfigDict(extra="forbid")

    accepted: bool = Field(description="Whether the feedback was accepted.")
    message_id: str = Field(description="Character message that received feedback.")
    value: FeedbackValue = Field(description="Feedback value that was recorded.")
    applied_changes: list[StyleAppliedChange] = Field(
        description="Parameter changes applied as a result of the feedback.",
    )
    profile: StyleProfileResponse = Field(
        description="Current style profile after applying feedback.",
    )


class StyleRequestRequest(BaseModel):
    """Request body for an explicit character style request."""

    model_config = ConfigDict(extra="forbid")

    text: str = Field(
        min_length=1,
        description="Explicit natural-language style request from the user.",
    )


class StyleRequestResponse(BaseModel):
    """Response returned by an explicit character style request."""

    model_config = ConfigDict(extra="forbid")

    accepted: bool = Field(description="Whether the request was accepted.")
    request_text: str = Field(description="Original explicit style request text.")
    applied_changes: list[StyleAppliedChange] = Field(
        description=(
            "Parameter changes applied for the request. Empty when no supported "
            "change was applicable."
        ),
    )
    profile: StyleProfileResponse = Field(
        description="Current style profile after processing the request.",
    )


class StyleResetEvent(BaseModel):
    """Summary of a style reset event."""

    model_config = ConfigDict(extra="forbid")

    trigger: Literal["reset"] = Field(
        default="reset",
        description="Reset trigger marker.",
    )
    reason: str = Field(description="Human-readable reason for the reset.")
    applied: bool = Field(description="Whether the reset was applied.")


class StyleResetResponse(BaseModel):
    """Response returned by a character style reset."""

    model_config = ConfigDict(extra="forbid")

    reset: bool = Field(description="Whether the profile was reset to defaults.")
    profile: StyleProfileResponse = Field(
        description="Style profile after reset (default values).",
    )
    event: StyleResetEvent = Field(description="Recorded reset event summary.")


__all__ = [
    "FeedbackValue",
    "StyleAppliedChange",
    "StyleChangeEvent",
    "StyleFeedbackRequest",
    "StyleFeedbackResponse",
    "StyleHistoryResponse",
    "StyleParameter",
    "StyleParameterName",
    "StyleProfile",
    "StyleProfileResponse",
    "StyleRequestRequest",
    "StyleRequestResponse",
    "StyleResetEvent",
    "StyleResetResponse",
    "StyleTrigger",
]
