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

## Validation evidence (T053, 2026-12-11)

### Run context / limitations

- Validation was performed in a non-interactive agent run (no attached browser/device session).
- **No real browser screenshots were captured** in this run. The screenshot list above remains the required manual artifact for a full UI sign-off.
- Evidence below is based on automated checks that passed in this run, plus code/contract coverage present in the workspace. It is **not** a claim of full manual browser walkthrough completion for TZ §11 A-E.

### Automated checks (passed)

| Scope | Command | Result |
|---|---|---|
| Backend tests | `cd backend && uv run pytest` | PASS (`232 passed`) |
| Backend lint | `cd backend && uv run ruff check .` | PASS |
| Backend format | `cd backend && uv run ruff format . --check` | PASS |
| Backend types | `cd backend && uv run mypy app` | PASS |
| Frontend unit/component tests | `cd frontend && npm run test` (Vitest) | PASS (`31 passed`) |
| Frontend production build | `cd frontend && npm run build` | PASS |

### TZ §11 / scenarios A-E evidence mapping

| Scenario | Evidence type | What was validated (this run) | Manual browser confirmation still needed |
|---|---|---|---|
| A. Memory persists across sessions | API/contract + component tests + code coverage | Backend memory API coverage exists in integration/unit test suite (included in `232 passed`); frontend Memory tab/store support view/delete flows (`MemoryTab.vue`, `memory.ts` store, `MemoryTab.test.ts` passed in Vitest). Persistence across a real reload/new browser session was **not** interactively exercised. | Yes: perform steps A1-A6 in a running browser, confirm fact appears after reload/new session and influences chat reply. |
| B. Mood change is visible and explained | API/contract + component tests + code coverage | Mood API/journal contracts covered by backend tests (included in `232 passed`); frontend character panel/journal/progress-bar components and visibility toggle covered (`CharacterPanel.vue`, `MoodBars.vue`, `EmotionJournal.vue`, `CharacterPanel.test.ts` passed). Real mood-change trigger and live UI update were **not** interactively exercised. | Yes: perform steps B1-B4 in browser, confirm updated mood, progress bars, and journal reason entry. |
| C. Fictional story is consistent and marked as fiction | Code/contract coverage | Chat/news rendering distinguishes `news_card` real-news items from fiction-labeled story items (`MessageList.vue`/`NewsCard.vue` include fiction labeling per implementation tasks; chat news-card contract covered by `test_chat_news_card.py` in backend suite). No live story-generation/browser rendering walkthrough was executed. | Yes: perform steps C1-C3 in browser, confirm "Вымысел" label and separation from real news cards. |
| D. Real news can be discussed and source opened | API/contract + code coverage | News endpoints/schemas and chat news-card contract are covered by backend tests (`232 passed`, including chat news-card contract extension). News tab renders source links (`NewsTab.vue`) and news cards carry original URL. Actual browser link-open and chat discussion flow were **not** interactively exercised. | Yes: perform steps D1-D4 in browser, open original source link, confirm real-news labeling. |
| E. Style adaptation visible and resettable | API/contract + component tests + code coverage | Style API/feedback/reset covered by backend tests (`232 passed`); Style tab renders current values/history/reason and reset action (`StyleTab.vue`, `StyleTab.test.ts` passed). End-to-end feedback-driven adaptation in live browser session was **not** interactively exercised. | Yes: perform steps E1-E5 in browser, confirm history "what/why" and reset result. |

### Feature 006 UI checks (evidence status)

- **Chat message types (user/character/news card) + source link:** covered by component/code structure and passing frontend/backend tests; no browser screenshot captured.
- **Fiction visually separated/labeled from real news:** covered by code/contract (news card contract + fiction label rendering); manual visual confirmation pending.
- **👍/👎 feedback controls/state:** covered by chat/style API + component tests (`ChatView.test.ts`, style store/tab tests) passing; manual click-through confirmation pending.
- **"Печатает…" indicator:** covered by chat UI/tests (`TypingIndicator.vue`, chat view tests) passing; manual timing/state confirmation pending.
- **Reply failure shows error + Retry, no duplicate user message:** covered by chat store/view tests and retry contract logic; manual failure-injection in browser pending.
- **Mood summary/journal/progress bars + show/hide:** covered by `CharacterPanel`/`MoodBars`/`EmotionJournal` components and `CharacterPanel.test.ts`; manual interaction confirmation pending.
- **Memory view/delete:** covered by memory store/tab/tests; manual confirmation pending.
- **News tab real news separate from fiction:** covered by News tab/code structure and backend news contracts; manual confirmation pending.
- **Style tab shows what/why + reset:** covered by style tab/store/tests; manual confirmation pending.
- **Settings for LLM provider, RSS sources, evaluator:** covered by settings/news source components, stores, API contracts, and backend settings tests; manual save/reopen confirmation pending.
- **Secret safety (configured/not configured only, no stored secret read-back):** covered by settings API/schema/service contract and backend integration tests (`test_settings_api.py`) plus frontend settings tests (`SettingsTab.test.ts`) passing; no secret values exposed in test assertions/contracts. Manual browser inspection still recommended.
- **Responsive layout (narrow/mobile + wide/desktop):** responsive CSS/layout implemented in app shell/styles; **no responsive browser screenshots captured** in this run, so visual responsive sign-off remains pending.

### Secret-safety check note

- Confirmed by automated/contract evidence: settings API uses configured booleans/write-only secret inputs; backend settings integration tests passed; frontend settings tests passed.
- Not observed in this run: browser DevTools/network/UI screenshot evidence. No secret values were recorded in this document.

### Overall status

- **Automated validation:** PASS (backend pytest/ruff/mypy, frontend vitest/build).
- **Manual TZ §11 browser walkthrough + screenshot evidence:** NOT completed in this run due to environment limitation (no interactive browser screenshot capture). Use the checklist above for the next interactive UI pass.
