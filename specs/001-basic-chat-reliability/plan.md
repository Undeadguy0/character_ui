# Implementation Plan: Basic Chat and Delivery Reliability

**Branch**: `001-basic-chat-reliability` | **Date**: 2026-12-08 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/001-basic-chat-reliability/spec.md`

## Summary

Deliver the MVP chat loop: a user sends a message, sees a typing indicator, and
receives a progressively streamed character reply from a fixed stub persona.
The user message is persisted before reply generation; failures show a visible
error with Retry (same message, no duplicate). Interrupted in-progress replies
auto-restart on chat reopen. Conversation history loads in order across sessions.

Technical approach (from research): FastAPI backend with SQLite/SQLAlchemy async
persistence, SSE reply streaming, OpenAI-compatible client behind config, and a
Vue 3 + TypeScript chat UI using `EventSource`. External generation is isolated
behind a service interface and tested with mocked failures.

## Technical Context

**Language/Version**: Python 3.14 (per `AGENTS.md`; MUST be confirmed per
`DECISIONS.md` #1 before dependency lock-in) + TypeScript 5.x (Vue 3)  
**Primary Dependencies**: FastAPI, Uvicorn, Pydantic, SQLAlchemy 2 (async),
aiosqlite, openai SDK (configurable `base_url`), httpx; Vue 3, Vite, CSS
variables (`design/tokens.css`)  
**Storage**: SQLite single-file DB (messages/conversation state for this feature)  
**Testing**: pytest, pytest-asyncio, respx; ruff; mypy  
**Target Platform**: Web app (Linux server backend + browser frontend), Docker
Compose  
**Project Type**: web application (`backend/` + `frontend/`)  
**Performance Goals**: Typing indicator visible within 1s for 95% of sends;
first visible reply chunk within 3s for 95% of successful attempts (normal
conditions)  
**Constraints**: Persist user message before generation; no message loss on
model/network/service failure or restart; no duplicate user message on retry;
hide partial text on failed reply; auto-restart interrupted reply on reopen; no
secrets in logs/client; stub persona only (no emotions/memory/stories/news)  
**Scale/Scope**: Single default conversation, single-user local MVP; full history
loaded in chronological order (pagination deferred)

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle / Gate | Status | Notes |
|---|---|---|
| I. Source Priority and Naivety | PASS | Spec derived from `ТЗ.md` reliability/UI sections + `AGENTS.md`/`STRUCTURE.md`. No contradictions guessed. Python version uncertainty is recorded in `DECISIONS.md` #1 and flagged (not guessed). |
| II. Declared Stack and Replaceable Integrations | PASS | Uses FastAPI/Uvicorn/Pydantic/SQLAlchemy async+aiosqlite/openai SDK with configurable `base_url`/Vue 3+TS+Vite/SSE/Docker. Reply generation isolated behind service interface. |
| III. Quality Gates | PASS | Plan requires pytest + pytest-asyncio + respx failure-path tests, ruff, mypy, and preservation of `ТЗ.md` §11 scenario (no regression). |
| IV. Secrets and Privacy Hygiene | PASS | Provider keys/URLs only in `.env`; `.env.example` without secrets; contracts/errors use user-safe messages; no provider secrets in logs. |
| V. Code Clarity and Traceable Changes | PASS | English identifiers/docstrings, Russian UI text, typing everywhere, small commits, AI transcripts preserved. |
| Design fidelity (constraints) | PASS (scoped) | UI work will follow `design/` tokens/styleguide; this feature implements only chat/reliability states needed now. |
| Data model compatibility | PASS | `Message` model is compatible with `STRUCTURE.md` and future expansion (type/meta/emotion/news fields later). |

**Gate result (pre-Phase 0): PASS.**

## Project Structure

### Documentation (this feature)

```text
specs/001-basic-chat-reliability/
├── plan.md              # This file (/speckit.plan command output)
├── research.md          # Phase 0 output (/speckit.plan command)
├── data-model.md        # Phase 1 output (/speckit.plan command)
├── quickstart.md        # Phase 1 output (/speckit.plan command)
├── contracts/           # Phase 1 output (/speckit.plan command)
│   └── chat-api.yaml
└── tasks.md             # Phase 2 output (/speckit.tasks command - NOT created by /speckit.plan)
```

### Source Code (repository root)

Paths and names follow `STRUCTURE.md` (source of truth for layout). This tree
shows only files needed for Feature 001; other files from `STRUCTURE.md` are
created in later features.

```text
backend/
├── Dockerfile
├── pyproject.toml
├── uv.lock
└── app/
    ├── main.py                  # FastAPI app, CORS, lifespan, routers
    ├── config.py                # Pydantic Settings (.env), no secrets in logs
    ├── db.py                    # async engine/session (SQLAlchemy 2 + aiosqlite)
    ├── dependencies.py          # DI: DB session, services, clients
    ├── models/
    │   └── message.py           # Message (role, content, status, timestamps)
    ├── schemas/
    │   └── chat.py              # request/response + SSE event schemas
    ├── api/
    │   └── chat.py              # POST message, GET history, SSE stream, POST retry
    ├── services/
    │   └── chat_service.py      # persist-before-generate, retry, interrupt recovery
    ├── llm/
    │   ├── client.py            # OpenAI-compatible wrapper (base_url, model, streaming)
    │   └── prompts.py           # prompt assembly (stub persona for this feature)
    ├── prompts/
    │   └── character_system.txt # fixed stub character persona/instructions
    └── utils/
        └── sse.py               # SSE event formatting (token/done/error)

