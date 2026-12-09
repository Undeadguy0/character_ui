# Implementation Plan: Character Emotion Model

**Branch**: `Undeadguy/feature-2-spec` | **Date**: 2026-12-08 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/002-emotion-model/spec.md`

## Summary

Add a per-character emotional state (joy, anger, sadness, fear, interest, trust;
each 0..1) that persists across sessions, updates after every user message using
the ТЗ §3 rules (confidence weight, sensitivity, saturation, exponential decay
to baseline), and is journaled per changed axis with cause and confidence. The
current mood is injected into reply-generation context so answers reflect mood.
Evaluator failures/timeouts/invalid results never block chat and never mutate
mood. Expose mood state and journal via read endpoints for the future UI
(feature 007); no mood visualization in this feature.

Technical approach (from research): pure `app/emotions/` domain module for
formulas/engine; SQLAlchemy models for `MoodState`, `EmotionLog`, and minimal
`CharacterProfile` (stable traits B/s/h + persona fields needed now); a
replaceable evaluator interface with default Jev HTTP client and neutral
failure-safe handling; `ChatService` integration at the start of
`_stream_reply_events` (before prompt assembly) with an idempotency guard by
`EmotionLog.message_id`; prompt builder extended with a mood context block.

## Technical Context

**Language/Version**: Python 3.14 (per `AGENTS.md`, confirmed in `DECISIONS.md` 2026-12-08) + TypeScript 5.x (Vue 3, existing frontend)  
**Primary Dependencies**: FastAPI, Uvicorn, Pydantic, SQLAlchemy 2 (async), aiosqlite, httpx (evaluator HTTP), openai SDK (existing LLM path); Vue 3/Vite (no new UI required)  
**Storage**: SQLite single-file DB (existing) + new tables `character_profiles`, `mood_states`, `emotion_log`  
**Testing**: pytest, pytest-asyncio, respx (mock evaluator/LLM HTTP), ruff, mypy  
**Target Platform**: Web app (Linux server backend + browser frontend), Docker Compose  
**Project Type**: web application (`backend/` + `frontend/`)  
**Performance Goals**: Mood evaluation/update adds no user-visible chat break; evaluator failure falls back within the evaluator timeout (default 8s, configurable) so reply still completes  
**Constraints**: Persisted mood/journal survive restart; no background ticks (decay on read/update only); evaluator failure => no mood change, no false log, chat continues; B_i/s_i/h_i are stable traits (not auto-mutated); secrets only in `.env`; no secrets in logs/errors  
**Scale/Scope**: Single default character, single default conversation (MVP); mood/journal read endpoints; no visualization/settings UI

## ТЗ §3 Formulas (verbatim, normative)

These formulas are copied from `ТЗ.md` §3 and are the normative domain rules for
implementation/tests (parameter values/defaults that are ambiguous are listed in
`DECISIONS.md` open decisions #3-#7).

- Оценщик (по умолчанию Jev) на каждую реплику и событие жизни возвращает дельты по осям d_i и уверенность c.

**Resolved constants**: `c0 = 0.5` (DECISIONS #3); `h_i` unit = hours (DECISIONS #7). `γ` and exact `B_i/s_i/h_i` values still pending (DECISIONS #7).
- Вес уверенности: `w = max(0, (c - c0) / (1 - c0))^γ`, где `c0 ≈ 0.5` и `γ ≥ 1`. Эффективная дельта: `d_eff = s_i · w · d_i`.
- Применение с насыщением: при `d_eff > 0` `E' = E + d_eff · (1 - E)`, при `d_eff < 0` `E' = E + d_eff · E`.
- Затухание к базе (экспоненциальная релаксация): `E(t) = B + (E0 - B) · e^(-k·Δt)`, где `k = ln2 / h`. Пересчёт идёт при каждом обращении по Δt от последнего обновления, без фоновых тиков.
- Опционально: противоположные эмоции гасят друг друга с коэффициентом `α ≈ 0.3`.
- Интерес управляет инициативой (насколько часто персонаж сам поднимает темы). Доверие растёт медленно и определяет, насколько личные истории персонаж рассказывает.
- Каждое изменение пишется в журнал: время, ось, дельта, причина (реплика или событие), уверенность оценщика.
- При сбое оценщика настроение не меняется (или считается простым запасным правилом), а диалог продолжается.

**Deferred/behavior note**: “Интерес управляет инициативой” и “доверие растёт медленно/определяет личные истории” are deferred to later features (initiative/stories); feature 002 only stores/updates these axes by the same rules and exposes them in state/journal.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle / Gate | Status | Notes |
|---|---|---|
| I. Source Priority and Naivety | PASS (with recorded open decisions) | Follows `ТЗ.md` > `STRUCTURE.md` > `design/` > `AGENTS.md`. Conflicts/ambiguities are not guessed: #4 (order before reply) resolved in DECISIONS/clarification; remaining open: DECISIONS #6 (α/pairs) and #7 exact `γ/B_i/s_i/h_i` defaults. Resolved: #3 `c0=0.5`, #4 evaluation order, #5 evaluator-failure behavior, #7 `h_i` unit = hours, #8 `source_type` enum, #9 journal order. |
| II. Declared Stack and Replaceable Integrations | PASS | Declared stack only. Evaluator behind common interface (`EvaluationInput -> EvaluationResult`), default Jev, httpx/respx-testable; LLM remains OpenAI-compatible/configurable. |
| III. Quality Gates | PASS | Plan requires pytest/pytest-asyncio + respx failure-path tests, ruff, mypy, and preservation of ТЗ §11 scenario. New tests include exact formula values, no-double-apply on retry/reconnect/autorestart, decay-no-journal. |
| IV. Secrets and Privacy Hygiene | PASS | Evaluator/LLM keys only in `.env`; no secrets in logs/errors/contracts; error responses user-safe. |
| V. Code Clarity and Traceable Changes | PASS | English identifiers/docstrings, typing, small modules; Russian user-facing text only; decisions recorded in `DECISIONS.md`. |
| Data model compatibility | PASS | Extends 3-layer model: stable traits in `CharacterProfile`, current mood in `MoodState`, journal in `EmotionLog`; compatible with future stories/memory. |
| Design fidelity (constraints) | PASS (scoped) | Feature 007 owns visualization; this feature exposes data only. |

**Gate result (pre-Phase 0): PASS** — implementation must not start until DECISIONS #6 and #7 exact defaults are resolved/confirmed (#3, #4, #5, #8, #9 resolved; #7 unit resolved).

## Project Structure

### Documentation (this feature)

```text
specs/002-emotion-model/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output
│   └── mood-api.yaml
└── tasks.md             # Phase 2 output (/speckit.tasks - NOT created here)
```

### Source Code (repository root)

Paths are aligned to `STRUCTURE.md` where possible; deviations from current
feature-001 code are called out explicitly.

```text
backend/
└── app/
    ├── main.py                        # EXTEND: include/register api/mood.py router
    ├── config.py                      # EXTEND: evaluator settings (url/enabled/timeout/provider/mapping)
    ├── dependencies.py                # EXTEND: DI for evaluator + mood service/engine deps
    ├── db.py                          # existing (create_all on startup)
    ├── models/
    │   ├── __init__.py                # EXTEND: import new models so SQLAlchemy metadata/create_all sees them
    │   ├── message.py                 # existing (feature 001)
    │   ├── character.py               # NEW (STRUCTURE): CharacterProfile (B_i/s_i/h_i, persona)
    │   ├── mood.py                    # NEW (STRUCTURE): MoodState (E_i per axis, updated_at)
    │   └── emotion_log.py             # NEW (STRUCTURE): EmotionLog
    ├── schemas/
    │   ├── chat.py                    # existing
    │   ├── mood.py                    # NEW (STRUCTURE): MoodState/EmotionLog API schemas
    │   └── evaluator.py               # NEW (STRUCTURE): EvaluationInput/Result/config schemas
    ├── api/
    │   ├── chat.py                    # existing (unchanged contract)
    │   └── mood.py                    # NEW (STRUCTURE): GET /api/mood, GET /api/mood/journal
    ├── services/
    │   ├── chat_service.py            # EXTEND: integration point in _stream_reply_events (see below)
    │   ├── prompt_builder.py          # STRUCTURE target name; see note below
    │   └── mood_service.py            # OPTIONAL/ALIGNMENT NOTE: STRUCTURE has no mood_service.py;
    │                                  # orchestration may live in chat_service + emotions.engine.
    │                                  # If added, keep thin and do not duplicate engine logic.
    ├── emotions/                      # NEW (STRUCTURE)
    │   ├── __init__.py
    │   ├── types.py                   # EmotionAxis, EmotionVector, constants (c0=0.5 resolved; gamma/alpha values pending DECISIONS #6/#7)
    │   ├── formulas.py                # pure functions: weight, effective_delta, saturation, decay
    │   └── engine.py                  # pure/domain application: decay + apply deltas (+ suppression if decided) + journal entries
    ├── evaluator/                     # NEW (STRUCTURE, minimal subset for feature 002)
    │   ├── __init__.py
    │   ├── base.py                    # Protocol evaluate(EvaluationInput) -> EvaluationResult
    │   ├── factory.py                 # build evaluator from config
    │   ├── jev_client.py              # default Jev preset
    │   ├── http_json.py               # generic HTTP JSON evaluator (body_template+mapping)
    │   └── fallback.py                # neutral/no-op safe wrapper (failure => no change)
    ├── llm/
    │   ├── client.py                  # existing
    │   └── prompts.py                 # EXISTING (feature 001). STRUCTURE also names services/prompt_builder.py.
    │                                  # Plan: keep llm/prompts.py for 002 minimal change OR introduce
    │                                  # services/prompt_builder.py and re-export/migrate; do not break imports.
    └── prompts/
        └── character_system.txt       # existing stub persona (feature 001)

