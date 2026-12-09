"""Prompt loading and thin compatibility wrapper for reply message assembly.

Canonical 3-layer assembly lives in ``app.services.prompt_builder``. This module
keeps feature-001 imports working: ``load_character_system_prompt`` and
``build_stub_reply_messages``.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from functools import lru_cache
from pathlib import Path

from app.services.prompt_builder import build_reply_messages

# ``app/llm/prompts.py`` → ``app/prompts/character_system.txt``
_CHARACTER_SYSTEM_PATH = (
    Path(__file__).resolve().parent.parent / "prompts" / "character_system.txt"
)


@lru_cache(maxsize=1)
def load_character_system_prompt() -> str:
    """Load the fixed stub persona system prompt from ``character_system.txt``."""
    return _CHARACTER_SYSTEM_PATH.read_text(encoding="utf-8").strip()


def build_stub_reply_messages(
    history: Sequence[Mapping[str, str]],
    user_message: str,
) -> list[dict[str, str]]:
    """Build reply messages via the canonical prompt builder.

    Uses the stub persona from ``character_system.txt`` and a neutral mood
    (default baselines) so existing callers keep working without a mood vector.
    """
    return build_reply_messages(
        history=history,
        user_message=user_message,
        persona=load_character_system_prompt(),
        mood=None,
    )
