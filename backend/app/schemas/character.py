"""Pydantic schemas for character management API."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class CharacterFriend(BaseModel):
    """Friend/relationship record returned by the API."""

    model_config = ConfigDict(extra="forbid")

    id: str
    name: str
    relationship: str | None = None
    notes: str | None = None


class CharacterFriendInput(BaseModel):
    """Friend payload for create/update requests."""

    model_config = ConfigDict(extra="forbid")

    id: str | None = None
    name: str = Field(min_length=1)
    relationship: str | None = None
    notes: str | None = None


class Character(BaseModel):
    """Character profile as returned by the API."""

    model_config = ConfigDict(extra="forbid")

    id: str
    name: str
    system_prompt: str = ""
    backstory: str | None = None
    lore: str | None = None
    city: str | None = None
    country: str | None = None
    friends: list[CharacterFriend] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class CharacterCreateRequest(BaseModel):
    """Request body for POST /api/characters."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    system_prompt: str = ""
    backstory: str | None = None
    lore: str | None = None
    city: str | None = None
    country: str | None = None
    friends: list[CharacterFriendInput] = Field(default_factory=list)


class CharacterUpdateRequest(BaseModel):
    """Partial update payload for PATCH /api/characters/{character_id}."""

    model_config = ConfigDict(extra="forbid")

    name: str | None = None
    system_prompt: str | None = None
    backstory: str | None = None
    lore: str | None = None
    city: str | None = None
    country: str | None = None
    friends: list[CharacterFriendInput] | None = None


class CharacterResponse(BaseModel):
    """Wrapper returned for a single character."""

    model_config = ConfigDict(extra="forbid")

    character: Character


class CharacterListResponse(BaseModel):
    """Wrapper returned by GET /api/characters."""

    model_config = ConfigDict(extra="forbid")

    items: list[Character]
