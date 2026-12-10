# Implementation Plan: Character Memory and Prompt Assembly

**Branch**: `003-character-memory-prompt` | **Date**: 2026-12-10 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/003-character-memory-prompt/spec.md`

## Summary

Add a dedicated memory layer (facts about user/character/friends) and
conversation summaries, then assemble the reply prompt from separate TЗ data
layers: stable character traits, current mood (feature 002), and memory. After
each completed exchange, extract important facts and refresh the conversation
summary outside the user-visible reply path. Expose memory facts to the client
interface (list/delete) for the future Memory tab (feature 007). Remove persona
duplication so the character persona has one canonical runtime source.

Technical approach: new `MemoryFact` (+ `ConversationSummary`) SQLAlchemy models
and schemas; `memory_service.py` for extraction, dedup/update, relevance
selection, and summarization; extend `services/prompt_builder.py` with a memory
block and reserved empty slots for stories (004) and news (005); hook
post-reply background memory processing in `chat_service.py` using a fresh DB
session so failures never block or delay the reply; add `GET/DELETE /api/memory`
endpoints; keep LLM access behind the existing OpenAI-compatible client and make
extraction/summarization prompts isolated in `llm/prompts.py`.

## Technical Context

**Language/Version**: Python 3.14 (per `AGENTS.md`, confirmed in `DECISIONS.md` 2026-12-08) + TypeScript 5.x (Vue 3 existing frontend; no Memory tab UI in this feature)  
**Primary Dependencies**: FastAPI, Uvicorn, Pydantic, SQLAlchemy 2 (async), aiosqlite, openai SDK (existing LLM path / OpenAI-compatible), httpx/respx for tests; Vue 3/Vite existing  
**Storage**: SQLite single-file DB (existing) + new tables `memory_facts` and `conversation_summaries`  
**Testing**: pytest, pytest-asyncio, respx (mock LLM HTTP), ruff, mypy  
**Target Platform**: Linux server backend + browser frontend, Docker Compose  
**Project Type**: web application (`backend/` + `frontend/`)  
**Performance Goals**: Memory extraction/summarization adds 0 ms to user-visible reply start/completion; fact list/delete responds in normal API time for MVP data sizes  
**Constraints**: Facts extracted after each completed exchange; no duplicates; superseded facts updated; only relevant facts + past-conversation summary in prompt (no full raw history by default); prompt blocks separated by layer with empty slots for stories/news; persona single canonical source (no `CharacterProfile.system_prompt` vs `character_system.txt` runtime duplication); extraction/summarization failure => chat continues, no corrupted memory, no reply delay; secrets only in `.env`  
**Scale/Scope**: Single default character, single default conversation (MVP); memory list/delete API; no Memory tab UI (feature 007)

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle / Gate | Status | Notes |
|---|---|---|
| I. Source Priority and Naivety | PASS | Spec/plan follow `ТЗ.md` §2/§5, `STRUCTURE.md`, `design/`, `AGENTS.md` priority. No product contradiction found. Implementation-detail choices (relevance selection heuristic, summary cadence, async hook) are documented in `research.md`; no unresolved `[NEEDS CLARIFICATION]`. |
| II. Declared Stack and Replaceable Integrations | PASS | Uses declared stack only. LLM calls reuse existing OpenAI-compatible client/config; fact extraction/summarization prompts are isolated and mockable (`respx`). No provider-specific logic in core flow. |
| III. Quality Gates | PASS | Plan includes pytest/pytest-asyncio unit+integration tests (including LLM failure paths), ruff, mypy, and preservation of `ТЗ.md` §11 scenario. |
| IV. Secrets and Privacy Hygiene | PASS | No new secrets; LLM keys remain env-only; memory API responses contain only user-relevant fact data, no provider secrets. |
| V. Code Clarity and Traceable Changes | PASS | English identifiers/docstrings/types; Russian user-facing text only where applicable; small modules; no gratuitous files. |
| Data model compatibility | PASS | Preserves 3-layer model (`CharacterProfile` stable traits, `MoodState` current mood, memory facts/summaries/messages). Story/news remain separate future layers. |
| Design fidelity (scope) | PASS | Memory tab UI is feature 007; this feature exposes data/API and prompt behavior only. |

**Gate result (pre-Phase 0): PASS.**

## Project Structure

### Documentation (this feature)

```text
specs/003-character-memory-prompt/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output
│   └── memory-api.yaml
└── tasks.md             # Phase 2 output (/speckit.tasks - NOT created here)
```

### Source Code (repository root)

```text
backend/
└── app/
    ├── main.py                        # EXTEND: register api/memory router
    ├── dependencies.py                # EXTEND: DI for MemoryService (optional thin wiring)
    ├── models/
    │   ├── __init__.py                # EXTEND: import MemoryFact, ConversationSummary
    │   └── memory.py                  # NEW: MemoryFact + ConversationSummary ORM models
    ├── schemas/
    │   ├── __init__.py                # EXTEND as needed
    │   └── memory.py                  # NEW: memory list/delete response schemas
    ├── api/
    │   └── memory.py                  # NEW: GET /api/memory, DELETE /api/memory/{fact_id}
    ├── services/
    │   ├── chat_service.py            # EXTEND: schedule post-reply memory processing; pass memory block inputs to prompt builder
    │   ├── memory_service.py          # NEW: extract facts, dedupe/update, summarize, select relevant context
    │   └── prompt_builder.py          # EXTEND: add memory block + reserved empty stories/news slots
    ├── llm/
    │   └── prompts.py                 # EXTEND: extraction/summarization prompt templates; keep stub prompt compatibility
    └── prompts/
        └── character_system.txt       # KEEP as default persona seed text (single text source); runtime uses profile.system_prompt

