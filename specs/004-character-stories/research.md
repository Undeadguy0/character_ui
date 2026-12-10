# Research: Character Life Stories (Feature 004)

## Decision 1: Trigger on next user interaction, no background ticks

- **Decision**: Run story-gap detection/generation inside the chat request path
  when a user sends the next message (`ChatService` before prompt assembly), not
  via cron/background scheduler.
- **Rationale**: Directly satisfies ТЗ §6 and FR-001/FR-002. Also matches
  `STRUCTURE.md` note: "Генерацию событий «между разговорами» запускать при
  открытии/возобновлении сессии (по разнице времени), а не cron-воркером".
- **Alternatives considered**:
  - Background worker/cron: rejected (explicitly forbidden by spec; adds infra).
  - Generate only via manual API: rejected (does not satisfy "on next
    interaction" product behavior; manual endpoint is kept as optional debug
    trigger only).

## Decision 2: Gap anchor and "meaningful gap" threshold

- **Decision**: Compute elapsed gap as `now - last_interaction_at`, where
  `last_interaction_at` is the latest persisted user message `created_at` in the
  same default conversation before the current message. If there is no previous
  user message, do not generate backfilled events. Default meaningful-gap
  threshold: **30 minutes** (configurable constant in service). Gaps below
  threshold produce no events.
- **Rationale**: Uses existing persisted data (no new scheduler state required).
  "Previous interaction" aligns with user-facing wording. 30 minutes avoids
  filler for quick consecutive messages but still creates events for real
  absences; value is documented as an assumption/default, not a ТЗ hardcode.
- **Alternatives considered**:
  - Use character/profile `updated_at`: ambiguous semantics.
  - Use last story event time: fails when no stories exist and mixes concerns.
  - Very small threshold (seconds): would create noisy filler (spec edge case).

## Decision 3: Idempotent gap processing (no duplicates)

- **Decision**: Persist `gap_start_at` and `gap_end_at` on each generated
  `StoryEvent` and treat a gap as already processed when a stored event exists
  for the same `character_id` with the same `gap_end_at` (and compatible
  `gap_start_at`). The chat-path generator checks this before calling the LLM.
  Manual `POST /api/stories/generate` uses the same service method and is
  therefore idempotent.
- **Rationale**: Satisfies FR-015 and edge case "triggered twice for same gap".
  Using persisted gap markers is robust across retries/restarts and does not
  rely on in-memory locks.
- **Alternatives considered**:
  - In-memory process lock only: lost on restart / not enough alone.
  - Unique DB constraint on free-text content: wrong uniqueness key.
  - Separate "gap ledger" table: possible, but heavier than needed for MVP.

## Decision 4: LLM JSON generation grounded in traits/timeline/friends

- **Decision**: Generate candidate life events via the existing
  OpenAI-compatible `LLMClient.generate_chat()` (non-streaming) with a dedicated
  prompt template in `llm/prompts.py`. Input context includes: elapsed gap
  window, stable character profile (traits, habits, friends/relationships,
  speech/personality cues), recent timeline entries, and current trust/interest
  signals. Output is strict JSON (`events[]` with `happened_at`, `title/summary`,
  `content`, `participants`, `is_intimate`, `suggested_mood_effect` optional).
  Invalid/unparseable output is treated as generation failure (fail-safe).
- **Rationale**: Reuses declared LLM stack and existing non-streaming pattern
  (memory extraction/summary). Structured JSON makes validation/idempotency/mood
  evaluation deterministic. Grounding fields satisfy FR-004.
- **Alternatives considered**:
  - Free-text generation: harder to validate/store/check.
  - Streaming generation: unnecessary; no user-visible token stream needed.

## Decision 5: Consistency check before storage

- **Decision**: Run a second LLM-assisted consistency check (`generate_chat`)
  over candidate event + existing timeline/traits/friends. Result is JSON:
  `is_consistent`, `contradiction`, `needs_explanation`, `explanation`,
  `safe_to_store`. Storage rules:
  - consistent -> store;
  - contradiction but intentionally explainable and explanation present ->
    store with `contradiction_note`/explanation included in content context;
  - contradiction without explanation, or checker failure/invalid output ->
    do not store (fail-safe).
