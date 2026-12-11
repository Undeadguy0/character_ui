"""Settings service for non-secret app configuration and secret status.

This service owns the single-row ``AppSettings`` record used by the web UI.
Only non-secret fields are persisted in SQLite. API keys/tokens/passwords are
never stored in the database, never returned by response schemas, and never
logged.

Secret handling (local MVP): configured status is derived from server-side
runtime settings/environment (``Settings.openai_api_key`` /
``Settings.evaluator_api_key``). When a write-only secret replacement is
provided via the API, the service applies it to the running process only
(``os.environ`` and the cached Settings object) so the process can treat the
secret as configured for its lifetime. The value is not persisted to SQLite and
is not echoed back.
"""

from __future__ import annotations

import logging
import os
from typing import Any

from pydantic import SecretStr
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings
from app.models.settings import (
    DEFAULT_EVALUATOR_DISPLAY_NAME,
    DEFAULT_EVALUATOR_PROVIDER_KIND,
    DEFAULT_LLM_MODEL,
    DEFAULT_LLM_PROVIDER_KIND,
    DEFAULT_SETTINGS_ID,
    AppSettings,
)
from app.schemas.settings import (
    EvaluatorSettingsResponse,
    LLMSettingsResponse,
    SettingsResponse,
    SettingsUpdateRequest,
    UISettingsResponse,
)

logger = logging.getLogger(__name__)

_LLM_API_KEY_ENV = "OPENAI_API_KEY"
_EVALUATOR_API_KEY_ENV = "EVALUATOR_API_KEY"


def _normalize_secret_input(value: str | None) -> str | None:
    """Return a cleaned secret replacement value, or None when unchanged.

    Empty / whitespace-only inputs are treated as "unchanged" so callers never
    clear or persist an accidental blank secret. The returned value is the
    stripped secret and must never be logged or stored in the database.
    """
    if value is None:
        return None
    cleaned = value.strip()
    if not cleaned:
        return None
    return cleaned


def _secret_is_configured(value: SecretStr | str | None) -> bool:
    """Check whether a server-side secret is configured without exposing it."""
    if value is None:
        return False
    raw = value.get_secret_value() if isinstance(value, SecretStr) else value
    return bool(raw.strip())


def _apply_process_secret(
    *,
    env_name: str,
    value: str,
    settings: Settings,
    attr: str,
) -> None:
    """Apply a write-only secret to process runtime only.

    The secret is stored in process environment and the cached Settings object
    for the current process lifetime. It is intentionally not persisted to DB.
    Callers must not log ``value``.
    """
    os.environ[env_name] = value
    setattr(settings, attr, SecretStr(value))


def _normalize_evaluator_config(value: Any) -> dict[str, object]:
    """Return a non-secret evaluator config mapping."""
    if isinstance(value, dict):
        # JSON/object keys are strings in practice; keep mapping shape.
        return dict(value)
    return {}


def _resolve_evaluator_enabled(config: dict[str, object], settings: Settings) -> bool:
    """Resolve evaluator enabled flag without using secret-bearing data."""
    raw = config.get("enabled")
    if isinstance(raw, bool):
        return raw
    return bool(settings.evaluator_enabled)


class SettingsService:
    """Read/update non-secret settings and report server-side secret status."""

    def __init__(self, session: AsyncSession, settings: Settings) -> None:
        self._session = session
        self._settings = settings

    async def get_or_create_settings(self) -> AppSettings:
        """Return the single settings row, creating defaults when missing."""
        result = await self._session.execute(
            select(AppSettings).where(AppSettings.id == DEFAULT_SETTINGS_ID)
        )
        row = result.scalar_one_or_none()
        if row is not None:
            return row

        row = AppSettings(
            id=DEFAULT_SETTINGS_ID,
            llm_provider_kind=DEFAULT_LLM_PROVIDER_KIND,
            llm_base_url=None,
            llm_model=DEFAULT_LLM_MODEL,
            evaluator_provider_kind=DEFAULT_EVALUATOR_PROVIDER_KIND,
            evaluator_display_name=DEFAULT_EVALUATOR_DISPLAY_NAME,
            evaluator_config={"enabled": bool(self._settings.evaluator_enabled)},
        )
        self._session.add(row)
        await self._session.commit()
        await self._session.refresh(row)
        return row

    async def get_settings(self) -> SettingsResponse:
        """Load settings and return a secret-safe API response."""
        row = await self.get_or_create_settings()
        return self._to_response(row)

    async def update_settings(self, payload: SettingsUpdateRequest) -> SettingsResponse:
        """Update non-secret settings and apply write-only secret replacements.

        Non-secret fields are persisted to the DB. Secret inputs are never
        persisted and never returned. Empty/null secret inputs mean unchanged.
        """
        row = await self.get_or_create_settings()

        # Apply non-secret LLM settings.
        row.llm_provider_kind = payload.llm.provider_kind
        row.llm_base_url = payload.llm.base_url
        row.llm_model = payload.llm.model.strip()

        # Apply non-secret evaluator settings. Preserve unknown non-secret config
        # keys while keeping the enabled flag in sync with the API contract.
        evaluator_config = _normalize_evaluator_config(row.evaluator_config)
        evaluator_config["enabled"] = bool(payload.evaluator.enabled)
        row.evaluator_provider_kind = payload.evaluator.provider_kind
        row.evaluator_display_name = payload.evaluator.display_name.strip()
        row.evaluator_config = evaluator_config

        # Apply write-only secret replacements to process runtime only.
        # Empty / whitespace-only input means "unchanged" (never clear/persist).
        llm_api_key = _normalize_secret_input(payload.llm.api_key)
        if llm_api_key is not None:
            _apply_process_secret(
                env_name=_LLM_API_KEY_ENV,
                value=llm_api_key,
                settings=self._settings,
                attr="openai_api_key",
            )
            logger.info("LLM API key replacement accepted for process runtime")

        evaluator_api_key = _normalize_secret_input(payload.evaluator.api_key)
        if evaluator_api_key is not None:
            _apply_process_secret(
                env_name=_EVALUATOR_API_KEY_ENV,
                value=evaluator_api_key,
                settings=self._settings,
                attr="evaluator_api_key",
            )
            logger.info("Evaluator API key replacement accepted for process runtime")

        await self._session.commit()
        await self._session.refresh(row)
        return self._to_response(row)

    def _to_response(self, row: AppSettings) -> SettingsResponse:
        """Build a secret-safe response from DB row + runtime secret state."""
        evaluator_config = _normalize_evaluator_config(row.evaluator_config)
        enabled = _resolve_evaluator_enabled(evaluator_config, self._settings)

        llm_api_key_configured = _secret_is_configured(self._settings.openai_api_key)
        evaluator_api_key_configured = _secret_is_configured(
            self._settings.evaluator_api_key
        )

        return SettingsResponse(
            llm=LLMSettingsResponse(
                provider_kind=row.llm_provider_kind,  # type: ignore[arg-type]
                base_url=row.llm_base_url,
                model=row.llm_model,
                api_key_configured=llm_api_key_configured,
            ),
            evaluator=EvaluatorSettingsResponse(
                provider_kind=row.evaluator_provider_kind,  # type: ignore[arg-type]
                display_name=row.evaluator_display_name,
                enabled=enabled,
                api_key_configured=evaluator_api_key_configured,
            ),
            ui=UISettingsResponse(),
            updated_at=row.updated_at,
        )


__all__ = ["SettingsService"]
