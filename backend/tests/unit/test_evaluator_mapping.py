"""Unit tests for http_json evaluator response mapping (Feature 002 / T017).

Exercises the public mapper used by ``app.evaluator.http_json``:

- ``map_evaluator_response`` / ``map_evaluator_response_from_mapping``
- ``EvaluatorMappingError`` for malformed, non-numeric, or out-of-range payloads
- ``HttpJsonEvaluator.evaluate`` for secret-free error text (respx)
"""

from __future__ import annotations

from typing import Any

import httpx
import pytest
import respx
from app.emotions.types import EmotionAxis
from app.evaluator.base import EvaluationInput, EvaluationResult
from app.evaluator.http_json import (
    EvaluatorMappingError,
    HttpJsonEvaluator,
    map_evaluator_response,
    map_evaluator_response_from_mapping,
)
from app.schemas.evaluator import EvaluatorResponseMapping

# Placeholder only — never a real provider credential.
_TEST_EVALUATOR_SECRET = "sk-eval-test-secret-do-not-leak"
_EVALUATOR_URL = "https://evaluator.test.local/v1/evaluate"


def _identity_mapping(**overrides: Any) -> EvaluatorResponseMapping:
    """Build default identity mapping with optional field overrides."""
    return EvaluatorResponseMapping(**overrides)


def test_mapped_json_yields_expected_deltas_and_confidence() -> None:
    """Identity paths/map produce EvaluationResult with expected values."""
    mapping = _identity_mapping()
    payload = {
        "confidence": 0.9,
        "deltas": {
            "joy": 0.4,
            "anger": -0.2,
            "sadness": 0.0,
            "fear": 0.1,
            "interest": 0.3,
            "trust": -0.1,
        },
    }

    result = map_evaluator_response_from_mapping(payload, mapping)

    assert isinstance(result, EvaluationResult)
    assert result.confidence == pytest.approx(0.9)
    assert result.provider == "http_json"
    assert result.deltas[EmotionAxis.JOY] == pytest.approx(0.4)
    assert result.deltas[EmotionAxis.ANGER] == pytest.approx(-0.2)
    assert result.deltas[EmotionAxis.SADNESS] == pytest.approx(0.0)
    assert result.deltas[EmotionAxis.FEAR] == pytest.approx(0.1)
    assert result.deltas[EmotionAxis.INTEREST] == pytest.approx(0.3)
    assert result.deltas[EmotionAxis.TRUST] == pytest.approx(-0.1)


def test_nested_json_paths_are_resolved() -> None:
    """confidence_path / deltas_path support simple dotted JSON paths."""
    mapping = _identity_mapping(
        confidence_path="result.score",
        deltas_path="data.deltas",
    )
    payload = {
        "result": {"score": 0.8},
        "data": {"deltas": {"joy": 0.25, "interest": 0.5}},
    }

    result = map_evaluator_response_from_mapping(payload, mapping, provider="custom")

    assert result.confidence == pytest.approx(0.8)
    assert result.provider == "custom"
    assert result.deltas[EmotionAxis.JOY] == pytest.approx(0.25)
    assert result.deltas[EmotionAxis.INTEREST] == pytest.approx(0.5)
    assert EmotionAxis.ANGER not in result.deltas


def test_axis_map_and_delta_scale_are_applied() -> None:
    """Provider axis names are remapped; deltas are multiplied by delta_scale."""
    mapping = _identity_mapping(
        delta_scale=0.01,
        axis_map={
            "happiness": "joy",
            "curiosity": "interest",
            "rage": "anger",
        },
    )
    payload = {
        "confidence": 0.75,
        "deltas": {
            "happiness": 40.0,
            "curiosity": -20.0,
            "rage": 10.0,
        },
    }

    result = map_evaluator_response_from_mapping(payload, mapping)

    assert result.confidence == pytest.approx(0.75)
    assert result.deltas[EmotionAxis.JOY] == pytest.approx(0.4)
    assert result.deltas[EmotionAxis.INTEREST] == pytest.approx(-0.2)
    assert result.deltas[EmotionAxis.ANGER] == pytest.approx(0.1)
    assert set(result.deltas) == {
        EmotionAxis.JOY,
        EmotionAxis.INTEREST,
        EmotionAxis.ANGER,
    }


def test_unknown_axes_are_ignored() -> None:
    """Provider axes absent from axis_map do not appear in deltas."""
    mapping = _identity_mapping()
    payload = {
        "confidence": 0.6,
        "deltas": {
            "joy": 0.2,
            "surprise": 0.9,
            "disgust": -0.5,
            "unknown_axis": 1.0,
        },
    }

    result = map_evaluator_response_from_mapping(payload, mapping)

    assert set(result.deltas) == {EmotionAxis.JOY}
    assert result.deltas[EmotionAxis.JOY] == pytest.approx(0.2)


