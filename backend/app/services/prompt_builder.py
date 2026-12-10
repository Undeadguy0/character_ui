"""Canonical prompt builder: persona, mood, memory, slots, recent history, turn.

Assembles separate context blocks in order:
1. Stable persona (system)
2. Current mood (system)
3. Memory block: relevant facts + past-conversation summary (system)
4. Reserved stories slot (feature 004, system placeholder)
5. Reserved news slot (feature 005, system placeholder)
6. Bounded recent completed-message window
7. Current user message

Full raw history is not injected by default; only the most recent
``max_history_messages`` items are included.
"""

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

DEFAULT_MAX_HISTORY_MESSAGES: int = 10

_EMPTY_STORIES_BLOCK = "Сюжетные истории (слот, feature 004):\n(пока нет)"
_EMPTY_NEWS_BLOCK = "Новости (слот, feature 005):\n(пока нет)"


def format_mood_block(mood: EmotionVector) -> str:
    """Format current mood as a Russian-labelled system context block."""
    lines = ["Текущее настроение:"]
    for axis in EmotionAxis:
        label = AXIS_LABEL_RU[axis]
        value = mood[axis]
        lines.append(f"{label}: {value}")
    return "\n".join(lines)


def _coerce_memory_fact_line(fact: object) -> str:
    """Render a single memory fact as a readable prompt line.

    Accepts a plain string, a mapping, or an object with common memory-fact
    attributes (subject_type, subject_name, content). This keeps the builder
    flexible without importing ORM models.
    """
    if isinstance(fact, str):
        return fact.strip()

    if isinstance(fact, Mapping):
        subject_type = str(fact.get("subject_type", "") or "").strip()
        subject_name = str(fact.get("subject_name", "") or "").strip()
        content = str(fact.get("content", "") or "").strip()
        if not content:
            # Fallback: keep non-empty string values for robustness.
            content = " ".join(
                str(value).strip()
                for key, value in fact.items()
                if isinstance(key, str) and str(value).strip()
            ).strip()
    else:
        subject_type = str(getattr(fact, "subject_type", "") or "").strip()
        subject_name = str(getattr(fact, "subject_name", "") or "").strip()
        content = str(getattr(fact, "content", "") or "").strip()
        if not content:
            content = str(fact).strip()

    label_parts = [part for part in (subject_type, subject_name) if part]
    label = "/".join(label_parts) if label_parts else "fact"
    return f"- [{label}] {content}" if content else f"- [{label}]"


def format_memory_block(
    *,
    memory_facts: Sequence[object] | None = None,
    memory_summary: str | None = None,
) -> str:
    """Format relevant memory facts and past-conversation summary as a block.

    The block is always present so prompt structure is stable. Empty content is
    rendered explicitly to avoid implicit omission.
    """
    lines: list[str] = ["Память персонажа:"]

    facts = list(memory_facts or ())
    lines.append("Релевантные факты:")
    if facts:
        for fact in facts:
            rendered = _coerce_memory_fact_line(fact)
            if rendered:
                lines.append(rendered)
    else:
        lines.append("(нет релевантных фактов)")

    summary = (memory_summary or "").strip()
    lines.append("Краткое содержание прошлых разговоров:")
    lines.append(summary if summary else "(нет сводки)")

    return "\n".join(lines)


def _coerce_story_value(entry: object, *names: str) -> object | None:
    """Return the first present attribute/key value from a story entry."""
    if isinstance(entry, Mapping):
        for name in names:
            if name in entry and entry[name] is not None:
                value: object | None = entry[name]
                return value
        return None
    for name in names:
        attr_value: object | None = getattr(entry, name, None)
        if attr_value is not None:
            return attr_value
    return None


def _format_story_datetime(value: object | None) -> str:
    """Format a story timestamp/date for prompt display."""
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    # datetime/date-like objects (avoid importing datetime at module level).
    isoformat = getattr(value, "isoformat", None)
    if callable(isoformat):
        try:
            rendered = isoformat(sep=" ", timespec="minutes")
        except TypeError:
            rendered = isoformat()
        if isinstance(rendered, str):
            # Keep prompt compact: drop seconds/microseconds/tz noise when present.
            return rendered.replace("T", " ").replace("+00:00", "Z").strip()
    return str(value).strip()


def _coerce_story_line(entry: object) -> str:
    """Render a story timeline entry as a compact prompt line.

    Accepts strings, mappings, or objects with common StoryEvent-like fields
    (happened_at/date, title, content, is_fiction). Structured entries always
    include the fiction marker ``[вымысел]``.
    """
    if isinstance(entry, str):
        text = entry.strip()
        if not text:
            return ""
        return text if "[вымысел]" in text else f"[вымысел] {text}"

    if isinstance(entry, Mapping) or not isinstance(entry, (str, bytes, bytearray)):
        happened_at = _coerce_story_value(entry, "happened_at", "date", "time")
        title = _coerce_story_value(entry, "title")
        content = _coerce_story_value(entry, "content", "text")
        is_fiction = _coerce_story_value(entry, "is_fiction")

        # If it doesn't look like a structured story entry, fall back to text.
        has_structured_fields = any(
            value is not None for value in (happened_at, title, content, is_fiction)
        )
        if has_structured_fields:
            date_text = _format_story_datetime(happened_at)
            title_text = str(title).strip() if title is not None else ""
            content_text = str(content).strip() if content is not None else ""

            main_text = ""
            if title_text and content_text:
                # Avoid duplicating when title and content are identical.
                main_text = (
                    title_text
                    if title_text == content_text
                    else f"{title_text}: {content_text}"
                )
            else:
                main_text = title_text or content_text

            parts: list[str] = ["[вымысел]"]
            if date_text:
                parts.append(date_text)
            if main_text:
                # Use " | " after date/marker when we have a date, else space.
                if date_text:
                    return f"[вымысел] {date_text} | {main_text}"
                return f"[вымысел] {main_text}"
            # Structured but empty payload: still keep an explicit marker.
            return "[вымысел]" if not date_text else f"[вымысел] {date_text}"

    text = str(entry).strip()
    if not text:
        return ""
    return text if "[вымысел]" in text else f"[вымысел] {text}"


