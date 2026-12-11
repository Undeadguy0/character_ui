# Implementation Plan: Multi-Character, Conversations, and Persona Prompt Block

**Branch**: `008-multi-character-and-conversations` | **Date**: 2026-12-11 | **Spec**: `specs/008-multi-character-and-conversations/spec.md`
**Input**: Feature specification from `/specs/008-multi-character-and-conversations/spec.md`

## Summary

Add multi-character support and per-character chats, then fix persona context in reply prompts. Implementation extends the existing FastAPI + Vue app: introduce `Conversation`, `CharacterFriend`, and `LoreSuggestion` models; migrate existing SQLite data with Alembic; move chat/mood/memory/news/stories/style APIs to explicit character/conversation context; update prompt assembly to inject a dedicated character meta block (name/bio/lore/city/country/friends) after persona and before mood; and add a character-management UI in the existing “Дневник” design style.

User constraint applied: keep `STRUCTURE.md` as the baseline layout, but allow justified structural/API refinements required by this feature (Alembic migrations, new models/routes/stores, removal of contextless old endpoints).

## Technical Context

**Language/Version**: Python 3.14 (`requires-python >=3.14,<3.15`), TypeScript 5.x (Vue 3 / Vite)  
**Primary Dependencies**: FastAPI, Uvicorn, Pydantic/Pydantic Settings, SQLAlchemy 2 async + aiosqlite, Alembic (new for this feature), httpx, feedparser, OpenAI SDK-compatible client; Vue 3, Pinia, Vite, Vitest  
**Storage**: Single SQLite file (`settings.database_url`, default `sqlite+aiosqlite:///./data/app.db`); Alembic migrations for schema evolution  
**Testing**: pytest + pytest-asyncio + httpx ASGITransport + respx; ruff; mypy (`app`); frontend `npm run test` (Vitest) / `npm run build`  
**Target Platform**: Linux server / local Docker deployment; browser SPA frontend  
**Project Type**: Web application (`backend/` + `frontend/`)  
**Performance Goals**: Local single-user MVP; reply streaming starts as before; memory/story/news/style failures remain fail-safe and do not block chat  
**Constraints**: Follow source priority (`ТЗ.md` > `STRUCTURE.md` > `design/` > `AGENTS.md`); no secrets in repo/logs/UI; do not recreate deleted default character; keep SSE/retry semantics except path/context changes; `app_settings` stays global; lore changes only by explicit user accept  
**Scale/Scope**: Small local dataset (tens/hundreds of characters/chats/messages), one active user, one browser client

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **I. Source Priority and Naivety**: PASS. Spec/plan follow `ТЗ.md` > `STRUCTURE.md` > `design/` > `AGENTS.md`. Ambiguities were clarified and recorded in `DECISIONS.md` (memory scope, Alembic, prompt composition, zero-character state).
- **II. Declared Stack and Replaceable Integrations**: PASS with justified addition. Stack remains FastAPI/SQLAlchemy async/SQLite/Vue3/TS/Vite/SSE. Alembic is added as a declared-optional migration tool in `STRUCTURE.md` and is required here for safe SQLite evolution; record in `DECISIONS.md` (already done). LLM/evaluator remain behind existing interfaces.
- **III. Quality Gates**: PASS (plan requirement). Implementation must finish with `uv run pytest`, `uv run ruff check .`, `uv run ruff format .` (no diff), `uv run mypy app`, frontend tests/build as affected, and TZ §11 scenario not broken.
- **IV. Secrets and Privacy Hygiene**: PASS. No new secret fields in DB/API responses; settings API remains masked; lore suggestions/audit store no secrets.
- **V. Code Clarity and Traceable Changes**: PASS. Python typing/docstrings/English identifiers; Russian UI text; small commits; no unrelated design-asset reads.

**Post-design re-check**: PASS. Design keeps old behavior fail-safe, uses explicit context instead of hidden defaults, and adds only necessary schema/API surface.

## Project Structure

### Documentation (this feature)

```text
specs/008-multi-character-and-conversations/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── characters-api.md
│   ├── conversations-chat-api.md
│   ├── character-data-api.md
│   └── prompt-contract.md
└── tasks.md             # created by /speckit.tasks, not this command
```

