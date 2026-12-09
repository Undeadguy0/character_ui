"""ORM model for stable character profile traits."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import DateTime, Float, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base

DEFAULT_CHARACTER_ID = "default"


def _utcnow() -> datetime:
    return datetime.now(UTC)


class CharacterProfile(Base):
    """Stable character identity and emotion-trait baselines (B_i, s_i, h_i)."""

    __tablename__ = "character_profiles"

    id: Mapped[str] = mapped_column(
        String(64),
        primary_key=True,
        default=DEFAULT_CHARACTER_ID,
    )
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    system_prompt: Mapped[str] = mapped_column(Text(), nullable=False)

    baseline_joy: Mapped[float] = mapped_column(Float(), nullable=False)
    baseline_anger: Mapped[float] = mapped_column(Float(), nullable=False)
    baseline_sadness: Mapped[float] = mapped_column(Float(), nullable=False)
    baseline_fear: Mapped[float] = mapped_column(Float(), nullable=False)
    baseline_interest: Mapped[float] = mapped_column(Float(), nullable=False)
    baseline_trust: Mapped[float] = mapped_column(Float(), nullable=False)

    sensitivity_joy: Mapped[float] = mapped_column(Float(), nullable=False, default=1.0)
    sensitivity_anger: Mapped[float] = mapped_column(
        Float(), nullable=False, default=1.0
    )
    sensitivity_sadness: Mapped[float] = mapped_column(
        Float(), nullable=False, default=1.0
    )
    sensitivity_fear: Mapped[float] = mapped_column(
        Float(), nullable=False, default=1.0
    )
    sensitivity_interest: Mapped[float] = mapped_column(
        Float(), nullable=False, default=1.0
    )
    sensitivity_trust: Mapped[float] = mapped_column(
        Float(), nullable=False, default=1.0
    )

    decay_half_life_joy_hours: Mapped[float] = mapped_column(Float(), nullable=False)
    decay_half_life_anger_hours: Mapped[float] = mapped_column(Float(), nullable=False)
    decay_half_life_sadness_hours: Mapped[float] = mapped_column(
        Float(), nullable=False
    )
    decay_half_life_fear_hours: Mapped[float] = mapped_column(Float(), nullable=False)
    decay_half_life_interest_hours: Mapped[float] = mapped_column(
        Float(), nullable=False
    )
    decay_half_life_trust_hours: Mapped[float] = mapped_column(Float(), nullable=False)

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
