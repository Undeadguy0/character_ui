---

description: "Task list for feature 003-character-memory-prompt"
---

# Tasks: Character Memory and Prompt Assembly

**Input**: Design documents from `/specs/003-character-memory-prompt/`
**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The constitution (Quality Gates) requires pytest/ruff/mypy and failure-path tests for external integrations; quickstart defines memory validation scenarios.

**Organization**: Tasks are grouped by user story so each story can be implemented and validated independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story label ([US1], [US2], [US3]) for story-phase tasks only
- Every task includes an exact file path

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Confirm existing code touchpoints and test scaffolding for feature 003

- [X] T001 Review existing integration points and confirm no conflicting memory implementation in backend/app/services/chat_service.py, backend/app/services/prompt_builder.py, backend/app/llm/prompts.py, backend/app/services/character_bootstrap.py, backend/app/main.py, and backend/app/models/__init__.py
- [X] T002 [P] Add memory test fixtures/helpers (mock extraction/summary LLM payloads, DB session helpers, async task wait helper) in backend/tests/conftest.py
- [X] T003 [P] Add feature 003 quickstart command notes to local run checklist section in README.md (do not remove existing content; keep section minimal and factual)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared models/contracts/prompt wiring that MUST exist before user story work

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Create memory ORM models in backend/app/models/memory.py: `MemoryFact` fields `id` (UUID/string PK), `character_id` (string, required), `conversation_id` (string, required, default `"default"`), `subject_type` (enum `user|character|friend`, required), `subject_name` (string, required, non-empty after trim), `fact_key` (string, required, normalized non-empty), `content` (text, required, non-empty after trim), `importance` (float, required, 0..1), `confidence` (float, nullable, 0..1 when present), `source_message_id` (string, nullable), `is_active` (bool, required, default true), `created_at` (UTC datetime, required), `updated_at` (UTC datetime, required), `last_seen_at` (UTC datetime, required); and `ConversationSummary` fields `id` (PK), `character_id` (required), `conversation_id` (required, default `"default"`), `summary_text` (text, required), `covered_until_message_id` (string, nullable), `covered_message_count` (int, required, >= 0), `created_at` (UTC datetime, required), `updated_at` (UTC datetime, required); include active-fact uniqueness for dedupe on (`character_id`, `conversation_id`, `subject_type`, normalized `subject_name`, `fact_key`) and one-summary-per-conversation scope constraint/index as per specs/003-character-memory-prompt/data-model.md
- [X] T005 [P] Create memory API schemas in backend/app/schemas/memory.py for `MemoryFact` response (id, subject_type enum `user|character|friend`, subject_name, content, importance 0..1, source_message_id nullable, created_at, updated_at, last_seen_at) and `MemoryListResponse` (`items: list[MemoryFact]`) matching specs/003-character-memory-prompt/contracts/memory-api.yaml
- [X] T006 [P] Add fact-extraction and conversation-summary LLM prompt templates (strict JSON output contract, no secrets) in backend/app/llm/prompts.py; extraction output must define `facts[]` items with `subject_type`, `subject_name`, `fact_key`, `content`, `importance`, `confidence`
- [X] T007 [P] Export memory models in backend/app/models/__init__.py so SQLAlchemy metadata/create_all includes `memory_facts` and `conversation_summaries`
- [X] T008 Extend prompt builder in backend/app/services/prompt_builder.py to assemble separate context blocks in order: persona, current mood, memory block (relevant facts + past-conversation summary), reserved empty stories slot (feature 004), reserved empty news slot (feature 005), then bounded recent completed-message window and current user message; ensure full raw history is not injected by default
- [X] T009 Create memory service skeleton in backend/app/services/memory_service.py with typed methods for extraction parsing/validation, upsert, relevance selection, summary refresh, and safe no-op failure handling (catch/log without secrets; never raise into chat path)

**Checkpoint**: Foundation ready - user story implementation can now begin

---

## Phase 3: User Story 1 - Character Remembers and Uses Relevant Context (Priority: P1) 🎯 MVP

**Goal**: After each completed exchange, extract/store important facts and a past-conversation summary; include only relevant facts + summary (plus bounded recent window) in reply context.

**Independent Test**: Save a user fact in one exchange/session, start a new exchange on a related topic, and verify the prompt context contains the relevant fact and summary while raw full history is not used by default.

### Tests for User Story 1

- [X] T010 [P] [US1] Add unit tests for prompt block ordering, memory block content, and empty stories/news slots in backend/tests/unit/test_prompt_builder.py
- [X] T011 [P] [US1] Add unit tests for fact extraction JSON parsing/validation and relevance selection (keyword/importance/recency, bounded top-N) in backend/tests/unit/test_memory_service.py
- [X] T012 [P] [US1] Add integration test for extract-store-use flow (fact appears in later reply context; no full raw history by default) in backend/tests/integration/test_memory_flow.py