def format_stories_block(stories: Sequence[object] | str | None = None) -> str:
    """Format the reserved stories slot (feature 004).

    Returns an explicit empty placeholder when no stories are provided.
    Accepts a preformatted string, or a sequence of story entries (strings,
    mappings, or StoryEvent-like objects). Structured entries render with the
    fiction marker ``[вымысел]`` and available date/title/content fields.
    Caller controls bounded recent selection by passing the desired subset.
    """
    if stories is None:
        return _EMPTY_STORIES_BLOCK
    if isinstance(stories, str):
        text = stories.strip()
        return (
            f"Сюжетные истории (слот, feature 004):\n{text}"
            if text
            else _EMPTY_STORIES_BLOCK
        )
    if isinstance(stories, (Mapping, bytes, bytearray)):
        # A single mapping/bytes payload is not a stories list; render as one entry.
        rendered = _coerce_story_line(stories)
        items = [rendered] if rendered else []
    else:
        items = [
            line
            for line in (_coerce_story_line(item) for item in stories)
            if line
        ]
    if not items:
        return _EMPTY_STORIES_BLOCK
    lines = ["Сюжетные истории (слот, feature 004):"]
    lines.extend(f"- {item}" for item in items)
    return "\n".join(lines)


def format_news_block(news: Sequence[object] | str | None = None) -> str:
    """Format the reserved news slot (feature 005).

    Returns an explicit empty placeholder when no news items are provided.
    """
    if news is None:
        return _EMPTY_NEWS_BLOCK
    if isinstance(news, str):
        text = news.strip()
        return f"Новости (слот, feature 005):\n{text}" if text else _EMPTY_NEWS_BLOCK
    items = [str(item).strip() for item in news if str(item).strip()]
    if not items:
        return _EMPTY_NEWS_BLOCK
    lines = ["Новости (слот, feature 005):"]
    lines.extend(f"- {item}" for item in items)
    return "\n".join(lines)


def _select_recent_history(
    history: Sequence[Mapping[str, str]],
    *,
    max_history_messages: int,
) -> list[Mapping[str, str]]:
    """Return the bounded recent message window.

    Full raw history is not injected by default. When the history is longer
    than the bound, only the most recent messages are kept.
    """
    if max_history_messages < 0:
        raise ValueError("max_history_messages must be >= 0")
    if max_history_messages == 0:
        return []
    if len(history) <= max_history_messages:
        return list(history)
    return list(history[-max_history_messages:])


def build_reply_messages(
    *,
    history: Sequence[Mapping[str, str]],
    user_message: str,
    persona: str,
    mood: EmotionVector | None = None,
    memory_facts: Sequence[object] | None = None,
    memory_summary: str | None = None,
    stories: Sequence[object] | str | None = None,
    news: Sequence[object] | str | None = None,
    max_history_messages: int = DEFAULT_MAX_HISTORY_MESSAGES,
) -> list[dict[str, str]]:
    """Build an OpenAI-style message list with separated context blocks.

    Block order:
    1. Stable persona (system)
    2. Current mood with Russian axis labels (system)
    3. Memory block: relevant facts + past-conversation summary (system)
    4. Reserved stories slot (feature 004, system placeholder)
    5. Reserved news slot (feature 005, system placeholder)
    6. Bounded recent completed-message window
    7. Current user message

    Domain role ``character`` is mapped to OpenAI ``assistant``. Unsupported
    history roles raise ``ValueError``.

    Full raw history is not injected by default: only the most recent
    ``max_history_messages`` history items are included.
    """
    mood_vector: EmotionVector = mood if mood is not None else _NEUTRAL_MOOD

    messages: list[dict[str, str]] = [
        {"role": "system", "content": persona},
        {"role": "system", "content": format_mood_block(mood_vector)},
        {
            "role": "system",
            "content": format_memory_block(
                memory_facts=memory_facts,
                memory_summary=memory_summary,
            ),
        },
        {"role": "system", "content": format_stories_block(stories)},
        {"role": "system", "content": format_news_block(news)},
    ]

    recent_history = _select_recent_history(
        history,
        max_history_messages=max_history_messages,
    )
    for item in recent_history:
        role = item["role"]
        mapped = _DOMAIN_ROLE_TO_OPENAI.get(role)
        if mapped is None:
            raise ValueError(f"Unsupported message role: {role!r}")
        messages.append({"role": mapped, "content": item["content"]})

    messages.append({"role": "user", "content": user_message})
    return messages
