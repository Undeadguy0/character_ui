"""Unit: Jev System One evaluator (Feature 007 / US1).

Covers request shaping, ``score``/``noul`` mapping, confidence aggregation,
unknown-axis handling, invalid payloads, and secret hygiene.
"""

from __future__ import annotations

import json
from typing import Any

import httpx
import pytest
import respx
from app.config import Settings, mask_secret
from app.emotions.types import EmotionAxis
from app.evaluator.base import EvaluationInput
from app.evaluator.fallback import SafeEmotionEvaluator
from app.evaluator.http_json import EvaluatorMappingError
from app.evaluator.systemone import (
    DEFAULT_MODEL,
    JevSystemOneEvaluator,
    build_request_body,
    map_answers,
)
from pydantic import SecretStr

SECRET = "sk-systemone-test-secret-do-not-leak"
URL = "https://opencode.test.local/inference/go/systemone/v1/systemone"


def make_input(
    *,
    text: str = "Я так рад тебя видеть!",
    context: tuple[str, ...] = (),
) -> EvaluationInput:
    """Build a representative evaluation input."""
    return EvaluationInput(
        text=text,
        source="user_message",
        context=context,
        mood_snapshot={axis: 0.5 for axis in EmotionAxis},
    )


def score_answer(score: float, confidence: float = 0.9) -> dict[str, Any]:
    """Build a System One ``score`` answer."""
    return {
        "type": "score",
        "score": score,
        "confidence": confidence,
        "legend": {"0": "strongly lower", "4": "strongly higher"},
        "probabilities": {"0": 0.0, "4": 1.0},
    }


def test_request_body_has_model_state_and_six_questions() -> None:
    """The request carries the configured model, a state, and 6 score questions."""
    body = build_request_body(make_input(text="Привет"), model=DEFAULT_MODEL)

    assert body["model"] == DEFAULT_MODEL
    assert isinstance(body["state"], str) and "Привет" in body["state"]
    assert "<message>" in body["state"]

    questions = body["questions"]
    assert set(questions) == {
        "joy",
        "anger",
        "sadness",
        "fear",
        "interest",
        "trust",
    }
    for question in questions.values():
        assert question["type"] == "score"
        assert len(question["criteria"]) == 5
        assert question["instructions"]


def test_state_isolates_message_from_context_and_mood() -> None:
    """State separates the scored message from background context and mood."""
    body = build_request_body(
        make_input(text="Текст", context=("первая строка", "вторая строка"))
    )
    state = body["state"]

    assert "<message>" in state and "Текст" in state
    assert "<background>\n" in state
    assert "первая строка" in state
    assert "вторая строка" in state
    assert "Score ONLY the content inside <message>" in state
    assert "current_mood" in state
    assert "joy=0.500" in state


def test_state_without_context_has_no_background_block() -> None:
    """No history means no background block, just the isolated message."""
    state = build_request_body(make_input(text="Текст"))["state"]
    assert "<background>\n" not in state


def test_message_precedes_background_in_state() -> None:
    """The scored message comes before background so recency favors it."""
    state = build_request_body(make_input(text="Текст", context=("старая строка",)))[
        "state"
    ]
    assert state.index("<message>") < state.index("<background>")


def test_score_maps_to_signed_delta() -> None:
    """A 5-step score maps linearly onto [-1, 1]."""
    result = map_answers(
        {
            "model": DEFAULT_MODEL,
            "answers": {
                "joy": score_answer(4, confidence=0.8),
                "anger": score_answer(0, confidence=0.6),
                "sadness": score_answer(2, confidence=1.0),
            },
        }
    )

    assert result.deltas[EmotionAxis.JOY] == pytest.approx(1.0)
    assert result.deltas[EmotionAxis.ANGER] == pytest.approx(-1.0)
    assert result.deltas[EmotionAxis.SADNESS] == pytest.approx(0.0)
    assert set(result.deltas) == {
        EmotionAxis.JOY,
        EmotionAxis.ANGER,
        EmotionAxis.SADNESS,
    }


def test_confidence_is_mean_of_answered_axes() -> None:
    """Overall confidence is the arithmetic mean over answered axes."""
    result = map_answers(
        {
            "answers": {
                "joy": score_answer(3, confidence=0.9),
                "anger": score_answer(3, confidence=0.5),
                "trust": score_answer(3, confidence=1.0),
            }
        }
    )

    assert result.confidence == pytest.approx((0.9 + 0.5 + 1.0) / 3)


def test_noul_maps_to_delta_and_uses_magnitude_as_confidence() -> None:
    """``noul`` 0..1 becomes a signed delta with |delta| as confidence."""
    result = map_answers(
        {
            "answers": {
                "joy": {"type": "noul", "noul": 0.98},
                "trust": {"type": "noul", "noul": 0.5},
            }
        }
    )

    assert result.deltas[EmotionAxis.JOY] == pytest.approx(0.96)
    assert result.deltas[EmotionAxis.TRUST] == pytest.approx(0.0)
    assert result.confidence == pytest.approx((0.96 + 0.0) / 2)


def test_provider_is_jev() -> None:
    """The provider identity stays ``jev`` for compatibility with logs/DB."""
    result = map_answers({"answers": {"joy": score_answer(4)}})
    assert result.provider == "jev"


def test_unknown_axes_are_ignored() -> None:
    """Axes outside the six known ones do not fail the evaluation."""
    result = map_answers(
        {
            "answers": {
                "joy": score_answer(4),
                "curiosity": score_answer(4),
            }
        }
    )

    assert set(result.deltas) == {EmotionAxis.JOY}


