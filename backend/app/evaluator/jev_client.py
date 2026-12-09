"""Default Jev emotion-evaluator preset.

Jev is the product default evaluator (ТЗ §3; STRUCTURE ``provider_kind=jev``).
This module does not perform HTTP itself: it composes
``app.evaluator.http_json.HttpJsonEvaluator`` with a fixed request body
template, Authorization header shape, and response mapping suitable for Jev.
Callers configure only endpoint URL, API key, and timeout (plus optional
mapping overrides from Settings).

Assumed Jev HTTP contract
-------------------------
``POST`` to ``evaluator_url`` with timeout ``evaluator_timeout_sec``.

Request headers:

- ``Authorization: Bearer <api_key>`` when the key is non-empty (omitted otherwise)
- ``Content-Type: application/json`` (set by the HTTP JSON client)

Request JSON body (placeholders filled by ``http_json``)::

    {
      "text": "{{text}}",
      "context": "{{context}}",
      "source": "{{source}}"
    }

Response JSON (identity axis map, ``delta_scale=1.0``)::

    {
      "confidence": <float 0..1>,
      "deltas": {
        "joy": <float -1..1>,
        "anger": <float -1..1>,
        "sadness": <float -1..1>,
        "fear": <float -1..1>,
        "interest": <float -1..1>,
        "trust": <float -1..1>
      }
    }

Illustrative design URL (configure via ``EVALUATOR_URL``, not hard-coded):
``https://api.jev.ai/v1/score``.

The API key (``SecretStr`` or str) is passed into ``HttpJsonEvaluator`` and
substituted via the ``${EVALUATOR_API_KEY}`` header placeholder. It is never
written to ``repr`` or other log-oriented strings; use ``mask_secret``.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Final, Protocol

import httpx
from pydantic import SecretStr

from app.config import mask_secret
from app.evaluator.base import EvaluationInput, EvaluationResult
from app.evaluator.http_json import HttpJsonEvaluator

PROVIDER_NAME: Final[str] = "jev"

JEV_BODY_TEMPLATE: Final[dict[str, str]] = {
    "text": "{{text}}",
    "context": "{{context}}",
    "source": "{{source}}",
}

JEV_AUTH_HEADER_TEMPLATE: Final[dict[str, str]] = {
    "Authorization": "Bearer ${EVALUATOR_API_KEY}",
}

JEV_DEFAULT_AXIS_MAP: Final[dict[str, str]] = {
    "joy": "joy",
    "anger": "anger",
    "sadness": "sadness",
    "fear": "fear",
    "interest": "interest",
    "trust": "trust",
}

JEV_DEFAULT_CONFIDENCE_PATH: Final[str] = "confidence"
JEV_DEFAULT_DELTAS_PATH: Final[str] = "deltas"
JEV_DEFAULT_DELTA_SCALE: Final[float] = 1.0
JEV_DEFAULT_TIMEOUT_SEC: Final[float] = 8.0


class SupportsJevSettings(Protocol):
    """Minimal settings surface needed to build the Jev preset."""

    evaluator_url: str
    evaluator_timeout_sec: float
    evaluator_api_key: SecretStr
    evaluator_confidence_path: str
    evaluator_deltas_path: str
    evaluator_delta_scale: float
    evaluator_axis_map: dict[str, str]


def _api_key_value(api_key: SecretStr | str | None) -> str:
    """Extract the raw API key without logging it."""
    if api_key is None:
        return ""
    if isinstance(api_key, SecretStr):
        return api_key.get_secret_value()
    return api_key


class JevEvaluator:
    """Jev preset: wraps ``HttpJsonEvaluator`` with fixed body/mapping defaults."""

    def __init__(
        self,
        *,
        url: str,
        api_key: SecretStr | str | None = None,
        timeout_sec: float = JEV_DEFAULT_TIMEOUT_SEC,
        confidence_path: str = JEV_DEFAULT_CONFIDENCE_PATH,
        deltas_path: str = JEV_DEFAULT_DELTAS_PATH,
        delta_scale: float = JEV_DEFAULT_DELTA_SCALE,
        axis_map: Mapping[str, str] | None = None,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        raw_key = _api_key_value(api_key)
        self._url = url
        self._api_key = raw_key
        self._timeout_sec = timeout_sec
        self._inner = HttpJsonEvaluator(
            url=url,
            timeout_sec=timeout_sec,
            api_key=raw_key,
            headers=dict(JEV_AUTH_HEADER_TEMPLATE) if raw_key else None,
            body_template=dict(JEV_BODY_TEMPLATE),
            confidence_path=confidence_path,
            deltas_path=deltas_path,
            delta_scale=delta_scale,
            axis_map=(
                dict(axis_map) if axis_map is not None else dict(JEV_DEFAULT_AXIS_MAP)
            ),
            provider=PROVIDER_NAME,
            client=client,
        )

    @classmethod
    def from_settings(
        cls,
        settings: SupportsJevSettings,
        *,
        client: httpx.AsyncClient | None = None,
    ) -> JevEvaluator:
        """Build from Settings fields (``evaluator_url`` / key / timeout / mapping)."""
        return cls(
            url=settings.evaluator_url,
            api_key=settings.evaluator_api_key,
            timeout_sec=settings.evaluator_timeout_sec,
            confidence_path=settings.evaluator_confidence_path,
            deltas_path=settings.evaluator_deltas_path,
            delta_scale=settings.evaluator_delta_scale,
            axis_map=settings.evaluator_axis_map,
            client=client,
        )

    @property
    def provider(self) -> str:
        """Evaluator identity string (always ``jev`` for this preset)."""
        return PROVIDER_NAME

    async def evaluate(self, input: EvaluationInput) -> EvaluationResult:
        """Delegate to the composed HTTP JSON evaluator."""
        return await self._inner.evaluate(input)

    async def aclose(self) -> None:
        """Close the underlying HTTP client when the inner evaluator owns it."""
        await self._inner.aclose()

    def __repr__(self) -> str:
        return (
            f"JevEvaluator(url={self._url!r}, "
            f"timeout_sec={self._timeout_sec!r}, "
            f"api_key={mask_secret(self._api_key)!r})"
        )


def build_jev_evaluator(
    *,
    url: str,
    api_key: SecretStr | str | None = None,
    timeout_sec: float = JEV_DEFAULT_TIMEOUT_SEC,
    confidence_path: str = JEV_DEFAULT_CONFIDENCE_PATH,
    deltas_path: str = JEV_DEFAULT_DELTAS_PATH,
    delta_scale: float = JEV_DEFAULT_DELTA_SCALE,
    axis_map: Mapping[str, str] | None = None,
    client: httpx.AsyncClient | None = None,
) -> JevEvaluator:
    """Compose a Jev-preset evaluator wired to url / api_key / timeout."""
    return JevEvaluator(
        url=url,
        api_key=api_key,
        timeout_sec=timeout_sec,
        confidence_path=confidence_path,
        deltas_path=deltas_path,
        delta_scale=delta_scale,
        axis_map=axis_map,
        client=client,
    )
