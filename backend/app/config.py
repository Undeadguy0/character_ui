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


class Settings(BaseSettings):
    """Runtime configuration for LLM, database, and CORS."""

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
            "database_url": self.database_url,
            "cors_origins": list(self.cors_origins),
        }

    def __repr__(self) -> str:
        return f"Settings({self.safe_repr()!r})"


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