def test_missing_axes_mean_no_change() -> None:
    """Omitted axes simply do not contribute deltas."""
    result = map_answers({"answers": {"joy": score_answer(4)}})
    assert set(result.deltas) == {EmotionAxis.JOY}
    assert not any(axis is EmotionAxis.TRUST for axis in result.deltas)


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"answers": {}},
        {"answers": {"joy": {"type": "score"}}},
        {"answers": {"joy": {"type": "score", "score": "high"}}},
        {"answers": {"joy": {"type": "score", "score": 99}}},
        {"answers": {"joy": {"type": "mystery", "value": 1}}},
        {"answers": {"joy": {"type": "noul", "noul": 1.5}}},
    ],
)
def test_invalid_payloads_raise_mapping_error(payload: dict[str, Any]) -> None:
    """Malformed or out-of-range answers raise ``EvaluatorMappingError``."""
    with pytest.raises(EvaluatorMappingError):
        map_answers(payload)


def test_non_object_payload_raises() -> None:
    """A non-object response is invalid."""
    with pytest.raises(EvaluatorMappingError):
        map_answers(["not", "an", "object"])


@pytest.mark.asyncio
@respx.mock
async def test_evaluate_posts_and_maps_without_session_header() -> None:
    """The evaluator posts the System One body and omits x-opencode-session."""
    route = respx.post(URL).mock(
        return_value=httpx.Response(
            200,
            json={
                "model": DEFAULT_MODEL,
                "answers": {"joy": score_answer(4, confidence=0.9)},
            },
        )
    )
    evaluator = JevSystemOneEvaluator(
        url=URL,
        api_key=SecretStr(SECRET),
        model=DEFAULT_MODEL,
    )

    result = await evaluator.evaluate(make_input())
    await evaluator.aclose()

    assert result.deltas[EmotionAxis.JOY] == pytest.approx(1.0)
    assert route.called
    request = route.calls[0].request
    assert request.headers["Authorization"] == f"Bearer {SECRET}"
    assert "x-opencode-session" not in request.headers

    body = json.loads(request.content)
    assert body["model"] == DEFAULT_MODEL
    assert set(body["questions"]) == {
        "joy",
        "anger",
        "sadness",
        "fear",
        "interest",
        "trust",
    }


@pytest.mark.asyncio
@respx.mock
async def test_http_error_is_wrapped_without_secret() -> None:
    """A 401 surfaces a status-only mapping error, never the API key."""
    respx.post(URL).mock(return_value=httpx.Response(401, text=f"bad key {SECRET}"))
    evaluator = JevSystemOneEvaluator(url=URL, api_key=SecretStr(SECRET))

    with pytest.raises(EvaluatorMappingError) as exc_info:
        await evaluator.evaluate(make_input())
    await evaluator.aclose()

    assert "status=401" in str(exc_info.value)
    assert SECRET not in str(exc_info.value)


@pytest.mark.asyncio
@respx.mock
async def test_timeout_is_wrapped_as_timeout() -> None:
    """A transport timeout is reported as a timeout, not a payload error."""
    respx.post(URL).mock(side_effect=httpx.ConnectTimeout("timed out"))
    evaluator = JevSystemOneEvaluator(url=URL, api_key=SecretStr(SECRET))

    with pytest.raises(EvaluatorMappingError) as exc_info:
        await evaluator.evaluate(make_input())
    await evaluator.aclose()

    assert "timed out" in str(exc_info.value).lower()


@pytest.mark.asyncio
@respx.mock
async def test_safe_wrapper_degrades_to_neutral_on_failure() -> None:
    """A failing System One call yields a neutral, non-blocking outcome."""
    respx.post(URL).mock(return_value=httpx.Response(500))
    evaluator = JevSystemOneEvaluator(url=URL, api_key=SecretStr(SECRET))
    safe = SafeEmotionEvaluator(evaluator)

    outcome = await safe.evaluate(make_input())
    await evaluator.aclose()

    assert outcome.failed is True
    assert outcome.reason_code == "http_error"
    assert outcome.result.deltas == {}
    assert outcome.result.confidence == 0.0


def test_repr_masks_api_key_and_settings_expose_model() -> None:
    """``repr`` hides the key; Settings reports the model safely."""
    evaluator = JevSystemOneEvaluator(
        url=URL, api_key=SecretStr(SECRET), model=DEFAULT_MODEL
    )
    assert SECRET not in repr(evaluator)
    assert mask_secret(SECRET) in repr(evaluator)
    assert DEFAULT_MODEL in repr(evaluator)

    settings = Settings(
        evaluator_api_key=SecretStr(SECRET),
        evaluator_model="jev-1.13-free",
    )
    safe = settings.safe_repr()
    assert safe["evaluator_model"] == "jev-1.13-free"
    assert safe["evaluator_api_key"] == mask_secret(SECRET)
    assert SECRET not in str(safe)


def test_from_settings_uses_configured_url_model_and_key() -> None:
    """Factory wiring reads url/model/timeout/key from Settings."""
    settings = Settings(
        evaluator_url=URL,
        evaluator_model="jev-1.13-free",
        evaluator_timeout_sec=3.5,
        evaluator_api_key=SecretStr(SECRET),
    )
    evaluator = JevSystemOneEvaluator.from_settings(settings)

    assert evaluator.url == URL
    assert evaluator.model == "jev-1.13-free"
    assert "3.5" in repr(evaluator)
    assert SECRET not in repr(evaluator)
