# Implementation Plan: Character Life Stories

**Branch**: `004-character-stories` | **Date**: 2026-12-10 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/004-character-stories/spec.md`

## Summary

Add an off-screen character life-story timeline (ТЗ §6). On the next user
interaction, detect elapsed time since the previous interaction and generate
plausible fictional life events for that gap (no background ticks). Ground new
stories in the existing timeline, stable character traits, and known friends;
check consistency before storage; if a contradiction is intentionally required,
store an explicit in-story explanation. For each stored life event, evaluate
mood impact through the existing feature-002 evaluator path and write mood
journal entries with a life-event reason. Expose timeline entries via a
client-facing API (separate from news) and inject relevant timeline context into
the reserved prompt slot added in feature 003. Story generation/checking/mood
evaluation failures must never block chat or persist broken timeline entries.

Technical approach: new `StoryEvent` ORM model + Pydantic schemas + `stories`
API router; `story_service.py` for gap detection, LLM-based generation,
consistency verification, idempotent persistence, and timeline retrieval;
extend `chat_service.py` to run a fail-safe "generate stories for gap" step
before prompt assembly and to pass selected timeline entries into
`build_reply_messages(stories=...)`; extend `llm/prompts.py` with
generation/consistency prompt templates; reuse `SafeEmotionEvaluator` and
`MoodService.record_evaluation(..., source_type=LIFE_EVENT, message_id=None)`;
add unit/integration tests (including failure-injection and no-duplicate-gap
cases).

## Technical Context

**Language/Version**: Python 3.14 (per `AGENTS.md`, confirmed in `DECISIONS.md` 2026-12-08) + TypeScript 5.x (Vue 3 existing frontend; timeline UI display is out of scope for this feature)  
**Primary Dependencies**: FastAPI, Uvicorn, Pydantic, SQLAlchemy 2 (async), aiosqlite, existing OpenAI-compatible LLM client (`app.llm.client`), existing evaluator/mood services, httpx/respx for tests; Vue 3/Vite existing  
**Storage**: SQLite single-file DB (existing) + new `story_events` table for fictional timeline entries; emotion journal/mood state reused  
**Testing**: pytest, pytest-asyncio, respx (mock LLM/evaluator HTTP), ruff, mypy  
**Target Platform**: Linux server backend + browser frontend, Docker Compose  
**Project Type**: web application (`backend/` + `frontend/`)  
**Performance Goals**: Story generation is attempted only on interactions with a meaningful gap; on failure/timeout it fails open and chat reply proceeds; timeline list API returns normal paginated MVP response  
**Constraints**: No background ticks/schedulers; generation triggered on next interaction by elapsed time; new stories grounded in timeline + stable traits + friends; contradiction check before storage; intentional contradiction requires in-story explanation; life-event mood changes go through feature-002 evaluator and are journaled as `life_event`; trust controls disclosure depth, interest controls proactive life-topic initiation; stories are fiction and stored/retrieved separately from news; timeline injected into feature-003 prompt slot; generation/check/eval failure must not break chat or persist broken/contradictory entries; no duplicate events for same processed gap; secrets only in `.env`  
**Scale/Scope**: Single default character, single default conversation (MVP); timeline API + prompt integration + backend generation logic; no timeline UI screen (later UI feature)

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle / Gate | Status | Notes |
|---|---|---|
| I. Source Priority and Naivety | PASS | Spec/plan follow `ТЗ.md` §2/§3/§6/§9, `STRUCTURE.md`, `design/` constraints, `AGENTS.md`. No unresolved product contradiction found. Implementation choices (gap threshold, bounded event count, idempotency marker, consistency-check mechanism, prompt selection window) are documented in `research.md` with reasonable defaults; no `[NEEDS CLARIFICATION]`. |
| II. Declared Stack and Replaceable Integrations | PASS | Uses declared stack only. LLM calls stay behind existing OpenAI-compatible client; emotion impact uses existing replaceable evaluator interface (`EvaluationInput.source=life_event`). External HTTP integrations remain mockable in tests. |
| III. Quality Gates | PASS | Plan includes pytest/pytest-asyncio unit+integration tests, failure-injection coverage (generation/check/evaluator/LLM path), ruff, mypy, and preservation of `ТЗ.md` §11 scenario (incl. "история о друге согласована с таймлайном"). |
| IV. Secrets and Privacy Hygiene | PASS | No new secrets; provider keys remain env-only. Timeline API returns story content/metadata only; no secrets/log leakage. |
| V. Code Clarity and Traceable Changes | PASS | English identifiers/docstrings/types; Russian user-facing text only where applicable; small modules; no gratuitous files. |
| Data model compatibility | PASS | Preserves 3-layer model: stable traits (`CharacterProfile`), current mood (`MoodState`), memory (`Message`/`MemoryFact`/`StoryEvent` timeline). `StoryEvent` is fictional and separate from `NewsCache`. |
| Design fidelity (scope) | PASS | Feature 004 delivers data/API/prompt behavior; timeline UI rendering is out of scope. Data model/contract includes fiction marker and separation from news so future UI can apply `design/` "вымысел/новость" rules (`FictionBlock` vs news card, stamp "вымысел"). |

**Gate result (pre-Phase 0): PASS.**

## Project Structure

### Documentation (this feature)

```text
specs/004-character-stories/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output
│   └── stories-api.yaml
└── tasks.md             # Phase 2 output (/speckit.tasks - NOT created here)
```

### Source Code (repository root)

```text
backend/
└── app/
    ├── main.py                        # EXTEND: register api/stories router
    ├── dependencies.py                # EXTEND: DI for StoryService (thin wiring)
    ├── models/
    │   ├── __init__.py                # EXTEND: import StoryEvent
    │   └── story.py                   # NEW: StoryEvent ORM model (timeline, fiction)
    ├── schemas/
    │   ├── __init__.py                # EXTEND as needed
    │   └── story.py                   # NEW: timeline list/response/generation schemas
    ├── api/
    │   └── stories.py                 # NEW: GET /api/stories, POST /api/stories/generate
    ├── services/
    │   ├── chat_service.py            # EXTEND: fail-safe story generation on next interaction; pass timeline stories into prompt
    │   ├── story_service.py           # NEW: gap detection, generation, consistency check, idempotent persist, timeline read
    │   └── prompt_builder.py          # EXTEND: render real story entries in existing stories slot (keep empty placeholder)
    ├── llm/
    │   └── prompts.py                 # EXTEND: story generation + contradiction-check prompt templates
    └── emotions/                      # NO CHANGE: reuse existing engine/types

