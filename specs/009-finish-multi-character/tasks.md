# Tasks: Finish Multi-Character Mode

**Input**: Design documents from `/specs/009-finish-multi-character/`
**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included (required by spec FR-013/FR-014/SC-003 and existing 008 TDD tasks T025-T027 already committed as red tests).

**Organization**: Tasks grouped by user story. Waves inside each phase maximize parallelism (different files = parallel agents). All tasks follow `- [ ] TXXX [P?] [US?] ...` format.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on incomplete tasks in same wave)
- **[Story]**: `[US1]`..`[US4]` maps to spec.md user stories
- Exact file paths included in every task

## User Story Mapping

- **US1 (P1)**: Данные персонажа изолированы и доступны (character-scoped data APIs, isolation, 404, no default)
- **US2 (P1)**: Работа с персонажами и чатами через интерфейс
- **US3 (P2)**: Правки lore только по подтверждению пользователя
- **US4 (P2)**: Предсказуемое поведение после обновления (regressions/cleanup/gates/smoke)

## Phase 1: Setup (Shared Context)

**Purpose**: Confirm baseline and align working context for parallel agent work.

- [x] T001 Review 009 spec/plan/contracts and 008 baseline artifacts in `specs/009-finish-multi-character/` and `specs/008-multi-character-and-conversations/`; capture current failing/legacy touchpoints in `specs/009-finish-multi-character/research.md` notes if needed
- [x] T002 [P] Verify backend/frontend dependency baselines and existing test commands in `backend/pyproject.toml` and `frontend/package.json` (no new deps unless required)
- [x] T003 [P] Confirm 008-red tests T025-T027 status and current route/client drift in `specs/008-multi-character-and-conversations/tasks.md`, `backend/app/api/*.py`, `frontend/src/api/*.ts`

**Checkpoint**: Baseline known; no code changes required.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared backend primitives that block US1/US3 implementation.

**⚠️ CRITICAL**: Complete before US1/US3 router/service rewrites.

### Wave 2.1 (parallel)

- [x] T004 [P] Add reusable character-existence/404 helper for character-scoped routers in `backend/app/dependencies.py` (or `backend/app/api/_context.py`) returning not-found when character missing; MUST NOT create default character
- [x] T005 [P] Add/confirm lore suggestion Pydantic schemas (create response, list response, accept/reject response, error detail shape for `no_suggestions`/generation failure) in `backend/app/schemas/lore_suggestion.py`
- [x] T006 [P] Add frontend lore suggestion types aligned to 009 contract in `frontend/src/types/loreSuggestion.ts`

### Wave 2.2 (sequential, small)

- [x] T007 Wire new shared helpers/exports for backend routers in `backend/app/dependencies.py` and `backend/app/schemas/__init__.py` (only if needed by imports)

**Checkpoint**: Shared context/typing primitives ready; US1 and US3 can proceed in parallel.

---

## Phase 3: User Story 1 - Данные персонажа изолированы и доступны (Priority: P1) 🎯 MVP

**Goal**: Mood/memory/stories/news/style (including RSS sources) work per character, isolated, 404-safe, no default-character fallback.

**Independent Test**: On clean DB create 2 characters; add memory/story/RSS source/style/mood-journal data to each; each sees only own data; missing character returns 404; no hidden default created.

### Wave 3.1 — Tests/spec alignment (parallel)

- [x] T008 [P] [US1] Update/confirm character-scope mood integration assertions in `backend/tests/integration/test_mood_journal.py` and `backend/tests/integration/test_mood_persistence.py` for `/api/characters/{character_id}/mood*` and 404 on missing character
      Note: coverage lives in `backend/tests/integration/test_mood_api.py` (`test_mood_journal_is_isolated_between_characters`) and `test_mood_persistence.py`; the two suggested filenames never existed.
- [x] T009 [P] [US1] Update/confirm memory isolation integration tests in `backend/tests/integration/test_memory_flow.py` for character-scope facts (shared across chats of same character, isolated across characters, delete scoped fact)
- [x] T010 [P] [US1] Update/confirm stories/news/style integration tests in `backend/tests/integration/test_story_timeline.py`, `backend/tests/integration/test_news_sources.py`, `backend/tests/integration/test_style_feedback.py` for character-scoped routes and RSS source ownership
      Note: coverage lives in `test_story_api.py`, `test_news_api.py`, `test_style_api.py`, plus the consolidated `test_character_data_isolation.py`.

