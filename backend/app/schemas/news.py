"""Pydantic schemas for character-scoped RSS news sources and cached news items."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl

NewsScope = Literal["city", "country"]
NewsSourceStatus = Literal["ok", "error", "never_fetched"]


class NewsItem(BaseModel):
    """A cached real-news item returned by the news API."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(description="News item identifier (UUID).")
    source_id: str = Field(
        description="Identifier of the source that produced the item."
    )
    source_name: str = Field(description="Human-readable name of the news source.")
    title: str = Field(description="Normalized news title.")
    summary: str | None = Field(
        default=None,
        description="Normalized plain-text summary or description.",
    )
    original_url: str = Field(description="Direct link to the original news item.")
    published_at: datetime | None = Field(
        default=None,
        description="Publication time reported by the source.",
    )
    fetched_at: datetime = Field(description="When the item was fetched and cached.")
    scope: NewsScope = Field(
        description="Location scope of the source: city or country."
    )


class NewsListResponse(BaseModel):
    """Wrapper returned by the character news list endpoint."""

    model_config = ConfigDict(extra="forbid")

    items: list[NewsItem] = Field(description="Cached real-news items.")


class NewsRefreshRequest(BaseModel):
    """Optional request body for a character news refresh."""

    model_config = ConfigDict(extra="forbid")

    source_id: str | None = Field(
        default=None,
        description="Optional source identifier to refresh only one configured source.",
    )


class NewsRefreshSourceStatus(BaseModel):
    """Per-source refresh outcome returned by POST /api/news/refresh."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(description="News source identifier (UUID).")
    name: str = Field(description="Human-readable news source name.")
    status: NewsSourceStatus = Field(
        description="Refresh outcome for the source: ok, error, or never_fetched.",
    )
    last_fetched_at: datetime | None = Field(
        default=None,
        description="Timestamp of the last refresh attempt.",
    )
    last_success_at: datetime | None = Field(
        default=None,
        description="Timestamp of the last successful fetch and parse.",
    )
    last_error: str | None = Field(
        default=None,
        description="User-safe error summary from the last failed refresh.",
    )


class NewsRefreshResponse(BaseModel):
    """Result returned by a character news refresh."""

    model_config = ConfigDict(extra="forbid")

    refreshed_sources: int = Field(
        ge=0,
        description="Number of sources that were refreshed.",
    )
    new_items: int = Field(
        ge=0,
        description="Number of newly stored news items.",
    )
    items_total: int = Field(
        ge=0,
        description="Total number of cached news items after refresh.",
    )
    sources: list[NewsRefreshSourceStatus] = Field(
        description="Per-source statuses for the refresh attempt.",
    )


class NewsSource(BaseModel):
    """Configured RSS/Atom news source returned by the news source API."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(description="News source identifier (UUID).")
    character_id: str = Field(description="Character the source belongs to.")
    name: str = Field(description="Human-readable source name.")
    feed_url: str = Field(description="RSS/Atom feed URL.")
    scope: NewsScope = Field(
        description="Location scope of the source: city or country."
    )
    enabled: bool = Field(description="Whether the source is active for refresh.")
    last_fetched_at: datetime | None = Field(
        default=None,
        description="Timestamp of the last refresh attempt.",
    )
    last_success_at: datetime | None = Field(
        default=None,
        description="Timestamp of the last successful fetch and parse.",
    )
    last_error: str | None = Field(
        default=None,
        description="User-safe error summary from the last failed refresh.",
    )


class NewsSourceListResponse(BaseModel):
    """Wrapper returned by the character news source list endpoint."""

    model_config = ConfigDict(extra="forbid")

    items: list[NewsSource] = Field(description="Configured news sources.")


class NewsSourceCreateRequest(BaseModel):
    """Request body for creating a character news source."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(
        min_length=1,
        description="Human-readable source name.",
    )
    feed_url: HttpUrl = Field(
        description="RSS/Atom feed URL (http or https).",
    )
    scope: NewsScope = Field(
        description="Location scope of the source: city or country."
    )
    enabled: bool = Field(
        default=True,
        description="Whether the source is active for refresh.",
    )


class NewsSourceUpdateRequest(BaseModel):
    """Request body for updating a character news source."""

    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(
        default=None,
        min_length=1,
        description="Updated human-readable source name.",
    )
    feed_url: HttpUrl | None = Field(
        default=None,
        description="Updated RSS/Atom feed URL (http or https).",
    )
    scope: NewsScope | None = Field(
        default=None,
        description="Updated location scope: city or country.",
    )
    enabled: bool | None = Field(
        default=None,
        description="Updated enabled flag.",
    )
