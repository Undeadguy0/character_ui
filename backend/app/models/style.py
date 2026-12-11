"""ORM models for adaptive communication style profile and audit history."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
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


class StyleProfile(Base):
    """Current adaptive communication-style profile for one character.

    Stores bounded style parameters and optional bounded sensitivity/half-life
    overrides. Baseline mood identity (B_i) is intentionally not represented or
    mutable here.
    """

    __tablename__ = "style_profiles"
    __table_args__ = (
        UniqueConstraint("character_id", name="uq_style_profiles_character_id"),
        CheckConstraint(
            "initiative_min <= initiative AND initiative <= initiative_max",
            name="ck_style_profiles_initiative_corridor",
        ),
        CheckConstraint(
            "verbosity_min <= verbosity AND verbosity <= verbosity_max",
            name="ck_style_profiles_verbosity_corridor",
        ),
        CheckConstraint(
            "formality_min <= formality AND formality <= formality_max",
            name="ck_style_profiles_formality_corridor",
        ),
        CheckConstraint(
            "humor_min <= humor AND humor <= humor_max",
            name="ck_style_profiles_humor_corridor",
        ),
        CheckConstraint(
            "topic_focus_min <= topic_focus AND topic_focus <= topic_focus_max",
            name="ck_style_profiles_topic_focus_corridor",
        ),
        Index("ix_style_profiles_character_id", "character_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    character_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("character_profiles.id", ondelete="CASCADE"),
        nullable=False,
    )

    initiative: Mapped[float] = mapped_column(Float(), nullable=False)
    initiative_min: Mapped[float] = mapped_column(Float(), nullable=False)
    initiative_max: Mapped[float] = mapped_column(Float(), nullable=False)

    verbosity: Mapped[float] = mapped_column(Float(), nullable=False)
    verbosity_min: Mapped[float] = mapped_column(Float(), nullable=False)
    verbosity_max: Mapped[float] = mapped_column(Float(), nullable=False)

    formality: Mapped[float] = mapped_column(Float(), nullable=False)
    formality_min: Mapped[float] = mapped_column(Float(), nullable=False)
    formality_max: Mapped[float] = mapped_column(Float(), nullable=False)

    humor: Mapped[float] = mapped_column(Float(), nullable=False)
    humor_min: Mapped[float] = mapped_column(Float(), nullable=False)
    humor_max: Mapped[float] = mapped_column(Float(), nullable=False)

    topic_focus: Mapped[float] = mapped_column(Float(), nullable=False)
    topic_focus_min: Mapped[float] = mapped_column(Float(), nullable=False)
    topic_focus_max: Mapped[float] = mapped_column(Float(), nullable=False)

    sensitivity_overrides: Mapped[dict[str, object] | None] = mapped_column(
        JSON(),
        nullable=True,
    )
    half_life_overrides: Mapped[dict[str, object] | None] = mapped_column(
        JSON(),
        nullable=True,
    )
    sensitivity_min_max: Mapped[dict[str, object] | None] = mapped_column(
        JSON(),
        nullable=True,
    )
    half_life_min_max: Mapped[dict[str, object] | None] = mapped_column(
        JSON(),
        nullable=True,
    )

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


class StyleChangeEvent(Base):
    """Auditable record of a style adaptation attempt or reset."""

    __tablename__ = "style_change_events"
    __table_args__ = (
        CheckConstraint(
            "trigger IN ("
            "'feedback_positive', "
            "'feedback_negative', "
            "'explicit_request', "
            "'reset', "
            "'system_rule'"
            ")",
            name="ck_style_change_events_trigger_allowed",
        ),
        CheckConstraint(
            "length(reason) > 0",
            name="ck_style_change_events_reason_not_empty",
        ),
        CheckConstraint(
            "length(parameter) > 0",
            name="ck_style_change_events_parameter_not_empty",
        ),
        Index("ix_style_change_events_character_id", "character_id"),
        Index(
            "ix_style_change_events_character_created_at",
            "character_id",
            "created_at",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    character_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("character_profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utcnow,
    )
    trigger: Mapped[str] = mapped_column(String(32), nullable=False)
    reason: Mapped[str] = mapped_column(Text(), nullable=False)
    message_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("messages.id", ondelete="SET NULL"),
        nullable=True,
    )
    parameter: Mapped[str] = mapped_column(String(64), nullable=False)
    old_value: Mapped[object | None] = mapped_column(JSON(), nullable=True)
    new_value: Mapped[object | None] = mapped_column(JSON(), nullable=True)
    applied: Mapped[bool] = mapped_column(Boolean(), nullable=False)
    meta: Mapped[dict[str, object] | None] = mapped_column(JSON(), nullable=True)


__all__ = ["StyleChangeEvent", "StyleProfile"]
