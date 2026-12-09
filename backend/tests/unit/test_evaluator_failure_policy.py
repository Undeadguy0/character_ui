"""Unit tests: SafeEmotionEvaluator failure policy (US4 / T035).

Covers the DECISIONS #5 safe wrapper in ``app.evaluator.fallback``:

- Failure → neutral ``EvaluationResult`` (empty deltas, confidence 0,
  ``raw=None``, ``provider="none"``) with ``failed=True`` and a short
  ``reason_code`` (no secrets / raw provider text).
- Success → pass-through with ``failed=False``, ``reason_code=None``.
- Invalid inner payloads are treated as failure (``invalid_payload``).
- ``asyncio.CancelledError`` is not swallowed.

ChatService already skips ``record_evaluation`` when ``outcome.failed``
(integration: ``test_evaluator_failure.py``); this file locks the wrapper
contract that makes that policy safe.
"""

from __future__ import annotations

import asyncio
from typing import Any

import httpx
import pytest
from app.emotions.types import EmotionAxis
from app.evaluator.base import EvaluationInput, EvaluationResult
from app.evaluator.fallback import (
    NEUTRAL_PROVIDER,
    EvaluatorFailureReason,
    SafeEmotionEvaluator,
    neutral_evaluation_result,
    wrap_evaluator,
)
from app.evaluator.http_json import EvaluatorMappingError

_SAMPLE_INPUT = EvaluationInput(
    text="привет",
    source="user_message",
    context=[],
    mood_snapshot=None,
)


def _assert_neutral_failure(
    outcome: Any,
    *,
    reason: EvaluatorFailureReason,
) -> None:
    """Assert SafeEvaluationOutcome is the DECISIONS #5 no-op failure."""
    assert outcome.failed is True
    assert outcome.reason_code is reason
    assert isinstance(outcome.reason_code, EvaluatorFailureReason)
    # Machine token only — never provider error bodies or secrets.
    assert str(outcome.reason_code) in {
        "timeout",
        "http_error",
        "invalid_payload",
        "unexpected",
    }
    result = outcome.result
    assert isinstance(result, EvaluationResult)
    assert dict(result.deltas) == {}
    assert result.confidence == pytest.approx(0.0)
    assert result.raw is None
    assert result.provider == NEUTRAL_PROVIDER
    assert result.provider == "none"


class _RaisingEvaluator:
    """Inner evaluator that always raises ``exc``."""

    def __init__(self, exc: BaseException) -> None:
        self._exc = exc

    async def evaluate(self, input: EvaluationInput) -> EvaluationResult:
        del input
        raise self._exc


class _ReturningEvaluator:
    """Inner evaluator that returns a fixed value (may be invalid)."""

    def __init__(self, value: object) -> None:
        self._value = value

    async def evaluate(self, input: EvaluationInput) -> EvaluationResult:
        del input
        return self._value  # type: ignore[return-value]


class _SlowEvaluator:
    """Inner evaluator that sleeps longer than the outer timeout."""

    async def evaluate(self, input: EvaluationInput) -> EvaluationResult:
        del input
        await asyncio.sleep(60.0)
        return EvaluationResult(
            deltas={EmotionAxis.JOY: 0.1},
            confidence=0.9,
            raw=None,
            provider="slow",
        )


def test_neutral_evaluation_result_shape() -> None:
    """Helper builds empty deltas / provider none / zero confidence."""
    result = neutral_evaluation_result()
    assert dict(result.deltas) == {}
    assert result.confidence == pytest.approx(0.0)
    assert result.raw is None
    assert result.provider == "none"


