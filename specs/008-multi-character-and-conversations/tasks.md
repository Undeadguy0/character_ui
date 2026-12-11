# Tasks: Multi-Character, Conversations, and Persona Prompt Block

> **Status (2026-12-11)**: Superseded. The unfinished tasks of this feature
> (T025–T046, character-scoped data APIs, lore suggestions, UI migration, legacy
> cleanup and gates) were consolidated into
> `specs/009-finish-multi-character/` and completed there. Check the 009 task
> file for the authoritative status of that work; do not re-run tasks from here.

**Input**: Design documents from `/specs/008-multi-character-and-conversations/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included (required by spec §3.6 and constitution quality gates; external-integration/fail-safe paths must be covered).

**Organization**: Tasks are grouped by user story. Within phases, tasks are split into **waves** for parallel agents. `[P]` marks tasks safe to run in parallel (different files or simple-merge overlap). Partial file overlap is allowed only where merge is mechanical (imports/router registration/exports).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other `[P]` tasks in same wave
- **[Story]**: User story label (`[US1]`..`[US5]`) for story phases only
- Every task includes exact file path(s)

## User Stories (derived from spec)

- **US1 (P1)**: Character & conversation management with isolation, migration, zero-character state.
- **US2 (P1)**: Persona/meta block in prompt + correct name/bio/lore answers.
- **US3 (P2)**: Character-scoped data APIs/services (mood/memory/stories/news/style) with per-character memory/stories.
- **US4 (P2)**: Lore suggestions (generate pending, accept/reject, audit) by explicit user action.
- **US5 (P3)**: Frontend character/chat management and UI in existing “Дневник” style.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Add migration tooling and base skeleton.

### Wave 1.1 (parallel)

- [X] T001 Add Alembic dependency and migration config in `backend/pyproject.toml`, `backend/uv.lock`, `backend/alembic.ini`, and `backend/alembic/env.py` (async SQLAlchemy engine from `backend/app/db.py`, SQLite batch mode enabled)
- [X] T002 [P] Add feature model/schema/router module skeletons in `backend/app/models/conversation.py`, `backend/app/models/character_friend.py`, `backend/app/models/lore_suggestion.py`, `backend/app/schemas/character.py`, `backend/app/schemas/conversation.py`, `backend/app/schemas/lore_suggestion.py`, `backend/app/api/characters.py`, `backend/app/api/conversations.py`
- [X] T003 [P] Add frontend feature module skeletons in `frontend/src/api/characters.ts`, `frontend/src/api/conversations.ts`, `frontend/src/types/character.ts`, `frontend/src/types/conversation.ts`, `frontend/src/types/loreSuggestion.ts`, `frontend/src/stores/characters.ts`

**Checkpoint**: Project compiles with new empty modules/imports.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, migration, and shared context primitives. BLOCKS all user stories.

### Wave 2.1 (parallel)

- [X] T004 [P] Extend `CharacterProfile` and add `Conversation`/`CharacterFriend`/`LoreSuggestion` ORM models in `backend/app/models/character.py`, `backend/app/models/conversation.py`, `backend/app/models/character_friend.py`, `backend/app/models/lore_suggestion.py`, and export them in `backend/app/models/__init__.py` (fields/constraints per `data-model.md`)
- [X] T005 [P] Update existing ORM relations/scope for character context in `backend/app/models/message.py`, `backend/app/models/memory.py`, `backend/app/models/story.py`, `backend/app/models/mood.py`, `backend/app/models/emotion_log.py`, `backend/app/models/news.py`, `backend/app/models/style.py` (conversation FK for messages; character-scope uniqueness for memory facts/summaries; story character-scope; cascade-safe FKs/indexes)
- [X] T006 [P] Create Alembic revision(s) for Feature 008 in `backend/alembic/versions/*_008_multi_character_conversations.py` (add tables/columns, SQLite batch rebuilds, migrate default character -> conversation id=`default`, preserve existing message rows)

### Wave 2.2 (parallel, after 2.1)

- [X] T007 [P] Update DB/bootstrap lifecycle in `backend/app/db.py`, `backend/app/main.py`, `backend/app/services/character_bootstrap.py` (Alembic-compatible startup, no silent recreation of deleted default character, zero-characters state allowed)
- [X] T008 [P] Add shared context/lookup helpers in `backend/app/dependencies.py`, `backend/app/services/character_service.py`, `backend/app/services/conversation_service.py` (get character/conversation or 404, character-conversation ownership checks, explicit cascade delete helpers)
- [X] T009 [P] Update base schemas for new context in `backend/app/schemas/chat.py`, `backend/app/schemas/character.py`, `backend/app/schemas/conversation.py`, `backend/app/schemas/memory.py`, `backend/app/schemas/news.py`, `backend/app/schemas/story.py`, `backend/app/schemas/style.py`, `backend/app/schemas/mood.py` (IDs/context fields; no secret fields)

**Checkpoint**: Migration applies; models/schemas load; no runtime path force-creates deleted default character.

---

## Phase 3: User Story 1 - Characters & Conversations (Priority: P1) 🎯 MVP

**Goal**: User can create/manage characters and separate chats; existing default data migrates; last character can be deleted leaving valid empty state.

**Independent Test**: On migrated DB, create two characters and one chat each via API; list messages per conversation shows isolation; delete last character leaves zero characters and no auto-recreated default.

### Wave 3.1 (parallel: tests)

- [X] T010 [P] [US1] Add migration regression test in `backend/tests/integration/test_migration_008.py` (pre-008 default data -> Alembic upgrade keeps messages/profile/mood; creates conversation id=`default`; no deleted-default recreation)
- [X] T011 [P] [US1] Add characters API integration tests in `backend/tests/integration/test_characters_api.py` (create/list/get/patch/delete, name required, zero-characters allowed after deleting last, cascade removes related rows)
- [X] T012 [P] [US1] Add conversations API integration tests in `backend/tests/integration/test_conversations_api.py` (create/list/patch/delete conversation under character, conversation ownership enforced, deleting conversation keeps character-level data)

### Wave 3.2 (parallel: implementation)

- [X] T013 [P] [US1] Implement character CRUD/cascade service in `backend/app/services/character_service.py` (create profile+initial mood/style defaults, list/get/patch, declarative friends replace, transactional cascade delete order per `data-model.md`)
- [X] T014 [P] [US1] Implement conversation service in `backend/app/services/conversation_service.py` (create/list/patch/delete; ownership checks; delete messages+conversation only)
- [X] T015 [US1] Implement characters router in `backend/app/api/characters.py` and register it in `backend/app/main.py` (endpoints per `contracts/characters-api.md`, error envelope, no secrets)

### Wave 3.3 (after 3.2, parallel where safe)

- [X] T016 [US1] Implement conversations router in `backend/app/api/conversations.py` and register it in `backend/app/main.py` (conversation CRUD endpoints per `contracts/conversations-chat-api.md`)
- [X] T017 [P] [US1] Update API dependencies/exports for character+conversation services in `backend/app/dependencies.py` and `backend/app/models/__init__.py` (simple-merge wiring only)

**Checkpoint**: US1 passes T010-T012; old chat routes still may exist temporarily but new character/conversation management works.

---

## Phase 4: User Story 2 - Persona Meta in Prompt (Priority: P1)

**Goal**: Character answers identity questions using explicit meta block; prompt order stable; empty system_prompt falls back to seed.

**Independent Test**: Create character with name/bio/lore/city/country/friends and ask “Как тебя зовут?” through chat API with fake LLM; captured prompt contains persona seed/fallback, meta block with name/friends, then mood/memory/style/stories/news in order.

### Wave 4.1 (parallel: tests)

- [X] T018 [P] [US2] Update prompt builder unit tests in `backend/tests/unit/test_prompt_builder.py` (meta block format/empty values, persona fallback to seed when `system_prompt` empty, fixed block order persona->meta->mood->memory->style->stories->news->history->user)
- [X] T019 [P] [US2] Add chat persona integration test in `backend/tests/integration/test_chat_persona_prompt.py` (character-specific name/bio/friends reach fake LLM prompt; “Как тебя зовут?” path uses selected character)

### Wave 4.2 (parallel: implementation)

- [X] T020 [P] [US2] Implement persona/meta prompt composition in `backend/app/services/prompt_builder.py` and `backend/app/llm/prompts.py` (add `format_character_meta_block(...)`, accept persona/meta inputs, keep bounded history behavior)
- [X] T021 [P] [US2] Update seed persona text in `backend/app/prompts/character_system.txt` (remove contradictions forbidding provided personal context; keep rule “do not invent contradicting facts when missing”)

### Wave 4.3 (after 4.2)

- [X] T022 [US2] Refactor chat orchestration to explicit context in `backend/app/services/chat_service.py` (use `character_id`/`conversation_id` args, load profile+friends, pass persona fallback/meta/memory character scope, pass character_name/friends to memory processing, no `DEFAULT_*` runtime dependency)
- [X] T023 [US2] Move chat HTTP endpoints to conversation context in `backend/app/api/conversations.py` and remove legacy `backend/app/api/chat.py` (SSE/retry semantics unchanged except paths/`stream_url`)
- [X] T024 [P] [US2] Update chat/service unit tests for explicit context in `backend/tests/unit/test_chat_service.py` and `backend/tests/unit/test_chat_service_mood.py` (no default constants, persona/meta passed)

**Checkpoint**: US2 passes T018-T019,T024; prompt contract matches `contracts/prompt-contract.md`.

---

## Phase 5: User Story 3 - Character-Scoped Data APIs (Priority: P2)

**Goal**: Mood/memory/stories/news/style operate on selected character; memory/stories shared across chats of same character and isolated across characters.

**Independent Test**: Same character remembers fact in new chat; different character does not. Mood/story/news/style data created for character A is not returned by character B endpoints.

### Wave 5.1 (parallel: tests)

- [ ] T025 [P] [US3] Update memory integration tests in `backend/tests/integration/test_memory_flow.py` (character-scope memory visible across chats of same character, isolated across characters, delete fact by character)
- [ ] T026 [P] [US3] Update mood/story/news/style integration tests in `backend/tests/integration/test_mood_api.py`, `backend/tests/integration/test_story_api.py`, `backend/tests/integration/test_news_api.py`, `backend/tests/integration/test_style_api.py` (new `/api/characters/{character_id}/...` paths and character isolation)
- [ ] T027 [P] [US3] Add cross-character isolation regression test in `backend/tests/integration/test_character_data_isolation.py` (mood journal, stories, news sources/items, style profile/history do not leak between characters)

### Wave 5.2 (parallel: service refactors)

- [ ] T028 [P] [US3] Refactor memory service for character scope in `backend/app/services/memory_service.py` (remove conversation-scope from fact/summary keying and reads, keep fail-safe behavior, use passed `character_name`/known friends)
- [ ] T029 [P] [US3] Refactor story/news/style/mood services for explicit character context in `backend/app/services/story_service.py`, `backend/app/services/news_service.py`, `backend/app/services/style_service.py`, `backend/app/services/mood_service.py` (remove `DEFAULT_CHARACTER_ID` runtime use; preserve fail-safe semantics)

### Wave 5.3 (parallel: routers, simple-merge in main/deps)

- [ ] T030 [P] [US3] Move mood and memory routers to character context in `backend/app/api/mood.py` and `backend/app/api/memory.py` (paths per `contracts/character-data-api.md`, 404 for missing character)
- [ ] T031 [P] [US3] Move stories/news/style routers to character context in `backend/app/api/stories.py`, `backend/app/api/news.py`, `backend/app/api/style.py` (paths per contract; RSS source management under character)
- [ ] T032 [US3] Wire updated routers/dependencies and remove old contextless assumptions in `backend/app/main.py` and `backend/app/dependencies.py` (keep `/api/settings` global)

**Checkpoint**: US3 passes T025-T027; no old contextless mood/memory/news/stories/style routes remain.

---

## Phase 6: User Story 4 - Lore Suggestions (Priority: P2)

**Goal**: User can explicitly request lore suggestions; LLM never applies directly; accept/reject audited.

**Independent Test**: POST suggestion creates pending record without profile change; accept applies fields and stores audit; reject leaves profile unchanged; evaluator/LLM failure returns safe error.

### Wave 6.1 (parallel: tests + service)

- [ ] T033 [P] [US4] Add lore suggestion integration tests in `backend/tests/integration/test_lore_suggestions_api.py` (create pending by explicit POST, list, accept applies+audits, reject no-op on profile, LLM failure does not mutate profile)
- [ ] T034 [P] [US4] Implement lore suggestion service in `backend/app/services/lore_suggestion_service.py` (build prompt/context, create pending suggestion, validate whitelist fields, transactional accept/reject audit updates)

### Wave 6.2 (after 6.1)

- [ ] T035 [US4] Add lore suggestion endpoints in `backend/app/api/characters.py` and schemas in `backend/app/schemas/lore_suggestion.py` (contracts/characters-api.md; explicit user action only)
- [ ] T036 [P] [US4] Add lore suggestion unit tests in `backend/tests/unit/test_lore_suggestion_service.py` (whitelist validation, no direct apply, audit snapshot/status transitions)

**Checkpoint**: US4 passes T033,T036; no automatic lore mutation in chat path.

---

## Phase 7: User Story 5 - Frontend Character/Chat UX (Priority: P3)

**Goal**: UI supports characters/chats, shows persona info, moves character-scoped tabs to selected character, and follows “Дневник” style.

**Independent Test**: User can create/edit/delete character, switch chats, see character name/bio in panel, view memory/news/style for selected character, and see empty state when last character deleted.

### Wave 7.1 (parallel: API/types/stores)

- [ ] T037 [P] [US5] Update frontend API clients for new contracts in `frontend/src/api/chat.ts`, `frontend/src/api/mood.ts`, `frontend/src/api/memory.ts`, `frontend/src/api/news.ts`, `frontend/src/api/style.ts`, `frontend/src/api/characters.ts`, `frontend/src/api/conversations.ts` (character/conversation path params, new retry stream_url)
- [ ] T038 [P] [US5] Update frontend types/stores for selection and context in `frontend/src/types/character.ts`, `frontend/src/types/conversation.ts`, `frontend/src/types/loreSuggestion.ts`, `frontend/src/stores/characters.ts`, `frontend/src/stores/chat.ts`, `frontend/src/stores/mood.ts`, `frontend/src/stores/memory.ts`, `frontend/src/stores/news.ts`, `frontend/src/stores/style.ts`

### Wave 7.2 (parallel: UI components)

- [ ] T039 [P] [US5] Add Characters screen components in `frontend/src/components/characters/CharacterList.vue`, `frontend/src/components/characters/CharacterForm.vue`, `frontend/src/components/characters/LoreSuggestionsPanel.vue` (create/edit/delete with confirmation, lore suggest/accept/reject, Дневник tokens/style)
- [ ] T040 [P] [US5] Update chat/persona UI for selected character/conversation in `frontend/src/components/chat/ChatView.vue`, `frontend/src/components/character/CharacterPanel.vue`, `frontend/src/components/tabs/NewsTab.vue`, `frontend/src/components/tabs/SettingsTab.vue` (conversation picker, name/bio/lore display, RSS sources in character context, settings remains global/non-secret)

### Wave 7.3 (after 7.1-7.2)

- [ ] T041 [US5] Integrate selection/empty-state flow in `frontend/src/App.vue` and `frontend/src/main.ts` (Characters tab/flow, selected character+conversation state, zero-characters CTA, no requests without context)
- [ ] T042 [P] [US5] Update/add frontend tests for new flows in `frontend/src/components/character/CharacterPanel.test.ts`, `frontend/src/components/tabs/SettingsTab.test.ts`, and new tests under `frontend/src/components/characters/*.test.ts` (character create/switch/delete-last empty state, chat context, RSS moved)

**Checkpoint**: US5 manual flow works; frontend tests/build pass for touched areas.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Regression, cleanup, and quality gates.

### Wave 8.1 (parallel)

- [ ] T043 [P] Update legacy integration tests to new contracts in `backend/tests/integration/test_chat_history.py`, `backend/tests/integration/test_chat_persist_before_llm.py`, `backend/tests/integration/test_chat_restart_recovery.py`, `backend/tests/integration/test_chat_sse.py`, `backend/tests/integration/test_chat_news_card.py`, `backend/tests/integration/test_chat_news_style_prompt.py`, `backend/tests/integration/test_evaluator_failure.py`, `backend/tests/integration/test_news_failure_safe.py`, `backend/tests/integration/test_mood_updates_chat.py`, `backend/tests/integration/test_mood_persistence.py`, `backend/tests/integration/test_settings_api.py`
- [ ] T044 [P] Remove dead default-context code paths and update docs in `backend/app/models/message.py`, `backend/app/services/character_bootstrap.py`, `backend/app/dependencies.py`, `frontend/src/api/chat.ts`, `STRUCTURE.md`, `DECISIONS.md` (reflect implemented 008 contract; keep decisions consistent)

### Wave 8.2 (sequential)

- [ ] T045 Run backend quality gates from `backend/` (`uv run pytest`, `uv run ruff check .`, `uv run ruff format . --check`, `uv run mypy app`) and fix regressions in touched files
- [ ] T046 Run frontend checks from `frontend/` (`npm run test`, `npm run build`) and perform quickstart manual smoke from `specs/008-multi-character-and-conversations/quickstart.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 (Setup)**: no dependencies.
- **Phase 2 (Foundational)**: depends on Phase 1; blocks US1-US5.
- **US1 (Phase 3)**: starts after Phase 2; MVP foundation.
- **US2 (Phase 4)**: depends on US1 conversation/character context.
- **US3 (Phase 5)**: depends on US1 context primitives; can run in parallel with US2 after Wave 4.2.
- **US4 (Phase 6)**: depends on US1; can run in parallel with US3/late US2.
- **US5 (Phase 7)**: depends on stable backend contracts from US1-US4.
- **Phase 8 (Polish)**: after desired stories complete.

### User Story Dependency Graph

```text
Setup -> Foundational -> US1 -> US2 -> US5
                     \-> US3 ------/
                     \-> US4 -----/
```

### Parallel Opportunities

- Wave 1.1: T001-T003
- Wave 2.1: T004-T006
- Wave 2.2: T007-T009
- US1: T010-T012 in parallel; T013-T014 in parallel; T017 parallel with T016 wiring
- US2: T018-T019 parallel; T020-T021 parallel; T024 parallel after T022 contract stabilizes
- US3: T025-T027 parallel; T028-T029 parallel; T030-T031 parallel
- US4: T033-T034 parallel; T036 parallel with T035
- US5: T037-T038 parallel; T039-T040 parallel; T042 parallel after integration

## Parallel Execution Examples

### US1

```text
Agent A: T010 backend/tests/integration/test_migration_008.py
Agent B: T011 backend/tests/integration/test_characters_api.py
Agent C: T012 backend/tests/integration/test_conversations_api.py
```

### US2

```text
Agent A: T020 backend/app/services/prompt_builder.py + backend/app/llm/prompts.py
Agent B: T021 backend/app/prompts/character_system.txt
Agent C: T018 backend/tests/unit/test_prompt_builder.py
```

### US3

```text
Agent A: T028 backend/app/services/memory_service.py
Agent B: T029 backend/app/services/story_service.py + news/style/mood services
Agent C: T030 backend/app/api/mood.py + backend/app/api/memory.py
Agent D: T031 backend/app/api/stories.py + backend/app/api/news.py + backend/app/api/style.py
```

## Implementation Strategy

### MVP First (US1 + US2)

1. Complete Phase 1-2.
2. Deliver US1 (characters/conversations/migration/zero-state).
3. Deliver US2 (persona meta prompt fix).
4. **Validate**: create character, ask “Как тебя зовут?”, confirm new chat uses same character memory scope decisions from API/model.

### Incremental Delivery

1. Foundation ready.
2. US1 -> test independently.
3. US2 -> test independently.
4. US3 -> migrate all character-scoped tabs/APIs.
5. US4 -> lore suggestions.
6. US5 -> full UI.

### Notes

- `[P]` means parallel-safe for agents; some tasks intentionally touch nearby registration files (e.g. `backend/app/main.py`, `backend/app/dependencies.py`) and require simple merge.
- Keep SSE event types unchanged; only paths/context/`stream_url` change.
- Do not reintroduce `DEFAULT_CHARACTER_ID`/`DEFAULT_CONVERSATION_ID` runtime behavior.
- Any implementation-time decision/contradiction must be recorded in `DECISIONS.md`.
