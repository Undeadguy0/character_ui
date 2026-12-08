# Tasks: Basic Chat and Delivery Reliability

**Input**: Design documents from `/specs/001-basic-chat-reliability/`
**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/chat-api.yaml, quickstart.md

**Tests**: Included (required by constitution quality gates and plan: pytest + pytest-asyncio + respx failure scenarios).

**Organization**: Tasks are grouped by user story. Every task touches its own file(s); `[P]` marks tasks that can run in parallel because they use different files and do not depend on incomplete tasks.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story label (`[US1]`, `[US2]`, `[US3]`) for story-phase tasks only
- Every task includes exact file path(s)

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create project skeleton and tooling config. All files are independent.

- [X] T001 [P] Create backend project config in backend/pyproject.toml (uv/PEP 621 deps: fastapi, uvicorn, pydantic, pydantic-settings, sqlalchemy[asyncio], aiosqlite, openai, httpx; dev: pytest, pytest-asyncio, respx, ruff, mypy; tool config for ruff/pytest/mypy)
- [X] T002 [P] Create backend container image in backend/Dockerfile
- [X] T003 [P] Create frontend project config in frontend/package.json (Vue 3, TypeScript, Vite scripts/deps)
- [X] T004 [P] Create frontend Vite config in frontend/vite.config.ts
- [X] T005 [P] Create frontend TypeScript config in frontend/tsconfig.json
- [X] T006 [P] Create frontend HTML entry in frontend/index.html
- [X] T007 [P] Create frontend container image in frontend/Dockerfile
- [X] T008 [P] Create environment template in .env.example (LLM base_url/model/api_key, DB path, CORS; no secrets)
- [X] T009 [P] Create compose stack in docker-compose.yml (backend + frontend services)

**Parallel in this phase (can run simultaneously):**
- T001, T002, T003, T004, T005, T006, T007, T008, T009 — all touch different files, no dependencies.

**Checkpoint**: Repository scaffold files exist.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core backend/frontend infrastructure that MUST be complete before user story work.

**⚠️ CRITICAL**: No user story work starts until this phase is complete.

- [X] T010 [P] Create Python package markers in backend/app/__init__.py, backend/app/models/__init__.py, backend/app/schemas/__init__.py, backend/app/api/__init__.py, backend/app/services/__init__.py, backend/app/llm/__init__.py, backend/app/utils/__init__.py, backend/tests/__init__.py, backend/tests/unit/__init__.py, backend/tests/integration/__init__.py
- [X] T011 [P] Implement app settings in backend/app/config.py (Pydantic Settings: LLM base_url/model/api_key, DB path, CORS; read .env; never log secrets)
- [X] T012 [P] Implement async DB engine/session in backend/app/db.py (SQLAlchemy 2 async + aiosqlite, session factory, Base metadata, init function)
- [X] T013 [P] Implement SSE event formatter in backend/app/utils/sse.py (format named SSE events with JSON data for reply_started/reply_chunk/reply_completed/reply_failed)
- [X] T014 [P] Implement OpenAI-compatible streaming client in backend/app/llm/client.py (configurable base_url/model/api_key; async stream text chunks; no secret leakage)
- [X] T015 [P] Create fixed stub persona prompt in backend/app/prompts/character_system.txt (Russian-speaking character, consistent tone; no emotions/memory/stories/news claims)
- [X] T016 [P] Implement chat Pydantic schemas in backend/app/schemas/chat.py (CreateMessageRequest with content stripped and non-empty validation; Message/Error/MessageList/RetryAccepted DTOs; SSE payload schemas matching contracts/chat-api.yaml)
- [X] T017 [P] Create frontend base API client in frontend/src/api/client.ts (base fetch wrapper, JSON parsing, user-safe error mapping, no secret handling)
- [X] T018 [P] Create frontend chat types in frontend/src/types/chat.ts (Message role/status unions, message/error/stream event types matching contracts/chat-api.yaml)
- [X] T019 [P] Create design tokens stylesheet in frontend/src/styles/tokens.css (CSS variables for light/dark themes aligned with design/tokens.css)
- [X] T020 [P] Create base stylesheet in frontend/src/styles/base.css (reset/layout defaults using token variables)
- [X] T021 Create prompt assembly helper in backend/app/llm/prompts.py (load character_system.txt, build message list for stub reply generation; depends on prompt file path from T015)
- [X] T022 [P] Create FastAPI app shell in backend/app/main.py (app object, CORS, lifespan that initializes DB tables; no feature routers yet)
- [X] T023 [P] Create DI base module in backend/app/dependencies.py (get_db session dependency, settings/provider wiring hooks)

