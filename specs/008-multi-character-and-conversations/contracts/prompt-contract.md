# Contract: Prompt Composition (Feature 008)

## Goal

Ensure the model receives explicit character identity/meta so it can answer “who are you / where are you from / who are your friends / what is your story” consistently with stored profile data.

## Reply Message Order

`build_reply_messages(...)` produces:

1. `system`: persona instructions.
   - source: `profile.system_prompt` when non-empty after trim
   - fallback: `load_character_system_prompt()` (`backend/app/prompts/character_system.txt`)
2. `system`: character meta block (`format_character_meta_block(...)`)
3. `system`: mood block (existing)
4. `system`: memory block (existing, character-scope facts+summary)
5. `system`: style block (existing)
6. `system`: stories slot/block (existing, character-scope)
7. `system`: news block (existing, character-scope)
8. recent bounded chat history (existing)
9. current user message

## Character Meta Block Format

```text
Персонаж:
- Имя: <name or (не задано)>
- Биография: <backstory or (не задано)>
- Город: <city or (не задано)>
- Страна: <country or (не задано)>
- Общий лор: <lore or (не задано)>
- Друзья и отношения:
  - <name>: <relationship or (не указано)> — <notes or (нет заметок)>
  (or "- (нет)")

Инструкция: отвечай от лица этого персонажа. Если спрашивают, как тебя зовут, откуда ты, кто твои друзья или что с тобой было — отвечай строго по указанным выше сведениям и доступной памяти/историям. Если сведений нет, честно скажи, что не знаешь, а не выдумывай противоречащих деталей.
```

## Rules

- Meta block is always present.
- No secrets/keys/tokens included.
- Empty fields rendered explicitly.
- Persona seed text must not forbid using provided persona/meta/memory/story/news context; it must forbid inventing contradicting facts when context is missing.
- Character name must be used for memory attribution/extraction prompts where applicable (`character_name` no longer hardcoded to “Персонаж”).

## Test Cases

- name-only character: prompt contains name and `(не задано)` for missing fields.
- non-empty profile: prompt contains bio/lore/city/country/friends.
- empty `system_prompt`: block 1 uses seed text.
- order is stable: persona -> meta -> mood -> memory -> style -> stories -> news.
- “Как тебя зовут?” integration: fake LLM receives prompt containing character name.