backend/tests/
├── conftest.py                        # EXTEND: memory fixtures/helpers as needed
├── unit/
│   ├── test_memory_service.py         # NEW: dedupe/update, relevance selection, failure-safe behavior
│   └── test_prompt_builder.py         # EXTEND/NEW: layer blocks, memory block, empty story/news slots, no full raw history by default
└── integration/
    ├── test_memory_flow.py            # NEW: extract fact, list, delete, next reply uses remaining memory
    ├── test_chat_persist_before_llm.py # existing (must remain green)
    ├── test_chat_sse.py               # existing (must remain green)
    └── test_evaluator_failure.py      # existing (must remain green)

frontend/
└── src/                               # no required UI changes for feature 003 (Memory tab is 007)
```

**Structure Decision**: Web application (`backend/` + `frontend/`), aligned with
`STRUCTURE.md`. Feature 003 adds only the memory/prompt paths listed above;
story/news/style/settings endpoints remain out of scope.

## Alignment Notes (STRUCTURE.md)

- `STRUCTURE.md` lists `models/memory.py`, `schemas/memory.py`, `api/memory.py`,
  `services/memory_service.py`, and `tests/integration/test_memory_flow.py` — all
  planned here.
- `STRUCTURE.md` lists `llm/prompts.py` templates for fact extraction and
  generation/checking flows; this feature adds fact-extraction and conversation
  summary templates there.
- `STRUCTURE.md` shows `ChatService` flow including memory extraction after
  answer. Plan keeps this but makes it non-blocking and failure-safe (ТЗ §5/§9,
  feature spec FR-008/FR-011).
- `STRUCTURE.md` says "В UI доступны просмотр и удаление" for memory; feature
  003 delivers client-facing API; Memory tab UI remains feature 007 (spec).
- Persona source decision: runtime prompt assembly already uses
  `CharacterProfile.system_prompt`; bootstrap seeds it from
  `app/prompts/character_system.txt`. Plan removes runtime duplication by making
  `character_system.txt` the seed/default text only and ensuring no second
  runtime prompt source is consulted for normal replies. (See `research.md`.)

## Complexity Tracking

No constitution violations requiring justification.

## Phase 0: Research Output

See [research.md](./research.md). Key decisions:
- Post-reply async memory processing with fresh DB session (no reply delay).
- LLM JSON extraction + deterministic subject/fact_key dedupe-update.
- Deterministic relevance selection (no embeddings) and bounded recent message window.
- Dedicated `ConversationSummary` model for past-conversation summary.
- `CharacterProfile.system_prompt` as canonical runtime persona; `character_system.txt` as seed default only.
- Memory API: `GET /api/memory`, `DELETE /api/memory/{fact_id}`.

## Phase 1: Design Output

- [data-model.md](./data-model.md): MemoryFact, ConversationSummary, ReplyContext composition, validation/state transitions.
- [contracts/memory-api.yaml](./contracts/memory-api.yaml): memory list/delete contract.
- [quickstart.md](./quickstart.md): validation scenarios and quality commands.

## Post-Design Constitution Check

| Principle / Gate | Status | Notes |
|---|---|---|
| I. Source Priority and Naivety | PASS | No unresolved contradictions. Design choices documented in `research.md`; persona duplication resolved per feature request. |
| II. Declared Stack and Replaceable Integrations | PASS | Reuses existing OpenAI-compatible client; no provider lock-in; mockable via respx. |
| III. Quality Gates | PASS | Tests cover extraction failure, dedupe/update, prompt composition, API list/delete, and 001/002 regressions. |
| IV. Secrets and Privacy Hygiene | PASS | No secrets in contracts/models/logging plan; env-only keys unchanged. |
| V. Code Clarity and Traceable Changes | PASS | Small typed modules; English code/docstrings; Russian user-safe messages where needed. |

**Gate result (post-Phase 1): PASS.**
