"""Safe neutral wrapper around any ``EmotionEvaluator`` (DECISIONS #5).

On success, passes through the inner ``EvaluationResult`` with
``failed=False``. On exception, timeout, or invalid result payload, returns a
neutral ``EvaluationResult`` (empty deltas, ``confidence=0.0``, ``raw=None``,
``provider="none"``) and ``failed=True`` with a short ``reason_code``.

No API keys or raw provider error bodies are included in the outcome. Reason
codes are fixed machine-readable tokens for the chat layer.

API for ``chat_service``
------------------------
Wrap the configured evaluator and call ``SafeEmotionEvaluator.evaluate``,
which returns ``SafeEvaluationOutcome`` (not bare ``EvaluationResult``):

- ``outcome.result`` — always a usable ``EvaluationResult`` (neutral on failure)
- ``outcome.failed`` — ``True`` when emotional assessment is unavailable
- ``outcome.reason_code`` — ``EvaluatorFailureReason`` when failed, else ``None``

When ``outcome.failed`` is true: do not mutate mood, do not write mood-change
journal rows, and emit the non-blocking "assessment unavailable" notice.
Otherwise apply ``outcome.result`` via the emotion engine as usual.

``asyncio.CancelledError`` is re-raised so task cancellation is not swallowed.
"""

from __future__ import annotations

import asyncio
import enum
import math
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Final

import httpx

from app.emotions.types import EmotionAxis
from app.evaluator.base import EmotionEvaluator, EvaluationInput, EvaluationResult
from app.evaluator.http_json import EvaluatorMappingError

NEUTRAL_PROVIDER: Final[str] = "none"


class EvaluatorFailureReason(enum.StrEnum):
    """Short user-safe reason codes for evaluator failure (no provider text)."""

    TIMEOUT = "timeout"
    HTTP_ERROR = "http_error"
    INVALID_PAYLOAD = "invalid_payload"
    UNEXPECTED = "unexpected"


@dataclass(frozen=True, slots=True)
class SafeEvaluationOutcome:
    """Safe evaluator call result for the chat layer.

    Attributes:
        result: Always a valid ``EvaluationResult``. On failure: empty
            ``deltas``, ``confidence=0.0``, ``raw=None``, ``provider="none"``.
        failed: ``True`` when the inner call failed or returned an invalid
            payload; ``False`` on success.
        reason_code: Machine-readable failure token when ``failed``, else
            ``None``. Never contains secrets or raw provider bodies.
    """

    result: EvaluationResult
    failed: bool = False
    reason_code: EvaluatorFailureReason | None = None


def neutral_evaluation_result() -> EvaluationResult:
    """Build the DECISIONS #5 no-op result (empty deltas, provider none)."""
    return EvaluationResult(
        deltas={},
        confidence=0.0,
        raw=None,
        provider=NEUTRAL_PROVIDER,
    )


def _is_finite_number(value: object) -> bool:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    return math.isfinite(float(value))


def _validate_result(result: object) -> EvaluationResult:
    """Ensure the inner return value is a usable ``EvaluationResult``.

    Raises ``EvaluatorMappingError`` (invalid_payload) on bad shape/ranges so
    the wrapper can convert it to a neutral outcome.
    """
    if not isinstance(result, EvaluationResult):
        raise EvaluatorMappingError("Evaluator returned a non-EvaluationResult value")
    if not _is_finite_number(result.confidence):
        raise EvaluatorMappingError("Evaluator confidence is not a finite number")
    confidence = float(result.confidence)
    if confidence < 0.0 or confidence > 1.0:
        raise EvaluatorMappingError("Evaluator confidence out of range")
    if not isinstance(result.deltas, Mapping):
        raise EvaluatorMappingError("Evaluator deltas must be a mapping")
    if not isinstance(result.provider, str) or not result.provider:
        raise EvaluatorMappingError("Evaluator provider must be a non-empty string")
    for key, value in result.deltas.items():
        if not isinstance(key, EmotionAxis):
            raise EvaluatorMappingError("Evaluator delta key is not an EmotionAxis")
        if not _is_finite_number(value):
            raise EvaluatorMappingError("Evaluator delta is not a finite number")
        delta = float(value)
        if delta < -1.0 or delta > 1.0:
            raise EvaluatorMappingError("Evaluator delta out of range")
    return result


def _classify_failure(exc: BaseException) -> EvaluatorFailureReason:
    """Map an exception to a short reason code without using provider text."""
    if isinstance(exc, (TimeoutError, asyncio.TimeoutError)):
        return EvaluatorFailureReason.TIMEOUT
    if isinstance(exc, httpx.TimeoutException):
        return EvaluatorFailureReason.TIMEOUT
    if isinstance(exc, httpx.HTTPStatusError):
        return EvaluatorFailureReason.HTTP_ERROR
    if isinstance(exc, httpx.HTTPError):
        return EvaluatorFailureReason.HTTP_ERROR
    if isinstance(exc, EvaluatorMappingError):
        message = str(exc).lower()
        if "timed out" in message:
            return EvaluatorFailureReason.TIMEOUT
        if "http error" in message or "status=" in message:
            return EvaluatorFailureReason.HTTP_ERROR
        return EvaluatorFailureReason.INVALID_PAYLOAD
    if isinstance(exc, (TypeError, ValueError)):
        return EvaluatorFailureReason.INVALID_PAYLOAD
    return EvaluatorFailureReason.UNEXPECTED


class SafeEmotionEvaluator:
    """Wraps any ``EmotionEvaluator`` and never raises to the chat layer.

    Optional ``timeout_sec`` applies an outer ``asyncio.wait_for`` around the
    inner ``evaluate`` call in addition to any HTTP client timeout.
    """

    def __init__(
        self,
        inner: EmotionEvaluator,
        *,
        timeout_sec: float | None = None,
    ) -> None:
        self._inner = inner
        self._timeout_sec = timeout_sec

    @property
    def inner(self) -> EmotionEvaluator:
        """The wrapped evaluator instance."""
        return self._inner

    @property
    def timeout_sec(self) -> float | None:
        """Optional outer timeout in seconds, or ``None`` if unset."""
        return self._timeout_sec

    def __repr__(self) -> str:
        return (
            f"SafeEmotionEvaluator(inner={self._inner!r}, "
            f"timeout_sec={self._timeout_sec!r})"
        )

    async def evaluate(self, input: EvaluationInput) -> SafeEvaluationOutcome:
        """Run the inner evaluator; return pass-through or neutral failure."""
        try:
            if self._timeout_sec is not None:
                raw_result = await asyncio.wait_for(
                    self._inner.evaluate(input),
                    timeout=self._timeout_sec,
                )
            else:
                raw_result = await self._inner.evaluate(input)
            result = _validate_result(raw_result)
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            return SafeEvaluationOutcome(
                result=neutral_evaluation_result(),
                failed=True,
                reason_code=_classify_failure(exc),
            )
        return SafeEvaluationOutcome(
            result=result,
            failed=False,
            reason_code=None,
        )


def wrap_evaluator(
    inner: EmotionEvaluator,
    *,
    timeout_sec: float | None = None,
) -> SafeEmotionEvaluator:
    """Return a ``SafeEmotionEvaluator`` around ``inner``."""
    return SafeEmotionEvaluator(inner, timeout_sec=timeout_sec)
