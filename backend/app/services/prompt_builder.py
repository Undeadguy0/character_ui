"""Canonical prompt builder: persona, mood, memory, style, slots, history, turn.

Assembles separate context blocks in order:
1. Stable persona (system)
2. Character meta (system)
3. Current mood (system)
4. Memory block: relevant facts + past-conversation summary (system)
5. Style adaptation block (feature 005, system, stable)
6. Stories slot (fiction only, feature 004, system)
7. News slot (real RSS news only, feature 005, system)
8. Bounded recent completed-message window
9. Current user message

Full raw history is not injected by default; only the most recent
``max_history_messages`` items are included.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from typing import SupportsInt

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

# Default style profile values/corridors (feature 005). Used when no profile is
# provided so the style block stays stable and explicit.
_STYLE_PARAM_SPECS: tuple[tuple[str, str, int, int, int], ...] = (
    # (field, label_ru, default, min, max)
    ("initiative", "инициатива", 50, 20, 90),
    ("verbosity", "длина ответов", 50, 20, 90),
    ("formality", "формальность", 30, 10, 80),
    ("humor", "юмор", 50, 10, 90),
    ("topic_focus", "важность тем", 50, 20, 90),
)


def _get_value(source: object, key: str) -> object | None:
    """Read a key/attribute from a mapping or object, returning None when absent."""
    if isinstance(source, Mapping):
        value = source.get(key)
        return value
    return getattr(source, key, None)


def _coerce_int(value: object | None, default: int) -> int:
    """Coerce a value to int, falling back to default on failure."""
    if value is None or isinstance(value, bool):
        return default
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return default
        try:
            return int(text)
        except ValueError:
            try:
                return int(float(text))
            except ValueError:
                return default
    if isinstance(value, SupportsInt):
        try:
            return int(value)
        except TypeError, ValueError:
            return default
    return default


def _coerce_style_param(
    style: object,
    *,
    field: str,
    default_value: int,
    default_min: int,
    default_max: int,
) -> tuple[int, int, int]:
    """Extract (value, min, max) for one style parameter.

    Supports:
    - API/nested shape:
      ``{"parameters": {"initiative": {"value": 55, "min": 20, "max": 90}}}``
    - Flat mapping/object: ``initiative=55, initiative_min=20, initiative_max=90``
    - Direct mapping: ``{"initiative": 55, ...}``
    Missing/invalid fields fall back to provided defaults.
    """
    params = _get_value(style, "parameters")
    nested = _get_value(params, field) if params is not None else None
    if isinstance(nested, Mapping):
        value = _coerce_int(nested.get("value", nested.get("current")), default_value)
        min_value = _coerce_int(nested.get("min"), default_min)
        max_value = _coerce_int(nested.get("max"), default_max)
        return value, min_value, max_value

    # Flat/object shape.
    value = _coerce_int(_get_value(style, field), default_value)
    min_value = _coerce_int(_get_value(style, f"{field}_min"), default_min)
    max_value = _coerce_int(_get_value(style, f"{field}_max"), default_max)
    return value, min_value, max_value


def format_style_block(style: object = None) -> str:
    """Format the stable style adaptation block (feature 005).

    The block is always present so prompt structure is stable. When ``style`` is
    None/missing, defaults are used.
    """
    lines = ["Стиль общения (адаптация):"]
    for field, label, default_value, default_min, default_max in _STYLE_PARAM_SPECS:
        if style is None:
            value, min_value, max_value = default_value, default_min, default_max
        else:
            value, min_value, max_value = _coerce_style_param(
                style,
                field=field,
                default_value=default_value,
                default_min=default_min,
                default_max=default_max,
            )
        lines.append(f"- {label}: {value}/100 (коридор {min_value}..{max_value})")
    lines.append(
        "Инструкция: соблюдай эти параметры в ответе, "
        "но не ломай базовую личность персонажа."
    )
    return "\n".join(lines)


_MISSING_VALUE = "(не задано)"
_NO_FRIENDS = "- (нет)"
_NO_RELATIONSHIP = "(не указано)"
_NO_NOTES = "(нет заметок)"


def _normalize_meta_text(value: object | None) -> str:
    """Normalize a character meta field to display text or the missing marker."""
    if value is None:
        return _MISSING_VALUE
    text = str(value).strip()
    return text if text else _MISSING_VALUE


def _coerce_friend_line(friend: object) -> str:
    """Render one friend/relationship entry for the character meta block."""
    if isinstance(friend, str):
        name = friend.strip()
        if not name:
            return ""
        return f"- {name}: {_NO_RELATIONSHIP} — {_NO_NOTES}"

    name = _normalize_meta_text(_get_value(friend, "name"))
    if name == _MISSING_VALUE:
        # Skip fully empty entries.
        raw_name = _get_value(friend, "name")
        if raw_name is None or not str(raw_name).strip():
            # Try to salvage a non-empty display from other fields; otherwise skip.
            has_other = any(
                str(_get_value(friend, key) or "").strip()
                for key in ("relationship", "notes")
            )
            if not has_other:
                return ""
            name = _MISSING_VALUE

    relationship = _normalize_meta_text(_get_value(friend, "relationship"))
    if relationship == _MISSING_VALUE:
        relationship = _NO_RELATIONSHIP
    notes = _normalize_meta_text(_get_value(friend, "notes"))
    if notes == _MISSING_VALUE:
        notes = _NO_NOTES
    return f"- {name}: {relationship} — {notes}"


def format_character_meta_block(character: object = None) -> str:
    """Format the explicit character meta block (feature 008).

    The block is always present. Empty/missing fields are rendered explicitly so
    the model can distinguish "unknown" from "not provided". No secrets are
    included.
    """
    name = _normalize_meta_text(_get_value(character, "name"))
    backstory = _normalize_meta_text(_get_value(character, "backstory"))
    city = _normalize_meta_text(_get_value(character, "city"))
    country = _normalize_meta_text(_get_value(character, "country"))
    lore = _normalize_meta_text(_get_value(character, "lore"))

    lines = [
        "Персонаж:",
        f"- Имя: {name}",
        f"- Биография: {backstory}",
        f"- Город: {city}",
        f"- Страна: {country}",
        f"- Общий лор: {lore}",
        "- Друзья и отношения:",
    ]

    friends_raw = _get_value(character, "friends")
    friend_lines: list[str] = []
    if isinstance(friends_raw, Sequence) and not isinstance(
        friends_raw, (str, bytes, bytearray)
    ):
        for friend in friends_raw:
            line = _coerce_friend_line(friend)
            if line:
                friend_lines.append(line)
    elif friends_raw is not None and not isinstance(
        friends_raw, (str, bytes, bytearray)
    ):
        # Single object/unknown iterable fallback.
        if isinstance(friends_raw, Iterable):
            for friend in friends_raw:
                line = _coerce_friend_line(friend)
                if line:
                    friend_lines.append(line)

    if friend_lines:
        lines.extend(friend_lines)
    else:
        lines.append(_NO_FRIENDS)

    lines.append("")
    lines.append(
        "Инструкция: отвечай от лица этого персонажа. "
        "Если спрашивают, как тебя зовут, откуда ты, кто твои друзья "
        "или что с тобой было — "
        "отвечай строго по указанным выше сведениям и доступной памяти/историям. "
        "Если сведений нет, честно скажи, что не знаешь, "
        "а не выдумывай противоречащих деталей."
    )
    return "\n".join(lines)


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


def _get_story_container_value(entry: object, name: str) -> tuple[bool, object | None]:
    """Return (present, value) for a key/attribute on a mapping or object."""
    if isinstance(entry, Mapping):
        if name in entry:
            return True, entry[name]
        return False, None
    if hasattr(entry, name):
        return True, getattr(entry, name)
    return False, None


def _extract_stories_container(
    stories: object,
) -> tuple[bool, object | None, str | None]:
    """Detect a stories container payload.

    Supported container shape (feature 004 / T022): mapping or object with
    ``items`` (or ``stories``) and optional ``instruction`` (or
    ``prompt_instruction``). Returns ``(is_container, items_source, instruction)``.

    Plain story-entry mappings/objects (e.g. a single StoryEvent-like payload)
    are not treated as containers so existing rendering stays backward-compatible.
    """
    if isinstance(stories, (str, bytes, bytearray)):
        return False, None, None

    container_keys = ("items", "stories", "instruction", "prompt_instruction")
    present: dict[str, object | None] = {}
    for key in container_keys:
        found, value = _get_story_container_value(stories, key)
        if found:
            present[key] = value

    if not present:
        return False, None, None

    # If it only carries instruction-like fields but also looks like a story
    # entry, keep legacy single-entry behavior.
    has_items_carrier = "items" in present or "stories" in present
    if not has_items_carrier:
        story_like_keys = (
            "title",
            "content",
            "text",
            "happened_at",
            "date",
            "time",
            "is_fiction",
        )
        if any(_get_story_container_value(stories, key)[0] for key in story_like_keys):
            return False, None, None

    items_source = present["items"] if "items" in present else present.get("stories")
    instruction_raw = (
        present["instruction"]
        if "instruction" in present
        else present.get("prompt_instruction")
    )
    instruction: str | None = None
    if instruction_raw is not None:
        instruction_text = str(instruction_raw).strip()
        instruction = instruction_text or None
    return True, items_source, instruction


def _coerce_story_items(items_source: object) -> list[str]:
    """Render a stories item source into non-empty story lines."""
    if items_source is None:
        return []
    if isinstance(items_source, str):
        text = items_source.strip()
        if not text:
            return []
        return [text if "[вымысел]" in text else f"[вымысел] {text}"]
    if isinstance(items_source, (Mapping, bytes, bytearray)):
        rendered = _coerce_story_line(items_source)
        return [rendered] if rendered else []
    if isinstance(items_source, Sequence):
        return [
            line for line in (_coerce_story_line(item) for item in items_source) if line
        ]
    # Unknown scalar/object payload: render as a single entry for robustness.
    rendered = _coerce_story_line(items_source)
    return [rendered] if rendered else []


def format_stories_block(stories: object = None) -> str:
    """Format the reserved stories slot (feature 004).

    Returns an explicit empty placeholder when no stories are provided.
    Accepts a preformatted string, a sequence of story entries (strings,
    mappings, or StoryEvent-like objects), or a container mapping/object with
    ``items``/``stories`` and optional ``instruction``/``prompt_instruction``.

    Structured entries render with the fiction marker ``[вымысел]`` and
    available date/title/content fields. When a non-empty instruction is
    provided with story items, it is rendered as a compact line before the
    items. Instruction alone does not fabricate events.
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

    is_container, items_source, instruction = _extract_stories_container(stories)
    if is_container:
        items = _coerce_story_items(items_source)
        if not items:
            # Instruction alone must not fabricate events.
            return _EMPTY_STORIES_BLOCK
        lines = ["Сюжетные истории (слот, feature 004):"]
        if instruction:
            lines.append(instruction)
        lines.extend(f"- {item}" for item in items)
        return "\n".join(lines)

    if isinstance(stories, (Mapping, bytes, bytearray)):
        # A single mapping/bytes payload is not a stories list; render as one entry.
        rendered = _coerce_story_line(stories)
        items = [rendered] if rendered else []
    elif isinstance(stories, Iterable):
        items = [
            line for line in (_coerce_story_line(item) for item in stories) if line
        ]
    else:
        rendered = _coerce_story_line(stories)
        items = [rendered] if rendered else []
    if not items:
        return _EMPTY_STORIES_BLOCK
    lines = ["Сюжетные истории (слот, feature 004):"]
    lines.extend(f"- {item}" for item in items)
    return "\n".join(lines)