### Wave 3.2 — Backend domain migration (parallel, different files)

- [x] T011 [P] [US1] Refactor mood router to `/api/characters/{character_id}/mood` and `/journal` with character existence check in `backend/app/api/mood.py`; remove `DEFAULT_CHARACTER_ID` usage
- [x] T012 [P] [US1] Refactor memory router to `/api/characters/{character_id}/memory/facts` (list/delete) with character existence check in `backend/app/api/memory.py`; remove `DEFAULT_CHARACTER_ID`/`DEFAULT_CONVERSATION_ID` runtime usage
- [x] T013 [P] [US1] Refactor stories router to `/api/characters/{character_id}/stories` and `/generate` with character existence check in `backend/app/api/stories.py`; remove default context assumptions
- [x] T014 [P] [US1] Refactor news/router source+items+refresh endpoints to `/api/characters/{character_id}/news*` in `backend/app/api/news.py`; enforce character ownership for sources/items and 404 for missing character/source
- [x] T015 [P] [US1] Refactor style router to `/api/characters/{character_id}/style*` (``, `/history`, `/feedback`, `/requests`, `/reset`) in `backend/app/api/style.py`; remove default context assumptions

### Wave 3.3 — Service/dependency alignment (parallel where files differ)

- [x] T016 [P] [US1] Update mood service/context loading for explicit character_id and missing-character behavior in `backend/app/services/mood_service.py` (preserve decay/journal semantics)
- [x] T017 [P] [US1] Update memory service API usage for character-scope facts/summaries in `backend/app/services/memory_service.py` (shared across same-character chats, no conversation-default fallback)
- [x] T018 [P] [US1] Update stories service for explicit character scope in `backend/app/services/story_service.py` (preserve fictional story behavior)
- [x] T019 [P] [US1] Update news service for explicit character-owned sources/items/refresh in `backend/app/services/news_service.py` (preserve fail-safe refresh behavior)
- [x] T020 [P] [US1] Update style service for explicit character scope in `backend/app/services/style_service.py` (preserve bounds/reset/history semantics)

### Wave 3.4 — Wiring (sequential)

- [x] T021 [US1] Wire character-scoped routers/dependencies and remove contextless assumptions in `backend/app/main.py` and `backend/app/dependencies.py` (keep `/api/settings` global)
- [x] T022 [US1] Run focused US1 backend tests for mood/memory/stories/news/style and fix regressions in touched files (`backend/tests/integration/test_mood_api.py`, `test_mood_persistence.py`, `test_memory_flow.py`, `test_story_api.py`, `test_news_api.py`, `test_style_api.py`, `test_character_data_isolation.py`)

**Checkpoint**: US1 independently passes; no old contextless mood/memory/news/stories/style routes.

---

## Phase 4: User Story 3 - Правки lore только по подтверждению пользователя (Priority: P2)

**Goal**: User can request lore suggestions explicitly; accept/reject applies only by user action; generation failure/no-op is safe.

**Independent Test**: Generate pending suggestion for character, accept => profile changed and audited; reject => unchanged; LLM failure/no-op => clear message, no pending row, no profile mutation.

### Wave 4.1 — Tests (parallel)

- [x] T023 [P] [US3] Add/confirm lore suggestion integration tests in `backend/tests/integration/test_lore_suggestions_api.py` (explicit POST create pending, list, accept applies+audits, reject no-op, missing character 404, generation failure/no-op creates no row)
- [x] T024 [P] [US3] Add/confirm lore suggestion unit tests in `backend/tests/unit/test_lore_suggestion_service.py` (whitelist validation, no direct apply, status transitions, no-row on no-op/failure)

### Wave 4.2 — Backend implementation (parallel, different files)

- [x] T025 [P] [US3] Implement lore suggestion service in `backend/app/services/lore_suggestion_service.py` (explicit generate, no-op/failure => clear error + no DB row, accept transactional apply + audit snapshot, reject status-only)
- [x] T026 [P] [US3] Implement lore suggestions API router in `backend/app/api/lore_suggestions.py` for `POST/GET /api/characters/{character_id}/lore-suggestions` and `POST .../{suggestion_id}/accept|reject`
- [x] T027 [P] [US3] Add lore suggestion service dependency/provider in `backend/app/dependencies.py` and export schema/model wiring as needed in `backend/app/schemas/__init__.py`

