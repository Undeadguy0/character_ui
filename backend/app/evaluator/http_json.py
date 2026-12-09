"""Generic HTTP JSON emotion evaluator (body template + response mapping).

Builds a JSON request from a configured body template with ``{{text}}``,
``{{context}}``, and ``{{source}}`` placeholders, POSTs via ``httpx.AsyncClient``,
then maps the JSON response using dotted paths, ``axis_map``, and ``delta_scale``.

After scaling, deltas are clamped to ``[-1, 1]`` and confidence to ``[0, 1]`` only
when they are already within those ranges after an optional pre-check; malformed
payloads, non-numeric values, and out-of-range values raise
``EvaluatorMappingError``. API keys are never included in exception messages
or ``repr``.
"""

from __future__ import annotations

import copy
import math
from collections.abc import Mapping, Sequence
from typing import Any, Final

import httpx
from pydantic import ValidationError

from app.config import mask_secret
from app.emotions.types import EmotionAxis
from app.evaluator.base import EvaluationInput, EvaluationResult
from app.schemas.evaluator import EvaluationResult as EvaluationResultSchema
from app.schemas.evaluator import EvaluatorResponseMapping

_PLACEHOLDER_TEXT: Final[str] = "{{text}}"
_PLACEHOLDER_CONTEXT: Final[str] = "{{context}}"
_PLACEHOLDER_SOURCE: Final[str] = "{{source}}"
_API_KEY_ENV_PLACEHOLDER: Final[str] = "${EVALUATOR_API_KEY}"

_DEFAULT_BODY_TEMPLATE: Final[dict[str, str]] = {
    "text": _PLACEHOLDER_TEXT,
    "context": _PLACEHOLDER_CONTEXT,
    "source": _PLACEHOLDER_SOURCE,
}

_DEFAULT_AXIS_MAP: Final[dict[str, str]] = {
    "joy": "joy",
    "anger": "anger",
    "sadness": "sadness",
    "fear": "fear",
    "interest": "interest",
    "trust": "trust",
}

_DELTA_LOW: Final[float] = -1.0
_DELTA_HIGH: Final[float] = 1.0
_CONFIDENCE_LOW: Final[float] = 0.0
_CONFIDENCE_HIGH: Final[float] = 1.0


class EvaluatorMappingError(ValueError):
    """Invalid evaluator response shape, types, or out-of-range values."""


def resolve_json_path(payload: object, path: str) -> object:
    """Walk a dotted JSON path (e.g. ``data.deltas``) through nested mappings."""
    if not path or not path.strip():
        raise EvaluatorMappingError("JSON path must be a non-empty string")
    current: object = payload
    for part in path.split("."):
        if not isinstance(current, Mapping) or part not in current:
            raise EvaluatorMappingError(f"JSON path {path!r} not found in response")
        current = current[part]
    return current


