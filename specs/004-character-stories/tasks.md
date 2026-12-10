# Tasks: Character Life Stories

**Input**: Design documents from `/specs/004-character-stories/`
**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/stories-api.yaml, quickstart.md

**Tests**: Included (constitution Principle III requires failure-scenario tests for external integrations; quickstart defines target test files).

**Organization**: Tasks are grouped by user story, but arranged in **waves** to maximize parallel work for subagents. Tasks marked `[P]` touch different files and have no dependency on incomplete tasks in the same wave.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: User story label (`[US1]`..`[US5]`) for story-phase tasks only
- Every task includes an exact file path

## Path Conventions

- Web app: `backend/app/`, `backend/tests/`, `frontend/src/` (no frontend code changes required for feature 004)
- Specs: `specs/004-character-stories/`

## Waves Overview (Parallel Execution)

| Wave | Goal | Can run in parallel | Depends on |
|------|------|---------------------|------------|
| Wave 0 | Foundational contracts/models/schemas | T001-T005 | — |
| Wave 1 | Independent core building blocks (service, prompts, API, prompt rendering) | T006-T010 | Wave 0 |
| Wave 2 | US1 MVP integration (chat trigger + generation flow) | T011-T014 | Wave 1 |
| Wave 3 | US2 mood/journal + failure safety hardening | T015-T018 | Wave 2 |
| Wave 4 | US3 consistency/contradiction + US4 trust/interest (parallel by method/section but same service file => split carefully) | T019-T022 | Wave 2 |
| Wave 5 | US5 API/prompt-surface validation + integration tests (parallel by file) | T023-T028 | Waves 2-4 |
| Wave 6 | Polish/regression/quality gates | T029-T032 | Wave 5 |

> Note: `backend/app/services/story_service.py` is the main shared implementation file. To keep subagent work safe, Wave 1 creates it, Wave 2 extends generation/idempotency, Wave 3 extends mood/failure handling, Wave 4 extends consistency/disclosure logic in ordered tasks (not parallel within same file). Tasks touching different files remain parallel.

---

## Phase 1: Wave 0 — Foundational (Shared Prerequisites)

**Purpose**: Create shared data contracts used by all stories. No user-story behavior yet.

**⚠️ CRITICAL**: Complete before Wave 1.

- [X] T001 [P] Create `StoryEvent` ORM model in `backend/app/models/story.py` with fields/constraints from data-model: `id` UUID PK, `character_id` FK to `character_profiles.id` indexed, `conversation_id` string default `"default"`, `happened_at` UTC datetime required indexed, `gap_start_at` UTC datetime required, `gap_end_at` UTC datetime required (must be >= `gap_start_at`), `title` required non-empty string, `content` required non-empty text, `is_fiction` bool required always `true`, `participants` JSON/list nullable, `mood_effect_summary` nullable text, `contradiction_note` nullable text, `is_intimate` bool required default `false`, `source_kind` string required default `"generated_gap_event"`, `created_at` UTC datetime required; add indexes for (`character_id`,`happened_at`) and (`character_id`,`created_at`).
- [X] T002 [P] Create Pydantic schemas in `backend/app/schemas/story.py` for `StoryEvent`, `StoryTimelineResponse` (`items` required), `StoryGenerateRequest` (`now` optional UTC datetime), `StoryGenerateResponse` (`created>=0`, `skipped_reason` nullable, `items`) matching `specs/004-character-stories/contracts/stories-api.yaml` (including `is_fiction` const/always true in response).
- [X] T003 [P] Add story prompt templates in `backend/app/llm/prompts.py` for (1) gap life-event generation JSON output (`events[]` with `happened_at`, `title`, `content`, `participants`, `is_intimate`, optional mood hint) grounded in traits/timeline/friends/gap/trust-interest, and (2) contradiction-check JSON output (`is_consistent`, `contradiction`, `needs_explanation`, `explanation`, `safe_to_store`); keep existing prompt functions backward compatible.
- [X] T004 [P] Export `StoryEvent` in `backend/app/models/__init__.py` and export story schemas in `backend/app/schemas/__init__.py` (if package exports are used) to make model/schema importable by services/API/tests.
- [X] T005 [P] Add story service dependency/wiring scaffold in `backend/app/dependencies.py` (factory/getter for `StoryService` using async DB session and existing LLM/evaluator/mood dependencies) without changing existing dependency behavior.

**Checkpoint**: Model/schema/prompt contracts exist; parallel Wave 1 can start.

---

## Phase 2: Wave 1 — Core Building Blocks (Parallel by File)

