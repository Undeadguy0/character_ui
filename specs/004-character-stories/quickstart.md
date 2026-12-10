# Quickstart / Validation Guide: Character Life Stories (Feature 004)

## Purpose

Validate feature 004 end-to-end: elapsed-gap story generation (no background
ticks), timeline persistence, contradiction safety, life-event mood journal
entries, prompt-slot integration, timeline API, and failure-safe chat behavior.

This is a validation guide (not implementation code). It references
`spec.md`, `data-model.md`, `research.md`, and `contracts/stories-api.yaml`.

## Prerequisites

- Python 3.14 + `uv` available.
- Backend dependencies installed: `cd backend && uv sync`.
- `.env` configured from `.env.example` (no secrets committed). LLM/evaluator
  keys may be dummy for mocked tests.
- Existing feature 001-003 behavior available (chat, mood, memory/prompt
  builder).

## Run

```bash
cd backend
uv run uvicorn app.main:app --reload
```

Optional manual timeline trigger (after at least one prior interaction exists):

```bash
curl -sS -X POST http://localhost:8000/api/stories/generate
curl -sS http://localhost:8000/api/stories
```

## Validation Scenarios

### 1. Gap-based generation on next interaction (US1, FR-001/FR-002/FR-015)

1. Send a user message and complete a normal chat exchange.
2. Simulate a meaningful time gap (test clock override or service-level time
   input) and send the next user message.
3. Confirm new `StoryEvent` rows are stored for the gap with `is_fiction=true`,
   `gap_start_at/gap_end_at`, and plausible `happened_at`.
4. Trigger the same gap again (retry/repeated request).
5. Confirm no duplicate timeline entries are created for the already processed
   gap.

Expected: at least one new timeline entry for a meaningful gap; no duplicates.

### 2. Life event affects mood and journal (US2, FR-007/FR-008)

1. Force a clearly positive or negative generated life event (mock LLM output).
2. Run generation/evaluation path.
3. Inspect mood state and mood journal.

Expected: mood updated via evaluator result; `EmotionLog` contains rows with
`source_type=life_event`, reason identifying the event, and no `message_id`
requirement for a user chat message.

### 3. Consistency / contradiction safety (US3, FR-004/FR-005/FR-006)

1. Seed profile with known friends and existing timeline facts.
2. Generate a candidate event that conflicts with timeline.
3. Verify it is rejected when no explanation is provided.
4. Generate a conflicting event that includes an explicit in-story explanation.
5. Verify stored event keeps the explanation (`contradiction_note` / explained
   content).

Expected: no unexplained contradictory event stored; explained contradiction is
stored transparently.

### 4. Failure safety (US2/edge, FR-014, SC-003)

Inject failures one at a time:
- story generation LLM timeout/invalid JSON;
- consistency checker failure/invalid JSON;
- life-event evaluator failure.

For each case send a chat message.

Expected: user receives a normal chat reply; no broken/contradictory timeline
entry persisted; evaluator failure does not invent mood changes.

### 5. Trust/interest influence (US4, FR-009/FR-010)

1. Prepare timeline events including an intimate/personal event.
2. With low trust, assemble/generate reply context.
3. With high trust, repeat.
4. Compare proactive life-topic instruction/behavior with low vs high interest.

Expected: low trust avoids intimate disclosure; high trust may allow personal
story; high interest increases proactive life-topic raising when suitable events
exist.

### 6. Prompt slot and separation (US5, FR-011/FR-012/FR-013)

1. Create timeline entries and (when news exists in system) news cache items.
2. Call `GET /api/stories`.
3. Build reply prompt / inspect prompt builder output.

Expected: API returns only fictional timeline entries (`is_fiction=true`), no
news items. Prompt contains timeline content in the stories slot and keeps news
slot separate.

### 7. Design alignment (handoff constraint)

Review against `design/` (STYLEGUIDE/README): stories are "вымысел" and must
remain visually/semantically distinguishable from news.

Expected for this feature scope: data/API carry fiction marker and separation;
actual FictionBlock/news-card rendering is deferred to UI feature.

## Automated Checks

```bash
cd backend
uv run pytest
uv run ruff check .
uv run ruff format .
uv run mypy app
```

Targeted tests for this feature (to be added during implementation):

```bash
cd backend
uv run pytest tests/unit/test_story_service.py tests/unit/test_prompt_builder.py -q
uv run pytest tests/integration/test_story_generation_flow.py tests/integration/test_story_failure_safe.py tests/integration/test_story_api.py -q
```

## Regression / TЗ §11

Re-run relevant existing suites (chat persistence/SSE/evaluator failure/memory
flow) and manually verify the TЗ §11 scenario is not broken, especially:
- story about a character's friend is consistent with timeline;
- mood change is recorded in journal with reason;
- chat remains usable on external-service failure.