### Implementation for User Story 1

- [X] T013 [US1] Implement LLM fact extraction in backend/app/services/memory_service.py: build exchange payload (user message + character reply), call existing OpenAI-compatible client, parse strict JSON, skip invalid/ambiguous facts, and persist valid `MemoryFact` rows attributed to user/character/friend
- [X] T014 [US1] Implement conversation summary refresh in backend/app/services/memory_service.py: create/update one `ConversationSummary` per character/conversation scope from previous summary plus newly completed messages; keep summary compact and safe on invalid LLM output
- [X] T015 [US1] Implement relevant memory selection in backend/app/services/memory_service.py (deterministic score: current-message overlap + subject match + importance + recency; bounded limit with safe fallback) and return prompt-ready memory block data
- [X] T016 [US1] Integrate memory context into reply assembly in backend/app/services/chat_service.py: load relevant facts/summary for current conversation and pass them to `build_reply_messages(...)` so prompt includes memory block and bounded recent window (not full raw history)
- [X] T017 [US1] Hook post-reply memory processing in backend/app/services/chat_service.py after completed reply persistence: schedule `asyncio.create_task` using a fresh session (`async_session_factory`) to run extraction + summary refresh for the completed exchange without awaiting in SSE path
- [X] T018 [US1] Align persona source to remove runtime duplication in backend/app/services/character_bootstrap.py and backend/app/llm/prompts.py so normal reply flow uses `CharacterProfile.system_prompt` as canonical runtime persona and `backend/app/prompts/character_system.txt` is seed/default content only (record final decision in DECISIONS.md)

**Checkpoint**: User Story 1 is independently functional - facts/summaries are captured and used in later replies

---

## Phase 4: User Story 2 - Memory Stays Accurate and Never Blocks the Chat (Priority: P1)

**Goal**: Prevent duplicates, update superseded facts, and guarantee memory failures never block/delay/corrupt chat.

**Independent Test**: Repeat and then change the same fact to confirm one active updated record; force extraction/summary failures and confirm reply still completes with unchanged memory.

### Tests for User Story 2

- [X] T019 [P] [US2] Add unit tests for dedupe (same subject_type/normalized subject_name/fact_key) and superseded-fact update behavior in backend/tests/unit/test_memory_service.py
- [X] T020 [P] [US2] Add integration test proving extraction/summarization failure (timeout/500/invalid JSON) does not block reply and does not corrupt existing memory in backend/tests/integration/test_memory_flow.py
- [X] T021 [P] [US2] Add integration regression assertion that memory background processing does not delay visible reply path (post-reply hook off-path) in backend/tests/integration/test_chat_sse.py

### Implementation for User Story 2

- [X] T022 [US2] Implement dedupe/upsert rules in backend/app/services/memory_service.py for active uniqueness key (`character_id`, `conversation_id`, `subject_type`, normalized `subject_name`, `fact_key`): update existing active row (`content`, `importance`, `confidence`, `source_message_id`, `updated_at`, `last_seen_at`) instead of creating duplicates
- [X] T023 [US2] Harden memory failure isolation in backend/app/services/memory_service.py and backend/app/services/chat_service.py: catch extraction/summary exceptions, log without secrets, keep existing facts/summary unchanged, and never await memory work inside `_stream_reply_events`
- [X] T024 [US2] Add safe handling for ambiguous/empty extraction results in backend/app/services/memory_service.py (skip uncertain subject attribution; no-op when no important facts; do not create empty/invalid records)

**Checkpoint**: User Story 2 is independently functional - memory stays clean and cannot break chat

---

## Phase 5: User Story 3 - User Can Review and Remove Memory Facts (Priority: P2)

**Goal**: Provide client-facing memory fact list/delete API; deleted facts disappear from memory and future prompt context.

**Independent Test**: Create facts, `GET /api/memory` to list them, `DELETE /api/memory/{fact_id}`, then confirm fact is absent from API and not used in next reply context.

### Tests for User Story 3

- [ ] T025 [US3] Add integration tests for `GET /api/memory` list response and `DELETE /api/memory/{fact_id}` (200/204/404) in backend/tests/integration/test_memory_flow.py
- [ ] T026 [US3] Add integration test confirming deleted fact is excluded from subsequent prompt context in backend/tests/integration/test_memory_flow.py

### Implementation for User Story 3

- [ ] T027 [US3] Implement memory list/delete service methods in backend/app/services/memory_service.py (list active facts newest-first with limit; delete by id; return not-found signal)
- [ ] T028 [US3] Implement memory API router in backend/app/api/memory.py for `GET /api/memory` (query `limit` default 100, min 1, max 200) and `DELETE /api/memory/{fact_id}` (204 on delete, 404 when missing) using schemas from backend/app/schemas/memory.py
- [ ] T029 [US3] Register memory router in backend/app/main.py and wire any required dependency provider in backend/app/dependencies.py
- [ ] T030 [US3] Ensure prompt selection excludes deleted/inactive facts in backend/app/services/memory_service.py and cover the contract fields in backend/app/schemas/memory.py

