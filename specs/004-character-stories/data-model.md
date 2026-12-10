# Data Model: Character Life Stories (Feature 004)

## Overview

Feature 004 adds a fictional life-story timeline for the default character.
Stories are stored separately from news and conversation messages, can influence
mood through the existing emotion pipeline, and are injected into the reserved
prompt slot from feature 003.

The design preserves the ТЗ three-layer model:
- **Stable traits**: `CharacterProfile` (existing, read-only here).
- **Current mood**: `MoodState` + `EmotionLog` (existing; updated by life-event
  evaluation).
- **Memory**: `Message`, `MemoryFact`, `ConversationSummary` (existing) plus
  `StoryEvent` timeline (new, this feature).

## Entities

### 1. StoryEvent (NEW, table `story_events`)

A fictional off-screen life event in the character timeline.

| Field | Type | Required | Constraints / Notes |
|---|---|---:|---|
| `id` | string (UUID) | yes | PK |
| `character_id` | string | yes | FK to `character_profiles.id`, indexed |
| `conversation_id` | string | yes | default `"default"`; scope for gap anchor |
| `happened_at` | datetime (UTC) | yes | event time/period anchor; indexed |
| `gap_start_at` | datetime (UTC) | yes | processed gap start (last interaction anchor) |
| `gap_end_at` | datetime (UTC) | yes | processed gap end (current interaction time); used for idempotency |
| `title` | string (short) | yes | short human-readable summary |
| `content` | text | yes | story text; may include in-story contradiction explanation |
| `is_fiction` | bool | yes | always `true` for this table |
| `participants` | JSON/text list | no | friend names/subjects mentioned; grounded in profile relationships |
| `mood_effect_summary` | JSON/text | no | optional summary of applied/considered mood effect |
| `contradiction_note` | text | no | explicit explanation when an intentional contradiction is included |
| `is_intimate` | bool | yes | default `false`; used by trust-based disclosure rules |
| `source_kind` | string/enum | yes | fixed `"generated_gap_event"` (MVP) |
| `created_at` | datetime (UTC) | yes | record creation time |

**Indexes / uniqueness (logical):**
- Index: (`character_id`, `happened_at`)
- Index: (`character_id`, `created_at`)
- Idempotency guard (service-level, optionally DB-level): no second event set for
  same (`character_id`, `conversation_id`, `gap_end_at`) when already processed.
  Implementation may use a dedupe key/hash; DB unique constraint is acceptable if
  added carefully.

**Validation rules:**
- `is_fiction` MUST be `true`.
- `content` MUST be non-empty.
- `happened_at` MUST fall within or be plausibly associated with
  `[gap_start_at, gap_end_at]`.
- `gap_end_at` MUST be >= `gap_start_at`.
- If `contradiction_note` is present, content MUST remain internally
  understandable (explanation is explicit).
- Events that fail contradiction check without explanation MUST NOT be inserted.

### 2. CharacterProfile (EXISTING, reused)

Source of stable traits and relationships used to ground story generation.

Relevant fields used:
- `system_prompt` / persona description (canonical runtime persona)
- traits/habits/biography fields present in profile
- friends/relationships data (as represented by profile model)
- baseline mood/sensitivity/decay settings (not modified by feature 004)

### 3. MoodState (EXISTING, reused)

Current mood vector (`joy, anger, sadness, fear, interest, trust`).
- `interest` informs proactive life-topic initiation.
- `trust` informs how personal/intimate story disclosure can be.

Feature 004 reads state and may update it only through the existing mood apply
path when a life-event evaluation succeeds.

### 4. EmotionLog (EXISTING, reused)

Append-only mood journal. Life-event mood changes are recorded as:

| Field | Value for life-event mood change |
|---|---|
| `character_id` | current character |
| `message_id` | `NULL` (no user message caused it) |
| `source_type` | `life_event` |
| `axis` | changed axis |
| `delta_applied` | applied delta |
| `confidence` | evaluator confidence |
| `reason` | human-readable reason identifying the life event (e.g. "Событие: ...") |
| `evaluator_provider` | evaluator provider |
| `created_at` | application time |

No journal row is written when evaluator fails or when no mood change is
applied.

### 5. Message (EXISTING, reused)

Used as gap anchor and chat context. No schema change required.
- Latest previous user message `created_at` in default conversation defines
  `gap_start_at` candidate.
- Current interaction time defines `gap_end_at`.

## Relationships

```text
CharacterProfile (1) ──< (many) StoryEvent
CharacterProfile (1) ──< (many) EmotionLog
CharacterProfile (1) ──< (many) Message
CharacterProfile (1) ──< (many) MemoryFact / ConversationSummary (existing)

StoryEvent (1 life event) ──< (0..many) EmotionLog rows
  (linked semantically by reason/time/source_type; no FK required in MVP)
```

## State / Lifecycle

### Story generation lifecycle (per next interaction)

```text
[no previous interaction] -> skip generation

[previous interaction exists]
  -> compute gap (start=last user message, end=now)
  -> gap < threshold? skip
  -> gap already processed? skip (idempotent)
  -> build generation context (traits + timeline + friends + trust/interest)
  -> LLM generate candidates
      -> failure/invalid/timeout: log, skip, continue chat
  -> for each candidate: consistency check
      -> contradiction w/o explanation OR checker failure: reject candidate
      -> contradiction w/ explanation: mark explained
      -> consistent: accept
  -> persist accepted candidates as StoryEvent(is_fiction=true)
  -> for each persisted event: evaluate mood (source=life_event)
      -> evaluator failure: no mood change, keep event
      -> success: record_evaluation(source_type=life_event) + journal rows
  -> load recent timeline for prompt/API
```

### Failure safety invariants

- Generation failure: no new `StoryEvent`, no mood change.
- Consistency check failure/invalid: candidate not stored.
- Evaluator failure for a valid stored event: event remains stored; no invented
  mood change; no life-event journal rows for that failed evaluation.
- Chat reply path continues in all failure cases (fail-open).

## Prompt Context Composition (feature 003 slot)

`build_reply_messages(..., stories=...)` receives selected timeline entries
(rendered as short lines) for the existing stories block.

Suggested rendered entry fields:
- date/time label
- short title/content
- fiction marker label (e.g. `[вымысел]`)
- optional note when story is intimate-shareable context (internal instruction,
  not user UI)

The block remains separate from the news block and may be empty.