### Source Code (repository root)

```text
backend/
├── alembic.ini                      # new
├── alembic/                         # new (env + versions)
├── app/
│   ├── main.py                      # remove silent default bootstrap assumptions
│   ├── db.py                        # engine/session; Alembic-compatible setup
│   ├── dependencies.py              # context-aware service providers
│   ├── models/
│   │   ├── character.py             # extend profile fields
│   │   ├── conversation.py          # new
│   │   ├── character_friend.py      # new
│   │   ├── lore_suggestion.py       # new
│   │   ├── message.py               # conversation FK semantics
│   │   ├── memory.py                # character-scope uniqueness
│   │   ├── story.py                 # character-scope alignment
│   │   ├── mood.py / emotion_log.py / news.py / style.py  # cascade/FK alignment
│   │   └── __init__.py              # export new models
│   ├── schemas/
│   │   ├── character.py             # new
│   │   ├── conversation.py          # new
│   │   ├── chat.py                  # stream_url/path context updates
│   │   ├── memory.py / mood.py / news.py / story.py / style.py
│   │   └── lore_suggestion.py       # new
│   ├── api/
│   │   ├── characters.py            # new
│   │   ├── conversations.py         # new (chat endpoints)
│   │   ├── chat.py                  # removed/replaced
│   │   ├── mood.py / memory.py / news.py / stories.py / style.py  # moved under character context
│   │   └── settings.py              # remains global
│   ├── services/
│   │   ├── chat_service.py          # explicit character/conversation context
│   │   ├── character_service.py     # new (CRUD/cascade)
│   │   ├── conversation_service.py  # new
│   │   ├── lore_suggestion_service.py # new
│   │   ├── prompt_builder.py        # meta block + persona fallback
│   │   ├── memory_service.py        # character-scope load/upsert, name/friends attribution
│   │   ├── story_service.py / news_service.py / style_service.py / mood_service.py
│   │   └── character_bootstrap.py   # migration-safe seed only; no silent recreation
│   ├── prompts/
│   │   └── character_system.txt     # align instructions with persona/meta/memory/stories/news blocks
│   └── utils/
└── tests/
    ├── unit/
    │   ├── test_prompt_builder.py
    │   ├── test_chat_service.py
    │   ├── test_memory_service.py
    │   └── test_character_service.py / test_lore_suggestion_service.py (new)
    └── integration/
        ├── test_migration_008.py (new)
        ├── test_characters_api.py (new)
        ├── test_conversations_api.py (new)
        ├── test_chat_* (updated paths/context)
        └── existing feature regression tests updated for new routes

frontend/
├── src/
│   ├── api/
│   │   ├── client.ts
│   │   ├── characters.ts            # new
│   │   ├── conversations.ts         # new
│   │   ├── chat.ts                  # updated endpoints
│   │   ├── mood/memory/news/style.ts # updated to character context
│   │   └── settings.ts              # global
│   ├── types/
│   │   ├── character.ts / conversation.ts / loreSuggestion.ts (new)
│   │   └── existing types updated
│   ├── stores/
│   │   ├── characters.ts            # new (selected character/conversation)
│   │   ├── chat.ts                  # selected conversation aware
│   │   ├── mood/memory/news/style/settings.ts
│   │   └── index wiring
│   ├── components/
│   │   ├── characters/              # new (list/card/form/lore suggestions) in Дневник style
│   │   ├── chat/                    # conversation picker / empty states
│   │   ├── character/               # panel shows name/bio/lore
│   │   ├── tabs/                    # NewsTab sources move to character context; SettingsTab no RSS ownership
│   │   └── common/
│   ├── App.vue                      # add Characters tab / selection flow
│   └── styles/                      # reuse existing tokens/components
└── tests/
```

**Structure Decision**: Web application with existing `backend/` and `frontend/` roots. This feature stays within those roots but adds Alembic migration infrastructure and new character/conversation resources. Old chat route module is replaced by character/conversation routes.

## Phase 0: Research (output: `research.md`)

Research focuses on resolving design choices implied by spec/constitution and existing code constraints:

