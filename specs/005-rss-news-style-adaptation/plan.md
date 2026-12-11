# Implementation Plan: RSS News and Style Adaptation

**Branch**: `005-rss-news-style-adaptation` | **Date**: 2026-12-11 | **Spec**: `specs/005-rss-news-style-adaptation/spec.md`
**Input**: Feature specification from `specs/005-rss-news-style-adaptation/spec.md`

## Summary

Implement feature 005 (ТЗ §7-8): real RSS news for the character's city/country and bounded style adaptation. Technical approach: add `NewsSource`/`NewsItem` models and a `NewsService` (httpx fetch + feedparser normalization, per-source fail-safe refresh, dedupe by URL/hash), add `StyleProfile`/`StyleChangeEvent` models and a `StyleService` (feedback/explicit-request/reset, corridor clamps, auditable history, B_i immutable, optional bounded s_i/h_i overrides), expose news/style API routers, and extend prompt assembly/chat orchestration to inject a stable style block and real-news slot without mixing news with fictional stories. Design alignment follows Diary handoff (`design/STYLEGUIDE.md`, `design/tokens.css`, `design/mockups/`) for data shapes/states (NewsCard, FeedbackControl, Slider, ChangeLogRow).

## Technical Context

**Language/Version**: Python 3.14 (backend), TypeScript 5.x + Vue 3 (frontend contracts/types alignment only where needed)  
**Primary Dependencies**: FastAPI, Uvicorn, Pydantic/Settings, SQLAlchemy 2 (async) + aiosqlite, httpx, feedparser, openai SDK (existing), pytest/pytest-asyncio/respx/ruff/mypy  
**Storage**: Single SQLite file (`DATABASE_URL`, default `sqlite+aiosqlite:///./data/app.db`); additive tables for news sources/items and style profile/change events  
**Testing**: pytest + pytest-asyncio + httpx ASGITransport/AsyncClient + respx for RSS/LLM isolation  
**Target Platform**: Linux dev/container, Docker Compose deployment; browser frontend (Diary web mockups)  
**Project Type**: Web application (FastAPI backend + Vue 3 frontend)  
**Performance Goals**: RSS refresh completes within configured timeout per source (default 8-10s budget); normal chat send/stream unaffected by RSS failures; style updates/history reads < 200ms p95 in local SQLite demo  
**Constraints**: No secrets in logs/API; RSS failures must not break chat; news never mixed with fiction; B_i immutable; style values only within corridors; preserve feature 001-004 behavior; UI text Russian; follow Diary design contract for exposed states/fields  
**Scale/Scope**: 1 default character, small number of RSS sources (1-10), cached news list (tens/hundreds), single-user local demo

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

### Pre-Phase 0 Gate Review

| Principle | Status | Notes |
|-----------|--------|-------|
| I. Source Priority and Naivety | PASS | Spec derived from ТЗ §7-8 and user feature input; no contradictions guessed. s_i/h_i shift is explicitly allowed by ТЗ/feature; B_i immutability preserved. Any implementation ambiguity (e.g. request parsing granularity) resolved by documented defaults in research; material unresolved conflicts will be recorded in `DECISIONS.md`. |
| II. Declared Stack and Replaceable Integrations | PASS | Uses declared stack (FastAPI/SQLAlchemy/SQLite/Pydantic/httpx/feedparser). RSS isolated behind `NewsService`; no LLM-provider-specific logic added. Existing evaluator/LLM abstractions unchanged. |
| III. Quality Gates | PASS (plan) | Plan includes unit + integration tests, including RSS failure scenarios and chat-not-broken regression. Implementation must pass `uv run pytest`, `ruff check`, `ruff format . --check`, `mypy app` and keep ТЗ §11 scenario intact. |
| IV. Secrets and Privacy Hygiene | PASS | No feed/API secrets stored in news/style tables; errors/logs must redact secrets; `.env` remains source for keys. |
| V. Code Clarity and Traceable Changes | PASS | New Python code will use typing/docstrings/English identifiers; user-facing strings remain Russian. Small commits; design assets read selectively. |

Gate result: **PASS** (no violations requiring Complexity Tracking).

## Project Structure

### Documentation (this feature)

```text
specs/005-rss-news-style-adaptation/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output
│   ├── news-api.md
│   ├── style-api.md
│   └── prompt-context.md
└── tasks.md             # Phase 2 output (/speckit.tasks - NOT created here)
```

### Source Code (repository root)

