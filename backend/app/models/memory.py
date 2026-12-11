"""ORM models for character memory facts and conversation summaries."""

from __future__ import annotations

import enum
import uuid
from datetime import UTC, datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class MemorySubjectType(enum.StrEnum):
    """Subject category a memory fact is about."""

    USER = "user"
    CHARACTER = "character"
    FRIEND = "friend"


def _uuid_str() -> str:
    """Return a random UUID as a string."""
    return str(uuid.uuid4())


def _utcnow() -> datetime:
    """Return the current UTC timestamp."""
    return datetime.now(UTC)


class MemoryFact(Base):
    """An active or inactive fact extracted from conversation."""

    __tablename__ = "memory_facts"
    __table_args__ = (
        Index(
            "uq_memory_facts_active_dedupe",
            "character_id",
            "subject_type",
            "subject_name",
            "fact_key",
            unique=True,
            sqlite_where=text("is_active = 1"),
        ),
        CheckConstraint(
            "importance >= 0.0 AND importance <= 1.0",
            name="ck_memory_facts_importance_range",
        ),
        CheckConstraint(
            "confidence IS NULL OR (confidence >= 0.0 AND confidence <= 1.0)",
            name="ck_memory_facts_confidence_range",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    character_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("character_profiles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    subject_type: Mapped[MemorySubjectType] = mapped_column(
        Enum(MemorySubjectType, native_enum=False, validate_strings=True),
        nullable=False,
    )
    subject_name: Mapped[str] = mapped_column(String(256), nullable=False)
    fact_key: Mapped[str] = mapped_column(String(256), nullable=False)
    content: Mapped[str] = mapped_column(Text(), nullable=False)
    importance: Mapped[float] = mapped_column(Float(), nullable=False)
    confidence: Mapped[float | None] = mapped_column(Float(), nullable=True)
    source_message_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("messages.id", ondelete="SET NULL"),
        nullable=True,
    )
    is_active: Mapped[bool] = mapped_column(Boolean(), nullable=False, default=True)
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
    last_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utcnow,
    )


class ConversationSummary(Base):
    """Compact summary of past conversation for prompt context."""

    __tablename__ = "conversation_summaries"
    __table_args__ = (
        Index(
            "uq_conversation_summaries_character_id",
            "character_id",
            unique=True,
        ),
        CheckConstraint(
            "covered_message_count >= 0",
            name="ck_conversation_summaries_covered_count_non_negative",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    character_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("character_profiles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    summary_text: Mapped[str] = mapped_column(Text(), nullable=False)
    covered_until_message_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("messages.id", ondelete="SET NULL"),
        nullable=True,
    )
    covered_message_count: Mapped[int] = mapped_column(Integer(), nullable=False)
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