**Parallel in this phase (can run simultaneously):**
- Wave A (all different files, no dependencies): T010, T011, T012, T013, T014, T015, T016, T017, T018, T019, T020
- Wave B (after T015; different files): T021
- Wave C (after T011, T012; different files, parallel with each other): T022, T023

**Checkpoint**: Foundation ready — DB/config/LLM wrapper/schemas/SSE/types/styles exist; user story implementation can begin.

---

## Phase 3: User Story 1 - Send a Message and See a Gradual Reply (Priority: P1) 🎯 MVP

**Goal**: User sends a message and sees a typing indicator, then a progressively streamed character reply from the fixed stub persona.

**Independent Test**: Open chat, send one message, confirm typing indicator appears and a complete character reply is displayed progressively; reply reflects stub persona.

### Tests for User Story 1

- [ ] T024 [P] [US1] Add integration test for send + SSE happy path in backend/tests/integration/test_chat_sse.py (POST creates user message; stream emits reply_started/reply_chunk/reply_completed; final reply content stored; mock LLM with respx/fake client)
- [ ] T025 [P] [US1] Add unit test for chat service happy path in backend/tests/unit/test_chat_service.py (user message persisted, reply generation returns completed character message; stub LLM client)

### Implementation for User Story 1

- [ ] T026 [P] [US1] Create Message ORM model in backend/app/models/message.py (fields: id, conversation_id, role enum user|character, content text, status enum completed|pending|failed, reply_to_message_id nullable FK, error_code nullable, error_message nullable, created_at, updated_at; constraints per data-model.md)
- [ ] T027 [P] [US1] Create chat API client module in frontend/src/api/chat.ts (list messages, send message, open reply stream/EventSource URL; uses frontend/src/api/client.ts)
- [ ] T028 [P] [US1] Create TypingIndicator component in frontend/src/components/chat/TypingIndicator.vue (visible "печатает…" state)
- [ ] T029 [P] [US1] Create MessageBubble component in frontend/src/components/chat/MessageBubble.vue (distinct user vs character styling; renders message content/status)
- [ ] T030 [P] [US1] Create ChatInput component in frontend/src/components/chat/ChatInput.vue (text input + send action; emits submit for non-empty trimmed text; disables send when disabled prop is true)
- [ ] T031 [US1] Implement chat service happy path in backend/app/services/chat_service.py (create user message as completed before generation; create pending character reply; stream chunks from LLM client; persist completed reply; depends on T026, T021, T014)
- [ ] T032 [US1] Implement chat API routes in backend/app/api/chat.py (POST /api/chat/messages persists message and returns 201; GET /api/chat/messages returns history in chronological order; GET /api/chat/messages/{messageId}/reply/stream streams SSE events; depends on T031, T016, T013)
- [ ] T033 [US1] Wire chat dependencies in backend/app/dependencies.py (provide chat service with DB session and LLM client; depends on T031)
- [ ] T034 [US1] Register chat router in backend/app/main.py (include app.api.chat router; depends on T032)
- [ ] T035 [US1] Create useChatStream composable in frontend/src/composables/useChatStream.ts (load history, send message, open SSE stream, append chunks progressively, set typing/streaming/completed states; depends on T027, T018, T019)
- [ ] T036 [US1] Create MessageList component in frontend/src/components/chat/MessageList.vue (renders ordered messages; shows typing indicator while reply pending/streaming; depends on T029, T028)
- [ ] T037 [US1] Create ChatView component in frontend/src/components/chat/ChatView.vue (composes MessageList + ChatInput; wires useChatStream; disables input while reply in flight; depends on T035, T036, T030)
- [ ] T038 [US1] Create App shell in frontend/src/App.vue (renders ChatView and base layout for feature 001; depends on T037, T020)
- [ ] T039 [US1] Create frontend entrypoint in frontend/src/main.ts (mount Vue app, import base styles/tokens; depends on T038)

