"""ORM models for real RSS news sources and cached news items."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


def _uuid_str() -> str:
    """Return a new UUID string identifier."""
    return str(uuid.uuid4())


def _utcnow() -> datetime:
    """Return the current UTC timestamp."""
    return datetime.now(UTC)


class NewsSource(Base):
    """Configured real-news RSS/Atom source for a character location scope."""

    __tablename__ = "news_sources"
    __table_args__ = (
        CheckConstraint("length(name) > 0", name="ck_news_sources_name_not_empty"),
        CheckConstraint(
            "feed_url LIKE 'http://%' OR feed_url LIKE 'https://%'",
            name="ck_news_sources_feed_url_http",
        ),
        CheckConstraint(
            "scope IN ('city', 'country')",
            name="ck_news_sources_scope_allowed",
        ),
        UniqueConstraint(
            "character_id",
            "feed_url",
            name="uq_news_sources_character_feed_url",
        ),
        Index("ix_news_sources_character_id", "character_id"),
        Index("ix_news_sources_character_enabled", "character_id", "enabled"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    character_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("character_profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(256), nullable=False)
    feed_url: Mapped[str] = mapped_column(String(2048), nullable=False)
    scope: Mapped[str] = mapped_column(String(16), nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean(), nullable=False, default=True)
    last_fetched_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    last_success_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    last_error: Mapped[str | None] = mapped_column(Text(), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utcnow,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utcnow,
        onupdate=_utcnow,
    )


class NewsItem(Base):
    """Normalized cached real-news item fetched from a configured source."""

    __tablename__ = "news_items"
    __table_args__ = (
        CheckConstraint("length(title) > 0", name="ck_news_items_title_not_empty"),
        CheckConstraint(
            "original_url LIKE 'http://%' OR original_url LIKE 'https://%'",
            name="ck_news_items_original_url_http",
        ),
        CheckConstraint(
            "length(content_hash) > 0",
            name="ck_news_items_content_hash_not_empty",
        ),
        UniqueConstraint(
            "source_id",
            "original_url",
            name="uq_news_items_source_original_url",
        ),
        UniqueConstraint(
            "source_id",
            "content_hash",
            name="uq_news_items_source_content_hash",
        ),
        Index("ix_news_items_source_id", "source_id"),
        Index("ix_news_items_character_id", "character_id"),
        Index("ix_news_items_character_published_at", "character_id", "published_at"),
        Index("ix_news_items_source_fetched_at", "source_id", "fetched_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    source_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("news_sources.id", ondelete="CASCADE"),
        nullable=False,
    )
    character_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("character_profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    external_id: Mapped[str | None] = mapped_column(String(512), nullable=True)
    title: Mapped[str] = mapped_column(String(512), nullable=False)
    summary: Mapped[str | None] = mapped_column(Text(), nullable=True)
    original_url: Mapped[str] = mapped_column(String(2048), nullable=False)
    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    fetched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    content_hash: Mapped[str] = mapped_column(String(128), nullable=False)
