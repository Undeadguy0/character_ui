"""Build the configured emotion evaluator from Settings.

Supported ``evaluator_provider_kind`` values: ``jev`` (Jev System One),
``http_json`` (generic JSON endpoint). When ``evaluator_enabled`` is false,
returns a no-op evaluator that never performs HTTP and yields empty deltas.
Unknown kinds raise ``ValueError``. API keys are never included in ``repr`` or
error messages.
"""

from __future__ import annotations

from typing import Final

import httpx
from pydantic import SecretStr

from app.config import Settings
from app.evaluator.base import EmotionEvaluator, EvaluationInput, EvaluationResult
from app.evaluator.http_json import HttpJsonEvaluator
from app.evaluator.systemone import JevSystemOneEvaluator

PROVIDER_DISABLED: Final[str] = "none"
KIND_JEV: Final[str] = "jev"
KIND_HTTP_JSON: Final[str] = "http_json"

_HTTP_JSON_AUTH_HEADER: Final[dict[str, str]] = {
    "Authorization": "Bearer ${EVALUATOR_API_KEY}",
}


class DisabledEvaluator:
    """No-op evaluator used when evaluation is disabled in Settings.

    Always returns empty deltas and confidence 0 without network I/O.
    """

    @property
    def provider(self) -> str:
        """Identity string returned in ``EvaluationResult.provider``."""
        return PROVIDER_DISABLED

    async def evaluate(self, input: EvaluationInput) -> EvaluationResult:
        """Return a neutral result; ignores ``input`` and performs no HTTP."""
        return EvaluationResult(
            deltas={},
            confidence=0.0,
            raw=None,
            provider=PROVIDER_DISABLED,
        )

    async def aclose(self) -> None:
        """No resources to release."""
        return None

    def __repr__(self) -> str:
        return "DisabledEvaluator()"


def _api_key_value(api_key: SecretStr | str | None) -> str:
    """Extract the raw API key without logging it."""
    if api_key is None:
        return ""
    if isinstance(api_key, SecretStr):
        return api_key.get_secret_value()
    return api_key


def _build_http_json_evaluator(
    settings: Settings,
    *,
    client: httpx.AsyncClient | None = None,
) -> HttpJsonEvaluator:
    """Wire Settings evaluator_* fields into ``HttpJsonEvaluator``."""
    raw_key = _api_key_value(settings.evaluator_api_key)
    return HttpJsonEvaluator(
        url=settings.evaluator_url,
        timeout_sec=settings.evaluator_timeout_sec,
        api_key=raw_key,
        headers=dict(_HTTP_JSON_AUTH_HEADER) if raw_key else None,
        confidence_path=settings.evaluator_confidence_path,
        deltas_path=settings.evaluator_deltas_path,
        delta_scale=settings.evaluator_delta_scale,
        axis_map=settings.evaluator_axis_map,
        provider=KIND_HTTP_JSON,
        client=client,
    )


def build_evaluator(
    settings: Settings,
    *,
    client: httpx.AsyncClient | None = None,
) -> EmotionEvaluator:
    """Return the evaluator configured by ``settings``.

    - ``evaluator_enabled`` false → ``DisabledEvaluator`` (no HTTP).
    - kind ``jev`` → ``JevSystemOneEvaluator`` from Settings.
    - kind ``http_json`` → ``HttpJsonEvaluator`` from Settings.
    - any other kind → ``ValueError`` with the unknown kind (no secrets).
    """
    if not settings.evaluator_enabled:
        return DisabledEvaluator()

    kind = settings.evaluator_provider_kind.strip().lower()
    if kind == KIND_JEV:
        return JevSystemOneEvaluator.from_settings(settings, client=client)
    if kind == KIND_HTTP_JSON:
        return _build_http_json_evaluator(settings, client=client)

    raise ValueError(
        f"Unknown evaluator provider kind: {kind!r} "
        f"(expected {KIND_JEV!r} or {KIND_HTTP_JSON!r})"
    )


__all__ = [
    "DisabledEvaluator",
    "PROVIDER_DISABLED",
    "build_evaluator",
]