**Parallel in this phase (can run simultaneously):**
- Wave A (tests, different files): T024, T025
- Wave B (different files, after foundation): T026, T027, T028, T029, T030
- Wave C (after T026/T021/T014): T031
- Wave D (after T031/T016/T013): T032
- Wave E (after T031 and T032; different files, parallel with each other): T033, T034
- Wave F (after T027/T018/T019): T035
- Wave G (after T028/T029): T036
- Wave H (after T035/T036/T030): T037
- Wave I (after T037/T020): T038
- Wave J (after T038): T039

**Checkpoint**: US1 works end-to-end: send message, see “печатает…”, see progressive reply, history endpoint returns messages.

---

## Phase 4: User Story 2 - No Message Loss and Safe Retry on Failure (Priority: P2)

**Goal**: User message is never lost; failed replies show error + Retry; Retry re-requests same message without duplicating it; interrupted in-progress reply auto-restarts on reopen.

**Independent Test**: Force LLM/network failure, confirm saved user message remains, error + Retry visible, retry creates no duplicate user message; reload during generation auto-restarts reply.

### Tests for User Story 2

- [ ] T040 [P] [US2] Add integration test for persist-before-LLM in backend/tests/integration/test_chat_persist_before_llm.py (user message committed before LLM call; simulated LLM failure still leaves user message in DB/history)
- [ ] T041 [P] [US2] Add integration test for failure/retry/no-duplicate in backend/tests/integration/test_chat_sse.py (failed stream emits reply_failed; retry endpoint/stream uses same user message id; no duplicate user message; partial output not stored as completed content)
- [ ] T042 [P] [US2] Add integration test for interrupted reply auto-restart in backend/tests/integration/test_chat_restart_recovery.py (pending orphaned reply is auto-restarted on history/load+stream flow; no manual Retry required; if restart fails show failed state)
- [ ] T043 [P] [US2] Add unit tests for retry/state transitions in backend/tests/unit/test_chat_service.py (pending->failed hides partial; failed->pending retry same message; pending interrupted -> restart; empty/whitespace rejected)

### Implementation for User Story 2

- [ ] T044 [US2] Extend chat service failure handling in backend/app/services/chat_service.py (mark pending reply failed with user-safe error_code/message; discard partial buffered content on failure; reject empty/whitespace user content; prevent duplicate in-flight generation for same message)
- [ ] T045 [US2] Add retry and interrupted-reply recovery in backend/app/services/chat_service.py (retry creates/resets attempt for same original user message only; detect latest orphaned pending reply and auto-restart generation on reopen/load flow; auto-restart failure becomes failed+retryable)
- [ ] T046 [US2] Extend chat API routes in backend/app/api/chat.py (POST /api/chat/messages/{messageId}/retry returns 202 RetryAcceptedResponse; stream endpoint restarts same-message attempt; map errors to user-safe ErrorResponse; 409 for in-flight/not-retryable cases per contract)
- [ ] T047 [P] [US2] Create ErrorBanner component in frontend/src/components/common/ErrorBanner.vue (shows user-safe error message and "Повторить" action)
- [ ] T048 [US2] Extend useChatStream for failure/retry/restart in frontend/src/composables/useChatStream.ts (on reply_failed/disconnect hide partial text and show error state; retry calls retry endpoint and reopens stream for same message; on load detect interrupted pending reply and auto-start stream without user action)
- [ ] T049 [US2] Extend ChatView for error/retry UX in frontend/src/components/chat/ChatView.vue (render ErrorBanner on failed reply; wire Retry to same message; keep send disabled during in-flight attempt; no duplicate user message on retry)
- [ ] T050 [US2] Extend MessageBubble failed-state rendering in frontend/src/components/chat/MessageBubble.vue (failed reply is not shown as successful content; supports hidden-partial/error presentation state)

