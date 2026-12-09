# Quickstart: Character Emotion Model (Feature 002)

## Purpose

Validate the emotion model end-to-end: mood updates after a user message,
mood/journal are readable, evaluator failure is safe, and mood persists/decays.

## Prerequisites

- Python 3.14 + `uv` installed (see `DECISIONS.md`).
- Node/npm installed for frontend (only for regression checks).
- `.env` present at repo root (copy from `.env.example` when available).
- Feature 001 chat flow working (backend + frontend or API-only).

## Setup

```bash
# Backend
cd backend
uv sync
uv run uvicorn app.main:app --reload

# Frontend (separate terminal, optional for this feature)
cd frontend
npm install
npm run dev
```

Default local URLs:
- Backend: `http://127.0.0.1:8000`
- Frontend: `http://127.0.0.1:5173`

## Scenario 1: Mood changes after a user message (ТЗ §11 mood/log)

1. Confirm current mood:
   - `GET /api/mood`
   - Expect 200 with `mood.values` (all axes in 0..1) and `updated_at`.
2. Send a clearly positive message through chat UI or:
   - `POST /api/chat/messages` with `{"content":"Мне сегодня очень радостно!"}`
   - Connect to `GET /api/chat/messages/{id}/reply/stream`.
3. Read mood again (`GET /api/mood`).
4. Read journal (`GET /api/mood/journal`).

**Expected**:
- Journal is returned newest-first (reverse chronological), bounded by the `limit` parameter.
- Reply is generated normally (feature 001 behavior intact).
- At least one emotion axis changed in the expected direction (e.g. `joy` increases) and values remain within 0..1.
- Journal contains new entries for changed axes with `source_type="user_message"`, `message_id`, `reason`, `confidence`, `delta_applied`, `created_at`.

## Scenario 2: Evaluator failure does not break chat

1. Configure evaluator to an invalid/unreachable endpoint (or run tests with respx mock failure).
2. Send a user message.
3. Observe chat reply and then `GET /api/mood` + `GET /api/mood/journal`.

**Expected**:
- User message is saved and visible.
- Character reply still completes (or fails only for LLM reasons unrelated to evaluator; evaluator failure itself does not block reply).
- Mood values unchanged by the failed evaluation (except normal decay already due).
- No new mood-change journal entries for that failed evaluation.
- User sees a visible non-blocking notice that the emotional assessment was unavailable.

## Scenario 3: Mood persists and decays across sessions

1. Note mood values and `updated_at` from `GET /api/mood`.
2. Stop and restart backend (or wait and reopen session).
3. Call `GET /api/mood` after a known delay.

**Expected**:
- Mood state is loaded (not reset to blank/default except missing-state recovery case).
- Values moved toward baseline according to elapsed time / half-life (or equal if no time passed).
- No background process was required; decay applied on read.
- Decay does **not** create new `EmotionLog` entries.

## Scenario 4: Missing/invalid mood state recovery

1. With a clean DB (or after removing mood row in a local dev-only scenario), call `GET /api/mood`.

**Expected**:
- Service recovers to baseline mood values for the default character.
- Chat remains usable.

## Scenario 5: Retry/reconnect does not apply evaluation twice

1. Send a user message and let the reply fail (e.g. LLM failure) after mood evaluation path runs.
2. Trigger retry / reconnect / reopen auto-restart for the same user message.
3. Inspect `GET /api/mood/journal`.

**Expected**:
- No duplicate mood-change journal entries for the same user message from retry/reconnect/autorestart.
- Mood is not shifted twice for the same user message (idempotency guard by existing `EmotionLog` record for message_id + `source_type=user_message`).

## API references

- Mood contract: `specs/002-emotion-model/contracts/mood-api.yaml`
- Data model: `specs/002-emotion-model/data-model.md`
- Existing chat contract: `specs/001-basic-chat-reliability/contracts/chat-api.yaml`

## Quality gates (before task is done)

```bash
# from backend/
uv run pytest
uv run ruff check .
uv run ruff format .
uv run mypy app
```

Feature 001 integration tests must remain green (no regression):
- `backend/tests/integration/test_chat_persist_before_llm.py`
- `backend/tests/integration/test_chat_sse.py`

Feature 002 tests expected by plan:
- `backend/tests/unit/test_emotion_formulas.py` (exact `w`, saturation, decay values)
- `backend/tests/unit/test_emotion_engine.py` (per-axis journal, no-op)
- `backend/tests/unit/test_evaluator_mapping.py`
- `backend/tests/unit/test_mood_service.py` (decay no-journal, recovery, failure safety)
- `backend/tests/integration/test_mood_updates_chat.py`
- `backend/tests/integration/test_evaluator_failure.py`
- `backend/tests/integration/test_mood_api.py`
- `backend/tests/integration/test_mood_idempotency.py` (retry/reconnect/autorestart no double-apply)

## Notes

- Full happy-path requires a valid LLM provider key in `.env`.
- Evaluator defaults/keys must stay in `.env`; never log raw secrets.
- Visualization (mood bars/panel) is feature 007; this feature validates data/API behavior.
- Implementation is blocked until `DECISIONS.md` #6 and #7 exact defaults are confirmed (α/pairs, γ/B_i/s_i/h_i values). #3 (`c0=0.5`), #4 (evaluation order), #5 (evaluator-failure behavior), #7 half-life unit = hours, #8 `source_type` enum, #9 journal order newest-first are resolved.