### Wave 4.3 — Wiring (sequential)

- [x] T028 [US3] Register lore suggestions router in `backend/app/main.py` and ensure character delete cascade still covers lore suggestions in `backend/app/services/character_service.py`
- [x] T029 [US3] Run focused US3 tests in `backend/tests/integration/test_lore_suggestions_api.py` and `backend/tests/unit/test_lore_suggestion_service.py`; fix regressions
      Fixed a real wiring bug found here: the router declared its own `get_lore_suggestion_service` without the LLM client, so live generation always returned `generation_failed`. It now uses the shared dependency (`LoreSuggestionServiceDep`) and imports the service error types directly (the old fallback stub classes broke `except` clauses).

**Checkpoint**: US3 independently passes; lore never mutates silently.

---

## Phase 5: User Story 2 - Работа с персонажами и чатами через интерфейс (Priority: P1)

**Goal**: UI works with new character/conversation model; no old `/api/chat/*` usage; RSS sources managed per character.

**Independent Test**: In browser create character, create chat, send/receive reply, switch chats, edit character, manage RSS sources in character context, refresh page, delete character.

### Wave 5.1 — Frontend API clients/types (parallel)

- [x] T030 [P] [US2] Replace old chat API client with conversation-scoped endpoints in `frontend/src/api/chat.ts` (list messages, create message, retry, SSE stream URL from response)
- [x] T031 [P] [US2] Update character-scoped data API clients in `frontend/src/api/mood.ts`, `frontend/src/api/memory.ts`, `frontend/src/api/stories.ts` (add if missing), `frontend/src/api/news.ts`, `frontend/src/api/style.ts` to use `/api/characters/{character_id}/...`
- [x] T032 [P] [US2] Add lore suggestions API client in `frontend/src/api/loreSuggestions.ts` and extend character/conversation types as needed in `frontend/src/types/character.ts`, `frontend/src/types/conversation.ts`, `frontend/src/types/loreSuggestion.ts`

### Wave 5.2 — Stores/state (parallel, different files)

- [x] T033 [P] [US2] Update chat store for selected conversation context and new API in `frontend/src/stores/chat.ts` (remove old default chat assumptions)
- [x] T034 [P] [US2] Update mood/memory/news/style stores to require selected character context in `frontend/src/stores/mood.ts`, `frontend/src/stores/memory.ts`, `frontend/src/stores/news.ts`, `frontend/src/stores/style.ts`
- [x] T035 [P] [US2] Add lore suggestions store (or extend characters store) in `frontend/src/stores/loreSuggestions.ts` / `frontend/src/stores/characters.ts` for generate/list/accept/reject flows

### Wave 5.3 — UI components (parallel, different files)

- [x] T036 [P] [US2] Create/update character management components in `frontend/src/components/characters/CharacterList.vue`, `CharacterForm.vue`, `CharacterCard.vue` (create/edit/delete with confirmation, empty state CTA)
- [x] T037 [P] [US2] Update chat components for conversation picker/empty states in `frontend/src/components/chat/ChatPanel.vue` and related chat components under `frontend/src/components/chat/`
- [x] T038 [P] [US2] Update character panel to show selected character name/bio/lore/city/friends in `frontend/src/components/character/CharacterPanel.vue`
- [x] T039 [P] [US2] Update tabs for selected-character context and RSS source ownership in `frontend/src/components/tabs/NewsTab.vue`, `frontend/src/components/tabs/MemoryTab.vue`, `frontend/src/components/tabs/StyleTab.vue`, `frontend/src/components/tabs/MoodJournalTab.vue` (only where present/needed)
- [x] T040 [P] [US2] Add lore suggestion UI (request, pending/history list, accept/reject, clear no-op/error message) in `frontend/src/components/characters/LoreSuggestionsPanel.vue` (or existing character component path)

### Wave 5.4 — App wiring and frontend tests (mixed)

- [x] T041 [US2] Wire character/conversation selection and new tabs/screens in `frontend/src/App.vue` and store exports in `frontend/src/stores/index.ts` (zero-character empty state, no hidden default)
- [x] T042 [P] [US2] Update/add frontend tests for API/store/components in `frontend/src/components/character/CharacterPanel.test.ts`, `frontend/src/components/tabs/SettingsTab.test.ts`, and new/updated tests under `frontend/src/components/characters/` and `frontend/src/stores/` as needed
      Added `frontend/src/components/characters/CharacterList.test.ts` (list/card/empty/error), `CharacterForm.test.ts` (validation, create payload, edit prefill, cancel), `LoreSuggestionsPanel.test.ts` (render, accept, reject, no-op/failure, no character).