def test_non_numeric_confidence_raises() -> None:
    """Non-numeric confidence at the configured path raises EvaluatorMappingError."""
    mapping = _identity_mapping()
    payload = {"confidence": "high", "deltas": {"joy": 0.1}}

    with pytest.raises(EvaluatorMappingError):
        map_evaluator_response_from_mapping(payload, mapping)


def test_non_numeric_delta_raises() -> None:
    """Non-numeric delta values raise EvaluatorMappingError."""
    mapping = _identity_mapping()
    payload = {"confidence": 0.7, "deltas": {"joy": "up"}}

    with pytest.raises(EvaluatorMappingError):
        map_evaluator_response_from_mapping(payload, mapping)


def test_out_of_range_confidence_raises() -> None:
    """Confidence outside [0, 1] raises EvaluatorMappingError."""
    mapping = _identity_mapping()
    payload = {"confidence": 1.5, "deltas": {"joy": 0.1}}

    with pytest.raises(EvaluatorMappingError):
        map_evaluator_response_from_mapping(payload, mapping)


def test_out_of_range_delta_raises() -> None:
    """Deltas outside [-1, 1] after scale raise EvaluatorMappingError."""
    mapping = _identity_mapping(delta_scale=1.0)
    payload = {"confidence": 0.5, "deltas": {"joy": 2.0}}

    with pytest.raises(EvaluatorMappingError):
        map_evaluator_response_from_mapping(payload, mapping)


def test_out_of_range_delta_after_scale_raises() -> None:
    """delta_scale that pushes a value past [-1, 1] raises EvaluatorMappingError."""
    mapping = _identity_mapping(delta_scale=10.0)
    payload = {"confidence": 0.5, "deltas": {"joy": 0.2}}

    with pytest.raises(EvaluatorMappingError):
        map_evaluator_response_from_mapping(payload, mapping)


def test_missing_confidence_path_raises() -> None:
    """Absent confidence_path raises EvaluatorMappingError."""
    mapping = _identity_mapping(confidence_path="result.confidence")
    payload = {"deltas": {"joy": 0.1}}

    with pytest.raises(EvaluatorMappingError):
        map_evaluator_response_from_mapping(payload, mapping)


def test_missing_or_non_object_deltas_raises() -> None:
    """Missing deltas path or a non-object deltas value raises."""
    mapping = _identity_mapping()

    with pytest.raises(EvaluatorMappingError):
        map_evaluator_response_from_mapping({"confidence": 0.5}, mapping)

    with pytest.raises(EvaluatorMappingError):
        map_evaluator_response_from_mapping(
            {"confidence": 0.5, "deltas": [0.1, 0.2]},
            mapping,
        )


def test_map_evaluator_response_keyword_api() -> None:
    """Keyword form of map_evaluator_response applies the same mapping rules."""
    result = map_evaluator_response(
        {"confidence": 0.55, "deltas": {"happiness": 50.0, "noise": 1.0}},
        confidence_path="confidence",
        deltas_path="deltas",
        delta_scale=0.01,
        axis_map={"happiness": "joy"},
        provider="http_json",
    )
    assert result.confidence == pytest.approx(0.55)
    assert set(result.deltas) == {EmotionAxis.JOY}
    assert result.deltas[EmotionAxis.JOY] == pytest.approx(0.5)


@pytest.mark.asyncio
@respx.mock
async def test_http_evaluate_mapping_error_hides_api_key() -> None:
    """Invalid mapped response must not leak the evaluator API key in errors."""
    respx.post(_EVALUATOR_URL).mock(
        return_value=httpx.Response(
            200,
            json={
                "confidence": "invalid",
                "deltas": {"joy": 0.1},
                "echo": f"Bearer {_TEST_EVALUATOR_SECRET}",
            },
        )
    )
    evaluator = HttpJsonEvaluator(
        url=_EVALUATOR_URL,
        api_key=_TEST_EVALUATOR_SECRET,
        headers={"Authorization": "Bearer ${EVALUATOR_API_KEY}"},
        mapping=_identity_mapping(),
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
        assert _TEST_EVALUATOR_SECRET not in message
        assert _TEST_EVALUATOR_SECRET not in repr(exc_info.value)
        assert _TEST_EVALUATOR_SECRET not in repr(evaluator)
    finally:
        await evaluator.aclose()
