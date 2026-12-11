"""OpenAI-compatible async streaming LLM client."""

from __future__ import annotations

from collections.abc import AsyncIterator, Mapping, Sequence
from typing import Any, Protocol

from openai import APIError, AsyncOpenAI, OpenAIError

from app.config import mask_secret

ChatMessage = Mapping[str, Any]


class SupportsLLMSettings(Protocol):
    """Minimal settings surface needed to build an LLMClient."""

    @property
    def base_url(self) -> str: ...

    @property
    def model(self) -> str: ...

    @property
    def api_key(self) -> str: ...


class LLMClientError(Exception):
    """User-safe failure from the LLM provider (no secrets in the message)."""


class LLMClient:
    """Thin AsyncOpenAI wrapper that streams chat completion text chunks."""

    def __init__(
        self,
        *,
        base_url: str,
        model: str,
        api_key: str,
        session_id: str | None = None,
        user_agent: str | None = None,
    ) -> None:
        self._base_url = base_url
        self._model = model
        self._api_key = api_key
        headers: dict[str, str] = {}
        if session_id:
            # OpenCode Go requires a stable session id on non-decision requests.
            headers["x-opencode-session"] = session_id
        if user_agent:
            # Go also expects clients to identify themselves instead of using
            # the generic SDK user agent.
            headers["User-Agent"] = user_agent
        self._client = AsyncOpenAI(
            base_url=base_url,
            api_key=api_key,
            default_headers=headers or None,
        )

    @classmethod
    def from_settings(cls, settings: SupportsLLMSettings) -> LLMClient:
        """Build a client from any object exposing base_url/model/api_key."""
        return cls(
            base_url=settings.base_url,
            model=settings.model,
            api_key=settings.api_key,
            session_id=getattr(settings, "openai_session_id", None) or None,
            user_agent="zhivoy-sobesednik/1.0",
        )

    @property
    def model(self) -> str:
        """Configured default model name."""
        return self._model

    @property
    def base_url(self) -> str:
        """Configured provider base URL."""
        return self._base_url

    def __repr__(self) -> str:
        return (
            f"LLMClient(base_url={self._base_url!r}, model={self._model!r}, "
            f"api_key={mask_secret(self._api_key)!r})"
        )

    def _sanitize(self, text: str) -> str:
        """Remove the API key from any provider/error text."""
        if not self._api_key:
            return text
        return text.replace(self._api_key, mask_secret(self._api_key))

    def _wrap_error(self, exc: BaseException) -> LLMClientError:
        """Convert provider exceptions into a secret-free LLMClientError."""
        raw = str(exc)
        safe = self._sanitize(raw) if raw else type(exc).__name__
        if isinstance(exc, APIError):
            code = getattr(exc, "code", None) or getattr(exc, "type", None)
            status = getattr(exc, "status_code", None)
            parts = ["LLM request failed"]
            if status is not None:
                parts.append(f"status={status}")
            if code is not None:
                parts.append(f"code={code}")
            return LLMClientError("; ".join(parts))
        return LLMClientError(f"LLM request failed: {safe}")

    async def stream_chat(
        self,
        messages: Sequence[ChatMessage],
        *,
        model: str | None = None,
    ) -> AsyncIterator[str]:
        """Yield text deltas from a chat completion stream.

        ``messages`` items are OpenAI-style dicts (at least ``role`` / ``content``).
        """
        try:
            async with self._client.chat.completions.stream(
                model=model or self._model,
                messages=list(messages),  # type: ignore[arg-type]
            ) as stream:
                async for event in stream:
                    if event.type == "content.delta" and event.delta:
                        yield event.delta
        except OpenAIError as exc:
            raise self._wrap_error(exc) from None
        except Exception as exc:
            # Catch-all so httpx/network details cannot leak the API key.
            raise self._wrap_error(exc) from None

    async def generate_chat(
        self,
        messages: Sequence[ChatMessage],
        *,
        model: str | None = None,
    ) -> str:
        """Return a full chat completion text (non-streaming).

        ``messages`` items are OpenAI-style dicts (at least ``role`` / ``content``).
        """
        try:
            completion = await self._client.chat.completions.create(
                model=model or self._model,
                messages=list(messages),  # type: ignore[arg-type]
            )
        except OpenAIError as exc:
            raise self._wrap_error(exc) from None
        except Exception as exc:
            # Catch-all so httpx/network details cannot leak the API key.
            raise self._wrap_error(exc) from None

        choices = getattr(completion, "choices", None) or []
        if not choices:
            return ""
        message = getattr(choices[0], "message", None)
        content = getattr(message, "content", None)
        return content or ""
