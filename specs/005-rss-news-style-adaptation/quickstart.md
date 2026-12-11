# Quickstart / Validation: RSS News and Style Adaptation

## Purpose

Validate feature 005 end-to-end: real RSS news (separate from fiction), RSS failure safety, style adaptation with corridors/audit/reset, and prompt-context injection.

## Prerequisites

- Python 3.14 + `uv` available.
- Repo dependencies installed for `backend/`.
- `.env` configured with a working LLM key for live chat checks (RSS/style API checks do not require LLM).
- At least one reachable RSS/Atom feed URL for a positive news test; an invalid URL for failure test.

## Setup

```bash
cd backend
uv sync
cp ../.env.example ../.env  # if needed; set real values locally, never commit secrets
uv run uvicorn app.main:app --reload
```

Optional frontend (for manual UI-adjacent checks):
```bash
cd frontend
npm install
npm run dev
```

## Automated validation

Run from `backend/`:

```bash
uv run pytest -q
uv run ruff check .
uv run ruff format . --check
uv run mypy app
```

Feature-focused tests (expected after implementation):
```bash
uv run pytest -q tests/unit/test_news_service.py tests/unit/test_style_service.py tests/unit/test_prompt_builder.py
uv run pytest -q tests/integration/test_news_api.py tests/integration/test_news_failure_safe.py tests/integration/test_style_api.py tests/integration/test_chat_news_style_prompt.py
```

## Manual scenario 1: configure source and fetch real news (US1 / FR-001..003, FR-008)

1. Create source:
   ```bash
   curl -sS -X POST http://127.0.0.1:8000/api/news/sources \
     -H 'Content-Type: application/json' \
     -d '{"name":"Клопс","feed_url":"<REAL_RSS_URL>","scope":"city","enabled":true}'
   ```
2. Refresh:
   ```bash
   curl -sS -X POST http://127.0.0.1:8000/api/news/refresh
   ```
3. List news:
   ```bash
   curl -sS http://127.0.0.1:8000/api/news
   ```

Expected:
- Items include `title`, `original_url`, source metadata, timestamps when available.
- Every item has a direct original link.
- No fictional story fields/items appear.

## Manual scenario 2: character discusses news (US1 / FR-005, FR-006, SC-001)

1. Send a chat message asking about local news (e.g. "Что нового в городе?").
2. Observe response.

Expected:
- Character can reference a stored real news item.
- Response context uses news slot (verifiable by tests/log-safe debug hooks), not story slot.
- News is not presented as character fiction.

## Manual scenario 3: RSS failure does not break chat (US1 edge / FR-007, SC-002)

1. Add an invalid/unreachable source or temporarily break URL.
2. Call `POST /api/news/refresh`.
3. Send a normal chat message.

Expected:
- Refresh reports per-source error; previously cached news remain available via `GET /api/news`.
- Chat still accepts message and produces normal reply/error handling per feature 001; no crash/data loss.

## Manual scenario 4: style feedback and explicit request (US2 / FR-009..013)

1. Send a chat message and capture character `reply_message_id`.
2. Submit feedback:
   ```bash
   curl -sS -X POST http://127.0.0.1:8000/api/style/feedback \
     -H 'Content-Type: application/json' \
     -d '{"message_id":"<REPLY_MESSAGE_ID>","value":"up"}'
   ```
3. Submit explicit request:
   ```bash
   curl -sS -X POST http://127.0.0.1:8000/api/style/requests \
     -H 'Content-Type: application/json' \
     -d '{"text":"Пожалуйста, отвечай короче и без шуток"}'
   ```
4. Read profile/history:
   ```bash
   curl -sS http://127.0.0.1:8000/api/style
   curl -sS http://127.0.0.1:8000/api/style/history
   ```

Expected:
- Parameters change only within corridors.
- Each applied change has history entry with what changed and why.
- `B_i` is unchanged; any `s_i/h_i` adjustment (if used) stays within limits.

## Manual scenario 5: persistence and one-action reset (US3 / FR-014..016, SC-004, SC-005)

1. Restart backend process.
2. `GET /api/style` and `GET /api/style/history`.

Expected:
- Style values and history persist.

3. Reset:
   ```bash
   curl -sS -X POST http://127.0.0.1:8000/api/style/reset
   ```

Expected:
- One action restores defaults.
- Reset event recorded in history.
- Next reply reflects default style.

## Design/structure alignment checks

- News data shape supports Diary `NewsCard`: source name, title, summary, published date, original link.
- Style data supports Diary `Slider` + `ChangeLogRow`: current value, min/max/default corridor, signed delta/history reason.
- Feedback supports `FeedbackControl` (up/down per message).
- News/fiction separation visible: stories remain under `/api/stories`, news under `/api/news`.

## Safety checks

- No secrets in logs/responses (`openai_api_key`, `evaluator_api_key`, feed auth headers if any).
- RSS errors do not break chat or lose messages (feature 001 guarantee).
- Style adaptation does not mutate `B_i`.
