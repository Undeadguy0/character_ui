"""Pydantic schemas for settings API (GET/PUT /api/settings).

Secrets are write-only: request models may accept ``api_key`` inputs, but
response models expose only ``api_key_configured`` booleans and never return
secret values.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, field_validator

LLMProviderKind = Literal["openai_compatible"]
EvaluatorProviderKind = Literal[
    "jev",
    "http_json",
    "openai_compatible",
    "rule_based",
    "neutral",
]


def _normalize_optional_secret(value: str | None) -> str | None:
    """Normalize write-only secret input.

    Omitted/null/empty values mean "unchanged" and are represented as ``None``
    so callers never persist an empty secret by accident.
    """

    if value is None:
        return None
    if value == "":
        return None
    return value


def _validate_http_url(value: str | None) -> str | None:
    """Validate an optional HTTP(S) URL.

    ``None`` is allowed (unset). Empty strings are treated as unset for
    optional URL fields. Any provided URL must be an absolute HTTP(S) URL with
    a network location.
    """

    if value is None:
        return None
    stripped = value.strip()
    if stripped == "":
        return None
    parts = urlsplit(stripped)
    if parts.scheme not in {"http", "https"} or not parts.netloc:
        msg = "Укажите корректный URL: он должен начинаться с http:// или https://."
        raise ValueError(msg)
    return stripped


def _normalize_required_text(value: str, *, field_name: str) -> str:
    """Strip required text and reject empty values with a Russian message."""
    stripped = value.strip()
    if not stripped:
        msg = f"Поле «{field_name}» не может быть пустым."
        raise ValueError(msg)
    return stripped


class LLMSettingsResponse(BaseModel):
    """Non-secret LLM settings returned by the settings API."""

    model_config = ConfigDict(extra="forbid")

    provider_kind: LLMProviderKind = Field(
        description="LLM provider kind (OpenAI-compatible).",
    )
    base_url: str | None = Field(
        default=None,
        description="Optional OpenAI-compatible base URL.",
    )
    model: str = Field(min_length=1, description="Configured LLM model name.")
    api_key_configured: bool = Field(
        description="Whether an LLM API key is configured server-side.",
    )


class EvaluatorSettingsResponse(BaseModel):
    """Non-secret evaluator settings returned by the settings API."""

    model_config = ConfigDict(extra="forbid")

    provider_kind: EvaluatorProviderKind = Field(
        description="Evaluator provider kind.",
    )
    display_name: str = Field(
        min_length=1,
        description="Human-readable evaluator name shown in UI.",
    )
    enabled: bool = Field(description="Whether evaluator is enabled.")
    api_key_configured: bool = Field(
        description="Whether an evaluator API key is configured server-side.",
    )


class UISettingsResponse(BaseModel):
    """UI-facing settings metadata."""

    model_config = ConfigDict(extra="forbid")

    secrets_write_only: Literal[True] = Field(
        default=True,
        description="Indicates secrets are write-only and never returned by API.",
    )


class SettingsResponse(BaseModel):
    """Response returned by GET/PUT /api/settings."""

    model_config = ConfigDict(extra="forbid")

    llm: LLMSettingsResponse
    evaluator: EvaluatorSettingsResponse
    ui: UISettingsResponse = Field(default_factory=UISettingsResponse)
    updated_at: datetime = Field(description="When settings were last updated.")


class LLMSettingsUpdate(BaseModel):
    """LLM settings update payload.

    ``api_key`` is write-only: omitted/null/empty means unchanged. The value is
    never returned by any response schema.
    """

    model_config = ConfigDict(extra="forbid")

    provider_kind: LLMProviderKind = Field(
        description="LLM provider kind (OpenAI-compatible).",
    )
    base_url: str | None = Field(
        default=None,
        description="Optional OpenAI-compatible base URL (HTTP/HTTPS).",
    )
    model: str = Field(min_length=1, description="LLM model name.")
    api_key: str | None = Field(
        default=None,
        description=(
            "Write-only API key replacement. Omit, null, or empty string to keep "
            "the current server-side secret unchanged."
        ),
        repr=False,
    )

    @field_validator("model")
    @classmethod
    def validate_model(cls, value: str) -> str:
        """Reject empty model names with an actionable Russian message."""
        return _normalize_required_text(value, field_name="Модель LLM")

    @field_validator("base_url")
    @classmethod
    def validate_base_url(cls, value: str | None) -> str | None:
        """Allow only absolute HTTP(S) URLs when base_url is provided."""
        return _validate_http_url(value)

    @field_validator("api_key", mode="before")
    @classmethod
    def normalize_api_key(cls, value: str | None) -> str | None:
        """Treat empty secret input as unchanged."""
        return _normalize_optional_secret(value)


class EvaluatorSettingsUpdate(BaseModel):
    """Evaluator settings update payload.

    ``api_key`` is write-only: omitted/null/empty means unchanged. The value is
    never returned by any response schema.
    """

    model_config = ConfigDict(extra="forbid")

    provider_kind: EvaluatorProviderKind = Field(
        description="Evaluator provider kind.",
    )
    display_name: str = Field(
        min_length=1,
        description="Human-readable evaluator name shown in UI.",
    )
    enabled: bool = Field(description="Whether evaluator is enabled.")
    api_key: str | None = Field(
        default=None,
        description=(
            "Write-only API key replacement. Omit, null, or empty string to keep "
            "the current server-side secret unchanged."
        ),
        repr=False,
    )

    @field_validator("display_name")
    @classmethod
    def validate_display_name(cls, value: str) -> str:
        """Reject empty evaluator names with an actionable Russian message."""
        return _normalize_required_text(value, field_name="Название оценщика")

    @field_validator("api_key", mode="before")
    @classmethod
    def normalize_api_key(cls, value: str | None) -> str | None:
        """Treat empty secret input as unchanged."""
        return _normalize_optional_secret(value)


class SettingsUpdateRequest(BaseModel):
    """Request body for PUT /api/settings."""

    model_config = ConfigDict(extra="forbid")

    llm: LLMSettingsUpdate
    evaluator: EvaluatorSettingsUpdate


__all__ = [
    "EvaluatorProviderKind",
    "EvaluatorSettingsResponse",
    "EvaluatorSettingsUpdate",
    "LLMProviderKind",
    "LLMSettingsResponse",
    "LLMSettingsUpdate",
    "SettingsResponse",
    "SettingsUpdateRequest",
    "UISettingsResponse",
]
