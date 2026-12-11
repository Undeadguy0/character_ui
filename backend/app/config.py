"""Application settings loaded from environment and .env files."""

from __future__ import annotations

from functools import lru_cache
from typing import Annotated, Any

from pydantic import BeforeValidator, Field, SecretStr
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


def _split_comma_separated(value: Any) -> Any:
    """Parse a comma-separated string into a list of stripped non-empty items."""
    if isinstance(value, str):
        return [item.strip() for item in value.split(",") if item.strip()]
    return value


CommaSeparatedStrings = Annotated[
    list[str],
    NoDecode,
    BeforeValidator(_split_comma_separated),
]


def mask_secret(value: str | SecretStr | None, *, visible: int = 4) -> str:
    """Return a log-safe masked representation of a secret."""
    if value is None:
        return "<unset>"
    raw = value.get_secret_value() if isinstance(value, SecretStr) else value
    if not raw:
        return "<empty>"
    if len(raw) <= visible:
        return "***"
    return f"{raw[:visible]}***"


def _default_evaluator_axis_map() -> dict[str, str]:
    """Identity map from provider axis names to the six internal emotion axes."""
    return {
        "joy": "joy",
        "anger": "anger",
        "sadness": "sadness",
        "fear": "fear",
        "interest": "interest",
        "trust": "trust",
    }


class Settings(BaseSettings):
    """Runtime configuration for LLM, evaluator, database, and CORS."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    openai_base_url: str = Field(
        default="https://api.openai.com/v1",
        validation_alias="OPENAI_BASE_URL",
        description="OpenAI-compatible API base URL",
    )
    openai_model: str = Field(
        default="gpt-4o-mini",
        validation_alias="OPENAI_MODEL",
        description="Chat model identifier",
    )
    openai_api_key: SecretStr = Field(
        default=SecretStr(""),
        validation_alias="OPENAI_API_KEY",
        description="Provider API key (never log the raw value)",
    )
    openai_session_id: str = Field(
        default="",
        validation_alias="OPENAI_SESSION_ID",
        description=(
            "Stable session id sent as x-opencode-session; required by "
            "OpenCode Go and optional for other providers"
        ),
    )

    evaluator_enabled: bool = Field(
        default=True,
        validation_alias="EVALUATOR_ENABLED",
        description="Whether emotion evaluation runs for user messages",
    )
    evaluator_provider_kind: str = Field(
        default="jev",
        validation_alias="EVALUATOR_PROVIDER_KIND",
        description="Evaluator backend kind (jev, http_json, ...)",
    )
    evaluator_url: str = Field(
        default="",
        validation_alias="EVALUATOR_URL",
        description="Emotion evaluator HTTP endpoint URL",
    )
    evaluator_timeout_sec: float = Field(
        default=8.0,
        validation_alias="EVALUATOR_TIMEOUT_SEC",
        description="Evaluator HTTP timeout in seconds",
    )
    evaluator_model: str = Field(
        default="jev-1.14",
        validation_alias="EVALUATOR_MODEL",
        description="Jev System One model used by the jev evaluator kind",
    )
    evaluator_api_key: SecretStr = Field(
        default=SecretStr(""),
        validation_alias="EVALUATOR_API_KEY",
        description="Evaluator API key (never log the raw value)",
    )
    evaluator_confidence_path: str = Field(
        default="confidence",
        validation_alias="EVALUATOR_CONFIDENCE_PATH",
        description="JSON path to confidence in the evaluator response",
    )
    evaluator_deltas_path: str = Field(
        default="deltas",
        validation_alias="EVALUATOR_DELTAS_PATH",
        description="JSON path to per-axis deltas in the evaluator response",
    )
    evaluator_delta_scale: float = Field(
        default=1.0,
        validation_alias="EVALUATOR_DELTA_SCALE",
        description="Multiplier applied to mapped evaluator deltas",
    )
    evaluator_axis_map: dict[str, str] = Field(
        default_factory=_default_evaluator_axis_map,
        validation_alias="EVALUATOR_AXIS_MAP",
        description=(
            "JSON object mapping provider axis names to internal axes "
            "(joy, anger, sadness, fear, interest, trust)"
        ),
    )

    database_url: str = Field(
        default="sqlite+aiosqlite:///./data/app.db",
        validation_alias="DATABASE_URL",
        description="SQLAlchemy async database URL",
    )

    cors_origins: CommaSeparatedStrings = Field(
        default_factory=lambda: [
            "http://localhost:5173",
            "http://localhost:80",
            "http://localhost",
            "http://127.0.0.1:5173",
            "http://127.0.0.1",
        ],
        validation_alias="CORS_ORIGINS",
        description="Allowed browser origins for CORS",
    )

    @property
    def base_url(self) -> str:
        """LLM provider base URL."""
        return self.openai_base_url

    @property
    def model(self) -> str:
        """LLM model name."""
        return self.openai_model

    @property
    def api_key(self) -> str:
        """LLM API key as a plain string for client construction."""
        return self.openai_api_key.get_secret_value()

    def safe_repr(self) -> dict[str, Any]:
        """Return a dict suitable for logging (secrets masked)."""
        return {
            "openai_base_url": self.openai_base_url,
            "openai_model": self.openai_model,
            "openai_api_key": mask_secret(self.openai_api_key),
            "openai_session_id": self.openai_session_id,
            "evaluator_enabled": self.evaluator_enabled,
            "evaluator_provider_kind": self.evaluator_provider_kind,
            "evaluator_url": self.evaluator_url,
            "evaluator_timeout_sec": self.evaluator_timeout_sec,
            "evaluator_model": self.evaluator_model,
            "evaluator_api_key": mask_secret(self.evaluator_api_key),
            "evaluator_confidence_path": self.evaluator_confidence_path,
            "evaluator_deltas_path": self.evaluator_deltas_path,
            "evaluator_delta_scale": self.evaluator_delta_scale,
            "evaluator_axis_map": dict(self.evaluator_axis_map),
            "database_url": self.database_url,
            "cors_origins": list(self.cors_origins),
        }

    def __repr__(self) -> str:
        return f"Settings({self.safe_repr()!r})"


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