def _format_news_datetime(value: object | None) -> str:
    """Format a news publication timestamp for prompt display."""
    if value is None:
        return ""
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return ""
        # Normalize common ISO forms to "YYYY-MM-DD HH:MM".
        normalized = text.replace("T", " ").replace("Z", "+00:00")
        # If it looks like an ISO datetime, trim to minutes.
        looks_like_iso_datetime = (
            len(normalized) >= 16
            and normalized[4:5] == "-"
            and normalized[10:11] == " "
        )
        if looks_like_iso_datetime:
            # Drop seconds/timezone for compact prompt display.
            return normalized[:16]
        return text
    isoformat = getattr(value, "isoformat", None)
    if callable(isoformat):
        try:
            rendered = isoformat(sep=" ", timespec="minutes")
        except TypeError:
            rendered = isoformat()
        if isinstance(rendered, str):
            rendered = rendered.replace("T", " ")
            if len(rendered) >= 16:
                return rendered[:16]
            return rendered.strip()
    return str(value).strip()


def _coerce_news_source_name(item: object) -> str:
    """Extract a human-readable source name from a news item."""
    source_name = _get_value(item, "source_name")
    if source_name is None:
        source = _get_value(item, "source")
        if isinstance(source, str):
            source_name = source
        elif source is not None:
            source_name = _get_value(source, "name")
    if source_name is None:
        source_name = _get_value(item, "name")
    text = str(source_name).strip() if source_name is not None else ""
    return text or "источник"