**Purpose**: Build independent story components that stories will compose.

**Checkpoint**: Story service, API skeleton, and prompt rendering are ready for integration.

- [X] T006 [US1] Implement core `StoryService` in `backend/app/services/story_service.py`: gap anchor lookup (latest previous user message `created_at` in default conversation, exclude current message), meaningful-gap threshold default 30 minutes, no-op when no previous interaction, gap window calculation, idempotency guard by (`character_id`,`conversation_id`,`gap_end_at`) / already processed gap, and timeline list query ordered chronologically by `happened_at` asc (`created_at` tie-breaker).
- [X] T007 [P] [US5] Implement timeline API router in `backend/app/api/stories.py` with `GET /api/stories?limit=1..200` (default 50) returning only fictional timeline entries and `POST /api/stories/generate` (optional `now`) calling `StoryService` idempotent generation; map errors to safe JSON error responses per contract.
- [X] T008 [P] [US5] Register stories router in `backend/app/main.py` (`/api/stories`) without breaking existing routes.
- [X] T009 [P] [US5] Extend `format_stories_block()` / story prompt rendering in `backend/app/services/prompt_builder.py` to render real timeline entries (bounded recent selection support via caller), include fiction marker `[вымысел]` and date/title/content, keep explicit empty placeholder when no stories, and keep news slot separate/unchanged.
- [X] T010 [P] [US1] Add/extend unit test fixtures/helpers for story timestamps and fake LLM responses in `backend/tests/conftest.py` (only if needed) to support deterministic gap/idempotency tests without touching unrelated fixtures.

**Parallel example (Wave 1):**
- Subagent A: T006 in `backend/app/services/story_service.py`
- Subagent B: T007 in `backend/app/api/stories.py`
- Subagent C: T009 in `backend/app/services/prompt_builder.py`
- Subagent D: T008 in `backend/app/main.py` (after T007 exists)

---

## Phase 3: Wave 2 — User Story 1 (P1) 🎯 MVP: Lives Between Conversations

**Goal**: Generate and persist fictional life events for a meaningful elapsed gap on next interaction, no background ticks, no duplicates.

**Independent Test**: With one prior user message, advance time by >30 minutes, trigger next interaction/generation, verify timeline has new `is_fiction=true` events; repeat same gap and verify no duplicates.

### Implementation

- [X] T011 [US1] Extend `StoryService` in `backend/app/services/story_service.py` to generate candidate events via `LLMClient.generate_chat()` using the generation prompt template; parse/validate strict JSON; create `StoryEvent` rows with required fields (`is_fiction=true`, `source_kind="generated_gap_event"`, gap bounds, happened_at inside/plausibly within gap); persist only valid candidates.
- [X] T012 [US1] Add idempotent "already processed gap" behavior in `backend/app/services/story_service.py` (return `created=0`, `skipped_reason="already_processed"` / `"no_previous_interaction"` / `"gap_too_small"`) and ensure retries do not duplicate events for same processed gap.
- [X] T013 [US1] Integrate fail-safe story generation trigger in `backend/app/services/chat_service.py`: on next user interaction before prompt assembly, attempt gap processing for default character/conversation using bounded failure handling; on any story-step failure/timeout log and continue chat without blocking reply.
- [X] T014 [US1] Pass selected recent timeline entries into `build_reply_messages(..., stories=...)` in `backend/app/services/chat_service.py` (bounded recent subset, chronological inside block) while keeping memory/mood/news block behavior unchanged.

**Checkpoint**: US1 MVP works end-to-end (gap -> timeline stored -> prompt sees stories) and is idempotent.

---

## Phase 4: Wave 3 — User Story 2 (P1): Mood Impact and Failure Safety

**Goal**: Life events affect mood via existing evaluator and are journaled as `life_event`; failures never break chat or persist broken entries.

**Independent Test**: Positive/negative generated event produces `EmotionLog.source_type=life_event` rows; evaluator failure leaves story stored but no invented mood delta; generation/check failure leaves no broken story and chat still replies.

### Implementation

