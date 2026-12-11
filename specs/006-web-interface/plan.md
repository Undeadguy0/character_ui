# Implementation Plan: Web Interface

**Branch**: `006-web-interface` | **Date**: 2026-12-11 | **Spec**: `specs/006-web-interface/spec.md`
**Input**: Feature specification from `specs/006-web-interface/spec.md`

## Summary

Deliver the full web UI for the "Живой собеседник" product on top of existing features 001-005: a diary-style chat with user/character/news-card message types, typing/error+retry states, 👍/👎 feedback, character mood panel + hideable emotional-background progress bars + mood journal, Memory/News/Style tabs, and Settings for LLM provider / RSS sources / evaluator provider. The plan aligns the frontend with the selected `design/` "Дневник" handoff (tokens, layout, components, states) and the project layout in `STRUCTURE.md`, reusing existing backend APIs and adding only a minimal non-secret settings API plus small chat/news-card contract extensions needed by TZ §10.

## Technical Context

**Language/Version**: Python 3.14 (backend, per `DECISIONS.md` #1) + TypeScript 5.x (frontend)  
**Primary Dependencies**: FastAPI, Pydantic/Pydantic Settings, SQLAlchemy 2 (async) + aiosqlite, httpx/feedparser/openai SDK (existing); Vue 3, Vite, Pinia, Vue Router-less single-shell layout (tabs/panels), Vitest + Vue Test Utils  
**Storage**: Single SQLite file (`backend` DB) for existing domain data and non-secret app settings; secrets remain in `.env`/env only (never DB, never client response)  
**Testing**: `uv run pytest` (backend unit/integration), `uv run ruff check .`, `uv run ruff format . --check`, `uv run mypy app`; frontend `npm run test` (Vitest) and `npm run build`  
**Target Platform**: Local web app (Linux/dev + Docker Compose), responsive browser UI for narrow mobile and wide desktop viewports  
**Project Type**: Web application (`backend/` + `frontend/`)  
**Performance Goals**: UI shows typing state immediately on send; chat history/tabs render within normal SPA expectations; no duplicate user messages on retry; news/mood/memory/style actions complete with visible success/error state  
**Constraints**: TZ/STRUCTURE/design priority; no secrets in logs/client code/API responses; keys write-only in settings (configured/not configured status only); preserve feature 001 reliability semantics; use existing 001-005 capabilities as source of truth; Russian UI text; English code identifiers/docstrings  
**Scale/Scope**: Single default character and single default conversation; local/demo scale; 6 primary UI surfaces (chat, character panel, memory, news, style, settings)

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **I. Source Priority and Naivety (PASS)**: Plan follows `ТЗ.md` > `STRUCTURE.md` > `design/` > `AGENTS.md`. Clarification recorded in `specs/006-web-interface/spec.md` (Session 2026-12-11) for secret handling; no unresolved contradiction remains. Design placeholders (Mira/Kaliningrad etc.) are treated as mockup content only.
- **II. Declared Stack and Replaceable Integrations (PASS)**: Keeps Python/FastAPI/Pydantic/SQLite+SQLAlchemy async/Vue3+TS+Vite/SSE/Docker stack. LLM and evaluator remain configurable behind existing abstractions; settings API exposes config/status only and does not couple dialog logic to a provider.
- **III. Quality Gates (PASS, planned)**: Implementation must pass `uv run pytest`, `uv run ruff check .`, `uv run ruff format .` (no errors), `uv run mypy app`, and keep TZ §11 scenario passable through UI. New/changed external-integration touchpoints (settings write-only secret handling, any evaluator test endpoint, chat/news rendering paths) get tests/mocks for failure cases.
- **IV. Secrets and Privacy Hygiene (PASS)**: API keys never returned by backend, never stored in SQLite, never rendered as stored values, never logged. Settings UI uses write-only replacement and configured/not configured status. `.env` remains secret source; `.env.example` stays secret-free.
- **V. Code Clarity and Traceable Changes (PASS)**: English identifiers/docstrings, Russian UI text per design/TZ. Small focused changes; reuse existing modules per `STRUCTURE.md`; no gratuitous files.

**Post-design re-check (Phase 1)**: PASS. Data model/contracts keep secrets out of persistence/responses, reuse existing domain APIs, and add only minimal settings extension. No constitution violation requiring Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/006-web-interface/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── ui-api.md
└── tasks.md             # created later by /speckit.tasks
```

### Source Code (repository root)

```text
backend/
├── app/
│   ├── api/
│   │   ├── chat.py
│   │   ├── mood.py
│   │   ├── memory.py
│   │   ├── news.py
│   │   ├── stories.py
│   │   ├── style.py
│   │   └── settings.py          # planned: GET/PUT settings, optional evaluator test
│   ├── models/
│   │   ├── message.py           # extend for news_card timeline metadata if needed
│   │   └── settings.py          # planned: non-secret app settings
│   ├── schemas/
│   │   ├── chat.py
│   │   ├── mood.py
│   │   ├── memory.py
│   │   ├── news.py
│   │   ├── story.py
│   │   ├── style.py
│   │   └── settings.py          # planned
│   ├── services/
│   │   ├── chat_service.py
│   │   ├── mood_service.py
│   │   ├── memory_service.py
│   │   ├── news_service.py
│   │   ├── story_service.py
│   │   ├── style_service.py
│   │   └── settings_service.py  # planned
│   └── utils/
│       └── logging.py           # secret redaction (planned/confirm)
└── tests/
    ├── unit/
    │   └── test_settings_service.py      # planned
    └── integration/
        ├── test_settings_api.py          # planned
        └── test_chat_news_card.py        # planned if chat contract extended

frontend/
├── src/
│   ├── api/
│   │   ├── client.ts
│   │   ├── chat.ts
│   │   ├── mood.ts              # planned
│   │   ├── memory.ts            # planned
│   │   ├── news.ts              # planned
│   │   ├── style.ts             # planned
│   │   └── settings.ts          # planned
│   ├── types/
│   │   ├── chat.ts
│   │   ├── mood.ts              # planned
│   │   ├── memory.ts            # planned
│   │   ├── news.ts              # planned
│   │   ├── style.ts             # planned
│   │   └── settings.ts          # planned
│   ├── stores/                  # planned Pinia stores
│   │   ├── chat.ts
│   │   ├── mood.ts
│   │   ├── memory.ts
│   │   ├── news.ts
│   │   ├── style.ts
│   │   └── settings.ts
│   ├── composables/
│   │   ├── useChatStream.ts
│   │   └── useTheme.ts          # planned
│   ├── components/
│   │   ├── chat/
│   │   │   ├── ChatView.vue
│   │   │   ├── MessageList.vue
│   │   │   ├── MessageBubble.vue
│   │   │   ├── NewsCard.vue
│   │   │   ├── ChatInput.vue
│   │   │   └── TypingIndicator.vue
│   │   ├── character/
│   │   │   ├── CharacterPanel.vue
│   │   │   ├── MoodBars.vue
│   │   │   └── EmotionJournal.vue
│   │   ├── tabs/
│   │   │   ├── MemoryTab.vue
│   │   │   ├── NewsTab.vue
│   │   │   ├── StyleTab.vue
│   │   │   └── SettingsTab.vue
│   │   └── common/
│   │       ├── AppTabs.vue
│   │       └── ErrorBanner.vue
│   ├── styles/
│   │   ├── tokens.css           # align with design/tokens.css
│   │   └── base.css
│   ├── App.vue
│   └── main.ts
└── tests/ or src/**/*.test.ts   # Vitest component/composable tests
```

**Structure Decision**: Web application with existing `backend/` and `frontend/` roots. The feature reuses current domain modules and adds a narrow settings backend slice plus the missing frontend UI components/stores/types needed by the spec and `design/` mockups.

## Phase 0: Research (complete)

See `specs/006-web-interface/research.md` for resolved decisions:
- align UI to `design/` "Дневник" handoff;
- Pinia stores for cross-tab state;
- reuse 001-005 APIs, add minimal settings API;
- write-only secret replacement / configured-status only (clarification A);
- chat news-card + fiction separation rules;
- SSE/retry reliability preservation;
- responsive desktop/mobile layout;
- test/validation strategy.

All Technical Context unknowns are resolved; no remaining `NEEDS CLARIFICATION`.

## Phase 1: Design & Contracts (complete)

- Data model: `specs/006-web-interface/data-model.md` (reused entities, settings non-secret model, UI view models, state rules).
- Contracts: `specs/006-web-interface/contracts/ui-api.md` (existing endpoints + planned settings endpoints + news-card chat extension rules).
- Validation guide: `specs/006-web-interface/quickstart.md` (setup, automated checks, TZ §11 A-E UI walkthrough, feature-specific checks).

## Implementation Notes (for /speckit.tasks)

1. **Design alignment first**: bring `frontend/src/styles/tokens.css`/base typography/layout in line with `design/tokens.css` and `design/STYLEGUIDE.md`; use mockups as reference for desktop/mobile composition.
2. **Backend settings slice**: add non-secret settings persistence + API; expose secret configured booleans from env/server-side state; never return secret values; add redaction/logging safety tests where applicable.
3. **Chat contract/UI**: preserve SSE/retry semantics; support 3 message types in UI; add news-card representation without mixing fiction and real news.
4. **Mood/memory/news/style panels**: wire existing endpoints; include loading/empty/error states and required actions (delete fact, open source, reset style, feedback).
5. **Verification**: backend pytest/ruff/mypy; frontend vitest/build; manual TZ §11 A-E through UI.

## Complexity Tracking

No constitution violations.