def _coerce_news_item_line(item: object) -> str:
    """Render a real RSS news item as a compact prompt line.

    Accepts strings, mappings, or objects with common news attributes
    (source_name/title/summary/original_url/published_at).
    """
    if isinstance(item, str):
        text = item.strip()
        return f"- {text}" if text else ""

    source_name = _coerce_news_source_name(item)
    title = str(_get_value(item, "title") or "").strip()
    summary = str(
        _get_value(item, "summary") or _get_value(item, "description") or ""
    ).strip()
    url = str(
        _get_value(item, "original_url")
        or _get_value(item, "url")
        or _get_value(item, "link")
        or ""
    ).strip()
    published_at = _format_news_datetime(
        _get_value(item, "published_at")
        or _get_value(item, "published")
        or _get_value(item, "date")
    )

    # Fallback for unknown objects: use string representation.
    if not any((title, summary, url, published_at)) and not isinstance(item, Mapping):
        # Avoid treating random objects as source-only lines.
        raw = str(item).strip()
        return f"- {raw}" if raw else ""

    meta = f"[{source_name}]"
    if published_at:
        meta = f"{meta} {published_at}"

    main = title or summary
    if title and summary and summary != title:
        main = f"{title} — {summary}"
    if not main:
        main = "(без заголовка)"

    line = f"- {meta} | {main}" if meta else f"- {main}"
    if url:
        line = f"{line} (ссылка: {url})"
    return line