- [X] T015 [US2] Extend `StoryService` in `backend/app/services/story_service.py` to evaluate each stored life event with `SafeEmotionEvaluator.evaluate(EvaluationInput(source="life_event", text=..., context=..., mood_snapshot=...))` and apply via `MoodService.record_evaluation(..., source_type=EmotionSourceType.LIFE_EVENT, message_id=None, reason="Событие: <title>")`; on evaluator failure follow no-mood-change behavior and keep valid event.
- [X] T016 [US2] Add fail-safe boundaries in `backend/app/services/story_service.py` for generation timeout/invalid JSON, checker failure, and evaluator failure: no broken/contradictory timeline entry persisted, no invented mood change, return structured skipped/failed-safe result for caller.
- [X] T017 [US2] Ensure chat path in `backend/app/services/chat_service.py` treats story-step errors as non-fatal (reply still generated) and does not duplicate user-visible assessment warnings except existing evaluator-warning semantics.
- [X] T018 [P] [US2] Add integration failure-safety test in `backend/tests/integration/test_story_failure_safe.py` covering generation failure, consistency-check failure/invalid JSON, and evaluator failure; assert chat reply continues and no broken timeline row/mood invention occurs per `specs/004-character-stories/spec.md` US2. (Выполнено после T019 по решению пользователя: вариант 3.)

**Checkpoint**: US2 safety guarantees hold under failure injection.

---

## Phase 5: Wave 4 — User Story 3 (P2) and User Story 4 (P2)

**Goal**: Stories are consistent with timeline/traits/friends and disclosure/initiative follow trust/interest.

**Independent Test (US3)**: Conflicting candidate without explanation is rejected; conflicting candidate with explicit explanation is stored with explanation.  
**Independent Test (US4)**: Low trust excludes intimate stories from disclosure context; high trust may include them; low/high interest changes proactive life-topic instruction.

### Implementation

- [X] T019 [US3] Implement consistency-check flow in `backend/app/services/story_service.py` using the contradiction-check prompt template before persistence: accept consistent events; reject unexplained contradictions/checker failures; for intentional explained contradiction store explanation (`contradiction_note` and/or explained content) and never store unexplained contradiction.
- [X] T020 [US3] Ground generation context in `backend/app/services/story_service.py` with stable profile traits/persona, known friends/relationships, and recent timeline entries; ensure participant names are constrained to known relationships or safely introduced non-conflicting phrasing.
- [X] T021 [P] [US4] Add trust/interest disclosure selection rules in `backend/app/services/story_service.py`: trust `<0.40` excludes `is_intimate=true` from shareable prompt context, `>=0.70` allows intimate/personal when available; interest `<0.40`/`>=0.70` controls proactive life-topic instruction metadata for prompt rendering.
- [X] T022 [P] [US4] Extend stories block rendering in `backend/app/services/prompt_builder.py` to include a short instruction line derived from trust/interest mode (non-intimate only vs personal allowed; low initiative vs may proactively raise recent life topic) while keeping block compact and separate from news.

**Checkpoint**: US3 and US4 behavior is testable and does not regress US1/US2.

---

## Phase 6: Wave 5 — User Story 5 (P3) and Cross-Story Tests (Parallel by File)

**Goal**: Timeline is available through API and prompt slot; automated coverage proves key scenarios.

**Independent Test (US5)**: `GET /api/stories` returns chronological fictional entries only; prompt includes stories in reserved stories slot; empty timeline returns empty list/placeholder.

### Tests / Validation Tasks

- [X] T023 [P] [US1] Add unit tests in `backend/tests/unit/test_story_service.py` for gap threshold (30 min default), no-previous-interaction no-op, idempotent same-gap processing, and bounded gap event creation.
- [X] T024 [P] [US3] Add unit tests in `backend/tests/unit/test_story_service.py` for contradiction rejection vs explained-contradiction acceptance and grounding inputs (timeline/friends/traits) passed to checker.
- [X] T025 [P] [US4] Add unit tests in `backend/tests/unit/test_story_service.py` for trust/interest disclosure selection (`is_intimate` filtering, initiative instruction mode).
- [X] T026 [P] [US5] Add/extend prompt builder tests in `backend/tests/unit/test_prompt_builder.py` to assert stories slot renders real timeline entries with `[вымысел]`, keeps empty placeholder, keeps news slot separate, and preserves block order (persona, mood, memory, stories, news, recent history, current user message).
- [X] T027 [P] [US5] Add integration API test in `backend/tests/integration/test_story_api.py` for `GET /api/stories` chronological order, `is_fiction=true`, no news mixing, and `POST /api/stories/generate` idempotent response (`created`/`skipped_reason`).
- [X] T028 [P] [US1] Add integration flow test in `backend/tests/integration/test_story_generation_flow.py` for meaningful gap -> story stored -> story available in prompt context/API; include retry/same-gap no-duplicate assertion.

**Checkpoint**: Story-specific unit/integration tests cover US1-US5 and are runnable independently by file.

---

## Phase 7: Wave 6 — Polish & Cross-Cutting Concerns

