# Quickstart / Validation Guide: Basic Chat and Delivery Reliability

This guide validates Feature 001 after implementation. It is a run/check guide,
not implementation code.

## Prerequisites

- Python + uv installed (version per `DECISIONS.md` #1 / `AGENTS.md`).
- Node.js/npm installed for frontend.
- `.env` created from `.env.example` with a valid LLM provider config
  (no secrets committed).
- Repository scaffold exists per `STRUCTURE.md` (`backend/`, `frontend/`,
  `docker-compose.yml`).

## Local Run

### Backend (`backend/`)

```bash
uv sync
uv run uvicorn app.main:app --reload
```

Expected: API starts at `http://localhost:8000` (OpenAPI at `/docs`).

### Frontend (`frontend/`)

```bash
npm install
npm run dev
```

Expected: Vite serves the chat UI at `http://localhost:5173`. Dev proxy forwards
`/api` to the backend (`vite.config.ts` → `http://localhost:8000`).

Primary UI entry: `frontend/src/components/chat/ChatView.vue` (mounted from
`App.vue`). Smoke-check that the view loads history, shows the input, and can
send a message when the backend is up.

Optional frontend unit/smoke (Vitest):

```bash
npm test
```

### Full stack (repo root)

```bash
docker compose up --build
```

Expected: backend on host port `8000`, frontend (nginx) on host port `80`.
Requires root `.env` (from `.env.example`).

## Validation Scenarios

### 1. Happy path (US1)

1. Open chat (`ChatView`).
2. Send a non-empty message.
3. Observe "печатает…" indicator.
4. Observe character reply appearing progressively.
5. Confirm final reply remains and indicator disappears.

Pass when: user message and completed character reply are both visible.

### 2. Empty message blocked (FR-013)

1. Try to send an empty or whitespace-only message.

Pass when: no new message is created and no reply generation starts.

### 3. Persist before generation (US2 / FR-003)

1. Send a message.
2. Immediately force a reply failure (e.g., invalid model key / unreachable
   provider / temporary network fault).

Pass when: the user message is already visible/saved even though reply failed.

### 4. Failure shows error + Retry, no duplicate (US2 / FR-009..FR-011)

1. From scenario 3, observe failed reply state.
2. Click "Повторить".
3. Let retry succeed.

Pass when: error state was visible, Retry was available, only one original user
message exists, and one final successful reply is shown.

### 5. Partial output hidden on failure (Clarification Q1 / FR-017)

1. Start a reply and interrupt generation mid-stream (network/service fault).
2. Observe the failed state.

Pass when: partial reply text is not left visible; only error state + Retry is
shown. After retry, only the final coherent reply is shown.

### 6. Reload/restart during generation (US3 / FR-018 / Clarification Q2)

1. Send a message and interrupt generation (close/reload page, or restart
   server during generation).
2. Reopen chat.

Pass when: saved user message is visible and reply generation restarts
automatically without pressing Retry. If automatic restart fails, error + Retry
is shown.

### 7. History persistence across sessions (US3 / FR-007/FR-008)

1. Exchange a few messages.
2. Close and reopen browser session (or restart services).
3. Reopen chat.

Pass when: previous messages load in original order and a new message can be
sent.

## Automated Checks (after implementation)

Run from `backend/`:

```bash
uv run pytest
uv run ruff check .
uv run ruff format .
uv run mypy app
```

Pass when: all commands succeed. Tests include mocked failure scenarios for
reply generation (and no secret leakage in logs/output).