**Checkpoint**: UI end-to-end flow works on new contracts; no old chat API calls.

---

## Phase 6: User Story 4 - Предсказуемое поведение после обновления (Priority: P2)

**Goal**: No legacy default-mode behavior, tests/checks green, smoke passes.

**Independent Test**: Full backend/frontend checks pass; manual smoke from `specs/009-finish-multi-character/quickstart.md` passes on clean DB.

### Wave 6.1 — Legacy test migration (parallel)

- [x] T043 [P] [US4] Update legacy backend integration tests to new character/conversation contracts in `backend/tests/integration/test_chat_history.py`, `test_chat_persist_before_llm.py`, `test_chat_restart_recovery.py`, `test_chat_sse.py`, `test_chat_news_card.py`, `test_chat_news_style_prompt.py`
- [x] T044 [P] [US4] Update remaining legacy backend tests for new context in `backend/tests/integration/test_evaluator_failure.py`, `test_news_failure_safe.py`, `test_mood_updates_chat.py`, `test_mood_persistence.py`, `test_settings_api.py`, `test_migration_008.py` (only where contract changed)

### Wave 6.2 — Dead code cleanup (parallel, after confirming replacements)

- [x] T045 [P] [US4] Remove dead default-context runtime code paths and stale comments/imports in `backend/app/models/message.py`, `backend/app/services/character_bootstrap.py`, `backend/app/api/*`, `backend/app/services/*` (keep migration-safe compatibility only where required)
- [x] T046 [P] [US4] Remove stale frontend default-chat assumptions/old endpoints and align copy in `frontend/src/api/chat.ts`, `frontend/src/stores/chat.ts`, `frontend/src/components/*`, `frontend/src/styles` only if needed for empty-state consistency

### Wave 6.3 — Quality gates and smoke (sequential)

- [x] T047 [US4] Run backend gates from `backend/`: `uv run pytest`, `uv run ruff check .`, `uv run ruff format . --check`, `uv run mypy app`; fix regressions in touched files
- [x] T048 [US4] Run frontend gates from `frontend/`: `npm run test`, `npm run build`; fix regressions in touched files
- [x] T049 [US4] Perform manual smoke per `specs/009-finish-multi-character/quickstart.md` and record any deviations in `DECISIONS.md` only if a real ambiguity/decision occurred
      Smoke run against the live Docker stack: create character → chat → SSE reply with persona → all character-scoped sections 200 → unknown character 404 → legacy routes 404 → lore generate/accept/reject → cross-character isolation → cascade delete → zero-state. No new decisions needed.

**Checkpoint**: All gates green; quickstart smoke passes.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Small cross-story consistency fixes after gates.

- [x] T050 [P] Update feature-adjacent docs/contracts notes if implementation required clarifications in `specs/009-finish-multi-character/contracts/*.md` and `specs/009-finish-multi-character/quickstart.md` (no behavior drift)
      `quickstart.md` repo-root path corrected to the real working copy; contracts needed no change.
- [x] T051 Run final focused regression for changed areas (`uv run pytest -q` targeted + frontend tests) and ensure no secrets/log noise in touched code paths

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 (Setup)**: no dependencies.
- **Phase 2 (Foundational)**: depends on Phase 1; blocks US1 and US3.
- **Phase 3 (US1)**: depends on Phase 2.
- **Phase 4 (US3)**: depends on Phase 2; can run in parallel with US1 (different files, except final wiring in `main.py`/`dependencies.py`).
- **Phase 5 (US2)**: depends on stable backend contracts from US1 and US3 (Wave 5.1 can start after contracts fixed; wiring/tests after backend green).
- **Phase 6 (US4)**: depends on US1-US3 and most of US2.
- **Phase 7 (Polish)**: after US4.

### User Story Dependencies

- **US1 (P1)**: starts after Foundational; no dependency on US2/US3.
- **US3 (P2)**: starts after Foundational; no dependency on US2; integrates with character model only.
- **US2 (P1)**: depends on US1+US3 API contracts.
- **US4 (P2)**: depends on US1-US3 implementation and US2 contract migration.