**Checkpoint**: User Story 3 is independently functional - facts are reviewable and removable via API

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, regression, and quality gates across all stories

- [ ] T031 [P] Update README.md with prompt-assembly documentation: how stable traits, current mood, memory (relevant facts + past summary), and reserved stories/news slots influence replies; include memory API notes and feature-003 validation commands
- [ ] T032 [P] Record persona-source decision and any feature-003 implementation decisions in DECISIONS.md (date, decision, rationale, affected files)
- [ ] T033 Run feature 003 validation scenarios from specs/003-character-memory-prompt/quickstart.md and fix any issues in backend/app/ (tests/fixtures only if needed)
- [ ] T034 Run quality gates from backend/: `uv run pytest`, `uv run ruff check .`, `uv run ruff format . --check`, `uv run mypy app` and fix regressions
- [ ] T035 [P] Run frontend regression checks from frontend/: `npm run test:run` and `npm run build` (confirm no feature-003 backend contract breakage)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 (Setup)**: No dependencies - start immediately
- **Phase 2 (Foundational)**: Depends on Phase 1 - BLOCKS all user stories
- **Phase 3 (US1)**: Depends on Phase 2 - MVP memory capture + prompt use
- **Phase 4 (US2)**: Depends on US1 implementation in same memory/chat files; validates/hardens accuracy and failure safety
- **Phase 5 (US3)**: Depends on Phase 2 models/schemas; can start after T004/T005/T009, but final verification depends on US1 prompt-selection path
- **Phase 6 (Polish)**: Depends on desired user stories being complete

### User Story Dependencies

- **US1 (P1)**: First deliverable (MVP). No dependency on US3.
- **US2 (P1)**: Builds on US1 memory flow; independently testable for dedupe/failure-safety outcomes.
- **US3 (P2)**: Independently testable API slice; uses foundational memory models/schemas and should integrate with US1 selection rules.

### Within Each User Story

- Tests first where practical; confirm they fail before implementation
- Models/schemas before services
- Services before routers/chat integration
- Core implementation before regression/polish
- Story checkpoint before moving on

### Parallel Opportunities

- T002 and T003 can run in parallel
- T005, T006, T007 can run in parallel after T004 starts/defines fields
- T010, T011, T012 can run in parallel (different test files/areas)
- T019, T020, T021 can run in parallel (different test files)
- T025 and T026 touch the same integration test file; run sequentially
- T028 follows T027 (router depends on stable service method signatures)
- T031, T032, T035 can run in parallel

---

## Parallel Example: User Story 1

```bash
# Parallel test tasks for US1:
Task: "T010 [US1] Add unit tests for prompt block ordering in backend/tests/unit/test_prompt_builder.py"
Task: "T011 [US1] Add unit tests for extraction parsing and relevance selection in backend/tests/unit/test_memory_service.py"
Task: "T012 [US1] Add integration test for extract-store-use flow in backend/tests/integration/test_memory_flow.py"

# Parallel foundational prep for US1:
Task: "T005 Create memory API schemas in backend/app/schemas/memory.py"
Task: "T006 Add extraction/summary prompt templates in backend/app/llm/prompts.py"
Task: "T007 Export memory models in backend/app/models/__init__.py"
```

## Parallel Example: User Story 3

```bash
# Sequential in same test file (US3):
Task: "T025 [US3] Add integration tests for GET/DELETE memory API in backend/tests/integration/test_memory_flow.py"
Task: "T026 [US3] Add integration test confirming deleted fact excluded from prompt context in backend/tests/integration/test_memory_flow.py"

# Implementation after service contract is stable:
Task: "T027 [US3] Implement memory list/delete service methods in backend/app/services/memory_service.py"
Task: "T028 [US3] Implement memory API router in backend/app/api/memory.py"
```

---

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: run US1 tests and a manual memory scenario from quickstart
5. Demo: character remembers a user fact in a later session

### Incremental Delivery

1. Setup + Foundational → memory schema/prompt/service plumbing ready
2. US1 → extract/store/use relevant facts + summary (MVP)
3. US2 → dedupe/update + failure isolation hardening
4. US3 → list/delete memory API for client/feature 007
5. Polish → README/DECISIONS, quickstart, full quality gates

### Suggested MVP Scope

- **MVP = through Phase 3 (US1)**, with T019-T024 from US2 strongly recommended before merge because failure safety is a P1 requirement.

---

## Notes

- [P] tasks touch different files and have no incomplete dependency
- [US#] labels map tasks to spec.md user stories for traceability
- Memory processing must never delay reply generation (FR-011)
- Do not inject full raw conversation history by default (FR-005)
- Keep persona as a single canonical runtime source (FR-007)
- Record any implementation decision/ambiguity resolution in DECISIONS.md
