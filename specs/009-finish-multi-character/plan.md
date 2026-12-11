# Implementation Plan: Finish Multi-Character Mode

**Branch**: `009-finish-multi-character` | **Date**: 2026-12-11 | **Spec**: `specs/009-finish-multi-character/spec.md`
**Input**: Feature specification from `/specs/009-finish-multi-character/spec.md`

## Summary

Complete the unfinished 008 multi-character work so the product is usable end-to-end, not only via the already-working character/chat/reply API slice. Scope is the remaining 008 gaps: character-scoped data APIs (mood/memory/stories/news/style, including RSS sources) with isolation and 404 semantics; lore-suggestion generation/accept/reject flow with explicit user confirmation and fail-safe "no suggestion" behavior; frontend migration to character/conversation contracts (character screen, chat switcher, character panel identity, RSS sources per character, removal of old `/api/chat/*` usage); and final regression cleanup (legacy tests, dead default-context code, green quality gates, smoke).

This plan reuses 008 decisions/contracts as baseline (`specs/008-multi-character-and-conversations/`) and adds only 009 deltas: explicit RSS-source scoping in UI/data flows, explicit no-legacy-default-mode requirement, and clarified lore-suggestion failure/no-op outcome.

## Technical Context

**Language/Version**: Python 3.14 (`>=3.14,<3.15`), TypeScript 5.x (Vue 3 / Vite)  
**Primary Dependencies**: FastAPI, Uvicorn, Pydantic/Pydantic Settings, SQLAlchemy 2 async + aiosqlite, Alembic, httpx, feedparser, OpenAI SDK-compatible client; Vue 3, Pinia, Vite, Vitest  
**Storage**: Single SQLite file (`settings.database_url`, default `sqlite+aiosqlite:///./data/app.db`); Alembic migrations already present for 008  
**Testing**: pytest + pytest-asyncio + httpx ASGITransport + respx; ruff; mypy (`app`); frontend `npm run test` (Vitest) and `npm run build`  
**Target Platform**: Linux server / local Docker deployment; browser SPA frontend  
**Project Type**: Web application (`backend/` + `frontend/`)  
**Performance Goals**: Local single-user MVP; chat reply/streaming remains responsive; news/memory/style/evaluator failures remain fail-safe and do not block chat  
**Constraints**: Source priority `ТЗ.md` > `STRUCTURE.md` > `design/` > `AGENTS.md`; no secrets in repo/logs/UI; no silent default-character recreation; zero-characters state is valid; memory/mood/style/stories/news shared across chats of same character; lore changes only by explicit user accept; `/api/settings` remains global; old contextless/default routes must not remain working  
**Scale/Scope**: Small local dataset (tens/hundreds of characters/chats/messages), one active user, one browser client

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **I. Source Priority and Naivety**: PASS. Spec follows ТЗ/STRUCTURE/DESIGN/AGENTS priority. Clarification recorded in spec (`Clarifications / Session 2026-12-11`) for lore-suggestion failure/no-op behavior. No unresolved ambiguity blocks planning.
- **II. Declared Stack and Replaceable Integrations**: PASS. Uses declared stack only; Alembic already adopted by 008. LLM provider stays behind OpenAI-SDK-compatible config; evaluator stays behind common interface; lore suggestion generation uses existing LLM/service boundary and remains fail-safe.
- **III. Quality Gates**: PASS (plan requirement). Completion requires `uv run pytest`, `uv run ruff check .`, `uv run ruff format .` (no diff), `uv run mypy app` from `backend/`; `npm run test`, `npm run build` from `frontend/`; manual smoke from 008 quickstart/TZ §11; no regression in 001-006 behavior.
- **IV. Secrets and Privacy Hygiene**: PASS. No secrets in lore suggestions/audit/logs/tests; `.env`/settings masking unchanged.
- **V. Code Clarity and Traceable Changes**: PASS. English identifiers/docstrings/typing; Russian UI text; small commits; preserve existing design system.

**Post-design re-check**: PASS. Design removes hidden default-character behavior, keeps fail-safe semantics, and adds only contracts needed for remaining 008 gaps.

## Project Structure

### Documentation (this feature)

```text
specs/009-finish-multi-character/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── character-data-api.md
│   ├── lore-suggestions-api.md
│   └── frontend-character-chat-contract.md
├── checklists/
│   └── requirements.md
└── tasks.md             # created by /speckit.tasks, not this command
```

### Source Code (repository root)

