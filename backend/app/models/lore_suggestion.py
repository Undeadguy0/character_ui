"""ORM model for a pending/applied/rejected lore suggestion."""

from __future__ import annotations

import enum
import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, DateTime, Enum, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base

if TYPE_CHECKING:
    from app.models.character import CharacterProfile


class LoreSuggestionStatus(enum.StrEnum):
    """Decision state of a lore suggestion."""

    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"


def _uuid_str() -> str:
    return str(uuid.uuid4())


def _utcnow() -> datetime:
    return datetime.now(UTC)


class LoreSuggestion(Base):
    """A user-reviewed lore/profile update proposal for a character."""

    __tablename__ = "lore_suggestions"
    __table_args__ = (
        Index(
            "ix_lore_suggestions_character_status_created_at",
            "character_id",
            "status",
            "created_at",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    character_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("character_profiles.id"),
        nullable=False,
        index=True,
    )
    source_message_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("messages.id"),
        nullable=True,
    )
    proposed_fields: Mapped[dict[str, Any]] = mapped_column(JSON(), nullable=False)
    current_fields: Mapped[dict[str, Any] | None] = mapped_column(JSON(), nullable=True)
    reason: Mapped[str | None] = mapped_column(Text(), nullable=True)
    status: Mapped[LoreSuggestionStatus] = mapped_column(
        Enum(LoreSuggestionStatus, native_enum=False, validate_strings=True),
        nullable=False,
        default=LoreSuggestionStatus.PENDING,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utcnow,
    )
    decided_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    applied_by: Mapped[str | None] = mapped_column(String(32), nullable=True)

    character: Mapped[CharacterProfile] = relationship(
        "CharacterProfile",
        back_populates="lore_suggestions",
    )
