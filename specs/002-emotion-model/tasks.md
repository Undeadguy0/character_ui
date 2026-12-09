---

description: "Task list for Feature 002 - Character Emotion Model"
---

# Tasks: Character Emotion Model

**Input**: Design documents from `/specs/002-emotion-model/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/mood-api.yaml`, `quickstart.md`

**Tests**: Included because the project constitution (Principle III) and `plan.md` require automated tests plus failure-path coverage for external integrations. Test tasks are interleaved as "write failing test → implement".

**Organization**: Tasks are grouped by user story so each story is independently implementable and testable.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: `[US1]`..`[US4]` map to the user stories in `spec.md`
- Exact file paths are given for every task

## Path Conventions

Web application: backend at `backend/app/`, tests at `backend/tests/`, frontend at `frontend/src/`. Run commands from `backend/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Pin the numeric constants that block all formula work, and add evaluator configuration.

- [ ] T001 Resolve and record the remaining numeric decisions in `DECISIONS.md`: item #6 (whether opposite-emotion suppression is enabled, its `α`, and the opposite pairs) and the exact values in item #7 (`γ`, `B_i`, `s_i`, `h_i` per axis). Record decision, rationale, affected files. Values: `γ ≥ 1`; `B_i` in 0..1; `s_i ≥ 0`; `h_i > 0` in hours with joy/anger/sadness/fear ≈ 2–4 h, interest ≈ 6 h, trust ≈ 24–48 h.
- [ ] T002 Extend `backend/app/config.py` with evaluator settings: `evaluator_enabled` (bool, default true), `evaluator_provider_kind` (default `"jev"`), `evaluator_url`, `evaluator_timeout_sec` (default 8), `evaluator_api_key` as `SecretStr`, plus response-mapping fields (`confidence_path`, `deltas_path`, `delta_scale`, axis map). Add masked values to `Settings.safe_repr()`; never expose the raw key.
- [ ] T003 [P] Update `.env.example` with secret-free evaluator placeholders (`EVALUATOR_ENABLED`, `EVALUATOR_PROVIDER_KIND`, `EVALUATOR_URL`, `EVALUATOR_TIMEOUT_SEC`, `EVALUATOR_API_KEY=`) and a comment that keys live only in `.env`.

**Checkpoint**: Constants and configuration exist; formula work can start.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Pure emotion domain logic, ORM models, evaluator interface, and mood orchestration that every user story needs.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Domain logic and formulas

- [ ] T004 [P] Create `backend/app/emotions/types.py`: `EmotionAxis` string enum with exactly `joy`, `anger`, `sadness`, `fear`, `interest`, `trust`; `EmotionVector` mapping type; constants `C0 = 0.5` (DECISIONS #3), `GAMMA` and `ALPHA` read from DECISIONS #6/#7.
- [ ] T005 Create `backend/app/emotions/formulas.py` with pure functions implementing ТЗ §3 exactly: `confidence_weight(c, c0=C0, gamma=GAMMA) -> float` returning `max(0, (c - c0) / (1 - c0)) ** gamma`; `effective_delta(sensitivity, weight, delta) -> float` returning `sensitivity * weight * delta`; `saturate(current, effective_delta) -> float` returning `current + d*(1-current)` when `d > 0` and `current + d*current` when `d < 0`; `decay(current, baseline, half_life_hours, elapsed_hours) -> float` returning `baseline + (current - baseline) * exp(-ln2/h * dt)`; plus a clamp to `[0, 1]` and a guard that treats negative elapsed time as 0.
- [ ] T006 [P] Create `backend/tests/unit/test_emotion_formulas.py` with exact numeric assertions: `c <= c0` gives weight 0; `c == 1.0` gives weight 1.0; `c = 0.75, c0 = 0.5, gamma = 1` gives 0.5; `gamma = 2` gives 0.25; `d_eff = s_i * w * d_i`; saturation of `E = 0.5` with `d_eff = 0.4` gives 0.7 and with `d_eff = -0.4` gives 0.1; decay returns baseline when `Δt = 0`, halfway value when `Δt == h`, approaches baseline for large `Δt`; results always within `[0, 1]`; negative `Δt` treated as 0; default `C0` is 0.5.

### ORM models

- [ ] T007 [P] Create `backend/app/models/character.py` with `CharacterProfile`: `id` (string PK, default `"default"`), `name`, `system_prompt`, six `baseline_*` floats (0..1), six `sensitivity_*` floats (>= 0, default 1.0), six `decay_half_life_*_hours` floats (> 0, unit hours), `created_at`, `updated_at` (UTC).
- [ ] T008 [P] Create `backend/app/models/mood.py` with `MoodState`: `character_id` (PK, FK → `character_profiles.id`), six axis floats (0..1), `updated_at` (UTC, reference for decay).
- [ ] T009 [P] Create `backend/app/models/emotion_log.py` with `EmotionLog`: `id` (UUID string PK), `character_id` (FK), `message_id` (nullable FK → `messages.id`), `source_type` enum with exactly `user_message`, `character_message`, `life_event`, `news_reaction`, `system`, `axis` enum, `delta_applied` float, `confidence` float (0..1), `reason` text, `evaluator_provider` string, `created_at` UTC.
- [ ] T010 Update `backend/app/models/__init__.py` to import `CharacterProfile`, `MoodState`, and `EmotionLog` so `Base.metadata.create_all()` creates the new tables.

### Evaluator (replaceable)

- [ ] T011 [P] Create `backend/app/evaluator/base.py`: `EvaluationInput` (`text`, `source`, `context`, `mood_snapshot`), `EvaluationResult` (`deltas: Mapping[EmotionAxis, float]`, `confidence: float`, `raw`, `provider`), and the `EmotionEvaluator` protocol with `async def evaluate(input: EvaluationInput) -> EvaluationResult`.
- [ ] T012 [P] Create `backend/app/evaluator/http_json.py`: generic HTTP JSON evaluator using `httpx.AsyncClient`, request body built from configured template placeholders (`{{text}}`, `{{context}}`, `{{source}}`), and a response mapper that reads `confidence_path`/`deltas_path`, applies `axis_map` and `delta_scale`, clamps values, and raises a validation error on malformed or out-of-range payloads.
- [ ] T013 [P] Create `backend/app/evaluator/jev_client.py`: default evaluator preset wired to `evaluator_url`/`evaluator_api_key`/timeout, reusing `http_json` mapping; document the preset in the module docstring.
- [ ] T014 Create `backend/app/evaluator/factory.py`: build the configured evaluator from `Settings` (`jev`, `http_json`) and return a disabled/no-op evaluator when `evaluator_enabled` is false.
- [ ] T015 Create `backend/app/evaluator/fallback.py`: a safe wrapper that catches exceptions, timeouts, and invalid payloads, returning a neutral `EvaluationResult` with empty deltas and `provider="none"`, plus a machine-readable failure indicator for the chat layer. Ensure no secret or raw provider text leaks.
- [ ] T016 [P] Create `backend/app/schemas/evaluator.py` with Pydantic models for `EvaluationInput`/`EvaluationResult` and the internal evaluator config mapping used by `http_json`.
- [ ] T017 [P] Create `backend/tests/unit/test_evaluator_mapping.py`: mapped JSON yields the expected deltas/confidence, `axis_map`/`delta_scale` are applied, unknown axes are ignored, out-of-range or non-numeric values raise, and no secret appears in error text.

### Mood orchestration

- [ ] T018 Create `backend/app/services/mood_service.py`: `get_or_create_state(character_id)`, `apply_decay(state, profile, now)` (persists `updated_at`; never writes journal), `has_applied_evaluation(message_id)` (queries `EmotionLog` for `source_type=user_message`), `record_evaluation(...)` (single transaction writing mood and one log row per changed axis), and `read_state()` after decay. Missing/invalid state recovers from baseline (FR-012).
- [ ] T019 Create `backend/app/emotions/engine.py`: pure function that takes profile traits, a decayed mood snapshot, and an `EvaluationResult`, and returns the new mood values plus the list of per-axis changes (`axis`, `previous`, `next`, `delta_applied`) using `formulas`. No DB or HTTP calls. Low-confidence results produce an empty change list.
- [ ] T020 [P] Create `backend/tests/unit/test_emotion_engine.py`: applying a confident evaluation changes only the provided axes; one change record per changed axis and none for unchanged axes; `c <= c0` produces zero changes; out-of-range input is clamped; missing axes treated as no change.
- [ ] T021 Create the default character bootstrap: id `"default"`, `system_prompt` seeded from `backend/app/prompts/character_system.txt` (file remains canonical; profile stores a copy), baseline/sensitivity/half-life values from DECISIONS #7, and a `MoodState` initialized to baselines. Wire it into the existing startup/lifespan path in `backend/app/main.py` so a clean DB is usable immediately.
- [ ] T022 [P] Create `backend/tests/unit/test_mood_service.py`: decay-on-read moves values toward baseline and updates `updated_at`; decay writes **no** journal rows; missing state recovers to baseline; negative elapsed time is a no-op; `has_applied_evaluation` is true only for `source_type=user_message`.
- [ ] T023 Extend `backend/app/dependencies.py` with DI providers for `Settings`-built evaluator, `MoodService`, and the emotion engine so routers/services receive them without globals.

**Checkpoint**: Domain formulas, models, evaluator, and mood orchestration are ready and unit-tested.

---

## Phase 3: User Story 1 - Mood Updates After a User Message and Shapes the Reply (Priority: P1) 🎯 MVP

**Goal**: A user message changes the character's mood, and the reply generated for that same message uses the updated mood.

**Independent Test**: Send one emotionally clear message and verify the stored mood moved in the expected direction within `[0, 1]`, and that the prompt used for the reply contains the updated mood block.

### Tests for User Story 1

- [ ] T024 [P] [US1] Create `backend/tests/unit/test_prompt_builder.py` (or extend it if present): the assembled prompt contains three separate blocks — stable persona, current mood, conversation history — and the mood block reflects the supplied vector values.
- [ ] T025 [P] [US1] Create `backend/tests/integration/test_mood_updates_chat.py`: with a fake evaluator returning high confidence and a positive `joy` delta, POST a message, stream the reply, then assert mood increased and stayed within `[0, 1]`.

### Implementation for User Story 1

- [ ] T026 [US1] Create `backend/app/services/prompt_builder.py` as the canonical 3-layer prompt builder (stable traits, current mood, memory/history). Include a Russian-labelled mood block built from the six axis values. Keep `backend/app/llm/prompts.py` as a thin compatibility wrapper delegating to it so feature 001 imports keep working.
- [ ] T027 [US1] Modify `backend/app/services/chat_service.py`: in `ChatService._stream_reply_events`, at the very start of the method and before loading history/building the prompt, (a) load profile and mood state, (b) apply decay, (c) check `MoodService.has_applied_evaluation(user_message.id)` and skip evaluation when true, (d) otherwise call the evaluator, apply `emotions.engine`, persist mood and journal rows, (e) expose an "assessment unavailable" signal when the evaluator failed. Keep the existing persist-before-generate and retry semantics untouched.
- [ ] T028 [US1] Modify `ChatService._history_for_prompt`/prompt assembly in `backend/app/services/chat_service.py` to pass the current mood vector into `backend/app/services/prompt_builder.py` (`build_reply_messages`), so FR-010 holds for every reply.
- [ ] T029 [US1] Add a unit test in `backend/tests/unit/test_chat_service_mood.py` asserting the order: user message persisted, then decay/evaluate, then prompt build, then LLM call; use a recording fake LLM client and a recording fake evaluator.

**Checkpoint**: US1 is functional — mood changes per message and reaches the reply prompt.

---

## Phase 4: User Story 4 - Evaluator Failure Does Not Break the Chat (Priority: P1)

**Goal**: Evaluator outage/timeout/invalid data never blocks the chat and never changes mood; the user still gets a reply plus a non-blocking notice.

**Independent Test**: Force the evaluator to fail, send a message, confirm the reply completes, mood is unchanged, no journal rows were added, and a notice is shown.

### Tests for User Story 4

- [ ] T030 [P] [US4] Create `backend/tests/integration/test_evaluator_failure.py`: evaluator raises, times out, and returns malformed JSON — in each case the reply completes, mood is unchanged (apart from decay already due), and no mood-change journal row exists.
- [ ] T031 [P] [US4] Add a test in `backend/tests/integration/test_evaluator_failure.py` asserting the failure notice event is emitted exactly once per message and does not abort the SSE stream.

### Implementation for User Story 4

- [ ] T032 [US4] Extend `backend/app/schemas/chat.py` with an informational SSE payload (for example `evaluation_unavailable` with a user-safe Russian message) and add its formatter in `backend/app/utils/sse.py`.
- [ ] T033 [US4] Modify `backend/app/services/chat_service.py` to emit the informational event when the safe evaluator wrapper reports failure, before or alongside the reply stream, without failing the reply.
- [ ] T034 [US4] Modify `frontend/src/composables/useChatStream.ts` to recognize the informational event and expose a non-blocking notice state, and render it in a dismissible inline banner (reuse `frontend/src/components/common/ErrorBanner.vue` or add `frontend/src/components/common/InfoBanner.vue`).
- [ ] T035 [US4] Ensure the failure path writes no `EmotionLog` row and leaves `MoodState` values untouched; add a `backend/tests/unit/test_evaluator_failure_policy.py` covering the safe wrapper's neutral result.

**Checkpoint**: US1 and US4 both work; evaluator outages are invisible to the conversation.

---

## Phase 5: User Story 2 - Mood Persists Across Sessions and Returns Toward Baseline Over Time (Priority: P2)

**Goal**: Mood survives restarts and settles toward baseline purely on read/update, with no background ticks.

**Independent Test**: Produce a mood change, simulate elapsed time, reopen, and verify the mood equals the last saved value relaxed toward baseline for that elapsed time.

### Tests for User Story 2

- [ ] T036 [P] [US2] Create `backend/tests/integration/test_mood_persistence.py`: a saved mood is loaded after a new session/session factory, and decay matches `B + (E0 - B) * e^(-ln2/h * Δt)` within rounding tolerance.
- [ ] T037 [P] [US2] Add to `backend/tests/integration/test_mood_persistence.py` a test asserting that reading mood repeatedly at the same instant does not drift values, and that a very long elapsed time leaves values near baseline within `[0, 1]`.

### Implementation for User Story 2

- [ ] T038 [US2] Create `backend/app/api/mood.py` with `GET /api/mood` returning the decayed current mood per `contracts/mood-api.yaml` (`character_id`, six values, `updated_at`), using `MoodService.read_state()`.
- [ ] T039 [US2] Create `backend/app/schemas/mood.py` with `MoodValues` (six floats constrained 0..1), `MoodState`, and `MoodStateResponse` matching the contract.
- [ ] T040 [US2] Register the mood router in `backend/app/main.py` (`include_router`) so `GET /api/mood` is reachable.

**Checkpoint**: US2 works — mood is durable and settles over time.

---

## Phase 6: User Story 3 - Every Mood Change Is Explainable in a Log (Priority: P2)

**Goal**: Every applied change is journaled per axis with time, delta, reason, source, and confidence; the journal is readable newest-first.

**Independent Test**: Trigger one mood update, then read the journal and confirm an entry exists with all required fields, newest first.

### Tests for User Story 3

- [ ] T041 [P] [US3] Extend `backend/tests/unit/test_emotion_engine.py` (or add `backend/tests/unit/test_emotion_journal.py`) asserting one log record per changed axis with `source_type=user_message`, `message_id`, `confidence`, `evaluator_provider`, and `reason` populated.
- [ ] T042 [P] [US3] Create `backend/tests/integration/test_mood_api.py`: `GET /api/mood` returns six bounded values; `GET /api/mood/journal` returns entries newest-first, honours `limit` (1..200, default 50), and rejects invalid `limit` with 400.

### Implementation for User Story 3

- [ ] T043 [US3] Extend `backend/app/schemas/mood.py` with `EmotionLogEntry` and `MoodJournalResponse` per the contract (canonical `source_type` enum from DECISIONS #8).
- [ ] T044 [US3] Add `GET /api/mood/journal` to `backend/app/api/mood.py`, ordered by `created_at` descending with `id` tie-breaker, applying `limit` from the query.
- [ ] T045 [US3] Add a repository/query helper in `backend/app/services/mood_service.py` for listing journal entries with the newest-first ordering and limit.

**Checkpoint**: US3 works — every mood change is explainable and inspectable.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, quality gates, and failure-path hardening across all stories.

- [ ] T046 [P] Document the emotion model in `README.md`: three data layers, the ТЗ §3 formulas, `c0=0.5`, half-life in hours, journal fields, and how mood influences the prompt.
- [ ] T047 [P] Update `STRUCTURE.md` notes where Feature 002 now deviates: evaluate-before-reply ordering and the canonical `source_type` set (`user_message`, `character_message`, `life_event`, `news_reaction`, `system`).
- [ ] T048 [P] Add a regression test that Feature 001 tests still pass unchanged: run `backend/tests/integration/test_chat_persist_before_llm.py` and `backend/tests/integration/test_chat_sse.py`.
- [ ] T049 Run the full quality gate from `backend/`: `uv run pytest`, `uv run ruff check .`, `uv run ruff format .`, `uv run mypy app`; fix all findings.
- [ ] T050 Execute `specs/002-emotion-model/quickstart.md` scenarios 1–5 manually against a running backend and record the outcome in `DECISIONS.md` (as done for Feature 001).
- [ ] T051 [P] Ensure no secrets reach logs: audit `backend/app/evaluator/`, `backend/app/services/chat_service.py`, and `backend/app/config.py` for raw key usage and confirm `mask_secret` covers evaluator credentials in error paths.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 (Setup)**: No dependencies; T001 blocks all formula work.
- **Phase 2 (Foundational)**: Depends on Phase 1; blocks every user story.
- **Phase 3 (US1)**: Depends on Phase 2.
- **Phase 4 (US4)**: Depends on Phase 2; independent of US1 implementation but shares `chat_service.py` (sequence after T027).
- **Phase 5 (US2)**: Depends on Phase 2.
- **Phase 6 (US3)**: Depends on Phase 2; touches `schemas/mood.py` and `api/mood.py` created in US2 (sequence after T038–T040).
- **Phase 7 (Polish)**: Depends on all chosen stories.

### User Story Dependencies

- **US1 (P1)**: No dependency on other stories — MVP.
- **US4 (P1)**: No conceptual dependency on US1, but both modify `chat_service.py`; implement after T027 to avoid conflicts.
- **US2 (P2)**: Independent; provides the read endpoint that US3 extends.
- **US3 (P2)**: Extends US2's `api/mood.py` and `schemas/mood.py`.

### Within Each Story

- Tests first (must fail), then implementation.
- Models/schemas before services, services before endpoints.
- Keep `ТЗ.md` §11 scenario green after each checkpoint.

### Parallel Opportunities

- T003, T004, T006/T007/T008/T009/T011/T012/T013/T016/T017 can run in parallel within their phases.
- T024 and T025 (US1 tests) in parallel; T030 and T031 (US4 tests) in parallel.
- T036 and T037 (US2 tests) in parallel; T041 and T042 (US3 tests) in parallel.
- T046, T047, T048, T051 in parallel during polish.
- Once Phase 2 is done, US2 can proceed while US1/US4 touch chat files; US3 sequence follows US2.

---

## Parallel Example: User Story 1

```bash
# Launch both US1 tests together:
Task: "Create backend/tests/unit/test_prompt_builder.py asserting three prompt blocks"
Task: "Create backend/tests/integration/test_mood_updates_chat.py asserting mood increases before reply"
```

## Parallel Example: User Story 3

```bash
# Launch both US3 tests together:
Task: "Extend journal assertions in backend/tests/unit/test_emotion_engine.py"
Task: "Create backend/tests/integration/test_mood_api.py for newest-first journal and limit"
```

---

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Phase 1 (constants + evaluator config).
2. Complete Phase 2 (formulas, models, evaluator, mood orchestration).
3. Complete Phase 3 (US1: evaluate before reply, mood in prompt).
4. **STOP and VALIDATE**: send one emotional message, assert mood changed and reply used it.
5. Demo the mood-influenced reply.

### Incremental Delivery

1. Phase 1 + Phase 2 → foundation ready.
2. Add US1 → validate → MVP.
3. Add US4 → validate evaluator outage safety (P1 reliability).
4. Add US2 → validate persistence/decay.
5. Add US3 → validate journal.
6. Polish: docs, STRUCTURE sync, full quality gate, quickstart.

### Risk Notes

- T001 is a hard blocker: `γ`, `B_i`, `s_i`, `h_i`, and the `α`/suppression decision determine expected test numbers. Do not start T005/T006 without it.
- `services/prompt_builder.py` vs `llm/prompts.py` is a STRUCTURE alignment point (research Decision 10); keep one canonical builder and a compatibility wrapper.
- The failure notice (FR-011) is the only frontend-touching part of Feature 002; visualization remains Feature 007.

---

## Notes

- `[P]` tasks touch different files and have no incomplete dependency.
- Every task lists an exact file path so it can be executed without extra context.
- Commit after each task or logical group; keep Feature 001 tests green throughout.
