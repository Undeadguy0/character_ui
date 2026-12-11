---

description: "Task list for Web Interface feature implementation"
---

# Tasks: Web Interface

**Input**: Design documents from `specs/006-web-interface/`
**Prerequisites**: `specs/006-web-interface/plan.md` (required), `specs/006-web-interface/spec.md` (required), `specs/006-web-interface/research.md`, `specs/006-web-interface/data-model.md`, `specs/006-web-interface/contracts/ui-api.md`, `specs/006-web-interface/quickstart.md`

**Tests**: Included where required by constitution/plan (failure-path coverage for changed external-integration touchpoints and UI regression checks for critical flows).

**Organization**: Tasks are grouped by user story. Within each phase, work is split into **waves** with maximum parallelism for subagent runs: tasks in the same wave touch different files and can run in parallel; the next wave starts after the previous wave completes.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story label (`[US1]`..`[US4]`) for story-phase tasks only
- Every task includes exact file path(s)

## Path Conventions

- Backend: `backend/app/`, `backend/tests/`
- Frontend: `frontend/src/`
- Design reference (read-only): `design/STYLEGUIDE.md`, `design/tokens.css`, `design/mockups/`
- Feature docs: `specs/006-web-interface/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Align frontend tooling/styles with the "Дневник" design handoff and prepare test scaffolding.

### Wave 1.1 (parallel)

- [X] T001 [P] Add Pinia dependency and Vue test tooling (vitest, @vue/test-utils, jsdom) in `frontend/package.json` and update `frontend/package-lock.json`
- [X] T002 [P] Replace placeholder theme tokens with "Дневник" design tokens from `design/tokens.css` in `frontend/src/styles/tokens.css` (preserve `data-theme` light/dark and `prefers-color-scheme` behavior)
- [X] T003 [P] Create Vitest config for Vue components in `frontend/vite.config.ts` and add test script/setup in `frontend/package.json` and `frontend/src/test/setup.ts`

### Wave 1.2 (parallel, after 1.1)

- [X] T004 [P] Rework global base styles/typography for "Дневник" (Lora headings, Golos Text body, IBM Plex Mono meta, focus-visible, reduced-motion) in `frontend/src/styles/base.css` and `frontend/index.html`
- [X] T005 [P] Add frontend API error/type helpers shared by all tabs (ErrorResponse parsing, safe message fallback, no secret logging) in `frontend/src/api/client.ts` and `frontend/src/types/api.ts`
- [X] T006 [P] Initialize Pinia app bootstrap in `frontend/src/main.ts` and create store barrel/index in `frontend/src/stores/index.ts`

**Checkpoint**: Frontend builds with Pinia/test setup and "Дневник" base styling.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared backend/frontend contracts and app shell that ALL user stories depend on.

**⚠️ CRITICAL**: No user story work starts until this phase is complete.

### Wave 2.1 — Backend settings + chat-contract foundation (parallel)

- [X] T007 [P] Create non-secret settings ORM model in `backend/app/models/settings.py` (single-row config: `id`, `llm_provider_kind`, `llm_base_url` nullable, `llm_model`, `evaluator_provider_kind`, `evaluator_display_name`, `evaluator_config` JSON non-secret, `updated_at`; no API key/token/password fields)
- [X] T008 [P] Create settings Pydantic schemas in `backend/app/schemas/settings.py` (GET/PUT shapes with `api_key_configured` booleans, write-only optional `api_key` inputs that are never returned, validation for provider kind and HTTP(S) URLs)
- [X] T009 [P] Extend chat schema/model for chat timeline card support in `backend/app/schemas/chat.py` and `backend/app/models/message.py` (support distinct news-card timeline item fields/metadata: `source_name`, `original_url`, `title/summary`, `is_fiction=false`; keep user/character SSE reply contract backward compatible)
- [X] T010 [P] Add frontend domain types for mood/memory/news/style/settings in `frontend/src/types/mood.ts`, `frontend/src/types/memory.ts`, `frontend/src/types/news.ts`, `frontend/src/types/style.ts`, and `frontend/src/types/settings.ts` (mirror `specs/006-web-interface/contracts/ui-api.md`; secret fields are write-only input names only)

### Wave 2.2 — Backend services/API wiring (parallel after 2.1)

- [X] T011 [P] Implement settings service in `backend/app/services/settings_service.py` (read/update non-secret settings, report `api_key_configured` from env/server-side state, accept write-only secret replacement without persisting/echoing value, clear/ignore empty secret input)
- [X] T012 [P] Extend chat service for news-card timeline items in `backend/app/services/chat_service.py` (persist/list news-card message type safely; never represent fictional story as `news_card`; preserve retry/no-duplicate semantics)
- [X] T013 [P] Add settings API router in `backend/app/api/settings.py` (GET `/api/settings`, PUT `/api/settings` per `specs/006-web-interface/contracts/ui-api.md`; return configured booleans only; no secrets in response/logs)

### Wave 2.3 — Backend integration + app registration (sequential where same files)

- [X] T014 Register settings model/router/dependency wiring in `backend/app/models/__init__.py`, `backend/app/dependencies.py`, and `backend/app/main.py`
- [X] T015 [P] Add backend integration tests for settings secret-safety contract in `backend/tests/integration/test_settings_api.py` (GET/PUT never return secret, write-only replacement keeps/updates configured status, invalid URL/provider returns validation error)
- [X] T016 [P] Add backend integration test for chat news-card contract extension in `backend/tests/integration/test_chat_news_card.py` (news card listed as distinct type with source URL; user/character retry flow unchanged)

### Wave 2.4 — Frontend shared shell/stores (parallel)

- [X] T017 [P] Create API modules for existing backends in `frontend/src/api/mood.ts`, `frontend/src/api/memory.ts`, `frontend/src/api/news.ts`, `frontend/src/api/style.ts`, and `frontend/src/api/settings.ts` (use `frontend/src/api/client.ts`; no secret read-back)
- [X] T018 [P] Create Pinia stores skeletons with loading/empty/error state in `frontend/src/stores/chat.ts`, `frontend/src/stores/mood.ts`, `frontend/src/stores/memory.ts`, `frontend/src/stores/news.ts`, `frontend/src/stores/style.ts`, and `frontend/src/stores/settings.ts`
- [X] T019 [P] Build "Дневник" app shell layout (header, chat area, character panel slot, tabs area, responsive desktop/mobile containers) in `frontend/src/App.vue` and `frontend/src/components/common/AppTabs.vue`

**Checkpoint**: Foundation ready — settings API exists, chat contract supports required message types, shared stores/API/shell are in place; US1–US4 can proceed.

---

## Phase 3: User Story 1 - Hold a Conversation in the Chat (Priority: P1) 🎯 MVP

**Goal**: User can chat with the character, see user/character/news-card message types, see "печатает…", give 👍/👎 feedback, and recover failed replies with Retry without duplicate user messages.

**Independent Test**: Open UI, send message, observe typing then character reply; render a news card with source link and a fiction-labeled story item distinctly; force reply failure and confirm error + Retry keeps original user message and no duplicate; submit 👍/👎 and see selected state.

### Wave 3.1 — Tests and store logic (parallel)

- [ ] T020 [P] [US1] Add Vitest tests for chat timeline/retry/feedback rendering in `frontend/src/components/chat/ChatView.test.ts` (user/character/news_card rendering, typing indicator, error+Retry visible, no duplicate user message after retry, feedback selected state)
- [ ] T021 [P] [US1] Extend chat store for timeline, SSE status, retry, and feedback state in `frontend/src/stores/chat.ts` (map API messages to timeline items, preserve partial-failure behavior, prevent duplicate user message on retry, store per-message feedback state)

### Wave 3.2 — UI components (parallel, different files)

- [ ] T022 [P] [US1] Implement chat timeline message rendering for user/character/news_card in `frontend/src/components/chat/MessageList.vue` and `frontend/src/components/chat/MessageBubble.vue` (distinct visual styles; Russian labels; accessible timestamps/status)
- [ ] T023 [P] [US1] Implement real-news card component with original-source link in `frontend/src/components/chat/NewsCard.vue` (shows source name/title/summary, opens original URL, marked as real news not fiction)
- [ ] T024 [P] [US1] Implement chat input and typing indicator states in `frontend/src/components/chat/ChatInput.vue` and `frontend/src/components/chat/TypingIndicator.vue` (disable empty send, show "печатает…" during pending/streaming, keep input usable after error)

### Wave 3.3 — Integration (sequential, same files)

- [ ] T025 [US1] Integrate ChatView with store/SSE stream, retry action, and 👍/👎 feedback calls in `frontend/src/components/chat/ChatView.vue` and `frontend/src/api/chat.ts` (use existing `/api/chat/*` + `/api/style/feedback`; on retry reuse same message id; show clear Russian error with Retry)
- [ ] T026 [US1] Add fiction-story timeline block rendering distinct from news cards in `frontend/src/components/chat/MessageList.vue` and `frontend/src/components/chat/NewsCard.vue` (visible "Вымысел" label/badge for story items; no real-source news styling for fiction)
- [ ] T027 [US1] Wire responsive chat-first layout in `frontend/src/App.vue` and `frontend/src/styles/base.css` (desktop/mobile composition per `design/mockups/`, primary chat actions reachable on narrow screens)

**Checkpoint**: US1 is independently functional and demoable (MVP).

---

## Phase 4: User Story 2 - See the Character's Mood and Emotional Context (Priority: P2)

**Goal**: User sees current mood summary, mood journal with reason, and hideable emotional-background progress bars.

**Independent Test**: Trigger a mood change via conversation, open character panel and journal to see updated mood and reasoned entry; open/hide emotional-background progress bars; reload and confirm latest mood/journal still visible.

### Wave 4.1 (parallel)

- [ ] T028 [P] [US2] Implement mood store loading/refresh logic in `frontend/src/stores/mood.ts` (fetch `/api/mood` and `/api/mood/journal`, handle loading/empty/error, newest-first journal)
- [ ] T029 [P] [US2] Create character panel mood summary component in `frontend/src/components/character/CharacterPanel.vue` (current mood label/summary, refresh-safe rendering, Russian UI text)
- [ ] T030 [P] [US2] Create emotional-background progress bars component in `frontend/src/components/character/MoodBars.vue` (6 axes joy/anger/sadness/fear/interest/trust, progress-bar visualization, show/hide control)

### Wave 4.2 (parallel after 4.1)

- [ ] T031 [P] [US2] Create mood journal component in `frontend/src/components/character/EmotionJournal.vue` (time, axis, delta, reason, confidence/source context; empty state)
- [ ] T032 [US2] Integrate mood panel into app shell with hide/show emotional background state in `frontend/src/App.vue` and `frontend/src/components/character/CharacterPanel.vue` (hidden state does not block chat; mobile-accessible toggle)

### Wave 4.3 (parallel after 4.2)

- [ ] T033 [P] [US2] Add Vitest coverage for mood panel/journal visibility and hide-show behavior in `frontend/src/components/character/CharacterPanel.test.ts`
- [ ] T034 [US2] Refresh mood state after chat completion/evaluation events in `frontend/src/stores/chat.ts` and `frontend/src/stores/mood.ts` (journal/mood stay consistent after new reply)

**Checkpoint**: US2 works independently; mood is visible and explainable.

---

## Phase 5: User Story 3 - Review Memory, News, and Communication Style (Priority: P3)

**Goal**: User can review/delete memory facts, view real news and open sources, and inspect/reset communication style with visible reasons.

**Independent Test**: Open Memory tab to view and delete a fact; open News tab and open original source; open Style tab to see current values and history ("what/why"), then Reset and see defaults restored.

### Wave 5.1 — Stores (parallel)

- [ ] T035 [P] [US3] Implement memory store actions in `frontend/src/stores/memory.ts` (list facts, delete fact, optimistic removal with rollback on error, empty/error states)
- [ ] T036 [P] [US3] Implement news store actions in `frontend/src/stores/news.ts` (list sources/items, refresh, source CRUD hooks for settings reuse, clear error handling)
- [ ] T037 [P] [US3] Implement style store actions in `frontend/src/stores/style.ts` (load profile/history, apply feedback result refresh, reset style, empty/error states)

### Wave 5.2 — Tab components (parallel, different files)

- [ ] T038 [P] [US3] Implement Memory tab UI in `frontend/src/components/tabs/MemoryTab.vue` (fact list, readable metadata, delete action, empty state "пока нет фактов")
- [ ] T039 [P] [US3] Implement News tab UI in `frontend/src/components/tabs/NewsTab.vue` (real news list, source name/date, original-source link, refresh action, explicit separation from fiction)
- [ ] T040 [P] [US3] Implement Style tab UI in `frontend/src/components/tabs/StyleTab.vue` (current parameters, history showing what changed and why, reset button with confirmation/result state)

### Wave 5.3 — Wiring and tests (parallel)

- [ ] T041 [US3] Wire tabs into `frontend/src/components/common/AppTabs.vue` and `frontend/src/App.vue` (Memory/Новости/Стиль tabs, mobile/desktop navigation, preserve selected tab state)
- [ ] T042 [P] [US3] Add Vitest coverage for Memory/Style tab critical actions in `frontend/src/components/tabs/MemoryTab.test.ts` and `frontend/src/components/tabs/StyleTab.test.ts` (delete fact, empty state, reset style, history reason visible)

**Checkpoint**: US3 works independently; memory/news/style are transparent and controllable.

---

## Phase 6: User Story 4 - Configure Providers and Sources Safely (Priority: P4)

**Goal**: User can configure LLM provider, RSS sources, and evaluator provider in Settings; secrets remain write-only and never exposed.

**Independent Test**: Open Settings, change non-secret provider settings and RSS sources, save and reopen to confirm persistence; verify saved secret shows only configured/not configured and cannot be read back; entering a new secret allows show/hide only for newly typed value before save.

### Wave 6.1 — Backend/settings contract hardening (parallel)

- [ ] T043 [P] [US4] Implement safe settings persistence/update rules in `backend/app/services/settings_service.py` (non-secret fields persisted; secret inputs write-only; empty input means unchanged; no secret in returned payload/logs)
- [ ] T044 [P] [US4] Add/adjust settings API validation and error mapping in `backend/app/api/settings.py` and `backend/app/schemas/settings.py` (actionable Russian errors, invalid provider/URL rejected, configured booleans only)

### Wave 6.2 — Frontend settings UI (parallel)

- [ ] T045 [P] [US4] Implement settings store in `frontend/src/stores/settings.ts` (load/save settings, track configured status, keep secret inputs local/write-only, clear secret inputs after successful save)
- [ ] T046 [P] [US4] Implement Settings tab UI in `frontend/src/components/tabs/SettingsTab.vue` (LLM provider/model/base URL, RSS sources management, evaluator provider settings; configured/not configured indicators; write-only secret inputs with show/hide for newly typed value only)

### Wave 6.3 — Integration and security checks (parallel)

- [ ] T047 [US4] Wire Settings tab and RSS source management flows in `frontend/src/components/common/AppTabs.vue`, `frontend/src/components/tabs/SettingsTab.vue`, and `frontend/src/stores/news.ts` (reuse `/api/news/sources` CRUD; show save/error states)
- [ ] T048 [P] [US4] Add Vitest tests for secret-safe settings behavior in `frontend/src/components/tabs/SettingsTab.test.ts` (no stored secret rendered after load/save, configured status shown, show/hide toggles only typed value)
- [ ] T049 [P] [US4] Extend backend settings integration tests for secret non-exposure in `backend/tests/integration/test_settings_api.py` (response body contains no submitted secret value; logs/errors remain secret-free for failure path)

**Checkpoint**: US4 works independently; settings are usable and secret-safe.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: End-to-end consistency, accessibility/responsive polish, and release validation.

### Wave 7.1 (parallel)

- [ ] T050 [P] Align final visual details with design handoff in `frontend/src/styles/base.css`, `frontend/src/App.vue`, and `frontend/src/components/common/AppTabs.vue` (check `design/STYLEGUIDE.md` states: focus, empty, error, loading, responsive narrow/wide)
- [ ] T051 [P] Add/refresh frontend tests for cross-cutting regressions in `frontend/src/composables/useChatStream.test.ts` and `frontend/src/components/chat/ChatView.test.ts` (retry no-dup, typing/error states, news-card vs fiction rendering)
- [ ] T052 [P] Run backend quality gates and fix feature-006 regressions in `backend/app/` and `backend/tests/` (`uv run pytest`, `uv run ruff check .`, `uv run ruff format . --check`, `uv run mypy app`)

### Wave 7.2 (after 7.1)

- [ ] T053 Run quickstart/TZ §11 UI validation and capture evidence notes in `specs/006-web-interface/quickstart.md` (A-E scenarios, screenshots list, responsive + secret-safety checks)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 (Setup)**: no dependencies.
- **Phase 2 (Foundational)**: depends on Phase 1; **blocks US1–US4**.
- **Phase 3 (US1)**: depends on Phase 2; MVP.
- **Phase 4 (US2)**: depends on Phase 2; integrates with chat refresh but independently testable.
- **Phase 5 (US3)**: depends on Phase 2; reuses style feedback from US1 but independently testable.
- **Phase 6 (US4)**: depends on Phase 2; reuses news source APIs and settings contracts.
- **Phase 7 (Polish)**: depends on desired US phases complete.

### User Story Dependency Graph

```text
Phase 1 -> Phase 2 -> US1 (P1, MVP)
                  -> US2 (P2)
                  -> US3 (P3)
                  -> US4 (P4)

Recommended delivery: US1 -> US2 -> US3 -> US4
Max parallel after Phase 2: US2, US3, US4 can run in parallel once US1 chat shell/store contracts are stable (US3 uses feedback endpoint already present; US4 uses news/settings).
```

### Parallel Opportunities (subagent-friendly)

- **Wave 1.1**: T001, T002, T003 (different files)
- **Wave 2.1**: T007, T008, T009, T010
- **Wave 2.2**: T011, T012, T013
- **Wave 2.3**: T015, T016 parallel after T014
- **Wave 2.4**: T017, T018, T019
- **US1**: T020/T021 parallel; T022/T023/T024 parallel; T025-T027 sequential integration
- **US2**: T028/T029/T030 parallel; T031/T032 then T033/T034
- **US3**: T035/T036/T037 parallel; T038/T039/T040 parallel; T042 parallel with T041
- **US4**: T043/T044 parallel; T045/T046 parallel; T048/T049 parallel
- **Polish**: T050/T051/T052 parallel

## Parallel Example: User Story 1

```bash
# Wave 3.1 (parallel):
Task T020: frontend/src/components/chat/ChatView.test.ts
Task T021: frontend/src/stores/chat.ts

# Wave 3.2 (parallel):
Task T022: frontend/src/components/chat/MessageList.vue + MessageBubble.vue
Task T023: frontend/src/components/chat/NewsCard.vue
Task T024: frontend/src/components/chat/ChatInput.vue + TypingIndicator.vue

# Wave 3.3 (sequential integration):
Task T025 -> T026 -> T027
```

## Parallel Example: User Story 3

```bash
# Wave 5.1 (parallel stores):
Task T035: frontend/src/stores/memory.ts
Task T036: frontend/src/stores/news.ts
Task T037: frontend/src/stores/style.ts

# Wave 5.2 (parallel UI tabs):
Task T038: frontend/src/components/tabs/MemoryTab.vue
Task T039: frontend/src/components/tabs/NewsTab.vue
Task T040: frontend/src/components/tabs/StyleTab.vue
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 + Phase 2.
2. Complete Phase 3 (US1).
3. Validate US1 independently (chat, typing, error+Retry no-dup, news card, fiction label, 👍/👎).
4. Demo/deploy MVP.

### Incremental Delivery

1. Setup + Foundational → stable shell/contracts.
2. US1 → chat MVP.
3. US2 → mood/journal/background visibility.
4. US3 → memory/news/style management.
5. US4 → safe settings.
6. Polish → TZ §11 A-E evidence and quality gates.

### Parallel Subagent Strategy

1. One agent completes Phase 1/2 integration points (T014, T019, T025, T041, T047 are coordination tasks).
2. After Phase 2, run wave-based subagents on disjoint files:
   - Agent A: US1 chat UI (`ChatView/MessageList/MessageBubble`)
   - Agent B: US1 support components (`NewsCard/ChatInput/TypingIndicator`)
   - Agent C: backend settings/tests (`backend/app/api/settings.py`, `backend/tests/integration/test_settings_api.py`)
3. For US3/US4, split by store vs tab component vs test file to avoid same-file conflicts.

## Notes

- `[P]` means different files and no dependency on incomplete work.
- `[US#]` label appears only in user-story phases.
- Settings secrets are write-only: never persist in DB, never return in API, never render stored value in UI.
- Fictional stories must remain visually distinct from real news (TZ §6/§7, FR-004/FR-016).
- Keep TZ §11 scenarios A-E passable through UI.
