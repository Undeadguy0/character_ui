# Quickstart Validation: Web Interface (Feature 006)

This guide validates the web UI end-to-end against `specs/006-web-interface/spec.md`, using the "Дневник" design handoff (`design/README.md`, `design/STYLEGUIDE.md`, `design/mockups/`) and the project structure (`STRUCTURE.md`).

## Prerequisites

- Python 3.14 + `uv` installed (see `DECISIONS.md` #1).
- Node.js/npm installed.
- `.env` created from `.env.example` with non-secret config and any required server-side secrets (API keys stay in env, never in UI code).
- At least one working LLM configuration for chat reply generation; evaluator/RSS can be configured or mocked depending on scenario.

## Run

From repo root:

```bash
docker compose up --build
```

Or locally:

```bash
# backend
cd backend
uv sync
uv run uvicorn app.main:app --reload

# frontend (new terminal)
cd frontend
npm install
npm run dev
```

Open the frontend URL shown by Vite (typically `http://localhost:5173`).

## Automated checks

```bash
cd backend
uv run pytest
uv run ruff check .
uv run ruff format . --check
uv run mypy app

cd ../frontend
npm run test
npm run build
```

## Manual UI validation (maps to TZ §11 / spec scenarios A-E)

### A. Memory persists across sessions
1. In chat, tell the character a fact about yourself (e.g. "Меня зовут ...").
2. Wait for the character reply.
3. Open **Память** tab and confirm the fact appears.
4. Reload the page / start a new session.
5. Ask about that fact in chat.
6. **Expected**: character response reflects the fact; fact is still visible in Memory.

### B. Mood change is visible and explained
1. Send a message likely to affect mood (or use configured evaluator test flow).
2. Open character panel / emotional background.
3. Open mood journal.
4. **Expected**: current mood/progress bars update; journal shows a new entry with time, axis/change, and reason.

### C. Fictional story is consistent and marked as fiction
1. Trigger/open a character life story (from timeline/story surface or chat context where shown).
2. Ask about a friend/event from that story.
3. **Expected**: story is clearly labeled **Вымысел** and visually distinct from news; details do not conflict with timeline.

### D. Real news can be discussed and source opened
1. Open **Новости** and refresh/load news.
2. Open a news item's original source link.
3. Discuss the same news in chat.
4. **Expected**: item is shown as real news (not fiction), has source link, and source opens.

### E. Style adaptation visible and resettable
1. Click 👍 or 👎 on a character reply (or send explicit style request if supported).
2. Open **Стиль общения**.
3. Confirm changed parameter/history entry and reason.
4. Click **Сбросить**.
5. **Expected**: values return to defaults; UI shows reset result.

## Feature 006 UI checks

- Chat shows three message types: user, character, news card (with source link).
- Fictional stories are visually separated/labeled and not shown as real news.
- 👍/👎 visible under character replies; selected feedback state is shown after submit.
- "Печатает…" indicator appears while reply is generating.
- On reply failure: error is shown with **Повторить**; original user message remains; retry does not duplicate it.
- Mood panel shows current mood summary and journal; emotional-background window has progress bars and can be shown/hidden.
- Memory tab allows viewing and deleting facts.
- News tab lists real news separately from fiction.
- Style tab shows what changed and why and supports reset.
- Settings allow editing LLM provider, RSS sources, evaluator provider.
- Secret fields: show configured/not configured only; never display stored secret; newly typed secret can be masked/unmasked before save only.
- Responsive: verify narrow mobile-width and wide desktop-width layouts; primary actions remain reachable.

## Evidence to capture

- Screenshots for desktop and mobile (light/dark if available) showing chat, mood/journal, memory, news, style, settings, error+retry.
- Notes confirming TZ §11 scenarios A-E passed through UI.