### Parallel Opportunities (max agents)

- **Wave 2.1**: T004, T005, T006 (3 agents)
- **Wave 3.1**: T008, T009, T010 (3 agents)
- **Wave 3.2**: T011-T015 (5 agents, one per domain router)
- **Wave 3.3**: T016-T020 (5 agents, one per domain service)
- **Wave 4.1**: T023, T024 (2 agents)
- **Wave 4.2**: T025, T026, T027 (3 agents)
- **US1 + US3 overlap**: after T007, Waves 3.1/3.2/3.3 can run in parallel with 4.1/4.2 (coordinate only T021/T028 on `main.py`/`dependencies.py`)
- **Wave 5.1**: T030, T031, T032 (3 agents)
- **Wave 5.2**: T033, T034, T035 (3 agents)
- **Wave 5.3**: T036-T040 (5 agents)
- **Wave 6.1**: T043, T044 (2 agents)
- **Wave 6.2**: T045, T046 (2 agents)

## Parallel Example: User Story 1

```bash
# Wave 3.2 (run 5 agents in parallel):
Task: "T011 [US1] Refactor mood router in backend/app/api/mood.py"
Task: "T012 [US1] Refactor memory router in backend/app/api/memory.py"
Task: "T013 [US1] Refactor stories router in backend/app/api/stories.py"
Task: "T014 [US1] Refactor news router in backend/app/api/news.py"
Task: "T015 [US1] Refactor style router in backend/app/api/style.py"

# Wave 3.3 (run 5 agents in parallel after/alongside router contracts settle):
Task: "T016 [US1] Update mood service in backend/app/services/mood_service.py"
Task: "T017 [US1] Update memory service in backend/app/services/memory_service.py"
Task: "T018 [US1] Update stories service in backend/app/services/story_service.py"
Task: "T019 [US1] Update news service in backend/app/services/news_service.py"
Task: "T020 [US1] Update style service in backend/app/services/style_service.py"
```

## Parallel Example: User Story 2

```bash
# Wave 5.1 (3 agents):
Task: "T030 [US2] Replace old chat API client in frontend/src/api/chat.ts"
Task: "T031 [US2] Update mood/memory/stories/news/style API clients in frontend/src/api/*.ts"
Task: "T032 [US2] Add lore suggestion API client/types in frontend/src/api/loreSuggestions.ts and frontend/src/types/*"

# Wave 5.3 (5 agents):
Task: "T036 [US2] Character management components in frontend/src/components/characters/*"
Task: "T037 [US2] Chat conversation picker in frontend/src/components/chat/*"
Task: "T038 [US2] Character panel identity in frontend/src/components/character/CharacterPanel.vue"
Task: "T039 [US2] Character-scoped tabs in frontend/src/components/tabs/*"
Task: "T040 [US2] Lore suggestions panel in frontend/src/components/characters/LoreSuggestionsPanel.vue"
```

## Implementation Strategy

### MVP First (US1 only)

1. Complete Phase 1 + Phase 2.
2. Complete Phase 3 (US1).
3. **STOP and VALIDATE**: character-scoped data APIs pass and no default fallback.
4. Demo backend isolation.

### Incremental Delivery

1. Setup + Foundational.
2. US1 → backend data isolation green.
3. US3 → lore suggestions green (can overlap with US1).
4. US2 → UI switched to new contracts.
5. US4 → legacy cleanup + full gates + smoke.

### Parallel Team Strategy

With multiple agents:

1. One agent does Phase 1/2 wiring.
2. After Phase 2: 5 agents on US1 routers, 5 on US1 services, 2-3 on US3 in parallel.
3. After backend contracts stable: 5 agents on frontend components, 3 on API/stores.
4. Final 2 agents split legacy test migration + cleanup, then 1 agent runs gates/smoke.

## Notes

- `[P]` means different files / no incomplete dependency.
- US3 is labeled `[US3]` to match spec.md (Lore suggestions) even though delivered in parallel with US1.
- Keep `/api/settings` global (do not move to character scope).
- Do not reintroduce `DEFAULT_CHARACTER_ID` / `DEFAULT_CONVERSATION_ID` runtime fallbacks.
- Lore generation failure/no-op must show clear message and create no pending suggestion/DB mutation.