```text
backend/
├── app/
│   ├── main.py
│   ├── dependencies.py
│   ├── api/
│   │   ├── characters.py
│   │   ├── conversations.py
│   │   ├── mood.py              # move to /api/characters/{character_id}/...
│   │   ├── memory.py            # move to /api/characters/{character_id}/...
│   │   ├── stories.py           # move to /api/characters/{character_id}/...
│   │   ├── news.py              # move to /api/characters/{character_id}/... incl. sources
│   │   ├── style.py             # move to /api/characters/{character_id}/...
│   │   ├── lore_suggestions.py  # new
│   │   └── settings.py          # global, unchanged scope
│   ├── models/
│   │   └── lore_suggestion.py   # exists; verify fields/statuses used by flow
│   ├── schemas/
│   │   ├── mood.py / memory.py / news.py / story.py / style.py  # context-aware responses as needed
│   │   └── lore_suggestion.py   # new
│   └── services/
│       ├── character_service.py
│       ├── conversation_service.py
│       ├── lore_suggestion_service.py  # new
│       ├── mood_service.py / memory_service.py / story_service.py / news_service.py / style_service.py
│       └── character_bootstrap.py / dependencies.py  # remove dead default-context assumptions
└── tests/
    ├── unit/
    │   └── test_lore_suggestion_service.py
    └── integration/
        ├── test_mood_journal.py / test_mood_persistence.py / test_mood_updates_chat.py
        ├── test_memory_flow.py
        ├── test_story_timeline.py
        ├── test_news_*.py
        ├── test_style_*.py
        ├── test_lore_suggestions_api.py  # new
        └── legacy chat/settings regression tests updated to new contracts

frontend/
├── src/
│   ├── api/
│   │   ├── chat.ts                # replace old /api/chat/* usage
│   │   ├── characters.ts / conversations.ts
│   │   ├── mood.ts / memory.ts / news.ts / style.ts  # character-scoped paths
│   │   └── loreSuggestions.ts     # new
│   ├── stores/
│   │   ├── characters.ts / chat.ts / mood.ts / memory.ts / news.ts / style.ts
│   │   └── loreSuggestions.ts     # new or fold into characters store
│   ├── components/
│   │   ├── characters/            # list/form/select/delete/lore suggestions
│   │   ├── chat/                  # conversation picker + empty states
│   │   ├── character/             # name/bio/lore display
│   │   └── tabs/                  # Memory/News/Style/Settings bound to selected character
│   ├── App.vue
│   └── styles/
└── src/components/**/*.test.ts
```

**Structure Decision**: Keep existing `backend/` + `frontend/` layout (008 baseline). No new top-level projects. Replace old contextless routes/clients; add lore-suggestion API/service/client only where missing.

## Phase 0: Research (output: `research.md`)

Focus on remaining implementation choices, grounded in current codebase state:

1. How to migrate old contextless routes to character-scoped routes without breaking SSE/retry/chat semantics.
2. How to handle lore-suggestion generation failures/no-op (clarified: clear message, no pending record, no profile mutation).
3. Frontend state model for selected character + selected conversation + empty/last-deleted states.
4. RSS/news source management ownership (must be character-scoped in UI and API).
5. Legacy test migration strategy (update paths/contracts, preserve behavior assertions).
6. Dead default-context cleanup boundaries (remove runtime dependence; keep only migration-safe compatibility if required).

All unknowns resolved in `research.md` (no NEEDS CLARIFICATION).

## Phase 1: Design & Contracts (outputs: `data-model.md`, `contracts/*`, `quickstart.md`)

### Data model

- Reuse 008 entities; document only 009-relevant invariants/deltas.
- Confirm `LoreSuggestion` lifecycle includes generation failure as non-persistent outcome (no row created).
- Confirm character-scoped ownership for memory facts/summaries, mood state/journal, stories, news sources/items, style profile/history, lore suggestions.

### Contracts

- `contracts/character-data-api.md`: character-scoped mood/memory/stories/news/style endpoints, 404/empty-state semantics, no implicit default.
- `contracts/lore-suggestions-api.md`: generate/list/accept/reject; explicit "no suggestion / generation failed" error contract.
- `contracts/frontend-character-chat-contract.md`: UI states and API client expectations (character selection, chat switching, RSS source management, removed old chat paths).

### Quickstart

- Run migration/start backend/frontend.
- Create two characters, verify isolation across mood/memory/news/style/stories.
- Verify lore suggestion accept/reject and no-op generation failure.
- Verify UI character/chat flow and RSS source character scoping.
- Run backend/frontend quality gates and manual smoke.

## Implementation Strategy

### Phase A — Backend character-scoped data APIs (008 Phase 5)
- Add `character_id` path context to mood/memory/stories/news/style routers and services.
- Enforce character existence (404) before reads/writes; never fall back to `default`.
- Keep behavior rules from features 002-005 (mood decay/journal, memory upsert/limit, story/news/style constraints).
- Make RSS sources/items strictly character-owned.

### Phase B — Lore suggestions (008 Phase 6)
- Add `lore_suggestion_service` and router.
- Generate proposal only on explicit user request; on LLM failure or no meaningful diff return clear error/message and create no row.
- Accept applies whitelisted profile/lore fields transactionally and records audit/status; reject records status only.

### Phase C — Frontend migration (008 Phase 7)
- Add/finish character and conversation UI flows.
- Switch all affected API clients/stores/components to character/conversation-scoped endpoints.
- Move RSS source management into selected-character context (not global settings/default).
- Handle empty state (no characters), deleted active character/chat, and loading/error states.

### Phase D — Regression and cleanup (008 Phase 8)
- Update legacy tests to new contracts/paths.
- Remove dead default-context code paths and old chat API usage.
- Run ruff/mypy/pytest/frontend tests/build and manual smoke.

## Risks & Mitigations

- **Hidden default fallback remains**: grep for `DEFAULT_CHARACTER_ID`/`DEFAULT_CONVERSATION_ID`/`/api/chat` runtime usage; add integration tests for no-default fresh DB.
- **Route contract drift frontend/backend**: update contracts and client types together; run frontend build + backend integration tests.
- **Lore suggestion accidental mutation**: service whitelist + transactional accept; tests for LLM failure/no-op create no row and mutate nothing.
- **Regression in 001-006 semantics**: keep SSE/retry/persist-before-LLM/news-fail-safe assertions; run full pytest.
- **SQLite/FK/cascade surprises**: preserve Alembic/pragma setup from 008; verify cascade delete in integration tests.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Breaking API path changes (remove old contextless/default routes) | Explicit character/conversation context is required for isolation and zero-default state | Keeping old routes preserves hidden global state and reintroduces data mixing/regressions |
