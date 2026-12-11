"""Jev System One emotion evaluator (OpenCode Go decision endpoint).

This is the ``kind=jev`` implementation. It speaks the System One protocol
(``POST /systemone`` with ``model``/``state``/``questions``) and maps the
per-axis answers back onto the internal ``EvaluationResult`` contract
(deltas in ``[-1, 1]`` plus a single confidence in ``[0, 1]``).

Design notes (see ``specs/007-jev-systemone-evaluator/spec.md``):

- one ``score`` question per emotion axis with a 5-step rubric, which yields a
  signed delta: ``delta = score / (len(criteria) - 1) * 2 - 1``;
- only axes present in the response contribute; missing axes mean "no change";
- confidence is the arithmetic mean of the answered axes' confidences;
- ``noul`` answers (when a model returns them anyway) map as
  ``delta = 2 * noul - 1`` with ``confidence = abs(2 * noul - 1)``;
- unknown axes in the response are ignored, malformed values raise
  ``EvaluatorMappingError`` so the safe wrapper degrades to neutral;
- the ``x-opencode-session`` header is not sent: decision endpoints require it.

Secrets never appear in ``repr``, logs, or exception text.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from typing import Any, Final

import httpx
from pydantic import SecretStr

from app.config import Settings, mask_secret
from app.emotions.types import EmotionAxis
from app.evaluator.base import EvaluationInput, EvaluationResult
from app.evaluator.http_json import EvaluatorMappingError

PROVIDER_NAME: Final[str] = "jev"
DEFAULT_MODEL: Final[str] = "jev-1.14"
DEFAULT_TIMEOUT_SEC: Final[float] = 8.0

# 5-step rubric keeps the request small while still giving a signed delta.
_SCORE_CRITERIA: Final[list[str]] = [
    "strongly lower",
    "lower",
    "neutral",
    "higher",
    "strongly higher",
]

_AXIS_QUESTIONS: Final[dict[str, str]] = {
    "joy": "How much joy does the assessed text express or elicit?",
    "anger": "How much anger does the assessed text express or elicit?",
    "sadness": "How much sadness does the assessed text express or elicit?",
    "fear": "How much fear does the assessed text express or elicit?",
    "interest": "How much interest does the assessed text express or elicit?",
    "trust": "How much trust does the assessed text express or elicit?",
}

_DELTA_LOW: Final[float] = -1.0
_DELTA_HIGH: Final[float] = 1.0
_CONFIDENCE_LOW: Final[float] = 0.0
_CONFIDENCE_HIGH: Final[float] = 1.0


def _build_state(input: EvaluationInput) -> str:
    """Compose a deterministic ``state`` string from the evaluation input.

    The message under evaluation is isolated inside ``<message>`` and any
    surrounding history inside ``<background>``. The instruction tells the
    model to score only the message: without this separation a long emotional
    history bleeds into the current turn (e.g. an earlier "I'm scared" makes a
    happy message look fearful).
    """
    lines = [
        "Score ONLY the content inside <message>. The <background> block is "
        "context and must not be scored.",
        f"<message>\n{input.text}\n</message>",
    ]
    background = [str(item) for item in input.context if str(item).strip()]
    if background:
        lines.append("<background>\n" + "\n".join(background) + "\n</background>")
    if input.mood_snapshot:
        mood = ", ".join(
            f"{axis.value}={float(value):.3f}"
            for axis, value in sorted(
                input.mood_snapshot.items(), key=lambda item: item[0].value
            )
        )
        if mood:
            lines.append(f"current_mood: {mood}")
    lines.append(f"source: {input.source}")
    return "\n".join(lines)


def build_request_body(
    input: EvaluationInput,
    *,
    model: str = DEFAULT_MODEL,
) -> dict[str, Any]:
    """Build the System One request body for the six emotion axes."""
    questions = {
        axis: {
            "type": "score",
            "instructions": instructions,
            "criteria": list(_SCORE_CRITERIA),
        }
        for axis, instructions in _AXIS_QUESTIONS.items()
    }
    return {
        "model": model,
        "state": _build_state(input),
        "questions": questions,
    }


def _require_number(value: object, *, label: str) -> float:
    """Return a finite float or raise ``EvaluatorMappingError``."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise EvaluatorMappingError(f"{label} must be a number")
    number = float(value)
    if not math.isfinite(number):
        raise EvaluatorMappingError(f"{label} must be a finite number")
    return number


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def map_answers(
    payload: object,
    *,
    provider: str = PROVIDER_NAME,
) -> EvaluationResult:
    """Map a System One ``answers`` payload to an ``EvaluationResult``.

    Raises ``EvaluatorMappingError`` on malformed payloads so failures degrade
    to a neutral result through the safe wrapper instead of mutating mood.
    """
    if not isinstance(payload, Mapping):
        raise EvaluatorMappingError("Evaluator response must be a JSON object")

    raw_answers = payload.get("answers")
    if raw_answers is None:
        # Some gateways nest the payload under ``data``; fail clearly otherwise.
        data = payload.get("data")
        raw_answers = data.get("answers") if isinstance(data, Mapping) else None
    if not isinstance(raw_answers, Mapping):
        raise EvaluatorMappingError("Evaluator response has no answers object")

    deltas: dict[EmotionAxis, float] = {}
    confidences: list[float] = []

    for raw_axis, raw_answer in raw_answers.items():
        axis_name = str(raw_axis)
        try:
            axis = EmotionAxis(axis_name)
        except ValueError:
            # Unknown axes are ignored, not fatal.
            continue
        if not isinstance(raw_answer, Mapping):
            raise EvaluatorMappingError(f"answer[{axis_name}] must be an object")

        answer_type = raw_answer.get("type")
        if answer_type == "score":
            score = _require_number(
                raw_answer.get("score"), label=f"answer[{axis_name}].score"
            )
            delta = score / (len(_SCORE_CRITERIA) - 1) * 2 - 1
            confidence = _require_number(
                raw_answer.get("confidence", 1.0),
                label=f"answer[{axis_name}].confidence",
            )
        elif answer_type == "noul":
            noul = _require_number(
                raw_answer.get("noul"), label=f"answer[{axis_name}].noul"
            )
            if not (_CONFIDENCE_LOW <= noul <= _CONFIDENCE_HIGH):
                raise EvaluatorMappingError(
                    f"answer[{axis_name}].noul out of range: {noul}"
                )
            delta = 2 * noul - 1
            confidence = abs(delta)
        else:
            raise EvaluatorMappingError(
                f"answer[{axis_name}] has unsupported type: {answer_type!r}"
            )

        if not (_DELTA_LOW <= delta <= _DELTA_HIGH):
            raise EvaluatorMappingError(
                f"answer[{axis_name}] produced out-of-range delta: {delta}"
            )
        if not (_CONFIDENCE_LOW <= confidence <= _CONFIDENCE_HIGH):
            raise EvaluatorMappingError(
                f"answer[{axis_name}].confidence out of range: {confidence}"
            )

        deltas[axis] = _clamp(delta, _DELTA_LOW, _DELTA_HIGH)
        confidences.append(_clamp(confidence, _CONFIDENCE_LOW, _CONFIDENCE_HIGH))

    if not deltas:
        raise EvaluatorMappingError("Evaluator returned no usable emotion axes")

    confidence = sum(confidences) / len(confidences)
    raw = {
        "model": payload.get("model"),
        "answers": {
            str(axis_name): dict(answer)
            for axis_name, answer in raw_answers.items()
            if isinstance(answer, Mapping)
        },
    }
    return EvaluationResult(
        deltas=deltas,
        confidence=_clamp(confidence, _CONFIDENCE_LOW, _CONFIDENCE_HIGH),
        raw=raw,
        provider=provider,
    )


