"""ORM model for append-only emotion change journal entries."""

from __future__ import annotations

import enum
import uuid
from datetime import UTC, datetime

from sqlalchemy import DateTime, Enum, Float, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class EmotionSourceType(enum.StrEnum):
    """Origin of an applied emotion evaluation."""

    USER_MESSAGE = "user_message"
    CHARACTER_MESSAGE = "character_message"
    LIFE_EVENT = "life_event"
    NEWS_REACTION = "news_reaction"
    SYSTEM = "system"


class EmotionAxis(enum.StrEnum):
    """Emotion axis changed by an applied evaluation."""

    JOY = "joy"
    ANGER = "anger"
    SADNESS = "sadness"
    FEAR = "fear"
    INTEREST = "interest"
    TRUST = "trust"


def _uuid_str() -> str:
    return str(uuid.uuid4())


def _utcnow() -> datetime:
    return datetime.now(UTC)


class EmotionLog(Base):
    """Immutable journal row for one axis change from an applied evaluation."""

    __tablename__ = "emotion_log"
    __table_args__ = (
        Index("ix_emotion_log_character_id", "character_id"),
        Index("ix_emotion_log_character_created_at", "character_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    character_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("character_profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    message_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("messages.id", ondelete="SET NULL"),
        nullable=True,
    )
    source_type: Mapped[EmotionSourceType] = mapped_column(
        Enum(EmotionSourceType, native_enum=False, validate_strings=True),
        nullable=False,
    )
    axis: Mapped[EmotionAxis] = mapped_column(
        Enum(EmotionAxis, native_enum=False, validate_strings=True),
        nullable=False,
    )
    delta_applied: Mapped[float] = mapped_column(Float(), nullable=False)
    confidence: Mapped[float] = mapped_column(Float(), nullable=False)
    reason: Mapped[str] = mapped_column(Text(), nullable=False)
    evaluator_provider: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utcnow,
    )
