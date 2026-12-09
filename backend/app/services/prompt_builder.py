"""Canonical 3-layer prompt builder: persona, mood, history (+ user turn)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from app.emotions.types import DEFAULT_BASELINE, EmotionAxis, EmotionVector

_DOMAIN_ROLE_TO_OPENAI: Mapping[str, str] = {
    "user": "user",
    "character": "assistant",
    "assistant": "assistant",
}

# Short Russian labels (ТЗ §2 / design content.json) for the six axes.
AXIS_LABEL_RU: Mapping[EmotionAxis, str] = {
    EmotionAxis.JOY: "радость",
    EmotionAxis.ANGER: "гнев",
    EmotionAxis.SADNESS: "грусть",
    EmotionAxis.FEAR: "страх",
    EmotionAxis.INTEREST: "интерес",
    EmotionAxis.TRUST: "доверие",
}

_NEUTRAL_MOOD: dict[EmotionAxis, float] = {
    axis: DEFAULT_BASELINE for axis in EmotionAxis
}


def format_mood_block(mood: EmotionVector) -> str:
    """Format current mood as a Russian-labelled system context block."""
    lines = ["Текущее настроение:"]
    for axis in EmotionAxis:
        label = AXIS_LABEL_RU[axis]
        value = mood[axis]
        lines.append(f"{label}: {value}")
    return "\n".join(lines)


def build_reply_messages(
    *,
    history: Sequence[Mapping[str, str]],
    user_message: str,
    persona: str,
    mood: EmotionVector | None = None,
) -> list[dict[str, str]]:
    """Build an OpenAI-style message list with three separate layers.

    1. Stable persona (system)
    2. Current mood with Russian axis labels (system, distinct from persona)
    3. Conversation history + current user turn

    Domain role ``character`` is mapped to OpenAI ``assistant``. Unsupported
    history roles raise ``ValueError``.
    """
    mood_vector: EmotionVector = mood if mood is not None else _NEUTRAL_MOOD

    messages: list[dict[str, str]] = [
        {"role": "system", "content": persona},
        {"role": "system", "content": format_mood_block(mood_vector)},
    ]
    for item in history:
        role = item["role"]
        mapped = _DOMAIN_ROLE_TO_OPENAI.get(role)
        if mapped is None:
            raise ValueError(f"Unsupported message role: {role!r}")
        messages.append({"role": mapped, "content": item["content"]})
    messages.append({"role": "user", "content": user_message})
    return messages
