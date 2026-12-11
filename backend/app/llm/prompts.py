"""Prompt templates and seed-persona helpers for reply message assembly.

Canonical reply prompt assembly lives in ``app.services.prompt_builder``. This
module keeps feature-001 imports working: ``load_character_system_prompt`` and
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

from app.services.prompt_builder import (
    build_reply_messages,
    format_character_meta_block,
)

__all__ = [
    "FACT_EXTRACTION_SYSTEM_PROMPT",
    "CONVERSATION_SUMMARY_SYSTEM_PROMPT",
    "STORY_GENERATION_SYSTEM_PROMPT",
    "build_fact_extraction_messages",
    "build_conversation_summary_messages",
    "build_story_generation_messages",
    "build_stub_reply_messages",
    "format_character_meta_block",
    "get_default_persona_seed",
    "load_character_system_prompt",
]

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
    *,
    character: Mapping[str, Any] | object | None = None,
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
        character=character,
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


STORY_GENERATION_SYSTEM_PROMPT = (
    "You generate plausible fictional off-screen life events for a character "
    "during a time gap between interactions.\n"
    "Return STRICT JSON only. No markdown, no comments, no extra keys outside "
    "the contract.\n"
    "\n"
    "Output contract (required):\n"
    "{\n"
    '  "events": [\n'
    "    {\n"
    '      "happened_at": "<ISO8601>",\n'
    '      "title": "string",\n'
    '      "content": "string",\n'
    '      "participants": ["string"],\n'
    '      "is_intimate": false,\n'
    '      "mood_hint": "optional string"\n'
    "    }\n"
    "  ]\n"
    "}\n"
    "\n"
    "Rules:\n"
    "- Generate 0..N plausible fictional off-screen life events that happened "
    "during the given gap window.\n"
    "- Ground events in the character's stable traits/persona, existing timeline, "
    "and known friends/relationships.\n"
    "- Do not contradict known timeline facts or stable traits.\n"
    '- If no meaningful event happened, return {"events": []}.\n'
    "- Events must be fictional life events (not news reports, not real-world "
    "headlines).\n"
    "- Respect trust/interest guidance:\n"
    "  - low trust: do not include intimate or deeply personal disclosure.\n"
    "  - high trust: personal/intimate disclosure is allowed when plausible.\n"
    "  - high interest: events may be more vivid or proactive in topic.\n"
    "  - low interest: events should be mundane or low-key.\n"
    "- Every happened_at must be an ISO 8601 timestamp that falls within the "
    "provided gap window.\n"
    "- participants must list named people involved (use known names when "
    "applicable); use an empty list when nobody else is involved.\n"
    "- Keep content concise, concrete, and in-character."
)

STORY_CONTRADICTION_CHECK_SYSTEM_PROMPT = (
    "You check whether a candidate fictional life event is consistent with a "
    "character's known timeline, traits, and relationships.\n"
    "Return STRICT JSON only. No markdown, no comments, no extra keys outside "
    "the contract.\n"
    "\n"
    "Output contract (required):\n"
    "{\n"
    '  "is_consistent": true,\n'
    '  "contradiction": "string or empty",\n'
    '  "needs_explanation": false,\n'
    '  "explanation": "string or empty",\n'
    '  "safe_to_store": true\n'
    "}\n"
    "\n"
    "Rules:\n"
    "- Compare the candidate event against known timeline, stable traits/persona, "
    "and known friends/relationships.\n"
    '- If there is no contradiction, set is_consistent=true, contradiction="", '
    'needs_explanation=false, explanation="", safe_to_store=true.\n'
    "- If a contradiction exists but there is an explicit in-story explanation "
    "that makes it understandable, set is_consistent=false, needs_explanation=true, "
    "and safe_to_store=true only when the explanation is present and clear; include "
    "the explanation.\n"
    "- If a contradiction exists without a clear explanation, or you are uncertain, "
    "set safe_to_store=false.\n"
    "- Do not invent new facts beyond evaluating the candidate.\n"
    "- When uncertain, prefer safe_to_store=false."
)


def build_story_generation_messages(
    *,
    character_name: str,
    persona: str,
    traits_summary: str,
    friends: Sequence[str],
    timeline_entries: Sequence[Mapping[str, Any] | str],
    gap_start: str,
    gap_end: str,
    trust_level: float,
    interest_level: float,
    max_events: int = 3,
) -> list[dict[str, str]]:
    """Build LLM messages for generating fictional gap life events.

    The returned prompt asks for strict JSON with a top-level ``events`` array.
    Each event is expected to contain ``happened_at``, ``title``, ``content``,
    ``participants``, ``is_intimate``, and an optional ``mood_hint``.

    Args:
        character_name: Character display name.
        persona: Canonical runtime persona/system prompt text.
        traits_summary: Short summary of stable traits, habits, and biography.
        friends: Known friend/relationship names.
        timeline_entries: Existing timeline entries for grounding/consistency.
        gap_start: ISO 8601 start of the elapsed gap window.
        gap_end: ISO 8601 end of the elapsed gap window.
        trust_level: Current trust level (0..1) controlling disclosure depth.
        interest_level: Current interest level (0..1) controlling vividness/initiative.
        max_events: Maximum number of events to generate.

    Returns:
        Chat message list suitable for an OpenAI-compatible chat completion call.
    """
    friends_line = ", ".join(
        _normalize_prompt_text(name) for name in friends if _normalize_prompt_text(name)
    )
    friends_text = friends_line if friends_line else "(none)"
    timeline_text = _format_timeline_entries_for_prompt(timeline_entries)
    trust_guidance = _describe_trust_disclosure_guidance(trust_level)
    interest_guidance = _describe_interest_story_guidance(interest_level)
    prompt = (
        "Generate plausible fictional off-screen life events for the character "
        "for the elapsed gap window.\n"
        "Return only strict JSON matching the output contract.\n\n"
        f"Character name: {_normalize_prompt_text(character_name)}\n"
        f"Max events to generate: {max(0, int(max_events))}\n"
        f"Gap start (inclusive window anchor): {_normalize_prompt_text(gap_start)}\n"
        f"Gap end (inclusive window anchor): {_normalize_prompt_text(gap_end)}\n"
        f"Trust level: {float(trust_level):.2f}\n"
        f"Interest level: {float(interest_level):.2f}\n"
        f"Trust guidance: {trust_guidance}\n"
        f"Interest guidance: {interest_guidance}\n\n"
        "Persona (stable):\n"
        f"{_normalize_prompt_text(persona) or '(none)'}\n\n"
        "Stable traits summary:\n"
        f"{_normalize_prompt_text(traits_summary) or '(none)'}\n\n"
        "Known friends/relationships:\n"
        f"{friends_text}\n\n"
        "Existing timeline (do not contradict):\n"
        f"{timeline_text}\n\n"
        "Constraints:\n"
        "- Only include events that happened during the gap window.\n"
        "- Keep events fictional (not news).\n"
        '- If no meaningful event fits, return {"events": []}.\n'
        "- Output JSON only."
    )
    return [
        {"role": "system", "content": STORY_GENERATION_SYSTEM_PROMPT},
        {"role": "user", "content": prompt},
    ]


def build_story_contradiction_check_messages(
    *,
    character_name: str,
    persona: str,
    traits_summary: str,
    friends: Sequence[str],
    timeline_entries: Sequence[Mapping[str, Any] | str],
    candidate_event: Mapping[str, Any] | str,
) -> list[dict[str, str]]:
    """Build LLM messages for checking a candidate story event consistency.

    The returned prompt asks for strict JSON with ``is_consistent``,
    ``contradiction``, ``needs_explanation``, ``explanation``, and
    ``safe_to_store``.

    Args:
        character_name: Character display name.
        persona: Canonical runtime persona/system prompt text.
        traits_summary: Short summary of stable traits, habits, and biography.
        friends: Known friend/relationship names.
        timeline_entries: Existing timeline entries for consistency checking.
        candidate_event: Candidate story event payload to validate.

    Returns:
        Chat message list suitable for an OpenAI-compatible chat completion call.
    """
    friends_line = ", ".join(
        _normalize_prompt_text(name) for name in friends if _normalize_prompt_text(name)
    )
    friends_text = friends_line if friends_line else "(none)"
    timeline_text = _format_timeline_entries_for_prompt(timeline_entries)
    candidate_text = _format_candidate_event_for_prompt(candidate_event)
    prompt = (
        "Check whether the candidate fictional life event is consistent with the "
        "character's known timeline, stable traits, and relationships.\n"
        "Return only strict JSON matching the output contract.\n\n"
        f"Character name: {_normalize_prompt_text(character_name)}\n\n"
        "Persona (stable):\n"
        f"{_normalize_prompt_text(persona) or '(none)'}\n\n"
        "Stable traits summary:\n"
        f"{_normalize_prompt_text(traits_summary) or '(none)'}\n\n"
        "Known friends/relationships:\n"
        f"{friends_text}\n\n"
        "Existing timeline:\n"
        f"{timeline_text}\n\n"
        "Candidate event:\n"
        f"{candidate_text}\n\n"
        "Decision guidance:\n"
        "- safe_to_store must be false when contradiction has no clear explanation "
        "or when you are uncertain.\n"
        "- safe_to_store may be true for an intentional contradiction only when an "
        "explicit in-story explanation is present and clear."
    )
    return [
        {"role": "system", "content": STORY_CONTRADICTION_CHECK_SYSTEM_PROMPT},
        {"role": "user", "content": prompt},
    ]


def _format_timeline_entries_for_prompt(
    timeline_entries: Sequence[Mapping[str, Any] | str],
) -> str:
    """Format timeline entries into stable plain-text lines for prompts."""
    lines: list[str] = []
    for item in timeline_entries:
        if isinstance(item, Mapping):
            happened_at = _normalize_prompt_text(
                item.get("happened_at") or item.get("date") or item.get("time") or ""
            )
            title = _normalize_prompt_text(item.get("title") or "")
            content = _normalize_prompt_text(
                item.get("content") or item.get("summary") or item.get("text") or ""
            )
            participants_raw = item.get("participants") or item.get("friends") or []
            participants = ""
            if isinstance(participants_raw, (list, tuple, set)):
                names = [
                    _normalize_prompt_text(name)
                    for name in participants_raw
                    if _normalize_prompt_text(name)
                ]
                participants = ", ".join(names)
            elif isinstance(participants_raw, str):
                participants = _normalize_prompt_text(participants_raw)
            parts = [part for part in (happened_at, title, content) if part]
            line = " | ".join(parts)
            if participants:
                line = (
                    f"{line} (participants: {participants})"
                    if line
                    else (f"(participants: {participants})")
                )
            if line:
                lines.append(f"- {line}")
            continue

        text = _normalize_prompt_text(item)
        if text:
            lines.append(f"- {text}")
    return "\n".join(lines) if lines else "(none)"


def _format_candidate_event_for_prompt(candidate_event: Mapping[str, Any] | str) -> str:
    """Format a candidate event payload for contradiction-check prompts."""
    if isinstance(candidate_event, Mapping):
        happened_at = _normalize_prompt_text(candidate_event.get("happened_at") or "")
        title = _normalize_prompt_text(candidate_event.get("title") or "")
        content = _normalize_prompt_text(candidate_event.get("content") or "")
        participants_raw = candidate_event.get("participants") or []
        participants = ""
        if isinstance(participants_raw, (list, tuple, set)):
            names = [
                _normalize_prompt_text(name)
                for name in participants_raw
                if _normalize_prompt_text(name)
            ]
            participants = ", ".join(names)
        elif isinstance(participants_raw, str):
            participants = _normalize_prompt_text(participants_raw)
        is_intimate = candidate_event.get("is_intimate")
        lines = [
            f"happened_at: {happened_at or '(none)'}",
            f"title: {title or '(none)'}",
            f"content: {content or '(none)'}",
            f"participants: {participants or '(none)'}",
            f"is_intimate: {is_intimate!s}",
        ]
        mood_hint = _normalize_prompt_text(candidate_event.get("mood_hint") or "")
        if mood_hint:
            lines.append(f"mood_hint: {mood_hint}")
        explanation = _normalize_prompt_text(
            candidate_event.get("explanation")
            or candidate_event.get("contradiction_note")
            or ""
        )
        if explanation:
            lines.append(f"explanation: {explanation}")
        return "\n".join(lines)

    text = _normalize_prompt_text(candidate_event)
    return text if text else "(none)"


def _describe_trust_disclosure_guidance(trust_level: float) -> str:
    """Map trust level to disclosure guidance for story generation."""
    trust = float(trust_level)
    if trust < 0.40:
        return "low trust: do not include intimate or deeply personal disclosure"
    if trust >= 0.70:
        return "high trust: personal or intimate disclosure is allowed when plausible"
    return (
        "medium trust: mild personal details are allowed, "
        "avoid deeply intimate disclosure"
    )


def _describe_interest_story_guidance(interest_level: float) -> str:
    """Map interest level to vividness/initiative guidance for story generation."""
    interest = float(interest_level)
    if interest < 0.40:
        return "low interest: keep events mundane or low-key"
    if interest >= 0.70:
        return "high interest: events may be more vivid and proactively topic-worthy"
    return "medium interest: keep events natural and moderately engaging"