backend/tests/
├── conftest.py                        # EXTEND: mood/evaluator fixtures, fake evaluator
├── unit/
│   ├── test_emotion_formulas.py       # exact values: w(c), d_eff, saturation, decay; clamp
│   ├── test_emotion_engine.py         # apply deltas, one journal row per changed axis, low-confidence no-op
│   ├── test_evaluator_mapping.py      # JSON mapping/validation/invalid response
│   └── test_mood_service.py           # decay-on-read, missing-state recovery, evaluator failure, no journal on decay
└── integration/
    ├── test_chat_persist_before_llm.py # existing (must remain green)
    ├── test_chat_sse.py               # existing (must remain green)
    ├── test_mood_updates_chat.py      # mood updates before reply; mood in prompt context
    ├── test_evaluator_failure.py      # evaluator failure => reply ok, mood unchanged, no journal
    ├── test_mood_api.py               # GET /api/mood, GET /api/mood/journal
    └── test_mood_idempotency.py       # retry/reconnect/autorestart does not apply evaluation twice

frontend/
└── src/                               # no required changes for feature 002 (viz is 007)
```

**Structure alignment notes (must be resolved during implementation/tasks):**
- `STRUCTURE.md` lists `services/prompt_builder.py`; feature 001 implemented `llm/prompts.py`. Feature 002 must not create a conflicting second prompt source. Preferred: introduce `services/prompt_builder.py` as the canonical builder (3-layer blocks) and keep `llm/prompts.py` as a thin compatibility wrapper, or record deviation in `DECISIONS.md`.
- `STRUCTURE.md` lists `emotions/engine.py` (pure logic) and does not list `mood_service.py`. Plan uses `emotions/engine.py` for formulas/state transitions and allows a thin orchestration service only if needed; do not place HTTP/DB orchestration inside pure engine.
- `STRUCTURE.md` lists evaluator files `response_mapper.py` and `llm_evaluator.py`. **Deferred for feature 002 MVP unless needed**: `llm_evaluator.py`, `response_mapper.py` (can be folded into `http_json.py` initially) — but keep interface compatible with STRUCTURE. `base.py`, `factory.py`, `jev_client.py`, `http_json.py`, `fallback.py` are the minimum planned set.
- New models MUST be imported from `app/models/__init__.py` (or equivalent import path used by startup) so `Base.metadata.create_all()` creates tables.
- `app/main.py` MUST include the mood router (`api/mood.py`).
- Persona source: feature 001 uses `app/prompts/character_system.txt`. Feature 002 introduces `CharacterProfile.system_prompt`. Choose one canonical source and keep them consistent (decision/implementation note): seed `CharacterProfile.system_prompt` from the existing prompt file or make prompt builder read profile first with file fallback; do not silently diverge.

## Integration Point (chat flow)

**Exact location**: `backend/app/services/chat_service.py`, method
`ChatService._stream_reply_events(self, user_message, reply)`, at the very start
of the method, before loading history / building prompt / calling LLM.

Required flow:
1. Persist user message (already done in `create_user_message` — unchanged, feature 001 invariant).
2. Acquire reply attempt (`start_reply_stream` / `_acquire_reply_attempt`) — unchanged.
3. In `_stream_reply_events`, before prompt assembly:
   - load character profile + mood state (recover from baseline if missing);
   - apply time decay to now (updates `MoodState.updated_at`; does **not** write `EmotionLog`);
   - **idempotency guard**: if `EmotionLog` already contains an applied evaluation record for this `message_id` with `source_type=user_message` (canonical enum per DECISIONS #8), skip evaluation/apply;
   - otherwise call evaluator for the user message, compute effective deltas by ТЗ §3 formulas, apply saturation, persist mood changes, write one `EmotionLog` row per changed axis;
   - on evaluator failure/timeout/invalid result: no mood mutation, no mood-change journal rows, and expose a user-visible non-blocking notice (DECISIONS #5 resolved).
4. Build prompt including current (possibly decayed/updated) mood block.
5. Stream LLM reply (existing behavior).

**Idempotency rule (required)**: one emotion evaluation is applied per one user
message. Retry (`/retry` then reconnect), SSE reconnect, and auto-restart on
reopen MUST NOT apply the evaluation again. Implementation must check for an
existing applied `EmotionLog` entry for the same `message_id` +
`source_type=user_message` before calling evaluator/applying deltas.

**Ordering decision (resolved, DECISIONS #4 / clarification 2026-12-08)**: evaluate/apply mood before answer generation so the reply reflects updated mood. `STRUCTURE.md` flow note must be synced during implementation.

## Phase 0: Research Output

See [research.md](./research.md). Key decisions:
- Decay-then-evaluate ordering; evaluation before prompt assembly (DECISIONS #4, resolved).
- Per-axis journal entries (ТЗ §3).
- Replaceable evaluator protocol; Jev default via HTTP JSON client; failure => neutral result (no change) plus a non-blocking user notice (DECISIONS #5 resolved).
- Minimal `CharacterProfile` + `MoodState` seeded for default character.
- Mood context injected as a separate prompt block (preserves 3-layer rule).

## Phase 1: Design Output

- [data-model.md](./data-model.md): CharacterProfile, MoodState, EmotionLog,
  validation, state transitions.
- [contracts/mood-api.yaml](./contracts/mood-api.yaml): mood state and journal
  read endpoints; error schema.
- [quickstart.md](./quickstart.md): runnable validation scenarios and quality
  commands.

### Post-Design Constitution Check

| Principle / Gate | Status | Notes |
|---|---|---|
| I. Source Priority and Naivety | PASS (with recorded open decisions) | ТЗ formulas copied verbatim; conflicts recorded in DECISIONS (#3, #4, #5, #8, #9 resolved, #7 unit resolved; #6 and #7 values open); no silent guessing. |
| II. Declared Stack and Replaceable Integrations | PASS | Evaluator interface replaceable; httpx isolated; OpenAI SDK unchanged. |
| III. Quality Gates | PASS | Unit+integration failure-path tests planned, including exact formula values and idempotency/no-journal cases; ТЗ §11 mood/log scenario covered. |
| IV. Secrets and Privacy Hygiene | PASS | No secrets in contracts/logs; evaluator key env-only. |
| V. Code Clarity and Traceable Changes | PASS | Small typed modules; English code, Russian user-safe errors; decision log updated. |

**Gate result (post-Phase 1): PASS** — but implementation blocked on DECISIONS #6 and #7 exact defaults (values/rules affect code and tests); #3, #4, #5, #8, #9 and #7 unit resolved.

## Tests (minimum expected)

Unit (`backend/tests/unit/`):
- `test_emotion_formulas.py` — exact numeric cases for `w(c,c0,gamma)` with `c0=0.5` (including boundary `c<=c0`, `c=1` giving `w=1`), plus a test pinning the default `c0`; exact `d_eff=s_i*w*d_i`; saturation for positive/negative `d_eff`; exponential decay `E(t)=B+(E0-B)*e^(-k*Δt)` with `k=ln2/h`; clamping to [0,1].
- `test_emotion_engine.py` — apply deltas per axis, one journal row per changed axis, low-confidence/no-op produces no journal rows, missing axes treated as no change.
- `test_evaluator_mapping.py` — JSON-path/mapping/scale/invalid payload handling (as applicable to selected evaluator subset).
- `test_mood_service.py` — decay-on-read updates state, missing-state recovery to baseline, evaluator failure leaves mood unchanged, **decay does not write journal entries** (failure-notice signal included).

Integration (`backend/tests/integration/`):
- `test_mood_updates_chat.py` — mood updated before reply (per DECISIONS #4) and mood included in prompt context.
- `test_evaluator_failure.py` — evaluator failure/timeout/invalid result => reply still works, mood unchanged, no mood-change journal, non-blocking user notice surfaced.
- `test_mood_api.py` — `GET /api/mood`, `GET /api/mood/journal`.
- `test_mood_idempotency.py` — **retry/reconnect/auto-restart does not apply evaluation twice** (guard by existing `EmotionLog` record for message_id + user source).
- existing `test_chat_persist_before_llm.py`, `test_chat_sse.py` remain green.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| None | — | — |
