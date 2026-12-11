"""ORM model for a character's friend or relationship record."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.orm import relationship as orm_relationship

from app.db import Base

if TYPE_CHECKING:
    from app.models.character import CharacterProfile


def _uuid_str() -> str:
    return str(uuid.uuid4())


def _utcnow() -> datetime:
    return datetime.now(UTC)


class CharacterFriend(Base):
    """Structured friend/relationship entry used in persona and memory context."""

    __tablename__ = "character_friends"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    character_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("character_profiles.id"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    relationship: Mapped[str | None] = mapped_column(String(128), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text(), nullable=True)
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

    character: Mapped[CharacterProfile] = orm_relationship(
        "CharacterProfile",
        back_populates="friends",
    )