1. Memory/story scope decision (character-scope) and migration impact on Feature 003.
2. Alembic + SQLite batch migration strategy for adding FK-backed `conversations` and profile columns.
3. Prompt block ordering and persona fallback behavior.
4. Zero-character lifecycle and bootstrap behavior.
5. API routing strategy (explicit context, remove old routes).
6. Conversation management minimal endpoints.
7. Friend management payload shape.
8. Lore suggestion audit storage.
9. SQLite FK/cascade enforcement strategy.
10. Frontend state/routing minimal approach within existing SPA shell.
11. Settings/global-vs-character boundary.

All unknowns resolved in `research.md` (no NEEDS CLARIFICATION remaining).

## Phase 1: Design & Contracts (outputs: `data-model.md`, `contracts/*`, `quickstart.md`)

### Data model

- Add `Conversation`, `CharacterFriend`, `LoreSuggestion`.
- Extend `CharacterProfile` with `backstory`, `lore`, `city`, `country`.
- Re-scope memory uniqueness/summaries to character.
- Define migration mapping for existing `default` character/chat/messages.
- Define cascade deletion order.

### Contracts

- `contracts/characters-api.md`: character CRUD, friends payload, lore suggestions, delete semantics.
- `contracts/conversations-chat-api.md`: conversation CRUD/list, message create/list, SSE stream, retry.
- `contracts/character-data-api.md`: mood/memory/stories/news/style under character context; settings remains global.
- `contracts/prompt-contract.md`: prompt block order, meta block format, fallback and safety rules.

### Quickstart

- How to run Alembic migration on existing local DB.
- How to create two characters and two chats.
- How to verify name/bio/lore prompt behavior.
- How to verify memory is shared across chats of same character but isolated across characters.
- How to verify lore suggestion accept/reject and delete-last-character empty state.

## Implementation Phases (for /speckit.tasks)

### Phase A — Schema & migration foundation
- Add Alembic config/env and first migration(s) for 008.
- Add ORM models/schemas for conversation/friends/lore suggestions/profile fields.
- Update DB init/bootstrap to be migration-safe and not auto-recreate deleted defaults.

### Phase B — Backend services and prompt
- Add character/conversation/lore services.
- Refactor chat service to require explicit IDs and load persona/meta/friends.
- Update prompt builder and character_system prompt.
- Refactor memory/story/news/style/mood services for explicit character context and character-scope memory/story behavior.

### Phase C — API surface
- Add new routers and remove old contextless routes.
- Update SSE/retry payload paths.
- Keep settings global.

### Phase D — Frontend
- Add API clients/types/stores for characters/conversations/lore suggestions.
- Add Characters screen/components and chat conversation picker.
- Move RSS source management to character context; keep Settings global.
- Preserve “Дневник” visual language (tokens, typography, paper surfaces, stamps).

### Phase E — Tests and regression
- Unit tests for prompt/meta and service scoping.
- Integration tests for migration, APIs, isolation, lore flow, delete-last-character.
- Update existing 001-006 tests for new paths/contracts.
- Run ruff/mypy/pytest/frontend build/tests.

## Risks & Mitigations

- **SQLite migration risk (FK/table rebuild)**: use Alembic batch mode and test upgrade on a pre-008 fixture DB.
- **Route breakage across backend/frontend/tests**: update contracts first, then change client/tests in same feature; remove old routes only after replacements compile/tests pass.
- **Hidden default-character coupling**: grep/remove `DEFAULT_CHARACTER_ID`/`DEFAULT_CONVERSATION_ID` usage from runtime paths; keep constants only for migration compatibility if needed.
- **Memory contract change (Feature 003)**: document in DECISIONS/spec and add explicit tests for same-character-new-chat memory visibility.
- **UI scope creep**: keep SPA shell/tokens; add only necessary character/conversation controls.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Alembic added (new dependency/tooling) | Existing SQLite DB needs safe schema evolution and data-preserving migration | `create_all()` cannot alter existing tables/add FKs; ad-hoc SQL would be less traceable and riskier |
| API contract break (remove old contextless routes) | Explicit character/conversation context is required to prevent data mixing | Keeping defaults would preserve hidden global state and undermine multi-character correctness |
