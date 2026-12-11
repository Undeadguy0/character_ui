"""ORM model for non-secret application settings.

Stores editable provider/evaluator configuration that is safe to persist in the
database. Secret credentials (API keys/tokens/passwords) are intentionally not
represented here; they are handled separately as write-only server-side inputs.
"""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import JSON, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base

DEFAULT_SETTINGS_ID = "default"
DEFAULT_LLM_PROVIDER_KIND = "openai_compatible"
DEFAULT_LLM_MODEL = "gpt-4o-mini"
DEFAULT_EVALUATOR_PROVIDER_KIND = "jev"
DEFAULT_EVALUATOR_DISPLAY_NAME = "Jev"


def _utcnow() -> datetime:
    """Return the current UTC timestamp."""
    return datetime.now(UTC)


def _default_evaluator_config() -> dict[str, object]:
    """Return a non-secret default evaluator configuration payload."""
    return {}


class AppSettings(Base):
    """Single-row non-secret application settings.

    The record stores UI-editable provider and evaluator settings that are safe
    to expose back to the client. It must never contain secret values such as
    API keys, tokens, or passwords.
    """

    __tablename__ = "app_settings"

    id: Mapped[str] = mapped_column(
        String(32),
        primary_key=True,
        default=DEFAULT_SETTINGS_ID,
    )
    llm_provider_kind: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        default=DEFAULT_LLM_PROVIDER_KIND,
    )
    llm_base_url: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    llm_model: Mapped[str] = mapped_column(
        String(256),
        nullable=False,
        default=DEFAULT_LLM_MODEL,
    )
    evaluator_provider_kind: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        default=DEFAULT_EVALUATOR_PROVIDER_KIND,
    )
    evaluator_display_name: Mapped[str] = mapped_column(
        String(128),
        nullable=False,
        default=DEFAULT_EVALUATOR_DISPLAY_NAME,
    )
    evaluator_config: Mapped[dict[str, object]] = mapped_column(
        JSON(),
        nullable=False,
        default=_default_evaluator_config,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utcnow,
        onupdate=_utcnow,
    )


__all__ = [
    "AppSettings",
    "DEFAULT_EVALUATOR_DISPLAY_NAME",
    "DEFAULT_EVALUATOR_PROVIDER_KIND",
    "DEFAULT_LLM_MODEL",
    "DEFAULT_LLM_PROVIDER_KIND",
    "DEFAULT_SETTINGS_ID",
]
