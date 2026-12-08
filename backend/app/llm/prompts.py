"""Prompt loading and message assembly for stub character replies."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from functools import lru_cache
from pathlib import Path

# ``app/llm/prompts.py`` → ``app/prompts/character_system.txt``
_CHARACTER_SYSTEM_PATH = (
    Path(__file__).resolve().parent.parent / "prompts" / "character_system.txt"
)

_DOMAIN_ROLE_TO_OPENAI: Mapping[str, str] = {
    "user": "user",
    "character": "assistant",
    "assistant": "assistant",
}


@lru_cache(maxsize=1)
def load_character_system_prompt() -> str:
    """Load the fixed stub persona system prompt from ``character_system.txt``."""
    return _CHARACTER_SYSTEM_PATH.read_text(encoding="utf-8").strip()


def build_stub_reply_messages(
    history: Sequence[Mapping[str, str]],
    user_message: str,
) -> list[dict[str, str]]:
    """Build an OpenAI-style message list for stub reply generation.

    Assembles ``system`` (from ``character_system.txt``), prior conversation
    turns from ``history``, and the new ``user_message``. Domain role
    ``character`` is mapped to OpenAI ``assistant``.

    ``history`` items must each provide ``role`` and ``content``. Roles may be
    ``user``, ``character``, or ``assistant``. Do not include the current user
    turn in ``history``; pass it via ``user_message``.
    """
    messages: list[dict[str, str]] = [
        {"role": "system", "content": load_character_system_prompt()},
    ]
    for item in history:
        role = item["role"]
        mapped = _DOMAIN_ROLE_TO_OPENAI.get(role)
        if mapped is None:
            raise ValueError(f"Unsupported message role: {role!r}")
        messages.append({"role": mapped, "content": item["content"]})
    messages.append({"role": "user", "content": user_message})
    return messages