backend/tests/
├── conftest.py                        # EXTEND: story fixtures/helpers as needed
├── unit/
│   ├── test_story_service.py         # NEW: gap logic, dedupe/idempotency, contradiction handling, trust/interest disclosure rules
│   └── test_prompt_builder.py         # EXTEND: stories slot renders timeline entries; empty slot preserved
└── integration/
    ├── test_story_generation_flow.py  # NEW: elapsed gap -> timeline stored -> prompt/API sees story
    ├── test_story_failure_safe.py     # NEW: generation/check/evaluator failure -> chat continues, no broken entry
    └── test_story_api.py              # NEW: GET /api/stories returns fiction timeline, separate from news

frontend/
└── src/                               # NO required UI changes for feature 004 (timeline display is later UI feature)
```

**Structure Decision**: Web application (`backend/` + `frontend/`), aligned with
`STRUCTURE.md`. Feature 004 adds only story/timeline paths listed above; news,
style, and settings remain out of scope except for separation constraints.

## Alignment Notes (STRUCTURE.md / design)

- `STRUCTURE.md` prescribes `models/story.py`, `schemas/story.py`,
  `api/stories.py`, `services/story_service.py`, and prompt templates for story
  generation/checking — all planned here.
- `STRUCTURE.md` notes "Генерацию событий «между разговорами» запускать при
  открытии/возобновлении сессии (по разнице времени), а не cron-воркером" —
  satisfied by chat-path trigger + optional manual generate endpoint.
- Existing `prompt_builder.py` already reserves a stories slot (feature 004)
  and keeps news slot separate (feature 005); this feature fills the stories
  slot with real timeline entries while preserving the empty placeholder.
- `design/STYLEGUIDE.md` requires fiction to be visually distinct (stamp
  «вымысел», `color.fiction*`) and news to carry source/link. Feature 004
  enforces this at data/API level (`is_fiction=true`, no news fields/mixture);
  rendering is deferred to UI feature.

## Complexity Tracking

No constitution violations requiring justification.

## Phase 0: Research Output

See [research.md](./research.md). Key decisions:
- Trigger story generation on next user interaction (no background ticks), with
  fail-open behavior.
- Gap anchor = previous user message time; default meaningful-gap threshold 30
  minutes; idempotent by processed gap markers.
- LLM JSON generation grounded in traits/timeline/friends; LLM consistency check
  before storage.
- Life-event mood impact via existing `SafeEmotionEvaluator` +
  `MoodService.record_evaluation(source_type=LIFE_EVENT)`.
- Trust controls disclosure depth; interest controls proactive life-topic
  initiation.
- Bounded timeline prompt selection; full timeline via API.

## Phase 1: Design Output

- [data-model.md](./data-model.md): `StoryEvent` entity, validation/lifecycle,
  reuse of `MoodState`/`EmotionLog`/`Message`, prompt composition.
- [contracts/stories-api.yaml](./contracts/stories-api.yaml): timeline list and
  manual/idempotent generation endpoint.
- [quickstart.md](./quickstart.md): validation scenarios and quality gates.

## Post-Design Constitution Check

| Principle / Gate | Status | Notes |
|---|---|---|
| I. Source Priority and Naivety | PASS | Design follows ТЗ/STRUCTURE/design constraints; no unresolved contradictions. Defaults/choices recorded in `research.md`. |
| II. Declared Stack and Replaceable Integrations | PASS | Reuses existing FastAPI/SQLAlchemy/OpenAI-compatible client/evaluator abstractions; no provider lock-in. |
| III. Quality Gates | PASS | Quickstart defines pytest/ruff/mypy and failure-injection scenarios; existing 001-003 regressions included. |
| IV. Secrets and Privacy Hygiene | PASS | No secrets in contracts/data model; env-only keys unchanged. |
| V. Code Clarity and Traceable Changes | PASS | Planned modules are small and typed; English code/docstrings; Russian user-facing text where applicable. |
| Data model compatibility | PASS | `StoryEvent` extends memory layer timeline without breaking 3-layer separation; news remains separate. |
| Design fidelity (scope) | PASS | API/data carry fiction marker and news separation required by `design/`; UI rendering deferred. |

**Gate result (post-Phase 1): PASS.**