**Purpose**: Final regression, quality gates, and handoff validation.

- [ ] T029 [P] Update feature notes in `specs/004-character-stories/quickstart.md` only if implementation reveals command/path drift (keep validation-focused; no implementation code).
- [ ] T030 Run backend tests `cd backend && uv run pytest` and fix regressions in touched files (`backend/app/services/story_service.py`, `backend/app/services/chat_service.py`, `backend/app/api/stories.py`, `backend/app/services/prompt_builder.py`) while preserving feature 001-003 behavior.
- [ ] T031 [P] Run lint/type checks `cd backend && uv run ruff check . && uv run ruff format . --check && uv run mypy app` and fix issues in files touched by feature 004.
- [ ] T032 Validate `specs/004-character-stories/quickstart.md` scenarios manually (or via scripted local run) and confirm ТЗ §11 story scenario is not broken: friend story consistent with timeline, mood journal records life-event reason, chat continues on story/evaluator failure.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Wave 0 (Phase 1)**: starts immediately.
- **Wave 1 (Phase 2)**: depends on Wave 0.
- **Wave 2 (US1, MVP)**: depends on Wave 1 (`story_service`, prompts, prompt builder, router).
- **Wave 3 (US2)**: depends on Wave 2 generation path.
- **Wave 4 (US3/US4)**: depends on Wave 2; T019/T020 sequential in `story_service.py`, T021/T022 parallel across service/prompt_builder files.
- **Wave 5 (US5/tests)**: depends on corresponding implementations; test files are parallel.
- **Wave 6 (Polish)**: depends on all desired stories.

### User Story Dependency Graph

```text
Wave 0 -> Wave 1 -> US1 (P1, MVP) -> US2 (P1, safety/mood)
                                   -> US3 (P2, consistency)
                                   -> US4 (P2, trust/interest)
US1 + Wave 1 ---------------------> US5 (P3, API/prompt surface; tests/validation)
US2 + US3 + US4 + US5 ------------> Polish
```

### Independence Notes

- **US1**: Independently testable once Wave 1 exists (gap generation + idempotency).
- **US2**: Builds on US1 event creation but is independently verifiable by failure injection and mood-journal assertions.
- **US3**: Independently verifiable by contradiction fixtures; does not require US5.
- **US4**: Independently verifiable by trust/interest fixtures; prompt instruction can be validated without UI.
- **US5**: Read/API surface independently verifiable with seeded timeline; no frontend dependency.

## Parallel Opportunities

- Wave 0: T001-T005 (all different files).
- Wave 1: T007, T008, T009, T010 in parallel after T006 interface is stable.
- Wave 5: T023-T028 all parallel (separate test files).
- Cross-story after US1: US3 (T019-T020) and US4 (T021-T022) can proceed in parallel with US2 planning, but same-file edits in `story_service.py` must be serialized; coordinate by section ownership.

## Parallel Example: After US1

```bash
# Parallel test authoring (different files):
Task: "T023 [US1] backend/tests/unit/test_story_service.py gap/idempotency tests"
Task: "T026 [US5] backend/tests/unit/test_prompt_builder.py stories-slot tests"
Task: "T027 [US5] backend/tests/integration/test_story_api.py API tests"
Task: "T028 [US1] backend/tests/integration/test_story_generation_flow.py flow test"

# Parallel implementation (different files):
Task: "T021 [US4] backend/app/services/story_service.py trust/interest selection (service section)"
Task: "T022 [US4] backend/app/services/prompt_builder.py trust/interest prompt instruction (builder file)"
```

## Implementation Strategy

### MVP First (deliver US1)

1. Complete Wave 0 + Wave 1.
2. Complete Wave 2 (US1).
3. Validate US1 independently (gap generation, idempotency, prompt timeline block).
4. Demo/checkpoint.

### Incremental Delivery

1. US1: life events appear on return.
2. US2: life events affect mood safely.
3. US3: consistency/contradiction protection.
4. US4: trust/interest-shaped disclosure.
5. US5: API/prompt surface finalized and tested.

### Subagent Wave Assignment (suggested)

- **Agent A (data/contracts)**: T001, T002, T004
- **Agent B (LLM/prompt builder)**: T003, T009, T022, T026
- **Agent C (service core)**: T006, T011, T012, T015, T016, T019, T020, T021
- **Agent D (API/integration)**: T005, T007, T008, T013, T014, T017, T027, T028
- **Agent E (QA/regression)**: T010, T018, T023, T024, T025, T029-T032

(Agents touching `story_service.py` must serialize edits; others can run in parallel.)