```text
backend/
├── app/
│   ├── api/
│   │   ├── chat.py                 # existing
│   │   ├── mood.py                 # existing
│   │   ├── memory.py               # existing
│   │   ├── stories.py              # existing
│   │   ├── news.py                 # NEW: news list/refresh/source config endpoints
│   │   └── style.py                # NEW: style profile/history/feedback/request/reset
│   ├── models/
│   │   ├── news.py                 # NEW: NewsSource, NewsItem
│   │   ├── style.py                # NEW: StyleProfile, StyleChangeEvent
│   │   └── ...                     # existing models unchanged
│   ├── schemas/
│   │   ├── news.py                 # NEW
│   │   ├── style.py                # NEW
│   │   └── ...
│   ├── services/
│   │   ├── news_service.py         # NEW: fetch/normalize/dedupe/fail-safe
│   │   ├── style_service.py        # NEW: corridors/audit/reset/B_i invariant
│   │   ├── prompt_builder.py       # EXTEND: style block + real news slot
│   │   └── chat_service.py         # EXTEND: inject news/style context, fail-safe
│   ├── dependencies.py             # EXTEND: news/style service deps
│   ├── main.py                     # EXTEND: include routers
│   └── config.py                   # EXTEND only if RSS limits/timeouts need config
└── tests/
    ├── unit/
    │   ├── test_news_service.py        # NEW
    │   ├── test_style_service.py       # NEW
    │   └── test_prompt_builder.py      # EXTEND/ADD cases
    └── integration/
        ├── test_news_api.py            # NEW
        ├── test_news_failure_safe.py   # NEW (RSS failure + chat still works)
        ├── test_style_api.py           # NEW
        └── test_chat_news_style_prompt.py # NEW

frontend/
└── src/
    ├── api/                        # EXTEND in UI/feature follow-up as needed (types/contracts ready)
    ├── types/                      # EXTEND with news/style DTOs when wiring UI
    └── components/tabs/            # existing placeholders; visual implementation belongs to UI feature

design/                             # read-only design contract for this feature
├── STYLEGUIDE.md                   # NewsCard, FeedbackControl, Slider, ChangeLogRow, SettingsModal
├── tokens.css                      # Diary tokens (no generated-file edits)
└── mockups/                        # news/style/settings screen references
```

**Structure Decision**: Use the existing web-app split (`backend/` + `frontend/`) and current backend layering (`api/`, `models/`, `schemas/`, `services/`). Feature 005 is backend-first (data + API + prompt integration) with frontend-contract alignment; UI rendering stays in UI feature per spec.

## Phase 0: Research Plan & Output

Research tasks dispatched (completed in `research.md`):

1. RSS storage model (source + cached item) aligned with ТЗ/STRUCTURE and no-mix invariant.
2. RSS fetch/parse/dedupe strategy (`httpx` + `feedparser`) with per-source failure isolation.
3. Prompt-builder extension for real news slot and new style block without breaking feature 003/004.
4. Style adaptation model: 5 parameters, corridors, audit events, reset semantics.
5. B_i/s_i/h_i rule application (`B_i` immutable; s_i/h_i bounded overlays) and safe reset.
6. API contract shape for frontend (news list/refresh/source config, style profile/history/feedback/request/reset).
7. Design alignment mapping from Diary components/states to data contracts.

**Output**: `specs/005-rss-news-style-adaptation/research.md` (all clarifications resolved; no NEEDS CLARIFICATION remaining).

## Phase 1: Design & Contracts

### Data model

- Define `NewsSource`, `NewsItem`, `StyleProfile`, `StyleChangeEvent` (and feedback logical mapping) in `data-model.md`.
- Preserve separation invariants: `NewsItem` real-news only; `StoryEvent` fiction only.
- Define style corridor invariants and reset behavior.

### API contracts

- `contracts/news-api.md`: sources CRUD (minimal), news list, refresh, error/status behavior.
- `contracts/style-api.md`: profile, history, feedback, explicit request, reset.
- `contracts/prompt-context.md`: prompt block order and format for style/news.

### Quickstart

- `quickstart.md` documents setup, automated tests, manual scenarios for US1-US3, RSS failure safety, and design/structure alignment checks.

### Agent context update

No `update-agent-context` script is present in this repository; agent context files were not modified by planning.

### Post-Phase 1 Constitution Re-check

| Principle | Status | Post-design notes |
|-----------|--------|-------------------|
| I. Source Priority and Naivety | PASS | Design follows ТЗ §7/§8 and feature spec; no unresolved contradictions. |
| II. Declared Stack and Replaceable Integrations | PASS | RSS uses feedparser+httpx behind service; no provider lock-in. |
| III. Quality Gates | PASS | Contracts/data model include testable failure paths (RSS fail-safe, corridor clamps, reset, persistence). |
| IV. Secrets and Privacy Hygiene | PASS | Contracts exclude secrets; source config stores URLs/metadata only. |
| V. Code Clarity and Traceable Changes | PASS | Planned module boundaries match existing structure; design references limited to allowed files. |

Gate result: **PASS**.

## Implementation Notes (for /speckit.tasks)

- Implement backend-first: models/schemas -> services -> routers -> prompt/chat integration -> tests.
- Add `news`/`style` routers to `app.main` and DI providers in `dependencies.py`.
- Extend `prompt_builder.build_reply_messages()` with optional `style` and `news` args; keep defaults backward compatible.
- In `ChatService` reply path, load style/news context best-effort: style defaults if missing profile; news empty on fetch/read issues; never fail chat because of RSS/style context load.
- For `POST /api/news/refresh`, return per-source statuses; do not raise on single-source RSS failure.
- Ensure `DELETE`/reset/feedback operations are auditable where required and do not mutate `B_i`.
- Frontend UI work (News/Style/Settings visual tabs) is deferred to UI feature; only API/type wiring needed by this feature should be added.

## Complexity Tracking

No constitution violations to justify.