**Parallel in this phase (can run simultaneously):**
- Wave A (tests, different files): T040, T041, T042, T043 — all parallel.
- Wave B (after T031 exists): T044 (service failure handling) starts first in backend/app/services/chat_service.py.
- Wave C (after T044): T045 (same file as T044, sequential).
- Wave D (after T045): T046 (backend/app/api/chat.py).
- Wave E (parallel with backend waves where files differ): T047 can run in parallel with T044/T045/T046 (different file).
- Wave F (after T035): T048 (frontend/src/composables/useChatStream.ts).
- Wave G (after T048 and T047; different files, parallel with each other): T049, T050.

**Checkpoint**: Failures are recoverable; no lost/duplicated user messages; partial failed output hidden; interrupted generation auto-restarts on reopen.

---

## Phase 5: User Story 3 - Resume Conversation Across Sessions (Priority: P3)

**Goal**: User reopens chat later and sees saved history in original order; can continue conversation.

**Independent Test**: Exchange messages, restart/reopen session, confirm history loads in order and new messages append normally.

### Tests for User Story 3

- [ ] T051 [P] [US3] Add integration test for history persistence/order in backend/tests/integration/test_chat_history.py (messages saved across app/session restart using persisted test DB; GET /api/chat/messages returns chronological order; empty history returns empty list)
- [ ] T052 [P] [US3] Add frontend state test for history load/empty state in frontend/src/composables/useChatStream.test.ts (loads existing history in order; empty state has no error; appends new message after load)

### Implementation for User Story 3

- [ ] T053 [US3] Extend history loading in backend/app/services/chat_service.py (list conversation messages in chronological order by created_at,id; include failed/pending states needed for reopen recovery)
- [ ] T054 [US3] Extend history endpoint behavior in backend/app/api/chat.py (GET /api/chat/messages returns full ordered history for default conversation; empty conversation returns empty messages array)
- [ ] T055 [US3] Extend useChatStream history bootstrap in frontend/src/composables/useChatStream.ts (load history on mount/reopen; preserve order; if latest reply is pending/interrupted trigger auto-restart flow without manual Retry)
- [ ] T056 [US3] Extend MessageList/ChatView empty-history state in frontend/src/components/chat/MessageList.vue (render clean empty conversation state with no error when history is empty)

**Parallel in this phase (can run simultaneously):**
- Wave A (tests, different files): T051, T052
- Wave B (after US2 backend stable): T053 (backend/app/services/chat_service.py)
- Wave C (after T053): T054 (backend/app/api/chat.py)
- Wave D (frontend, after US2): T055 (frontend/src/composables/useChatStream.ts)
- Wave E (frontend, after US1/US2 UI): T056 (frontend/src/components/chat/MessageList.vue) — can run in parallel with T053/T054/T055 because it touches a different file.

**Checkpoint**: History persists and reloads in order; empty state is clean; reopen continues conversation.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Final validation and repo-level delivery artifacts.

- [ ] T057 [P] Add backend test fixtures and secret-safe logging guard in backend/tests/conftest.py (async test DB/session fixture, test app/client fixture, fake LLM/respx helpers; ensure no secrets in test config)
- [ ] T058 [P] Add frontend chat view smoke/manual-test note in specs/001-basic-chat-reliability/quickstart.md (only if implementation details require path/command updates; keep as validation guide)
- [ ] T059 Run backend quality gates in backend/ (`uv run pytest`, `uv run ruff check .`, `uv run ruff format . --check`, `uv run mypy app`) and fix any issues in touched backend files under backend/app/ and backend/tests/
- [ ] T060 Run quickstart.md end-to-end validation scenarios from specs/001-basic-chat-reliability/quickstart.md and record any follow-up in DECISIONS.md if an ambiguity required a decision