- **Rationale**: Satisfies FR-005/FR-006 and ТЗ §6. Keeps rule explicit and
  auditable. Fail-safe prevents silent timeline corruption.
- **Alternatives considered**:
  - No check: violates spec.
  - Pure rule-based contradiction detection: too brittle for natural-language
  - Only generation prompt instruction: insufficient guarantee.

## Decision 6: Mood impact uses existing evaluator and mood journal

- **Decision**: For each stored life event, call
  `SafeEmotionEvaluator.evaluate(EvaluationInput(source="life_event", ...))`.
  On success, apply via `MoodService.record_evaluation(...,
  source_type=EmotionSourceType.LIFE_EVENT, message_id=None, reason="Событие:
  <short title>")` so mood journal records life-event cause (FR-007/FR-008).
  On evaluator failure, do not invent mood changes (existing safe behavior) but
  keep the already-validated story entry; log warning. On generation/check
  failure, no event is stored and no mood change is applied.
- **Rationale**: Reuses feature-002 contracts exactly. Separates "valid story
  stored" from "mood evaluation unavailable" (matches US2 scenario 5) while
  still honoring FR-014 for broken/contradictory generation/check failures.
- **Alternatives considered**:
  - Directly mutate mood without evaluator: violates spec dependency on 002.
  - Roll back stored story when evaluator fails: would discard a valid story and
    conflicts with "no invented mood change" being the evaluator-failure path.

## Decision 7: Trust/interest influence disclosure and initiative

- **Decision**: Use current `MoodState.trust` and `MoodState.interest` (0..1,
  feature 002) as control signals:
  - Trust gates disclosure depth in generation/selection: low trust (<0.40)
    allows only non-intimate events; mid trust allows mild personal details;
    high trust (>=0.70) allows intimate/personal stories when available.
  - Interest gates proactive topic-raising instructions in prompt assembly:
    low interest (<0.40) => "do not proactively bring up life stories unless
    asked"; high interest (>=0.70) => "may proactively mention a relevant recent
    life event". 
  The timeline block passed to prompt builder includes a short instruction/header
  with current trust/interest disclosure mode and selected suitable events.
- **Rationale**: Satisfies FR-009/FR-010 using existing emotion axes (ТЗ §3),
  no new model. Thresholds are simple, testable defaults.
- **Alternatives considered**:
  - New trust/interest subsystem: out of scope and conflicts with ТЗ model.
  - Hardcoded random initiative: not tied to interest.

## Decision 8: Timeline prompt selection is bounded

- **Decision**: Inject only a bounded recent/relevant subset into prompt (default
  last 5 events, chronological inside the block) plus disclosure instruction.
  Full timeline remains stored and available via API.
- **Rationale**: Prevents prompt bloat, keeps context relevant, and matches
  feature-003 pattern (bounded context, no full raw history by default).
- **Alternatives considered**:
  - Inject whole timeline: grows unbounded and dilutes prompt.
  - Inject only latest one: loses continuity.

## Decision 9: API shape and news separation

- **Decision**: Add `GET /api/stories` (chronological timeline, fiction only)
  and `POST /api/stories/generate` (optional manual/idempotent trigger for "since
  last interaction" gap; returns generation result). Response items always expose
  `is_fiction=true` and do not include news-source fields.
- **Rationale**: Satisfies FR-013/FR-011 and STRUCTURE.md (`api/stories.py`,
  "GET таймлайн, POST генерация событий \"между разговорами\""). Manual endpoint
  supports quickstart/testing without background workers.
- **Alternatives considered**:
  - GET only: harder to validate generation in isolation.
  - Mixing news and stories endpoint: violates separation rule.

## Decision 10: Failure handling is fail-open and non-corrupting

- **Decision**: Wrap generation/check/evaluation application in service-level
  try/except boundaries. On any failure: log safely, skip storing broken
  candidates, do not mutate mood from failed evaluation, and allow chat reply to
  continue. Chat path uses a bounded timeout for the story step; timeout is
  treated as generation failure.
- **Rationale**: Directly satisfies FR-014/SC-003 and ТЗ §9.
- **Alternatives considered**:
  - Propagate errors to chat endpoint: breaks core chat.
  - Store partial unverified candidates: risks timeline corruption.
