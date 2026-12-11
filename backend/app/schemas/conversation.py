"""Pydantic schemas for conversation management and conversation-scoped chat."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class Conversation(BaseModel):
    """Conversation metadata as returned by the API."""

    model_config = ConfigDict(extra="forbid")

    id: str
    character_id: str
    title: str | None = None
    created_at: datetime
    updated_at: datetime


class ConversationCreateRequest(BaseModel):
    """Request body for POST /api/characters/{character_id}/conversations."""

    model_config = ConfigDict(extra="forbid")

    title: str | None = None


class ConversationUpdateRequest(BaseModel):
    """Request body for PATCH /api/conversations/{conversation_id}."""

    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None)


class ConversationResponse(BaseModel):
    """Wrapper returned for a single conversation."""

    model_config = ConfigDict(extra="forbid")

    conversation: Conversation


class ConversationListResponse(BaseModel):
    """Wrapper returned by GET /api/characters/{character_id}/conversations."""

    model_config = ConfigDict(extra="forbid")

    items: list[Conversation]
