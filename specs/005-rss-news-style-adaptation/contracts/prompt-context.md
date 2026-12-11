# Contract: Prompt Context (Feature 005 additions)

## Builder signature (additive)

`build_reply_messages(...)` adds optional args:
- `news: Sequence[object] | object | None = None` (real news items; existing reserved slot becomes populated)
- `style: Mapping[str, object] | object | None = None` (current style profile)

Existing callers remain valid (defaults keep previous behavior).

## Block order

1. System: persona (stable traits)
2. System: current mood
3. System: memory (facts + summary)
4. System: style adaptation block (new, stable)
5. System: stories slot (fiction only, feature 004)
6. System: news slot (real RSS news only, feature 005)
7. Recent completed non-system messages (bounded window)
8. Current user message

## News block format

When items exist:
```text
Новости (реальные, из RSS):
- [источник] YYYY-MM-DD HH:MM | Заголовок — краткое описание (ссылка: https://...)
Инструкция: это реальные новости. Можно обсуждать их или упомянуть уместно; не выдавать за вымышленные истории персонажа.
```

When empty: keep existing reserved empty block (`Новости (слот, feature 005):\n(пока нет)`).

## Style block format

```text
Стиль общения (адаптация):
- инициатива: 55/100 (коридор 20..90)
- длина ответов: 45/100 (коридор 20..90)
- формальность: 35/100 (коридор 10..80)
- юмор: 60/100 (коридор 10..90)
- важность тем: 50/100 (коридор 20..90)
Инструкция: соблюдай эти параметры в ответе, но не ломай базовую личность персонажа.
```

## Invariants

- News never includes `StoryEvent` fiction.
- Stories never include RSS news.
- Style block reflects active profile (including reset defaults).
- No secrets (RSS credentials/API keys) in prompt blocks.
