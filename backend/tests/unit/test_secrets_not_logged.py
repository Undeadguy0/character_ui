"""Regression: evaluator/LLM credentials must never appear in logs or errors.

Covers Settings.safe_repr / __repr__, evaluator client __repr__, and
HttpJsonEvaluator error wrapping (T051).
"""

from __future__ import annotations

import httpx
import pytest
import respx
from app.config import Settings, mask_secret
from app.evaluator.base import EvaluationInput
from app.evaluator.fallback import SafeEmotionEvaluator
from app.evaluator.http_json import EvaluatorMappingError, HttpJsonEvaluator
from app.evaluator.systemone import JevSystemOneEvaluator
from pydantic import SecretStr

_OPENAI_SECRET = "sk-openai-test-secret-do-not-leak"
_EVAL_SECRET = "sk-eval-test-secret-do-not-leak"
_EVAL_URL = "https://evaluator.test.local/v1/score"


def test_mask_secret_and_settings_safe_repr_hide_both_keys() -> None:
    """safe_repr and __repr__ mask openai_api_key and evaluator_api_key."""
    settings = Settings(
        openai_api_key=SecretStr(_OPENAI_SECRET),
        evaluator_api_key=SecretStr(_EVAL_SECRET),
    )
    safe = settings.safe_repr()
    rendered = repr(settings)

    assert safe["openai_api_key"] == mask_secret(_OPENAI_SECRET)
    assert safe["evaluator_api_key"] == mask_secret(_EVAL_SECRET)
    assert _OPENAI_SECRET not in rendered
    assert _EVAL_SECRET not in rendered
    assert _OPENAI_SECRET not in str(safe)
    assert _EVAL_SECRET not in str(safe)


def test_evaluator_repr_masks_api_key() -> None:
    """Jev System One / HttpJson / Safe wrapper repr never include the raw key."""
    http_ev = HttpJsonEvaluator(url=_EVAL_URL, api_key=_EVAL_SECRET)
    jev = JevSystemOneEvaluator(url=_EVAL_URL, api_key=SecretStr(_EVAL_SECRET))
    safe = SafeEmotionEvaluator(jev)

    for obj in (http_ev, jev, safe):
        text = repr(obj)
        assert _EVAL_SECRET not in text
        assert mask_secret(_EVAL_SECRET) in text or "SafeEmotionEvaluator" in text


@pytest.mark.asyncio
@respx.mock
async def test_http_error_paths_do_not_leak_evaluator_key() -> None:
    """Status, transport, and generic failures sanitize or omit the API key."""
    cases: list[tuple[object, str]] = [
        (httpx.Response(401, text=f"unauthorized {_EVAL_SECRET}"), "status="),
        (httpx.ConnectError(f"refused {_EVAL_SECRET}"), "ConnectError"),
        (RuntimeError(f"upstream echoed {_EVAL_SECRET}"), "failed"),
    ]

    for mock_value, needle in cases:
        respx.post(_EVAL_URL).mock(
            return_value=mock_value if isinstance(mock_value, httpx.Response) else None,
            side_effect=None if isinstance(mock_value, httpx.Response) else mock_value,
        )
        evaluator = HttpJsonEvaluator(
            url=_EVAL_URL,
            api_key=_EVAL_SECRET,
            headers={"Authorization": "Bearer ${EVALUATOR_API_KEY}"},
        )
        try:
            with pytest.raises(EvaluatorMappingError) as exc_info:
                await evaluator.evaluate(
                    EvaluationInput(
                        text="привет",
                        source="user_message",
                        context=[],
                        mood_snapshot=None,
                    )
                )
            message = str(exc_info.value)
            assert _EVAL_SECRET not in message
            assert _EVAL_SECRET not in repr(exc_info.value)
            assert needle.lower() in message.lower()
        finally:
            await evaluator.aclose()


@pytest.mark.asyncio
@respx.mock
async def test_safe_evaluator_outcome_exposes_only_reason_code() -> None:
    """SafeEmotionEvaluator failure surface has no provider/secret text."""
    respx.post(_EVAL_URL).mock(
        side_effect=httpx.ConnectError(f"refused {_EVAL_SECRET}"),
    )
    inner = HttpJsonEvaluator(url=_EVAL_URL, api_key=_EVAL_SECRET)
    safe = SafeEmotionEvaluator(inner)
    try:
        outcome = await safe.evaluate(
            EvaluationInput(
                text="привет",
                source="user_message",
                context=[],
                mood_snapshot=None,
            )
        )
        assert outcome.failed is True
        assert outcome.reason_code is not None
        assert _EVAL_SECRET not in repr(outcome)
        assert _EVAL_SECRET not in str(outcome.reason_code)
        assert outcome.result.raw is None
    finally:
        await inner.aclose()