@pytest.mark.asyncio
async def test_success_passthrough_not_failed() -> None:
    """Valid inner result is returned unchanged with failed=False."""
    inner_result = EvaluationResult(
        deltas={EmotionAxis.JOY: 0.4, EmotionAxis.ANGER: -0.1},
        confidence=0.85,
        raw={"ok": True},
        provider="http_json",
    )
    safe = wrap_evaluator(_ReturningEvaluator(inner_result))

    outcome = await safe.evaluate(_SAMPLE_INPUT)

    assert outcome.failed is False
    assert outcome.reason_code is None
    assert outcome.result is inner_result
    assert outcome.result.deltas[EmotionAxis.JOY] == pytest.approx(0.4)
    assert outcome.result.provider == "http_json"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("exc", "reason"),
    [
        (TimeoutError("simulated timeout"), EvaluatorFailureReason.TIMEOUT),
        (
            httpx.TimeoutException("request timed out"),
            EvaluatorFailureReason.TIMEOUT,
        ),
        (
            httpx.ConnectError("connection refused"),
            EvaluatorFailureReason.HTTP_ERROR,
        ),
        (
            httpx.HTTPStatusError(
                "server error",
                request=httpx.Request("POST", "https://evaluator.test/v1"),
                response=httpx.Response(
                    500,
                    request=httpx.Request("POST", "https://evaluator.test/v1"),
                ),
            ),
            EvaluatorFailureReason.HTTP_ERROR,
        ),
        (
            EvaluatorMappingError("Response body is not valid JSON"),
            EvaluatorFailureReason.INVALID_PAYLOAD,
        ),
        (
            EvaluatorMappingError("Evaluator request timed out"),
            EvaluatorFailureReason.TIMEOUT,
        ),
        (
            EvaluatorMappingError("HTTP error status=502"),
            EvaluatorFailureReason.HTTP_ERROR,
        ),
        (ValueError("bad shape"), EvaluatorFailureReason.INVALID_PAYLOAD),
        (TypeError("not a mapping"), EvaluatorFailureReason.INVALID_PAYLOAD),
        (RuntimeError("simulated crash"), EvaluatorFailureReason.UNEXPECTED),
    ],
    ids=[
        "timeout_error",
        "httpx_timeout",
        "httpx_connect",
        "httpx_status",
        "mapping_invalid",
        "mapping_timeout_message",
        "mapping_http_message",
        "value_error",
        "type_error",
        "unexpected_runtime",
    ],
)
async def test_failure_yields_neutral_result_and_reason_code(
    exc: BaseException,
    reason: EvaluatorFailureReason,
) -> None:
    """Each classified exception → failed=True, neutral result, reason_code."""
    safe = SafeEmotionEvaluator(_RaisingEvaluator(exc))

    outcome = await safe.evaluate(_SAMPLE_INPUT)

    _assert_neutral_failure(outcome, reason=reason)
    # Exception text must not leak into the machine token.
    token = str(outcome.reason_code)
    assert "simulated" not in token
    assert "secret" not in token.lower()
    assert " " not in token


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "bad_result",
    [
        "not-a-result",
        EvaluationResult(
            deltas={EmotionAxis.JOY: 0.1},
            confidence=1.5,
            raw=None,
            provider="http_json",
        ),
        EvaluationResult(
            deltas={EmotionAxis.JOY: 2.0},
            confidence=0.5,
            raw=None,
            provider="http_json",
        ),
        EvaluationResult(
            deltas={EmotionAxis.JOY: 0.1},
            confidence=0.5,
            raw=None,
            provider="",
        ),
        EvaluationResult(
            deltas={"joy": 0.1},  # type: ignore[dict-item]
            confidence=0.5,
            raw=None,
            provider="http_json",
        ),
    ],
    ids=[
        "non_result",
        "confidence_oor",
        "delta_oor",
        "empty_provider",
        "non_axis_key",
    ],
)
async def test_invalid_inner_result_is_neutral_invalid_payload(
    bad_result: object,
) -> None:
    """Inner return that fails validation → invalid_payload + neutral."""
    safe = wrap_evaluator(_ReturningEvaluator(bad_result))

    outcome = await safe.evaluate(_SAMPLE_INPUT)

    _assert_neutral_failure(
        outcome,
        reason=EvaluatorFailureReason.INVALID_PAYLOAD,
    )


@pytest.mark.asyncio
async def test_outer_timeout_sec_yields_timeout_neutral() -> None:
    """``timeout_sec`` wait_for expiry maps to timeout + neutral result."""
    safe = wrap_evaluator(_SlowEvaluator(), timeout_sec=0.01)

    outcome = await safe.evaluate(_SAMPLE_INPUT)

    _assert_neutral_failure(outcome, reason=EvaluatorFailureReason.TIMEOUT)


@pytest.mark.asyncio
async def test_cancelled_error_is_reraised() -> None:
    """Task cancellation must not be converted into a neutral outcome."""
    safe = wrap_evaluator(_RaisingEvaluator(asyncio.CancelledError()))

    with pytest.raises(asyncio.CancelledError):
        await safe.evaluate(_SAMPLE_INPUT)


@pytest.mark.asyncio
async def test_failure_outcome_is_noop_for_mood_policy() -> None:
    """Neutral failure has no axis deltas — chat must not journal/mutate.

    Empty deltas + failed=True is the contract ChatService uses to skip
    ``MoodService.record_evaluation`` (no EmotionLog, MoodState untouched).
    """
    safe = wrap_evaluator(_RaisingEvaluator(RuntimeError("boom")))
    outcome = await safe.evaluate(_SAMPLE_INPUT)

    _assert_neutral_failure(outcome, reason=EvaluatorFailureReason.UNEXPECTED)
    assert not outcome.result.deltas
    assert outcome.failed is True
    # Applying empty deltas would be a no-op even if called; policy is skip.
    assert outcome.reason_code is not None