def _extract_news_items(news: object) -> list[object]:
    """Normalize news payload into a list of item objects."""
    if news is None:
        return []
    if isinstance(news, str):
        text = news.strip()
        return [text] if text else []
    if isinstance(news, Mapping):
        # Container shape: {"items": [...]} / {"news": [...]}
        for key in ("items", "news", "results"):
            if key in news:
                value = news[key]
                if value is None:
                    return []
                if isinstance(value, str):
                    text = value.strip()
                    return [text] if text else []
                if isinstance(value, Mapping):
                    return [value]
                if isinstance(value, Sequence) and not isinstance(
                    value, (str, bytes, bytearray)
                ):
                    return list(value)
                return [value]
        # A single mapping news item.
        return [news]
    if isinstance(news, Sequence) and not isinstance(news, (str, bytes, bytearray)):
        return list(news)
    # Unknown object: treat as a single item.
    return [news]


def format_news_block(news: object = None) -> str:
    """Format the real-news slot (feature 005).

    When real news items exist, renders the RSS news block with source/date/title/
    summary/link and an instruction that news is real (not fiction). When empty,
    keeps the reserved empty placeholder block for prompt stability.

    Backward compat: a plain string payload or a sequence of plain strings uses
    the legacy reserved-slot text format.
    """
    if news is None:
        return _EMPTY_NEWS_BLOCK
    if isinstance(news, str):
        text = news.strip()
        if not text:
            return _EMPTY_NEWS_BLOCK
        # Backward compat: preformatted string payload.
        if text.startswith("Новости ("):
            return text
        return f"Новости (слот, feature 005):\n{text}"

    items = _extract_news_items(news)
    if not items:
        return _EMPTY_NEWS_BLOCK

    # Backward compat: a sequence of plain strings keeps legacy slot format.
    if all(isinstance(item, str) for item in items):
        legacy_items = [
            item.strip() for item in items if isinstance(item, str) and item.strip()
        ]
        if not legacy_items:
            return _EMPTY_NEWS_BLOCK
        lines = ["Новости (слот, feature 005):"]
        lines.extend(f"- {item}" for item in legacy_items)
        return "\n".join(lines)

    lines_out: list[str] = []
    for item in items:
        rendered = _coerce_news_item_line(item)
        if rendered:
            lines_out.append(rendered)
    if not lines_out:
        return _EMPTY_NEWS_BLOCK

    lines = ["Новости (реальные, из RSS):"]
    lines.extend(lines_out)
    lines.append(
        "Инструкция: это реальные новости. Можно обсуждать их или упомянуть уместно; "
        "не выдавать за вымышленные истории персонажа."
    )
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
    character: Mapping[str, object] | object | None = None,
    memory_facts: Sequence[object] | None = None,
    memory_summary: str | None = None,
    stories: object = None,
    news: Sequence[object] | object | None = None,
    style: Mapping[str, object] | object | None = None,
    max_history_messages: int = DEFAULT_MAX_HISTORY_MESSAGES,
) -> list[dict[str, str]]:
    """Build an OpenAI-style message list with separated context blocks.

    Block order:
    1. Stable persona (system) - profile.system_prompt or seed fallback
    2. Character meta (system) - explicit name/bio/lore/city/country/friends
    3. Current mood with Russian axis labels (system)
    4. Memory block: relevant facts + past-conversation summary (system)
    5. Style adaptation block (feature 005, system, stable)
    6. Stories slot (fiction only, feature 004, system)
    7. News slot (real RSS news only, feature 005, system)
    8. Bounded recent completed-message window
    9. Current user message

    Domain role ``character`` is mapped to OpenAI ``assistant``. Unsupported
    history roles raise ``ValueError``.

    Full raw history is not injected by default: only the most recent
    ``max_history_messages`` history items are included.
    """
    persona_text = persona.strip() if isinstance(persona, str) else ""
    if not persona_text:
        # Lazy import to avoid circular dependency with app.llm.prompts.
        from app.llm.prompts import load_character_system_prompt

        persona_text = load_character_system_prompt()

    mood_vector: EmotionVector = mood if mood is not None else _NEUTRAL_MOOD

    messages: list[dict[str, str]] = [
        {"role": "system", "content": persona_text},
        {"role": "system", "content": format_character_meta_block(character)},
        {"role": "system", "content": format_mood_block(mood_vector)},
        {
            "role": "system",
            "content": format_memory_block(
                memory_facts=memory_facts,
                memory_summary=memory_summary,
            ),
        },
        {"role": "system", "content": format_style_block(style)},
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
