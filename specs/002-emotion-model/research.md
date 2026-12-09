# Research: Character Emotion Model

## Decision 1: Python version and dependency baseline

- **Decision**: Use Python 3.14 as declared in `AGENTS.md` and confirmed in `DECISIONS.md` (2026-12-08).
- **Rationale**: Keeps feature 002 aligned with feature 001 and current project decision; avoids silent downgrade.
- **Alternatives considered**: Python 3.12/3.13 fallback — rejected for now; would be reconsidered only if dependency lock-in fails and recorded in `DECISIONS.md`.

## Decision 2: Integration point in chat flow

- **Decision (resolved, DECISIONS #4 / clarification 2026-12-08)**: Keep feature-001 invariant "persist user message before LLM generation". Perform mood evaluation inside `ChatService._stream_reply_events` at the very start of the method, before loading history/building prompt/calling LLM. Sequence: load profile+mood -> apply decay -> idempotency guard -> (if not already applied) evaluate user message -> apply deltas/write journal -> build prompt including current mood -> stream LLM.
- **Rationale**: Satisfies FR-003/FR-007/FR-010/FR-011 and US1 acceptance 3 (reply reflects updated mood) while keeping evaluation after durable user-message save. Placing it at `_stream_reply_events` start makes the integration point concrete in existing code.
- **Alternatives considered / conflict**: `STRUCTURE.md` describes `evaluate mood` after `persist answer`; resolved in favor of evaluation before reply generation (DECISIONS #4). `STRUCTURE.md` must be synced. Evaluate before persisting user message — rejected because it risks coupling durability to evaluator.

## Decision 3: Decay application

- **Decision**: Apply exponential relaxation `E(t)=B+(E0-B)*e^(-k*Δt)`, `k=ln2/h`, whenever mood is read or updated. No background scheduler/ticks. When handling a new user message, apply decay first, then apply evaluation deltas.
- **Rationale**: Directly matches ТЗ §3 and spec FR-007; deterministic and restart-safe because it uses `updated_at` and current time.
- **Alternatives considered**: Periodic background decay job — rejected by spec/ТЗ ("без фоновых тиков"). Decay only on read — rejected because update would use stale pre-decay values.

## Decision 4: Evaluator contract and failure handling

- **Decision**: Define a replaceable evaluator protocol `evaluate(EvaluationInput) -> EvaluationResult` where result contains per-axis `deltas` and `confidence` (0..1). Default implementation is a Jev HTTP client; a generic HTTP JSON evaluator supports configurable mapping. Any evaluator exception/timeout/invalid payload is handled safely so chat continues (DECISIONS #5 resolved).
- **Rationale**: Matches ТЗ §3 and constitution principle II/III/IV. Keeps provider-specific logic out of chat flow; makes failure paths testable with respx.
- **Alternatives considered**: Hard-code Jev response shape in chat service — rejected (not replaceable). Simple keyword fallback rule — allowed by ТЗ but requires explicit rule definition (DECISIONS #5).
- **Resolved (DECISIONS #5)**: evaluator failure/timeout/invalid result => mood unchanged, no mood-change journal row, and a visible non-blocking user notice; no backup mood rule. Optional opposite-emotion suppression (`α ≈ 0.3`, pairs undefined) is still pending (DECISIONS #6).

## Decision 5: Mood/journal persistence shape

- **Decision**: Store one `MoodState` row per character with explicit columns for the six axes plus `updated_at`; store `EmotionLog` as append-only rows (one row per changed emotion axis per applied evaluation). Store stable traits (`B_i`, `s_i`, `h_i`) in `CharacterProfile`.
- **Rationale**: Matches ТЗ 3-layer model and STRUCTURE.md. Explicit columns keep queries/simple validation clear for MVP; log rows are auditable and map directly to "ось, дельта, причина...".
- **Alternatives considered**: JSON blob for all axes — rejected for weaker validation/query clarity. One log row per evaluation with nested payload — rejected because ТЗ specifies axis/delta per change and spec requires one entry per changed axis.
- **Resolved (DECISIONS #8)**: canonical `source_type` values are `user_message`, `character_message`, `life_event`, `news_reaction`, plus `system` (deviates from STRUCTURE's `message|story|news|system`; STRUCTURE should be updated). **Resolved (DECISIONS #9)**: journal API returns newest-first (reverse chronological) with a result limit.

## Decision 6: Default character bootstrap

- **Decision**: Provide a deterministic default character/profile/mood bootstrap (seed on startup/migration path used by app init) with neutral baseline mood values and stable trait defaults from product config/seed data. Feature 002 does not add character-edit UI.
- **Rationale**: Mood state needs an owning character and baseline traits; ТЗ requires stable traits exist as a layer. Minimal seed unblocks feature 002 without inventing manual-edit UX.
- **Alternatives considered**: Create character manually before using chat — rejected for poor MVP ergonomics. Hard-code mood without profile row — rejected because it breaks the 3-layer model.

## Decision 7: Prompt integration

- **Decision**: Extend prompt assembly to include mood as a separate context block (current axis values and short Russian labels) alongside the existing system persona and history. The builder remains deterministic and pure.
- **Rationale**: Satisfies FR-010 and constitution/ТЗ rule that layers are separate blocks. Keeps prompt assembly testable.
- **Alternatives considered**: Inject mood into system prompt text file — rejected because mood is dynamic state, not stable persona text. Omit mood from prompt — rejected by FR-010.

## Decision 8: API surface

- **Decision**: Add read-only endpoints: `GET /api/mood` (current mood state, after decay) and `GET /api/mood/journal` (recent change entries, newest-first with a bounded limit — DECISIONS #9). No write endpoint in feature 002.
- **Rationale**: Satisfies spec "state available to client interface" while keeping visualization/settings out of scope.
- **Alternatives considered**: Only internal state, no endpoint — rejected by spec. Full CRUD/settings endpoints — rejected (out of scope; feature 007/010).

## Decision 9: Concurrency / duplicate evaluation

- **Decision**: One emotion evaluation is applied per one user message. Reuse existing chat in-flight reply guard and add an idempotency guard: before evaluating/applying, check `EmotionLog` for an existing applied entry for the same `message_id` and `source_type=user_message` (DECISIONS #8). Retry, SSE reconnect, and auto-restart on reopen MUST NOT apply evaluation again.
- **Rationale**: Prevents double mood shifts when reply is retried/reconnected; aligns with feature 001 retry semantics and ТЗ "одно сообщение пользователя -> одна оценка эффекта".
- **Alternatives considered**: Re-evaluate on every retry — rejected (would amplify mood changes on transport failures). Global mood mutex — unnecessary for single-user MVP.

## Decision 10: Structure alignment with existing code / STRUCTURE.md

- **Decision**: Follow `STRUCTURE.md` for new emotion modules (`emotions/engine.py`, `emotions/formulas.py`, `emotions/types.py`, `evaluator/*`, `api/mood.py`, models/schemas names). Keep feature-001 `llm/prompts.py` working; prefer introducing `services/prompt_builder.py` as canonical 3-layer builder with compatibility wrapper rather than duplicating prompt logic. Do not add `mood_service.py` unless needed; if added, it is thin orchestration and engine remains pure.
- **Rationale**: Minimizes churn while converging to STRUCTURE.md.
- **Open**: canonical persona source (`CharacterProfile.system_prompt` vs `app/prompts/character_system.txt`) and prompt-builder file location need implementation-time confirmation (record in tasks/DECISIONS if deviation remains).

## Open planning decisions (block implementation)

See `DECISIONS.md` #6 plus exact defaults in #7: opposite-emotion suppression `α`/pairs and `γ`/`B_i`/`s_i`/`h_i` values. (#3 `c0=0.5`, #4 evaluation order, #5 evaluator-failure behavior, #7 `h_i` unit=hours, #8 `source_type` enum, #9 journal order resolved.) These affect formulas/constants, behavior, and tests.