**Parallel in this phase (can run simultaneously):**
- Wave A (different files): T057, T058
- Wave B (after implementation complete): T059
- Wave C (after T059): T060

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 (Setup)**: no dependencies.
- **Phase 2 (Foundational)**: depends on Phase 1 — BLOCKS all user stories.
- **Phase 3 (US1)**: depends on Phase 2 — MVP.
- **Phase 4 (US2)**: depends on US1 (extends same chat flow with failure/retry/restart behavior).
- **Phase 5 (US3)**: depends on US1; benefits from US2 restart/recovery behavior for interrupted replies.
- **Phase 6 (Polish)**: depends on desired user stories.

### User Story Dependencies

- **US1 (P1)**: independent after Foundational.
- **US2 (P2)**: builds on US1 chat flow; independently testable by forced-failure scenarios.
- **US3 (P3)**: builds on US1 history/load flow; independently testable by reopen/restart scenarios.

### Within Each User Story

- Tests first (where included) and confirm they fail before implementation.
- Models/schemas/types before services.
- Services before API wiring.
- API before frontend stream wiring.
- UI composition before app entry mount.
- Story checkpoint before next priority.

## Parallel Opportunities Summary

- **Setup**: 9/9 tasks parallel (T001-T009).
- **Foundational**: 11 tasks parallel in Wave A (T010-T020), then T021, then T022-T023 parallel.
- **US1**: tests parallel (T024-T025), UI/client/model scaffolds parallel (T026-T030), final wiring has two parallel pairs (T033-T034).
- **US2**: backend tests T040-T043 all parallel; T047 parallel with backend work; T049/T050 parallel after T048.
- **US3**: tests parallel (T051-T052); T056 parallel with backend history work (different file).

## Parallel Example: User Story 1

```text
Run together (different files):
T024 backend/tests/integration/test_chat_sse.py
T025 backend/tests/unit/test_chat_service.py

Run together (different files):
T026 backend/app/models/message.py
T027 frontend/src/api/chat.ts
T028 frontend/src/components/chat/TypingIndicator.vue
T029 frontend/src/components/chat/MessageBubble.vue
T030 frontend/src/components/chat/ChatInput.vue

Run together after T032/T031 (different files):
T033 backend/app/dependencies.py
T034 backend/app/main.py
```

## Parallel Example: User Story 2

```text
Run together (different files):
T040 backend/tests/integration/test_chat_persist_before_llm.py
T041 backend/tests/integration/test_chat_sse.py
T042 backend/tests/integration/test_chat_restart_recovery.py
T043 backend/tests/unit/test_chat_service.py

Run together (different files):
T047 frontend/src/components/common/ErrorBanner.vue
T044/T045/T046 backend work (sequential among themselves because they share service/api files)

Run together after T048 (different files):
T049 frontend/src/components/chat/ChatView.vue
T050 frontend/src/components/chat/MessageBubble.vue
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational.
3. Complete Phase 3: US1.
4. **STOP and VALIDATE**: send message, see typing, see progressive reply.
5. Demo/deploy MVP.

### Incremental Delivery

1. Setup + Foundational → base ready.
2. US1 → basic chat MVP.
3. US2 → reliability (no loss, retry, restart recovery).
4. US3 → history persistence/resume.
5. Each story adds value without breaking previous stories.

## Notes

- `[P]` means different files and no dependency on incomplete tasks.
- Tasks touching the same file are intentionally sequential (not marked `[P]`).
- US2 tests T041/T042 are sequential because they touch the same integration test file.
- Any ambiguity discovered during implementation must be clarified with the user and recorded in `DECISIONS.md` (Constitution Principle I).
