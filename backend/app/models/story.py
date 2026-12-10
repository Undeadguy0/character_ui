"""ORM model for fictional character life-story events."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


def _uuid_str() -> str:
    return str(uuid.uuid4())


def _utcnow() -> datetime:
    return datetime.now(UTC)


class StoryEvent(Base):
    """A fictional off-screen life event in a character timeline."""

    __tablename__ = "story_events"
    __table_args__ = (
        CheckConstraint("gap_end_at >= gap_start_at", name="ck_story_events_gap_order"),
        CheckConstraint("is_fiction = 1", name="ck_story_events_is_fiction_true"),
        CheckConstraint("length(title) > 0", name="ck_story_events_title_not_empty"),
        CheckConstraint(
            "length(content) > 0",
            name="ck_story_events_content_not_empty",
        ),
        Index("ix_story_events_character_happened_at", "character_id", "happened_at"),
        Index("ix_story_events_character_created_at", "character_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    character_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("character_profiles.id"),
        nullable=False,
        index=True,
    )
    conversation_id: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        default="default",
    )
    happened_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
    )
    gap_start_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    gap_end_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(256), nullable=False)
    content: Mapped[str] = mapped_column(Text(), nullable=False)
    is_fiction: Mapped[bool] = mapped_column(Boolean(), nullable=False, default=True)
    participants: Mapped[list[str] | None] = mapped_column(JSON(), nullable=True)
    mood_effect_summary: Mapped[str | None] = mapped_column(Text(), nullable=True)
    contradiction_note: Mapped[str | None] = mapped_column(Text(), nullable=True)
    is_intimate: Mapped[bool] = mapped_column(Boolean(), nullable=False, default=False)
    source_kind: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        default="generated_gap_event",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utcnow,
    )
