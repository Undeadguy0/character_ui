# Data Model: Character Emotion Model

## Overview

Feature 002 adds the emotion layer to the existing chat MVP (feature 001).
It introduces stable character traits, current mood state, and an append-only
emotion journal. It does not change the `Message` table contract.

Normative formulas are in `specs/002-emotion-model/plan.md` (ТЗ §3 verbatim).
Resolved constants: `c0 = 0.5` (DECISIONS #3), half-life unit = hours (DECISIONS #7), `source_type` enum (DECISIONS #8), journal order newest-first (DECISIONS #9). Open: `DECISIONS.md` #6 and exact #7 defaults.

## Entities

### CharacterProfile (stable traits layer)

Represents the manually maintained character identity/trait baseline used by mood
rules and prompt assembly.

| Field | Type | Required | Notes |
|---|---|---|---|
| id | string (PK) | yes | Stable id, e.g. `default`. |
| name | string | yes | Character display name (may be placeholder until product decision). |
| system_prompt | text | yes | Stable persona instructions; canonical source must stay consistent with existing `app/prompts/character_system.txt` (seed/fallback strategy to be pinned in tasks). |
| baseline_joy/sadness/anger/fear/interest/trust | float | yes | `B_i` per axis, each 0..1. |
| sensitivity_joy/sadness/anger/fear/interest/trust | float | yes | `s_i` per axis, >= 0 (default 1.0). |
| decay_half_life_joy/sadness/anger/fear/interest/trust_hours | float | yes | `h_i` per axis, > 0, unit = hours (DECISIONS #7). |
| created_at | datetime (UTC) | yes | |
| updated_at | datetime (UTC) | yes | Manual edits only (future). |

**Validation rules**:
- Baselines MUST be within [0, 1].
- Sensitivities MUST be non-negative.
- Half-life values MUST be > 0.
- Automatic mood updates MUST NOT modify this entity.

### MoodState (current mood layer)

Current emotional state for one character.

| Field | Type | Required | Notes |
|---|---|---|---|
| character_id | string (PK, FK -> character_profiles.id) | yes | One row per character. |
| joy/sadness/anger/fear/interest/trust | float | yes | `E_i` per axis, each 0..1. |
| updated_at | datetime (UTC) | yes | Time of last applied decay/update. |

**Validation rules**:
- All axis values MUST be clamped/stored within [0, 1].
- `updated_at` is the reference for decay (`Δt`).
- Missing row is recoverable by creating state from profile baselines.

**Relationships**:
- CharacterProfile 1-to-1 MoodState.

### EmotionLog (append-only audit)

One record per changed emotion axis for an applied evaluation.

| Field | Type | Required | Notes |
|---|---|---|---|
| id | string (PK) | yes | UUID. |
| character_id | string (FK) | yes | Owner character. |
| message_id | string (FK -> messages.id, nullable) | conditional | Set for user-message source; null for future life-event source. |
| source_type | enum | yes | Canonical values (DECISIONS #8): `user_message`, `character_message`, `life_event`, `news_reaction`, `system`. Feature 002 writes `user_message`; other values are reserved for later features. |
| axis | enum | yes | `joy|anger|sadness|fear|interest|trust`. |
| delta_applied | float | yes | Actual applied delta after confidence weight + sensitivity + saturation. |
| confidence | float | yes | Evaluator confidence 0..1. |
| reason | text | yes | Human-readable cause (e.g. user message excerpt / event summary). |
| evaluator_provider | string | yes | e.g. `jev`, `http_json`, `none`. |
| created_at | datetime (UTC) | yes | Event time. |

**Validation rules**:
- No entry is written when evaluation fails or when effective change is zero/no-op.
- No entry is written for time-based decay (decay changes `MoodState.updated_at/values`, not journal).
- One entry per changed axis per applied evaluation event.
- One evaluation is applied per user message: before applying, check for existing applied log row for same `message_id` + `source_type=user_message` (idempotency guard for retry/reconnect/auto-restart).
- Entries are immutable after insert.

### Message (existing, feature 001)

No schema change required. `Message.id` is referenced by `EmotionLog.message_id`
for user-message-triggered mood changes.

## Derived / Value Objects (non-persisted)

### EmotionEvaluationResult

| Field | Type | Notes |
|---|---|---|
| deltas | map[axis -> float] | Proposed raw deltas `d_i` (may be empty/partial). |
| confidence | float | 0..1. |
| provider | string | Evaluator identity. |
| raw | object/string nullable | Diagnostic payload; MUST NOT contain secrets. |

### EffectiveMoodUpdate

| Field | Type | Notes |
|---|---|---|
| axis | axis | Changed axis. |
| previous_value | float | Before update (after decay). |
| next_value | float | After saturation/clamp. |
| delta_applied | float | `next_value - previous_value`. |

## State Transitions

### MoodState lifecycle

```text
[missing] --bootstrap/recover--> baseline state (updated_at=now)
baseline/current --read/update (decay)--> decayed state (updated_at=now)
decayed --apply evaluation (effective delta != 0)--> updated state + EmotionLog row(s)
decayed --evaluation no-op/failure--> decayed state (no EmotionLog mood-change rows)
```

### Evaluation application (per message)

```text
user message persisted (feature 001, unchanged)
  -> reply stream attempt starts (_stream_reply_events, before prompt assembly)
  -> load profile traits + mood state (recover baseline if missing)
  -> decay mood to now (persist updated_at; NO journal)
  -> if EmotionLog already has applied entry for message_id + user source: skip evaluation/apply
  -> else call evaluator(user_message, context, mood_snapshot)
     -> success: compute effective deltas per axis, apply saturation, persist mood, insert one log row per changed axis
     -> failure/invalid/timeout: no mood mutation, no mood-change log
  -> build prompt including current mood
  -> stream LLM reply (existing flow)
```

Ordering note: resolved (DECISIONS #4 / clarification 2026-12-08) — evaluation/apply happens before answer generation; `STRUCTURE.md` flow note to be synced.

## Invariants

- Mood values always in [0, 1].
- Only `MoodState` and `EmotionLog` change automatically; `CharacterProfile` stable traits do not.
- Evaluator failure leaves mood unchanged and surfaces a non-blocking user notice (DECISIONS #5 resolved).
- Journal entry exists iff an axis value was actually changed by an applied evaluation.
- Time decay never creates journal entries.
- At most one applied evaluation per user message (idempotency guard by message_id + `source_type=user_message`).
- Decay uses elapsed time from stored `updated_at`; negative elapsed time is treated as 0.
