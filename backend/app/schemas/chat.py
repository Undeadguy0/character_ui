"""Pydantic schemas for chat messages and SSE reply events."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

MessageRole = Literal["user", "character"]
MessageStatus = Literal["completed", "pending", "failed"]
RetryStatus = Literal["pending"]
MessageType = Literal["message", "news_card"]


class CreateMessageRequest(BaseModel):
    """Request body for creating a user message in a conversation."""

    model_config = ConfigDict(extra="forbid")

    # Plain str so empty/whitespace reach the service and map to HTTP 400
    # (Pydantic NonEmptyStr would yield 422 before our ErrorResponse mapping).
    content: str = Field(
        description="User message text; whitespace-only values are rejected.",
    )


class ErrorObject(BaseModel):
    """Machine code plus user-safe Russian message."""

    model_config = ConfigDict(extra="forbid")

    code: str
    message: str


class Message(BaseModel):
    """Single conversation message or chat timeline item as returned by the API."""

    model_config = ConfigDict(extra="forbid")

    id: str
    role: MessageRole
    content: str
    status: MessageStatus
    type: MessageType = "message"
    reply_to_message_id: str | None = None
    error: ErrorObject | None = None
    source_name: str | None = None
    original_url: str | None = None
    title: str | None = None
    summary: str | None = None
    is_fiction: bool | None = None
    created_at: datetime


class MessageResponse(BaseModel):
    """Wrapper returned after persisting a user message."""

    model_config = ConfigDict(extra="forbid")

    message: Message


class MessageListResponse(BaseModel):
    """Chronological conversation history."""

    model_config = ConfigDict(extra="forbid")

    messages: list[Message]


class RetryAcceptedResponse(BaseModel):
    """Response returned when a reply retry is accepted."""

    model_config = ConfigDict(extra="forbid")

    message_id: str
    status: RetryStatus = "pending"
    stream_url: str = Field(
        description="Relative URL to the SSE reply stream endpoint.",
    )


class ErrorResponse(BaseModel):
    """Standard error envelope."""

    model_config = ConfigDict(extra="forbid")

    error: ErrorObject


class ReplyStartedEvent(BaseModel):
    """SSE ``reply_started`` payload."""

    model_config = ConfigDict(extra="forbid")

    message_id: str
    reply_message_id: str


class ReplyChunkEvent(BaseModel):
    """SSE ``reply_chunk`` payload."""

    model_config = ConfigDict(extra="forbid")

    message_id: str
    reply_message_id: str
    delta: str


class ReplyCompletedEvent(BaseModel):
    """SSE ``reply_completed`` payload."""

    model_config = ConfigDict(extra="forbid")

    message_id: str
    reply_message_id: str
    content: str


class ReplyFailedEvent(BaseModel):
    """SSE ``reply_failed`` payload."""

    model_config = ConfigDict(extra="forbid")

    message_id: str
    reply_message_id: str
    error: ErrorObject


class EvaluationUnavailableEvent(BaseModel):
    """SSE ``evaluation_unavailable`` informational payload (DECISIONS #5).

    Non-blocking notice when emotional assessment failed; chat reply continues.
    ``message`` is user-facing Russian text only (no secrets / provider errors).
    """

    model_config = ConfigDict(extra="forbid")

    message: str
    reason_code: str | None = Field(
        default=None,
        description="Optional machine token (e.g. timeout, http_error).",
    )