def _substitute_placeholders(
    value: object,
    *,
    text: str,
    context: str,
    source: str,
) -> object:
    """Recursively replace text/context/source placeholders in strings."""
    if isinstance(value, str):
        return (
            value.replace(_PLACEHOLDER_TEXT, text)
            .replace(_PLACEHOLDER_CONTEXT, context)
            .replace(_PLACEHOLDER_SOURCE, source)
        )
    if isinstance(value, Mapping):
        return {
            key: _substitute_placeholders(
                item, text=text, context=context, source=source
            )
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [
            _substitute_placeholders(item, text=text, context=context, source=source)
            for item in value
        ]
    return value


def build_request_body(
    body_template: Mapping[str, Any],
    *,
    text: str,
    context: str,
    source: str,
) -> dict[str, Any]:
    """Expand template placeholders into a JSON-serializable request body."""
    expanded = _substitute_placeholders(
        dict(body_template),
        text=text,
        context=context,
        source=source,
    )
    if not isinstance(expanded, dict):
        raise EvaluatorMappingError("body_template must expand to a JSON object")
    return expanded


def _format_context(context: Sequence[str]) -> str:
    return "\n".join(context)


def _require_finite_number(value: object, *, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise EvaluatorMappingError(f"{label} must be a number")
    number = float(value)
    if not math.isfinite(number):
        raise EvaluatorMappingError(f"{label} must be a finite number")
    return number


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def map_evaluator_response(
    payload: object,
    *,
    confidence_path: str = "confidence",
    deltas_path: str = "deltas",
    delta_scale: float = 1.0,
    axis_map: Mapping[str, str] | None = None,
    provider: str = "http_json",
) -> EvaluationResult:
    """Map a provider JSON payload to a normalized ``EvaluationResult``.

    Unknown provider axes (absent from ``axis_map``) are ignored. Non-numeric
    or out-of-range values raise ``EvaluatorMappingError``. In-range scaled
    values are clamped to the unit delta/confidence intervals (no-op when
    already inside bounds) before schema validation.
    """
    if not isinstance(payload, Mapping):
        raise EvaluatorMappingError("Evaluator response must be a JSON object")

    raw_confidence = resolve_json_path(payload, confidence_path)
    confidence = _require_finite_number(raw_confidence, label="confidence")

    raw_deltas = resolve_json_path(payload, deltas_path)
    if not isinstance(raw_deltas, Mapping):
        raise EvaluatorMappingError("deltas path must resolve to a JSON object")

    mapping = dict(axis_map) if axis_map is not None else dict(_DEFAULT_AXIS_MAP)
    deltas: dict[EmotionAxis, float] = {}
    for provider_axis, raw_value in raw_deltas.items():
        key = str(provider_axis)
        if key not in mapping:
            continue
        internal_name = mapping[key]
        try:
            axis = EmotionAxis(internal_name)
        except ValueError as exc:
            raise EvaluatorMappingError(
                f"axis_map target {internal_name!r} is not a valid emotion axis"
            ) from exc
        delta = _require_finite_number(raw_value, label=f"delta[{key}]") * delta_scale
        if not (_DELTA_LOW <= delta <= _DELTA_HIGH):
            raise EvaluatorMappingError(
                f"delta[{key}] out of range after scale: {delta}"
            )
        deltas[axis] = _clamp(delta, _DELTA_LOW, _DELTA_HIGH)

    if not (_CONFIDENCE_LOW <= confidence <= _CONFIDENCE_HIGH):
        raise EvaluatorMappingError(f"confidence out of range: {confidence}")
    confidence = _clamp(confidence, _CONFIDENCE_LOW, _CONFIDENCE_HIGH)

    try:
        validated = EvaluationResultSchema(
            deltas=deltas,
            confidence=confidence,
            provider=provider,
            raw=copy.deepcopy(payload),
        )
    except ValidationError as exc:
        raise EvaluatorMappingError(
            f"Evaluator response failed validation: {exc.error_count()} error(s)"
        ) from None

    return EvaluationResult(
        deltas=dict(validated.deltas),
        confidence=validated.confidence,
        raw=validated.raw,
        provider=validated.provider,
    )


def map_evaluator_response_from_mapping(
    payload: object,
    mapping: EvaluatorResponseMapping,
    *,
    provider: str = "http_json",
) -> EvaluationResult:
    """Map a payload using an ``EvaluatorResponseMapping`` config object."""
    return map_evaluator_response(
        payload,
        confidence_path=mapping.confidence_path,
        deltas_path=mapping.deltas_path,
        delta_scale=mapping.delta_scale,
        axis_map=mapping.axis_map,
        provider=provider,
    )


class HttpJsonEvaluator:
    """Emotion evaluator that POSTs JSON to a configurable HTTP endpoint."""

    def __init__(
        self,
        *,
        url: str,
        timeout_sec: float = 8.0,
        api_key: str = "",
        headers: Mapping[str, str] | None = None,
        body_template: Mapping[str, Any] | None = None,
        confidence_path: str = "confidence",
        deltas_path: str = "deltas",
        delta_scale: float = 1.0,
        axis_map: Mapping[str, str] | None = None,
        mapping: EvaluatorResponseMapping | None = None,
        provider: str = "http_json",
        client: httpx.AsyncClient | None = None,
    ) -> None:
        if mapping is not None:
            confidence_path = mapping.confidence_path
            deltas_path = mapping.deltas_path
            delta_scale = mapping.delta_scale
            axis_map = mapping.axis_map

        self._url = url
        self._timeout_sec = timeout_sec
        self._api_key = api_key
        self._headers = dict(headers) if headers is not None else {}
        self._body_template: dict[str, Any] = (
            dict(body_template)
            if body_template is not None
            else dict(_DEFAULT_BODY_TEMPLATE)
        )
        self._confidence_path = confidence_path
        self._deltas_path = deltas_path
        self._delta_scale = delta_scale
        self._axis_map = (
            dict(axis_map) if axis_map is not None else dict(_DEFAULT_AXIS_MAP)
        )
        self._provider = provider
        self._owns_client = client is None
        self._client = client or httpx.AsyncClient(timeout=timeout_sec)

    @property
    def provider(self) -> str:
        """Evaluator identity string returned in ``EvaluationResult.provider``."""
        return self._provider

    @property
    def url(self) -> str:
        """Configured evaluator endpoint URL."""
        return self._url

    def __repr__(self) -> str:
        return (
            f"HttpJsonEvaluator(url={self._url!r}, provider={self._provider!r}, "
            f"timeout_sec={self._timeout_sec!r}, "
            f"api_key={mask_secret(self._api_key)!r})"
        )

    def _sanitize(self, text: str) -> str:
        if not self._api_key:
            return text
        return text.replace(self._api_key, mask_secret(self._api_key))

    def _resolved_headers(self) -> dict[str, str]:
        resolved: dict[str, str] = {}
        for key, value in self._headers.items():
            if _API_KEY_ENV_PLACEHOLDER in value:
                resolved[key] = value.replace(_API_KEY_ENV_PLACEHOLDER, self._api_key)
            else:
                resolved[key] = value
        return resolved

    def _wrap_http_error(self, exc: BaseException) -> EvaluatorMappingError:
        if isinstance(exc, EvaluatorMappingError):
            return EvaluatorMappingError(self._sanitize(str(exc)))
        if isinstance(exc, httpx.HTTPStatusError):
            status = exc.response.status_code
            return EvaluatorMappingError(f"Evaluator HTTP error: status={status}")
        if isinstance(exc, httpx.TimeoutException):
            return EvaluatorMappingError("Evaluator request timed out")
        if isinstance(exc, httpx.HTTPError):
            return EvaluatorMappingError(
                f"Evaluator request failed: {type(exc).__name__}"
            )
        safe = self._sanitize(str(exc)) if str(exc) else type(exc).__name__
        return EvaluatorMappingError(f"Evaluator request failed: {safe}")

    async def evaluate(self, input: EvaluationInput) -> EvaluationResult:
        """POST the templated body and return a mapped ``EvaluationResult``."""
        context_text = _format_context(input.context)
        body = build_request_body(
            self._body_template,
            text=input.text,
            context=context_text,
            source=input.source,
        )
        headers = self._resolved_headers()
        try:
            response = await self._client.post(
                self._url,
                json=body,
                headers=headers,
                timeout=self._timeout_sec,
            )
            response.raise_for_status()
            try:
                payload: object = response.json()
            except ValueError as exc:
                raise EvaluatorMappingError(
                    "Evaluator response is not valid JSON"
                ) from exc
            return map_evaluator_response(
                payload,
                confidence_path=self._confidence_path,
                deltas_path=self._deltas_path,
                delta_scale=self._delta_scale,
                axis_map=self._axis_map,
                provider=self._provider,
            )
        except EvaluatorMappingError:
            raise
        except Exception as exc:
            raise self._wrap_http_error(exc) from None

    async def aclose(self) -> None:
        """Close the underlying client when this instance owns it."""
        if self._owns_client:
            await self._client.aclose()
