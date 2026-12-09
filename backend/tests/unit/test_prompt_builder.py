"""Unit tests for 3-layer prompt assembly (Feature 002 / T024).

Asserts ``app.services.prompt_builder.build_reply_messages`` (T026) returns an
OpenAI-style message list with three separate blocks:

1. stable persona (system)
2. current mood with Russian axis labels (system, distinct from persona)
3. conversation history (+ current user turn)

The mood block must reflect the supplied six-axis vector. Collection/import
fails until T026 lands ``backend/app/services/prompt_builder.py``.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

import pytest
from app.emotions.types import EmotionAxis, EmotionVector
from app.services.prompt_builder import build_reply_messages

# ТЗ §2 / design content.json short Russian labels for the six axes.
_AXIS_LABEL_RU: Mapping[EmotionAxis, str] = {
    EmotionAxis.JOY: "радость",
    EmotionAxis.ANGER: "гнев",
    EmotionAxis.SADNESS: "грусть",
    EmotionAxis.FEAR: "страх",
    EmotionAxis.INTEREST: "интерес",
    EmotionAxis.TRUST: "доверие",
}

_PERSONA = "Ты — тестовый персонаж со стабильными чертами. UNIQUE_PERSONA_MARKER_7f3a."

_MOOD: dict[EmotionAxis, float] = {
    EmotionAxis.JOY: 0.82,
    EmotionAxis.ANGER: 0.11,
    EmotionAxis.SADNESS: 0.23,
    EmotionAxis.FEAR: 0.04,
    EmotionAxis.INTEREST: 0.91,
    EmotionAxis.TRUST: 0.67,
}

_HISTORY: list[dict[str, str]] = [
    {"role": "user", "content": "Привет, как дела?"},
    {"role": "character", "content": "Хорошо, спасибо!"},
]

_USER_MESSAGE = "Мне сегодня очень радостно!"


def _build(
    *,
    persona: str = _PERSONA,
    mood: EmotionVector | None = None,
    history: Sequence[Mapping[str, str]] | None = None,
    user_message: str = _USER_MESSAGE,
) -> list[dict[str, str]]:
    """Call the T026 builder with keyword args (pure, deterministic)."""
    return build_reply_messages(
        history=list(history if history is not None else _HISTORY),
        user_message=user_message,
        persona=persona,
        mood=mood if mood is not None else _MOOD,
    )


def _system_messages(messages: Sequence[Mapping[str, str]]) -> list[Mapping[str, str]]:
    return [m for m in messages if m["role"] == "system"]


def _persona_message(messages: Sequence[Mapping[str, str]]) -> Mapping[str, str]:
    marker = "UNIQUE_PERSONA_MARKER_7f3a"
    matches = [m for m in _system_messages(messages) if marker in m["content"]]
    assert len(matches) == 1, "persona must be exactly one system message"
    return matches[0]


def _mood_message(messages: Sequence[Mapping[str, str]]) -> Mapping[str, str]:
    """Mood block: system message with Russian joy label, not the persona."""
    persona = _persona_message(messages)
    joy_label = _AXIS_LABEL_RU[EmotionAxis.JOY]
    matches = [
        m
        for m in _system_messages(messages)
        if m is not persona and joy_label in m["content"]
    ]
    assert len(matches) == 1, "mood must be its own system message"
    return matches[0]


def test_build_reply_messages_has_three_separate_blocks() -> None:
    """Assembled prompt has distinct persona, mood, and history layers."""
    messages = _build()

    assert isinstance(messages, list)
    assert all(isinstance(m, dict) for m in messages)
    assert all("role" in m and "content" in m for m in messages)

    persona_msg = _persona_message(messages)
    mood_msg = _mood_message(messages)
    assert persona_msg is not mood_msg
    assert persona_msg["content"] != mood_msg["content"]
    assert "UNIQUE_PERSONA_MARKER_7f3a" in persona_msg["content"]
    assert "UNIQUE_PERSONA_MARKER_7f3a" not in mood_msg["content"]

    # History turns + current user message are non-system conversation blocks.
    non_system = [m for m in messages if m["role"] != "system"]
    assert len(non_system) >= 3
    assert non_system[0]["role"] == "user"
    assert non_system[0]["content"] == "Привет, как дела?"
    assert non_system[1]["role"] == "assistant"
    assert non_system[1]["content"] == "Хорошо, спасибо!"
    assert non_system[-1]["role"] == "user"
    assert non_system[-1]["content"] == _USER_MESSAGE


def test_mood_block_uses_russian_labels_for_six_axes() -> None:
    """Mood block includes short Russian labels for all six ТЗ axes."""
    mood_content = _mood_message(_build())["content"]

    for axis, label in _AXIS_LABEL_RU.items():
        assert label in mood_content, f"missing RU label for {axis.value}"


def test_mood_block_reflects_supplied_vector_values() -> None:
    """Mood block text includes the numeric values from the supplied vector."""
    mood_content = _mood_message(_build(mood=_MOOD))["content"]

    for axis, value in _MOOD.items():
        assert str(value) in mood_content, (
            f"mood block must include {axis.value}={value}; got:\n{mood_content}"
        )


def test_mood_block_changes_when_vector_changes() -> None:
    """Different mood vectors produce different mood-block content."""
    high_joy = dict(_MOOD)
    high_joy[EmotionAxis.JOY] = 0.95
    low_joy = dict(_MOOD)
    low_joy[EmotionAxis.JOY] = 0.05

    high_content = _mood_message(_build(mood=high_joy))["content"]
    low_content = _mood_message(_build(mood=low_joy))["content"]

    assert high_content != low_content
    assert "0.95" in high_content
    assert "0.05" in low_content
    assert "0.95" not in low_content


def test_persona_block_uses_supplied_persona_text() -> None:
    """Stable-persona block is the caller-supplied persona, not a fixed file only."""
    custom = "CUSTOM_STABLE_TRAITS_BLOCK xyz-42"
    messages = _build(persona=custom)
    persona_msg = next(
        m for m in _system_messages(messages) if "xyz-42" in m["content"]
    )
    assert custom in persona_msg["content"]


def test_empty_history_still_includes_persona_mood_and_user() -> None:
    """With no prior turns, persona + mood blocks and the user message remain."""
    messages = _build(history=[], user_message="Первое сообщение")

    _persona_message(messages)
    _mood_message(messages)

    non_system = [m for m in messages if m["role"] != "system"]
    assert len(non_system) == 1
    assert non_system[0] == {"role": "user", "content": "Первое сообщение"}


def test_unsupported_history_role_raises() -> None:
    """Unknown history roles are rejected (same contract as feature-001 prompts)."""
    with pytest.raises(ValueError, match="role"):
        _build(history=[{"role": "system", "content": "sneaky"}])
