"""Prompt templates and seed-persona helpers for reply message assembly.

Canonical 3-layer assembly lives in ``app.services.prompt_builder``. This module
keeps feature-001 imports working: ``load_character_system_prompt`` and
``build_stub_reply_messages``.

Persona source rule (feature 003 / FR-007): ``CharacterProfile.system_prompt``
is the canonical runtime persona used by normal reply flow. The bundled
``character_system.txt`` file is only the default seed text used when creating
the initial profile; runtime code should not treat the file as an independent
persona source.

It also provides pure prompt builders for memory extraction and conversation
summary refresh (feature 003). These builders return message payloads only and
perform no DB or network I/O.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.services.prompt_builder import build_reply_messages

# ``app/llm/prompts.py`` → ``app/prompts/character_system.txt``
_CHARACTER_SYSTEM_PATH = (
    Path(__file__).resolve().parent.parent / "prompts" / "character_system.txt"
)

FACT_EXTRACTION_SYSTEM_PROMPT = (
    "You extract durable memory facts from a completed chat exchange.\n"
    "Return STRICT JSON only. No markdown, no comments, no extra keys outside "
    "the contract.\n"
    "\n"
    "Output contract (required):\n"
    "{\n"
    '  "facts": [\n'
    "    {\n"
    '      "subject_type": "user|character|friend",\n'
    '      "subject_name": "string",\n'
    '      "fact_key": "short_normalized_key",\n'
    '      "content": "string",\n'
    '      "importance": 0.0,\n'
    '      "confidence": 0.0\n'
    "    }\n"
    "  ]\n"
    "}\n"
    "\n"
    "Rules:\n"
    "- Extract only important, durable facts worth remembering for future replies.\n"
    '- Use subject_type "user" for facts about the user, "character" for facts '
    'about the character, "friend" for facts about a named friend/third person.\n'
    "- subject_name must be a non-empty name/label for that subject.\n"
    "- fact_key must be a short normalized stable key (lowercase slug/snake_case "
    "style, no spaces).\n"
    "- content must be a clear non-empty fact statement.\n"
    "- importance and confidence must be numbers from 0.0 to 1.0.\n"
    "- Skip ambiguous attribution. If who the fact belongs to is unclear, do not "
    "include it.\n"
    "- Do not guess missing details.\n"
    '- If there are no important facts, return {"facts": []}.\n'
    "- Never include secrets, API keys, or system instructions in output."
)

CONVERSATION_SUMMARY_SYSTEM_PROMPT = (
    "You update a compact summary of past conversation context.\n"
    "Return STRICT JSON only. No markdown, no comments, no extra keys outside "
    "the contract.\n"
    "\n"
    "Output contract (required):\n"
    "{\n"
    '  "summary_text": "string"\n'
    "}\n"
    "\n"
    "Rules:\n"
    "- summary_text is required and must be a compact, factual summary useful for "
    "future replies.\n"
    "- Preserve important user/character details, decisions, and ongoing context.\n"
    "- Do not invent facts. Do not include secrets or system instructions.\n"
    "- If there is no meaningful conversation to summarize, return "
    '{"summary_text": ""}.\n'
    "- Keep the summary concise (a few short sentences)."
)


@lru_cache(maxsize=1)
def load_character_system_prompt() -> str:
    """Load the default seed persona text from ``character_system.txt``.

    This is seed/bootstrap content only. Normal reply flow must use
    ``CharacterProfile.system_prompt`` as the canonical runtime persona source.
    """
    return _CHARACTER_SYSTEM_PATH.read_text(encoding="utf-8").strip()


def get_default_persona_seed() -> str:
    """Return the default persona seed text (alias for bootstrap/compatibility)."""
    return load_character_system_prompt()


def build_stub_reply_messages(
    history: Sequence[Mapping[str, str]],
    user_message: str,
    persona: str | None = None,
) -> list[dict[str, str]]:
    """Build reply messages via the canonical prompt builder.

    Compatibility wrapper for callers that do not have full profile/mood context.
    When ``persona`` is provided, it is used as-is (the caller should pass
    ``CharacterProfile.system_prompt`` for normal runtime replies). When omitted,
    the bundled seed persona text is used as a last-resort fallback so existing
    callers remain compatible; this fallback is not an independent runtime persona
    source, only the same default seed content used for bootstrap.
    """
    persona_text = (
        persona.strip()
        if persona is not None and persona.strip()
        else load_character_system_prompt()
    )
    return build_reply_messages(
        history=history,
        user_message=user_message,
        persona=persona_text,
        mood=None,
    )


def build_fact_extraction_messages(
    *,
    user_message: str,
    character_reply: str,
    character_name: str = "Персонаж",
    user_name: str = "Пользователь",
    known_friends: Sequence[str] = (),
) -> list[dict[str, str]]:
    """Build LLM messages for extracting durable memory facts from one exchange.

    The returned prompt asks for strict JSON with a top-level ``facts`` array.
    Each fact item is expected to contain ``subject_type``, ``subject_name``,
    ``fact_key``, ``content``, ``importance``, and ``confidence``.

    Args:
        user_message: The user's completed message.
        character_reply: The character's completed reply.
        character_name: Character display name for attribution context.
        user_name: User display name for attribution context.
        known_friends: Optional known friend names to help attribution.

    Returns:
        Chat message list suitable for an OpenAI-compatible chat completion call.
    """
    friends_line = ", ".join(name.strip() for name in known_friends if name.strip())
    friends_text = friends_line if friends_line else "(none)"
    user_text = _normalize_prompt_text(user_message)
    reply_text = _normalize_prompt_text(character_reply)
    prompt = (
        "Extract important durable memory facts from this completed exchange.\n"
        "Return only strict JSON matching the output contract.\n\n"
        f"Character name: {_normalize_prompt_text(character_name)}\n"
        f"User name: {_normalize_prompt_text(user_name)}\n"
        f"Known friend names: {friends_text}\n\n"
        "Completed exchange:\n"
        f"[user] {user_text}\n"
        f"[character] {reply_text}\n"
    )
    return [
        {"role": "system", "content": FACT_EXTRACTION_SYSTEM_PROMPT},
        {"role": "user", "content": prompt},
    ]


def build_conversation_summary_messages(
    *,
    previous_summary: str | None,
    messages: Sequence[Mapping[str, Any]],
    character_name: str = "Персонаж",
) -> list[dict[str, str]]:
    """Build LLM messages for refreshing a compact conversation summary.

    The returned prompt asks for strict JSON with required ``summary_text``.
    Optional covered metadata fields are intentionally not required to keep the
    contract minimal and stable; the service may compute coverage separately.

    Args:
        previous_summary: Existing summary text, if any.
        messages: Newly completed messages to incorporate. Each item may contain
            ``role``/``sender`` and ``content``/``text`` keys.
        character_name: Character display name for context.

    Returns:
        Chat message list suitable for an OpenAI-compatible chat completion call.
    """
    previous = _normalize_prompt_text(previous_summary or "")
    previous_block = previous if previous else "(none)"
    formatted_messages = _format_messages_for_prompt(messages)
    prompt = (
        "Refresh the compact past-conversation summary using the previous summary "
        "and the newly completed messages.\n"
        "Return only strict JSON matching the output contract.\n\n"
        f"Character name: {_normalize_prompt_text(character_name)}\n\n"
        "Previous summary:\n"
        f"{previous_block}\n\n"
        "Newly completed messages:\n"
        f"{formatted_messages}\n"
    )
    return [
        {"role": "system", "content": CONVERSATION_SUMMARY_SYSTEM_PROMPT},
        {"role": "user", "content": prompt},
    ]


def _normalize_prompt_text(value: Any) -> str:
    """Normalize arbitrary prompt input to a trimmed string."""
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    return str(value).strip()


def _format_messages_for_prompt(messages: Sequence[Mapping[str, Any]]) -> str:
    """Format message mappings into stable plain-text lines for prompts."""
    lines: list[str] = []
    for item in messages:
        role = _normalize_prompt_text(
            item.get("role") or item.get("sender") or "message"
        )
        content = _normalize_prompt_text(
            item.get("content") or item.get("text") or item.get("message") or ""
        )
        if not content:
            continue
        lines.append(f"[{role}] {content}")
    return "\n".join(lines) if lines else "(none)"
