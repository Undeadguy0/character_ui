"""ORM model for current character mood state."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import DateTime, Float, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


def _utcnow() -> datetime:
    return datetime.now(UTC)


class MoodState(Base):
    """Current emotional state (E_i) for one character; one row per character."""

    __tablename__ = "mood_states"

    character_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("character_profiles.id", ondelete="CASCADE"),
        primary_key=True,
    )
    joy: Mapped[float] = mapped_column(Float(), nullable=False)
    anger: Mapped[float] = mapped_column(Float(), nullable=False)
    sadness: Mapped[float] = mapped_column(Float(), nullable=False)
    fear: Mapped[float] = mapped_column(Float(), nullable=False)
    interest: Mapped[float] = mapped_column(Float(), nullable=False)
    trust: Mapped[float] = mapped_column(Float(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utcnow,
    )