backend/tests/
├── conftest.py                  # test DB, fixtures, mocked clients
├── unit/
│   └── test_chat_service.py     # service rules: persist-before-generate, retry, states
└── integration/
    ├── test_chat_persist_before_llm.py  # user message saved before LLM call
    └── test_chat_sse.py                 # streaming, failure, retry, no-duplicate

frontend/
├── Dockerfile
├── package.json
├── vite.config.ts
├── tsconfig.json
├── index.html
└── src/
    ├── main.ts
    ├── App.vue                  # chat layout (feature 001 scope)
    ├── api/
    │   ├── client.ts            # base fetch, errors, no secret leakage
    │   └── chat.ts              # send message + read SSE reply stream
    ├── types/
    │   └── chat.ts              # TS types (mirror backend schemas)
    ├── composables/
    │   └── useChatStream.ts     # SSE/stream state, "печатает…", retry
    ├── components/
    │   ├── chat/
    │   │   ├── ChatView.vue
    │   │   ├── MessageList.vue
    │   │   ├── MessageBubble.vue    # user / character
    │   │   ├── ChatInput.vue
    │   │   └── TypingIndicator.vue
    │   └── common/
    │       └── ErrorBanner.vue       # error + "Повторить"
    └── styles/
        ├── tokens.css           # CSS variables (light/dark) from design/
        └── base.css

docker-compose.yml
.env.example
```

**Structure Decision**: Web application with `backend/` and `frontend/` as
defined by `STRUCTURE.md`. This feature touches only the minimal chat slice
(message model/schema/API/service, stub prompt, chat UI, tests) and does not
create emotion/memory/story/news modules.

## Phase 0: Research Output

- `research.md` resolves planning unknowns for this feature:
  - Python version handling (follow DECISIONS.md #1; no guess/lock).
  - SSE streaming contract.
  - Persist-before-generate durability.
  - Retry identity / no-duplicate rule.
  - Auto-restart of interrupted pending replies on reopen.
  - Partial-output hiding on failure.
  - Stub persona scope.

No unresolved NEEDS CLARIFICATION remain in the plan.

## Phase 1: Design Output

- `data-model.md`: Conversation/Message entities, validation, and reply attempt
  state transitions.
- `contracts/chat-api.yaml`: endpoints for history, send, stream, retry; SSE
  event contract; error schema.
- `quickstart.md`: runnable validation scenarios and quality commands.

### Post-Design Constitution Check

| Principle / Gate | Status | Notes |
|---|---|---|
| I. Source Priority and Naivety | PASS | Design follows spec clarifications; no unresolved ambiguity left. |
| II. Declared Stack and Replaceable Integrations | PASS | Contracts use SSE/HTTP; generation behind service/client boundary; provider configurable via env. |
| III. Quality Gates | PASS | Quickstart includes failure/retry/restart scenarios and backend quality commands; tests planned with respx mocks. |
| IV. Secrets and Privacy Hygiene | PASS | Error schema is user-safe; no secret fields in contract; config remains `.env`-based. |
| V. Code Clarity and Traceable Changes | PASS | Planned structure uses typed schemas/models and focused modules. |

**Gate result (post-Phase 1): PASS.**

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| None | — | — |
