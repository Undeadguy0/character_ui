"""Unit tests for prompt assembly (Features 002/003/004/005/006 + 008).

Asserts ``app.services.prompt_builder.build_reply_messages`` returns an
OpenAI-style message list with separate blocks in stable order:

1. stable persona (system) - from profile.system_prompt or seed fallback
2. character meta (system) - explicit name/bio/lore/city/country/friends
3. current mood (system)
4. memory (system)
5. style (system)
6. stories (system)
7. news (system)
8. recent bounded chat history
9. current user message

Also asserts ``format_character_meta_block`` renders the 008 contract format.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

import pytest
from app.emotions.types import EmotionAxis, EmotionVector
from app.services.prompt_builder import (
    build_reply_messages,
    format_character_meta_block,
)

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

_CHARACTER: dict[str, object] = {
    "name": "Мира",
    "backstory": "Живёт в Калининграде и любит море.",
    "lore": "Ведёт дневник наблюдений.",
    "city": "Калининград",
    "country": "Россия",
    "friends": [
        {"name": "Алексей", "relationship": "друг", "notes": "любит кофе"},
    ],
}

_NAME_ONLY_CHARACTER: dict[str, object] = {
    "name": "Одинокий персонаж",
    "backstory": "",
    "lore": None,
    "city": "",
    "country": None,
    "friends": [],
}


def _build(
    *,
    persona: str = _PERSONA,
    mood: EmotionVector | None = None,
    history: Sequence[Mapping[str, str]] | None = None,
    user_message: str = _USER_MESSAGE,
    character: Mapping[str, object] | object | None = _CHARACTER,
) -> list[dict[str, str]]:
    """Call the builder with keyword args (pure, deterministic)."""
    return build_reply_messages(
        history=list(history if history is not None else _HISTORY),
        user_message=user_message,
        persona=persona,
        mood=mood if mood is not None else _MOOD,
        character=character,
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


def _meta_message(messages: Sequence[Mapping[str, str]]) -> Mapping[str, str]:
    """Character meta block: system message with the persona meta header."""
    matches = [
        m
        for m in _system_messages(messages)
        if m["content"].startswith("Персонаж:")
        and "Инструкция:" in m["content"]
        and "Имя:" in m["content"]
    ]
    assert len(matches) == 1, "character meta must be exactly one system message"
    return matches[0]


def test_build_reply_messages_has_separate_persona_meta_mood_and_history_blocks() -> (
    None
):
    """Assembled prompt has distinct persona, meta, mood, and history layers."""
    messages = _build()

    assert isinstance(messages, list)
    assert all(isinstance(m, dict) for m in messages)
    assert all("role" in m and "content" in m for m in messages)

    persona_msg = _persona_message(messages)
    meta_msg = _meta_message(messages)
    mood_msg = _mood_message(messages)
    assert persona_msg is not meta_msg
    assert persona_msg is not mood_msg
    assert meta_msg is not mood_msg
    assert "UNIQUE_PERSONA_MARKER_7f3a" in persona_msg["content"]
    assert "UNIQUE_PERSONA_MARKER_7f3a" not in meta_msg["content"]
    assert "UNIQUE_PERSONA_MARKER_7f3a" not in mood_msg["content"]
    assert meta_msg["content"].startswith("Персонаж:")
    assert "Имя: Мира" in meta_msg["content"]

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


def _memory_message(messages: Sequence[Mapping[str, str]]) -> Mapping[str, str]:
    """Memory block: system message containing the memory heading."""
    matches = [
        m for m in _system_messages(messages) if "Память персонажа:" in m["content"]
    ]
    assert len(matches) == 1, "memory must be exactly one system message"
    return matches[0]


def _stories_message(messages: Sequence[Mapping[str, str]]) -> Mapping[str, str]:
    """Stories slot: reserved feature-004 system placeholder/block."""
    matches = [
        m
        for m in _system_messages(messages)
        if "Сюжетные истории (слот, feature 004):" in m["content"]
    ]
    assert len(matches) == 1, "stories slot must be exactly one system message"
    return matches[0]


def _news_message(messages: Sequence[Mapping[str, str]]) -> Mapping[str, str]:
    """News slot: reserved feature-005 system placeholder/block."""
    matches = [
        m
        for m in _system_messages(messages)
        if "Новости (слот, feature 005):" in m["content"]
    ]
    assert len(matches) == 1, "news slot must be exactly one system message"
    return matches[0]


def _real_news_message(messages: Sequence[Mapping[str, str]]) -> Mapping[str, str]:
    """Real RSS news block: system message with the real-news heading."""
    matches = [
        m
        for m in _system_messages(messages)
        if "Новости (реальные, из RSS):" in m["content"]
    ]
    assert len(matches) == 1, "real news block must be exactly one system message"
    return matches[0]


def _style_message(messages: Sequence[Mapping[str, str]]) -> Mapping[str, str]:
    """Style adaptation block: system message with the style heading."""
    matches = [
        m
        for m in _system_messages(messages)
        if "Стиль общения (адаптация):" in m["content"]
    ]
    assert len(matches) == 1, "style must be exactly one system message"
    return matches[0]


def test_prompt_block_order_meta_mood_memory_style_stories_news_history_user() -> None:
    """Prompt blocks follow the required order before recent history and user turn."""
    history = [
        {"role": "user", "content": "Старое сообщение 1"},
        {"role": "character", "content": "Старый ответ 1"},
        {"role": "user", "content": "Старое сообщение 2"},
        {"role": "character", "content": "Старый ответ 2"},
    ]
    messages = build_reply_messages(
        history=history,
        user_message="Текущее сообщение",
        persona=_PERSONA,
        mood=_MOOD,
        character=_CHARACTER,
        memory_facts=[
            {
                "subject_type": "user",
                "subject_name": "Аня",
                "content": "любит чай",
            }
        ],
        memory_summary="Пользователь и персонаж уже обсуждали чай.",
        stories=None,
        news=None,
        max_history_messages=10,
    )

    persona_msg = _persona_message(messages)
    meta_msg = _meta_message(messages)
    mood_msg = _mood_message(messages)
    memory_msg = _memory_message(messages)
    style_msg = _style_message(messages)
    stories_msg = _stories_message(messages)
    news_msg = _news_message(messages)

    persona_idx = messages.index(dict(persona_msg))
    meta_idx = messages.index(dict(meta_msg))
    mood_idx = messages.index(dict(mood_msg))
    memory_idx = messages.index(dict(memory_msg))
    style_idx = messages.index(dict(style_msg))
    stories_idx = messages.index(dict(stories_msg))
    news_idx = messages.index(dict(news_msg))

    assert (
        persona_idx
        < meta_idx
        < mood_idx
        < memory_idx
        < style_idx
        < stories_idx
        < news_idx
    )

    non_system = [m for m in messages if m["role"] != "system"]
    assert non_system == [
        {"role": "user", "content": "Старое сообщение 1"},
        {"role": "assistant", "content": "Старый ответ 1"},
        {"role": "user", "content": "Старое сообщение 2"},
        {"role": "assistant", "content": "Старый ответ 2"},
        {"role": "user", "content": "Текущее сообщение"},
    ]
    assert messages[news_idx + 1 :] == non_system


def test_memory_block_includes_relevant_facts_and_summary() -> None:
    """Memory block contains relevant facts and past-conversation summary."""
    messages = build_reply_messages(
        history=[],
        user_message="Напомни, что я люблю?",
        persona=_PERSONA,
        mood=_MOOD,
        character=_CHARACTER,
        memory_facts=[
            {
                "subject_type": "user",
                "subject_name": "Пользователь",
                "content": "любит зелёный чай",
            },
            "персонаж обещал рекомендовать новые сорта чая",
        ],
        memory_summary="Ранее пользователь говорил, что пьёт чай по утрам.",
    )

    memory_content = _memory_message(messages)["content"]
    assert "Релевантные факты:" in memory_content
    assert "любит зелёный чай" in memory_content
    assert "персонаж обещал рекомендовать новые сорта чая" in memory_content
    assert "Краткое содержание прошлых разговоров:" in memory_content
    assert "Ранее пользователь говорил, что пьёт чай по утрам." in memory_content


def test_stories_and_news_slots_are_present_and_explicitly_empty() -> None:
    """Stories/news slots are present as explicit reserved empty placeholders."""
    messages = build_reply_messages(
        history=[],
        user_message="Привет",
        persona=_PERSONA,
        mood=_MOOD,
        character=_CHARACTER,
        memory_facts=None,
        memory_summary=None,
        stories=None,
        news=None,
    )

    stories_content = _stories_message(messages)["content"]
    news_content = _news_message(messages)["content"]

    assert "Сюжетные истории (слот, feature 004):" in stories_content
    assert "(пока нет)" in stories_content
    assert "Новости (слот, feature 005):" in news_content
    assert "(пока нет)" in news_content


def test_full_raw_history_not_injected_when_exceeding_default_window() -> None:
    """Only the bounded recent window is included when history exceeds default 10."""
    history = [
        {"role": "user" if index % 2 == 0 else "character", "content": f"msg-{index}"}
        for index in range(1, 13)  # 12 messages, older than default window
    ]

    messages = build_reply_messages(
        history=history,
        user_message="текущее",
        persona=_PERSONA,
        mood=_MOOD,
        character=_CHARACTER,
    )

    non_system = [m for m in messages if m["role"] != "system"]
    contents = [m["content"] for m in non_system]

    # Default window is 10: oldest two raw messages must be excluded.
    assert "msg-1" not in contents
    assert "msg-2" not in contents
    assert contents[:10] == [
        "msg-3",
        "msg-4",
        "msg-5",
        "msg-6",
        "msg-7",
        "msg-8",
        "msg-9",
        "msg-10",
        "msg-11",
        "msg-12",
    ]
    assert contents[-1] == "текущее"
    assert len(non_system) == 11  # 10 recent history + current user message


def test_stories_slot_renders_real_timeline_entries_with_fiction_marker() -> None:
    """Real story entries render with [вымысел] marker and date/title/content."""
    messages = build_reply_messages(
        history=[],
        user_message="Что нового?",
        persona=_PERSONA,
        mood=_MOOD,
        character=_CHARACTER,
        stories=[
            {
                "happened_at": "2026-05-10 14:30",
                "title": "Встреча в парке",
                "content": "Случайно встретила старого друга и долго гуляла.",
                "is_fiction": True,
            },
            {
                "happened_at": "2026-05-10 18:00",
                "title": "Вечерний чай",
                "content": "Пила чай и читала письма.",
                "is_fiction": True,
            },
        ],
        news=None,
    )

    stories_content = _stories_message(messages)["content"]
    assert stories_content.startswith("Сюжетные истории (слот, feature 004):")
    assert "(пока нет)" not in stories_content
    assert stories_content.count("[вымысел]") == 2
    assert "2026-05-10 14:30" in stories_content
    assert "Встреча в парке" in stories_content
    assert "Случайно встретила старого друга и долго гуляла." in stories_content
    assert "2026-05-10 18:00" in stories_content
    assert "Вечерний чай" in stories_content
    assert "Пила чай и читала письма." in stories_content

    # Stories must not leak into the separate news slot.
    news_content = _news_message(messages)["content"]
    assert "Новости (слот, feature 005):" in news_content
    assert "(пока нет)" in news_content
    assert "Встреча в парке" not in news_content
    assert "Вечерний чай" not in news_content


def test_stories_slot_empty_placeholder_when_no_stories() -> None:
    """Empty/None stories keep explicit placeholder (no fabricated events)."""
    for empty_value in (None, [], "", "   "):
        messages = build_reply_messages(
            history=[],
            user_message="Привет",
            persona=_PERSONA,
            mood=_MOOD,
            character=_CHARACTER,
            stories=empty_value,
            news=None,
        )
        stories_content = _stories_message(messages)["content"]
        assert stories_content == "Сюжетные истории (слот, feature 004):\n(пока нет)"


def test_news_slot_stays_separate_when_stories_present() -> None:
    """Real stories and real news render in their own slots without leaking."""
    messages = build_reply_messages(
        history=[],
        user_message="Привет",
        persona=_PERSONA,
        mood=_MOOD,
        character=_CHARACTER,
        stories=[
            {
                "happened_at": "2026-05-10 09:00",
                "title": "Утренняя прогулка",
                "content": "Прошла по набережной и кормила чаек.",
                "is_fiction": True,
            }
        ],
        news=["В городе открылся новый парк."],
    )

    stories_content = _stories_message(messages)["content"]
    news_content = _news_message(messages)["content"]

    assert "[вымысел]" in stories_content
    assert "Утренняя прогулка" in stories_content
    assert "Прошла по набережной и кормила чаек." in stories_content
    assert "В городе открылся новый парк." not in stories_content

    assert "Новости (слот, feature 005):" in news_content
    assert "В городе открылся новый парк." in news_content
    assert "(пока нет)" not in news_content
    assert "Утренняя прогулка" not in news_content
    assert "[вымысел]" not in news_content


def test_block_order_preserved_with_real_stories_and_news() -> None:
    """Order stays persona, meta, mood, memory, style, stories, news, history, user."""
    history = [
        {"role": "user", "content": "старое сообщение"},
        {"role": "character", "content": "старый ответ"},
    ]
    messages = build_reply_messages(
        history=history,
        user_message="текущее сообщение",
        persona=_PERSONA,
        mood=_MOOD,
        character=_CHARACTER,
        memory_facts=["любит чай"],
        memory_summary="Пили чай.",
        stories=[
            {
                "happened_at": "2026-05-10 12:00",
                "title": "Случай в кафе",
                "content": "Уронила ложку и рассмеялась.",
                "is_fiction": True,
            }
        ],
        news=["Новая выставка в музее."],
        max_history_messages=10,
    )

    persona_msg = _persona_message(messages)
    meta_msg = _meta_message(messages)
    mood_msg = _mood_message(messages)
    memory_msg = _memory_message(messages)
    style_msg = _style_message(messages)
    stories_msg = _stories_message(messages)
    news_msg = _news_message(messages)

    persona_idx = messages.index(dict(persona_msg))
    meta_idx = messages.index(dict(meta_msg))
    mood_idx = messages.index(dict(mood_msg))
    memory_idx = messages.index(dict(memory_msg))
    style_idx = messages.index(dict(style_msg))
    stories_idx = messages.index(dict(stories_msg))
    news_idx = messages.index(dict(news_msg))

    assert (
        persona_idx
        < meta_idx
        < mood_idx
        < memory_idx
        < style_idx
        < stories_idx
        < news_idx
    )

    stories_content = stories_msg["content"]
    assert "[вымысел]" in stories_content
    assert "Случай в кафе" in stories_content
    assert "Уронила ложку и рассмеялась." in stories_content

    news_content = news_msg["content"]
    assert "Новая выставка в музее." in news_content
    assert "Случай в кафе" not in news_content

    non_system = [m for m in messages if m["role"] != "system"]
    assert non_system == [
        {"role": "user", "content": "старое сообщение"},
        {"role": "assistant", "content": "старый ответ"},
        {"role": "user", "content": "текущее сообщение"},
    ]
    assert messages[news_idx + 1 :] == non_system


def test_stories_instruction_metadata_renders_instruction_and_items() -> None:
    """Stories container with items+instruction renders instruction and items (T022)."""
    messages = build_reply_messages(
        history=[],
        user_message="Как прошёл день?",
        persona=_PERSONA,
        mood=_MOOD,
        character=_CHARACTER,
        stories={
            "instruction": (
                "Можно ненавязчиво упомянуть недавнее событие, если это уместно."
            ),
            "items": [
                {
                    "happened_at": "2026-05-10 16:00",
                    "title": "Письмо от друга",
                    "content": "Получила неожиданное письмо от старого друга.",
                    "is_fiction": True,
                }
            ],
        },
        news=None,
    )

    stories_content = _stories_message(messages)["content"]
    assert "Сюжетные истории (слот, feature 004):" in stories_content
    assert (
        "Можно ненавязчиво упомянуть недавнее событие, если это уместно."
        in stories_content
    )
    assert "[вымысел]" in stories_content
    assert "2026-05-10 16:00" in stories_content
    assert "Письмо от друга" in stories_content
    assert "Получила неожиданное письмо от старого друга." in stories_content

    # Instruction appears before the rendered item.
    instruction_idx = stories_content.index("Можно ненавязчиво упомянуть")
    item_idx = stories_content.index("[вымысел]")
    assert instruction_idx < item_idx

    # Container instruction must not leak into other blocks.
    assert "Можно ненавязчиво упомянуть" not in _persona_message(messages)["content"]
    assert "Можно ненавязчиво упомянуть" not in _news_message(messages)["content"]


def test_real_news_block_rendered_in_news_slot_with_rss_format() -> None:
    """Real RSS news items render in the news slot using the feature-005 format."""
    messages = build_reply_messages(
        history=[],
        user_message="Что нового в городе?",
        persona=_PERSONA,
        mood=_MOOD,
        character=_CHARACTER,
        stories=None,
        news=[
            {
                "source_name": "Калининград.Ru",
                "published_at": "2026-05-10 09:00",
                "title": "Открылся новый парк",
                "summary": "В центре города открыли парк после реконструкции",
                "original_url": "https://example.com/news/park",
            }
        ],
    )

    news_content = _real_news_message(messages)["content"]
    assert news_content.startswith("Новости (реальные, из RSS):")
    assert (
        "- [Калининград.Ru] 2026-05-10 09:00 | Открылся новый парк — "
        "В центре города открыли парк после реконструкции "
        "(ссылка: https://example.com/news/park)"
    ) in news_content
    assert (
        "Инструкция: это реальные новости. Можно обсуждать их или упомянуть уместно; "
        "не выдавать за вымышленные истории персонажа."
    ) in news_content
    # Real news block replaces the empty reserved placeholder.
    assert "Новости (слот, feature 005):" not in news_content
    assert "(пока нет)" not in news_content


def test_empty_news_slot_preserved_when_no_news() -> None:
    """Empty news input keeps the reserved feature-005 slot placeholder."""
    for empty_value in (None, [], "", "   "):
        messages = build_reply_messages(
            history=[],
            user_message="Привет",
            persona=_PERSONA,
            mood=_MOOD,
            character=_CHARACTER,
            stories=None,
            news=empty_value,
        )

        news_content = _news_message(messages)["content"]
        assert news_content == "Новости (слот, feature 005):\n(пока нет)"
        # No real-news marker/instruction when there is no news.
        assert "Новости (реальные, из RSS):" not in news_content
        assert "не выдавать за вымышленные истории персонажа" not in news_content


def test_stories_and_real_news_remain_separate_blocks_without_mixing() -> None:
    """Fictional stories and real RSS news stay in separate labeled blocks."""
    messages = build_reply_messages(
        history=[],
        user_message="Что обсудим?",
        persona=_PERSONA,
        mood=_MOOD,
        character=_CHARACTER,
        stories=[
            {
                "happened_at": "2026-05-10 14:30",
                "title": "Встреча в парке",
                "content": "Случайно встретила старого друга и долго гуляла.",
                "is_fiction": True,
            }
        ],
        news=[
            {
                "source_name": "Городские вести",
                "published_at": "2026-05-10 09:00",
                "title": "Новая выставка в музее",
                "summary": "Открылась выставка местных художников",
                "original_url": "https://example.com/news/museum",
            }
        ],
    )

    stories_content = _stories_message(messages)["content"]
    news_content = _real_news_message(messages)["content"]

    # Stories block: fiction slot/marker only, no real-news payload.
    assert stories_content.startswith("Сюжетные истории (слот, feature 004):")
    assert "[вымысел]" in stories_content
    assert "Встреча в парке" in stories_content
    assert "Случайно встретила старого друга и долго гуляла." in stories_content
    assert "Новости (реальные, из RSS):" not in stories_content
    assert "Городские вести" not in stories_content
    assert "Новая выставка в музее" not in stories_content
    assert "https://example.com/news/museum" not in stories_content
    assert "не выдавать за вымышленные истории персонажа" not in stories_content

    # News block: real RSS marker/instruction only, no fictional story payload.
    assert news_content.startswith("Новости (реальные, из RSS):")
    assert "Городские вести" in news_content
    assert "Новая выставка в музее" in news_content
    assert "Открылась выставка местных художников" in news_content
    assert "https://example.com/news/museum" in news_content
    assert "не выдавать за вымышленные истории персонажа" in news_content
    assert "Сюжетные истории (слот, feature 004):" not in news_content
    assert "[вымысел]" not in news_content
    assert "Встреча в парке" not in news_content
    assert "Случайно встретила старого друга и долго гуляла." not in news_content


def test_real_news_block_keeps_prompt_order_after_stories_slot() -> None:
    """Real RSS news occupies the news slot after stories and before history."""
    history = [
        {"role": "user", "content": "старое сообщение"},
        {"role": "character", "content": "старый ответ"},
    ]
    messages = build_reply_messages(
        history=history,
        user_message="текущее сообщение",
        persona=_PERSONA,
        mood=_MOOD,
        character=_CHARACTER,
        memory_facts=["любит чай"],
        memory_summary="Пили чай.",
        stories=[
            {
                "happened_at": "2026-05-10 12:00",
                "title": "Случай в кафе",
                "content": "Уронила ложку и рассмеялась.",
                "is_fiction": True,
            }
        ],
        news=[
            {
                "source_name": "Калининград.Ru",
                "published_at": "2026-05-10 09:00",
                "title": "Открылся новый парк",
                "summary": "В центре города открыли парк после реконструкции",
                "original_url": "https://example.com/news/park",
            }
        ],
        max_history_messages=10,
    )

    persona_idx = messages.index(dict(_persona_message(messages)))
    meta_idx = messages.index(dict(_meta_message(messages)))
    mood_idx = messages.index(dict(_mood_message(messages)))
    memory_idx = messages.index(dict(_memory_message(messages)))
    style_idx = messages.index(dict(_style_message(messages)))
    stories_idx = messages.index(dict(_stories_message(messages)))
    news_idx = messages.index(dict(_real_news_message(messages)))

    assert (
        persona_idx
        < meta_idx
        < mood_idx
        < memory_idx
        < style_idx
        < stories_idx
        < news_idx
    )

    non_system = [m for m in messages if m["role"] != "system"]
    assert non_system == [
        {"role": "user", "content": "старое сообщение"},
        {"role": "assistant", "content": "старый ответ"},
        {"role": "user", "content": "текущее сообщение"},
    ]
    assert messages[news_idx + 1 :] == non_system


def test_style_block_present_and_stable_with_defaults() -> None:
    """Style block is always present and uses stable defaults when style is missing."""
    messages = build_reply_messages(
        history=[],
        user_message="Привет",
        persona=_PERSONA,
        mood=_MOOD,
        character=_CHARACTER,
        memory_facts=None,
        memory_summary=None,
        stories=None,
        news=None,
        style=None,
    )

    style_content = _style_message(messages)["content"]
    assert style_content.startswith("Стиль общения (адаптация):")
    assert "- инициатива: 50/100 (коридор 20..90)" in style_content
    assert "- длина ответов: 50/100 (коридор 20..90)" in style_content
    assert "- формальность: 30/100 (коридор 10..80)" in style_content
    assert "- юмор: 50/100 (коридор 10..90)" in style_content
    assert "- важность тем: 50/100 (коридор 20..90)" in style_content
    assert (
        "Инструкция: соблюдай эти параметры в ответе, "
        "но не ломай базовую личность персонажа."
    ) in style_content

    # Same result when style argument is omitted entirely (default None).
    omitted_style_messages = build_reply_messages(
        history=[],
        user_message="Привет",
        persona=_PERSONA,
        mood=_MOOD,
        character=_CHARACTER,
        memory_facts=None,
        memory_summary=None,
        stories=None,
        news=None,
    )
    assert _style_message(omitted_style_messages)["content"] == style_content


def test_style_block_reflects_updated_values_and_keeps_structure() -> None:
    """Style block reflects updated profile values while keeping stable structure."""
    updated_style = {
        "parameters": {
            "initiative": {"value": 55, "min": 20, "max": 90},
            "verbosity": {"value": 45, "min": 20, "max": 90},
            "formality": {"value": 35, "min": 10, "max": 80},
            "humor": {"value": 60, "min": 10, "max": 90},
            "topic_focus": {"value": 50, "min": 20, "max": 90},
        }
    }

    messages = build_reply_messages(
        history=[],
        user_message="Расскажи что-нибудь",
        persona=_PERSONA,
        mood=_MOOD,
        character=_CHARACTER,
        memory_facts=["любит чай"],
        memory_summary="Обсуждали чай.",
        stories=None,
        news=None,
        style=updated_style,
    )

    style_content = _style_message(messages)["content"]
    assert style_content.startswith("Стиль общения (адаптация):")
    assert "- инициатива: 55/100 (коридор 20..90)" in style_content
    assert "- длина ответов: 45/100 (коридор 20..90)" in style_content
    assert "- формальность: 35/100 (коридор 10..80)" in style_content
    assert "- юмор: 60/100 (коридор 10..90)" in style_content
    assert "- важность тем: 50/100 (коридор 20..90)" in style_content
    assert (
        "Инструкция: соблюдай эти параметры в ответе, "
        "но не ломай базовую личность персонажа."
    ) in style_content

    default_content = _style_message(
        build_reply_messages(
            history=[],
            user_message="Расскажи что-нибудь",
            persona=_PERSONA,
            mood=_MOOD,
            character=_CHARACTER,
            style=None,
        )
    )["content"]
    assert style_content != default_content
    # Structure stays stable (same heading/labels/instruction, different values).
    for label in (
        "инициатива",
        "длина ответов",
        "формальность",
        "юмор",
        "важность тем",
    ):
        assert label in style_content
        assert label in default_content
    assert "Инструкция:" in style_content


def test_prompt_block_order_includes_style_before_stories_news_history() -> None:
    """Full block order includes meta and style before stories/news
    and before history/user."""
    history = [
        {"role": "user", "content": "Старое сообщение"},
        {"role": "character", "content": "Старый ответ"},
    ]
    messages = build_reply_messages(
        history=history,
        user_message="Текущее сообщение",
        persona=_PERSONA,
        mood=_MOOD,
        character=_CHARACTER,
        memory_facts=["любит чай"],
        memory_summary="Пили чай.",
        stories=[
            {
                "happened_at": "2026-05-10 12:00",
                "title": "Случай в кафе",
                "content": "Уронила ложку и рассмеялась.",
                "is_fiction": True,
            }
        ],
        news=[
            {
                "source_name": "Калининград.Ru",
                "published_at": "2026-05-10 09:00",
                "title": "Открылся новый парк",
                "summary": "В центре города открыли парк после реконструкции",
                "original_url": "https://example.com/news/park",
            }
        ],
        style={
            "parameters": {
                "initiative": {"value": 55, "min": 20, "max": 90},
                "verbosity": {"value": 45, "min": 20, "max": 90},
                "formality": {"value": 35, "min": 10, "max": 80},
                "humor": {"value": 60, "min": 10, "max": 90},
                "topic_focus": {"value": 50, "min": 20, "max": 90},
            }
        },
        max_history_messages=10,
    )

    persona_idx = messages.index(dict(_persona_message(messages)))
    meta_idx = messages.index(dict(_meta_message(messages)))
    mood_idx = messages.index(dict(_mood_message(messages)))
    memory_idx = messages.index(dict(_memory_message(messages)))
    style_idx = messages.index(dict(_style_message(messages)))
    stories_idx = messages.index(dict(_stories_message(messages)))
    news_idx = messages.index(dict(_real_news_message(messages)))

    assert (
        persona_idx
        < meta_idx
        < mood_idx
        < memory_idx
        < style_idx
        < stories_idx
        < news_idx
    )

    non_system = [m for m in messages if m["role"] != "system"]
    assert non_system == [
        {"role": "user", "content": "Старое сообщение"},
        {"role": "assistant", "content": "Старый ответ"},
        {"role": "user", "content": "Текущее сообщение"},
    ]
    assert messages[news_idx + 1 :] == non_system

    # Sanity check: style block is the updated one, not defaults.
    style_content = _style_message(messages)["content"]
    assert "- инициатива: 55/100 (коридор 20..90)" in style_content
    assert "- юмор: 60/100 (коридор 10..90)" in style_content


def test_format_character_meta_block_renders_full_profile() -> None:
    """Meta block renders name/bio/lore/city/country/friends per contract."""
    block = format_character_meta_block(
        {
            "name": "Мира",
            "backstory": "Живёт у моря и любит наблюдать за людьми.",
            "lore": "Ведёт дневник наблюдений.",
            "city": "Калининград",
            "country": "Россия",
            "friends": [
                {"name": "Алексей", "relationship": "друг", "notes": "любит кофе"},
                {"name": "Лена", "relationship": "соседка", "notes": ""},
            ],
        }
    )

    assert block.startswith("Персонаж:")
    assert "- Имя: Мира" in block
    assert "- Биография: Живёт у моря и любит наблюдать за людьми." in block
    assert "- Город: Калининград" in block
    assert "- Страна: Россия" in block
    assert "- Общий лор: Ведёт дневник наблюдений." in block
    assert "- Друзья и отношения:" in block
    assert "- Алексей: друг — любит кофе" in block
    # Empty notes render as (нет заметок) per contract.
    assert "- Лена: соседка — (нет заметок)" in block
    assert "Инструкция:" in block
    assert "отвечай от лица этого персонажа" in block
    assert "не выдумывай противоречащих деталей" in block


def test_format_character_meta_block_renders_empty_values() -> None:
    """Empty/missing character fields are rendered explicitly."""
    block = format_character_meta_block(_NAME_ONLY_CHARACTER)

    assert "- Имя: Одинокий персонаж" in block
    assert "- Биография: (не задано)" in block
    assert "- Город: (не задано)" in block
    assert "- Страна: (не задано)" in block
    assert "- Общий лор: (не задано)" in block
    assert "- Друзья и отношения:" in block
    assert "- (нет)" in block
    # No leaked "None" / empty placeholders.
    assert "None" not in block


def test_name_only_character_prompt_contains_name_and_explicit_empty_markers() -> None:
    """Name-only character: prompt meta contains name and (не задано) markers."""
    messages = build_reply_messages(
        history=[],
        user_message="Как тебя зовут?",
        persona=_PERSONA,
        mood=_MOOD,
        character=_NAME_ONLY_CHARACTER,
    )

    meta_content = _meta_message(messages)["content"]
    assert "- Имя: Одинокий персонаж" in meta_content
    assert "- Биография: (не задано)" in meta_content
    assert "- Город: (не задано)" in meta_content
    assert "- Страна: (не задано)" in meta_content
    assert "- Общий лор: (не задано)" in meta_content
    assert "- (нет)" in meta_content


def test_meta_block_is_always_present_in_prompt() -> None:
    """Meta block is present even when character has minimal data."""
    messages = build_reply_messages(
        history=[],
        user_message="Привет",
        persona=_PERSONA,
        mood=_MOOD,
        character={"name": "Тест"},
    )

    meta_msg = _meta_message(messages)
    assert meta_msg["role"] == "system"
    assert "Имя: Тест" in meta_msg["content"]


def test_persona_fallback_uses_seed_when_system_prompt_empty() -> None:
    """Empty/whitespace persona falls back to seed character_system prompt."""
    from app.llm.prompts import load_character_system_prompt

    seed = load_character_system_prompt()
    assert seed  # sanity: seed file exists

    for empty_persona in ("", "   ", "\n\t"):
        messages = build_reply_messages(
            history=[],
            user_message="Привет",
            persona=empty_persona,
            mood=_MOOD,
            character=_CHARACTER,
        )
        persona_msg = messages[0]
        assert persona_msg["role"] == "system"
        assert persona_msg["content"] == seed
        # Meta block remains second.
        meta_msg = _meta_message(messages)
        assert messages.index(dict(meta_msg)) == 1


def test_persona_fallback_not_used_when_system_prompt_present() -> None:
    """Non-empty persona is used as-is (no seed fallback)."""
    from app.llm.prompts import load_character_system_prompt

    seed = load_character_system_prompt()
    messages = build_reply_messages(
        history=[],
        user_message="Привет",
        persona=_PERSONA,
        mood=_MOOD,
        character=_CHARACTER,
    )

    persona_msg = _persona_message(messages)
    assert persona_msg["content"] == _PERSONA
    assert persona_msg["content"] != seed