class JevSystemOneEvaluator:
    """Emotion evaluator backed by the Jev System One decision endpoint."""

    def __init__(
        self,
        *,
        url: str,
        api_key: SecretStr | str = "",
        model: str = DEFAULT_MODEL,
        timeout_sec: float = DEFAULT_TIMEOUT_SEC,
        provider: str = PROVIDER_NAME,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self._url = url
        self._api_key = (
            api_key.get_secret_value() if isinstance(api_key, SecretStr) else api_key
        )
        self._model = model
        self._timeout_sec = timeout_sec
        self._provider = provider
        self._owns_client = client is None
        self._client = client or httpx.AsyncClient(timeout=timeout_sec)

    @classmethod
    def from_settings(
        cls,
        settings: Settings,
        *,
        client: httpx.AsyncClient | None = None,
    ) -> JevSystemOneEvaluator:
        """Build from Settings (``evaluator_url``/key/model/timeout)."""
        return cls(
            url=settings.evaluator_url,
            api_key=settings.evaluator_api_key,
            model=settings.evaluator_model,
            timeout_sec=settings.evaluator_timeout_sec,
            client=client,
        )

    @property
    def provider(self) -> str:
        """Evaluator identity string returned in ``EvaluationResult.provider``."""
        return self._provider

    @property
    def url(self) -> str:
        """Configured System One endpoint URL."""
        return self._url

    @property
    def model(self) -> str:
        """Configured System One model name."""
        return self._model

    def __repr__(self) -> str:
        return (
            f"JevSystemOneEvaluator(url={self._url!r}, model={self._model!r}, "
            f"timeout_sec={self._timeout_sec!r}, "
            f"api_key={mask_secret(self._api_key)!r})"
        )

    def _sanitize(self, text: str) -> str:
        if not self._api_key:
            return text
        return text.replace(self._api_key, mask_secret(self._api_key))

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"
        return headers

    def _wrap_http_error(self, exc: BaseException) -> EvaluatorMappingError:
        if isinstance(exc, EvaluatorMappingError):
            return EvaluatorMappingError(self._sanitize(str(exc)))
        if isinstance(exc, httpx.HTTPStatusError):
            return EvaluatorMappingError(
                f"Evaluator HTTP error: status={exc.response.status_code}"
            )
        if isinstance(exc, httpx.TimeoutException):
            return EvaluatorMappingError("Evaluator request timed out")
        if isinstance(exc, httpx.HTTPError):
            return EvaluatorMappingError(
                f"Evaluator request failed: {type(exc).__name__}"
            )
        safe = self._sanitize(str(exc)) if str(exc) else type(exc).__name__
        return EvaluatorMappingError(f"Evaluator request failed: {safe}")

    async def evaluate(self, input: EvaluationInput) -> EvaluationResult:
        """POST the System One body and map the answers to deltas + confidence."""
        body = build_request_body(input, model=self._model)
        try:
            response = await self._client.post(
                self._url,
                json=body,
                headers=self._headers(),
                timeout=self._timeout_sec,
            )
            response.raise_for_status()
            try:
                payload: object = response.json()
            except ValueError as exc:
                raise EvaluatorMappingError(
                    "Evaluator response is not valid JSON"
                ) from exc
            return map_answers(payload, provider=self._provider)
        except EvaluatorMappingError:
            raise
        except Exception as exc:
            raise self._wrap_http_error(exc) from None

    async def aclose(self) -> None:
        """Close the underlying client when this instance owns it."""
        if self._owns_client:
            await self._client.aclose()


def build_jev_systemone_evaluator(
    *,
    url: str,
    api_key: SecretStr | str = "",
    model: str = DEFAULT_MODEL,
    timeout_sec: float = DEFAULT_TIMEOUT_SEC,
    client: httpx.AsyncClient | None = None,
) -> JevSystemOneEvaluator:
    """Compose a System One evaluator wired to url / key / model / timeout."""
    return JevSystemOneEvaluator(
        url=url,
        api_key=api_key,
        model=model,
        timeout_sec=timeout_sec,
        client=client,
    )


__all__ = [
    "DEFAULT_MODEL",
    "JevSystemOneEvaluator",
    "PROVIDER_NAME",
    "build_jev_systemone_evaluator",
    "build_request_body",
    "map_answers",
]
