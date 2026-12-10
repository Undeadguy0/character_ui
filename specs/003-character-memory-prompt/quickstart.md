# Quickstart / Validation Guide: Character Memory and Prompt Assembly

## Prerequisites

- Python 3.14 + `uv` available (backend).
- Node/npm available if frontend checks are needed (feature 003 has no required UI changes).
- Repo root: `/home/undeadguy/orca/workspaces/cach_factories_testcase/planning-3`
- Valid `.env` for live LLM chat checks (copy from `.env.example`; never commit secrets). Automated tests use mocked LLM/evaluator HTTP.

## Setup

```bash
cd backend
uv sync
```

(Optional live run)

```bash
cd backend
uv run uvicorn app.main:app --reload
```

## Automated Validation (primary)

Run from `backend/`:

```bash
uv run pytest tests/unit/test_memory_service.py tests/unit/test_prompt_builder.py tests/integration/test_memory_flow.py tests/integration/test_chat_persist_before_llm.py tests/integration/test_chat_sse.py tests/integration/test_evaluator_failure.py -q
uv run ruff check .
uv run ruff format . --check
uv run mypy app
```

## Scenario 1 — Fact extracted and stored after exchange

**Covers**: FR-001, FR-002, US1 acceptance 1-2.

1. Run `test_memory_flow.py` case that sends a user message containing a stable fact (e.g. name/city/preference) with mocked LLM reply and mocked extraction response.
2. Wait for post-reply memory processing hook (test awaits the service helper/task).
3. Query `GET /api/memory`.

**Expected**:
- Response contains an active fact with correct `subject_type` (`user`/`character`/`friend`), `subject_name`, and `content`.
- Fact is stored in `memory_facts` (separate from `messages`).

## Scenario 2 — Relevant memory used in a later reply, not full raw history

**Covers**: FR-004, FR-005, FR-006, US1 acceptance 3-5, SC-004.

1. Seed/store a known user fact and a conversation summary (or produce via prior exchange).
2. Start a new exchange on a related topic with mocked LLM capture of prompt messages.
3. Inspect the prompt/messages passed to the LLM client.

**Expected**:
- Prompt contains separate blocks: persona (stable traits), current mood, memory (relevant facts + past-conversation summary).
- Prompt contains reserved empty stories/news slots (or explicitly empty block markers).
- Prompt includes relevant fact and summary; it does **not** include the full raw transcript by default (only bounded recent window + current message).

## Scenario 3 — Dedupe and superseded fact update

**Covers**: FR-003, US2 acceptance 1-2, SC-002.

1. Process an exchange that extracts fact A (same subject + fact key).
2. Process a later exchange that repeats fact A.
3. Process an exchange that changes fact A.

**Expected**:
- After repeat: still one active record for that fact key (no duplicate).
- After update: same logical record has updated content; old value is not returned as active current fact.

## Scenario 4 — Extraction/summarization failure does not block chat

**Covers**: FR-008, FR-011, US2 acceptance 3-5, SC-003.

1. Force extraction or summarization LLM call to fail (timeout/500/invalid JSON) via respx.
2. Send a normal chat message.

**Expected**:
- User message is saved and character reply is still delivered (SSE completes or fallback behavior remains functional).
- No 500 caused by memory processing; no corrupted memory rows.
- Reply start is not delayed by memory processing (memory runs after reply path / off-path).

## Scenario 5 — Memory list and delete API

**Covers**: FR-009, FR-010, US3, SC-005.

1. Create/list facts via `GET /api/memory`.
2. Delete one fact via `DELETE /api/memory/{fact_id}`.
3. Call `GET /api/memory` again and run a new reply generation.

**Expected**:
- List returns active facts with subject/content metadata.
- Delete returns `204`; deleted fact no longer appears in list.
- Deleted fact is absent from subsequent prompt context.

## Scenario 6 — Persona single source + prompt block documentation

**Covers**: FR-007, FR-012, SC-006.

1. Review code paths: normal reply prompt uses `CharacterProfile.system_prompt`; bootstrap seeds from `character_system.txt`; no second runtime persona source.
2. Review `README.md` section describing prompt blocks.

**Expected**:
- No conflicting runtime persona duplication.
- README documents how stable traits, current mood, memory, and reserved stories/news slots influence replies.

## Regression / Safety Checks

- Existing feature 001/002 chat + evaluator tests remain green.
- No secrets in logs/errors/responses.
- `DECISIONS.md` updated if any implementation ambiguity required a user decision.

## Notes

- Live end-to-end LLM extraction quality depends on a real model/key; deterministic CI validation relies on mocked responses.
- Feature 007 owns the Memory tab UI; this feature validates API/data/prompt behavior.
