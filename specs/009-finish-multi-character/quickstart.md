# Quickstart / Validation: Finish Multi-Character Mode (009)

## Prerequisites

- Python 3.14 + uv
- Node/npm
- `.env` configured (no secrets committed)
- From repo root: `/home/undeadguy/orca/workspaces/cach_factories_testcase/feat-9`

## 1. Backend

```bash
cd backend
uv sync
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
```

Expected: app starts on clean DB without creating a default character.

## 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

## 3. Manual smoke (end-to-end)

### A. Empty state / create character
1. Open app on clean DB.
2. Confirm no implicit "default" character is required.
3. Create character A (name + bio/lore/city/country/friends).

Expected: character appears; card shows saved identity.

### B. Chat flow (persona)
1. Create chat for A.
2. Send "Как тебя зовут?"
3. Refresh page.

Expected: reply uses A's name/context; chat/messages persist; streaming/retry UI works.

### C. Character-scoped data isolation
1. Create character B.
2. For A: add memory fact, story, RSS source/news, style change/feedback, produce mood journal entries.
3. Open B's same sections.

Expected: B sees empty/own state only; A data not visible in B. Missing character id returns not-found.

### D. Shared across chats of same character
1. Create second chat for A.
2. Check memory/mood/style/stories/news context.

Expected: character data is shared across A's chats; only message history differs.

### E. Lore suggestion confirmation
1. Request lore suggestion for A.
2. Accept one suggestion.
3. Request another and reject it.
4. Trigger no-op/failure case (if available) or simulate unavailable evaluator/LLM.

Expected: only accepted suggestion changes profile/lore; rejected does not; no-op/failure shows clear message and creates no pending suggestion.

### F. Delete and zero-state
1. Delete A (confirm).
2. Delete B.

Expected: no orphan data visible; empty state "Создать персонажа"; reload does not recreate deleted character.

## 4. Automated checks

Backend:

```bash
cd backend
uv run pytest
uv run ruff check .
uv run ruff format . --check
uv run mypy app
```

Frontend:

```bash
cd frontend
npm run test
npm run build
```

## 5. Regression focus

- 001: persist-before-LLM, SSE, retry, history.
- 002: mood state/journal updates.
- 003: memory facts/summaries shared per character, isolated across characters.
- 004/005: stories/news remain separated; RSS per character.
- 006: UI tabs/panels still function in character context.
- 008: no old `/api/chat/*` or contextless data routes; no silent default.
