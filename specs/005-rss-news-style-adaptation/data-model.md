# Data Model: RSS News and Style Adaptation

## Overview

Feature 005 adds real-news ingestion/cache and bounded style adaptation. It reuses existing entities:
- `CharacterProfile` (location `city/country`, baseline/sensitivity/half-life identity)
- `Message` (feedback target; chat remains source of truth)
- `StoryEvent` (fictional timeline; must remain separate from news)
- prompt assembly contract from feature 003 (`build_reply_messages` blocks/slots)

No existing table is redefined. New tables are additive.

## Entity: NewsSource

Purpose: configured real-news feed for the character's city/country.

| Field | Type | Required | Notes |
|---|---|---|---|
| `id` | string (UUID) | yes | PK |
| `character_id` | string | yes | FK to `character_profiles.id`, indexed |
| `name` | string | yes | Human-readable source name (e.g. "Клопс") |
| `feed_url` | string | yes | RSS/Atom URL (https) |
| `scope` | string | yes | `city` or `country` (matches character location scope) |
| `enabled` | bool | yes | default true |
| `last_fetched_at` | datetime(tz) | no | Last refresh attempt time |
| `last_success_at` | datetime(tz) | no | Last successful fetch/parse time |
| `last_error` | text | no | User-safe error summary (no secrets) |
| `created_at` | datetime(tz) | yes | |
| `updated_at` | datetime(tz) | yes | |

Validation rules:
- `feed_url` must be non-empty and use http/https scheme.
- `scope` in allowed set.
- Unique per character+feed_url (or character+name+feed_url) to avoid accidental duplicates.

State:
- `enabled=true/false`.
- fetch status is derived from timestamps/error (`never_fetched`, `ok`, `error`).

## Entity: NewsItem

Purpose: normalized cached real-news item.

| Field | Type | Required | Notes |
|---|---|---|---|
| `id` | string (UUID) | yes | PK |
| `source_id` | string | yes | FK to `news_sources.id`, indexed |
| `character_id` | string | yes | FK to `character_profiles.id`, indexed |
| `external_id` | string | no | GUID/id from feed when present |
| `title` | string | yes | Normalized title |
| `summary` | text | no | Normalized plain-text summary/description |
| `original_url` | string | yes | Direct link to original source |
| `published_at` | datetime(tz) | no | Source publication time |
| `fetched_at` | datetime(tz) | yes | When item was fetched |
| `content_hash` | string | yes | Hash for dedupe/fallback identity |
| `created_at` | datetime(tz) | yes | |

Validation rules:
- `original_url` required and valid http/https URL; items without link are not stored as discussable news.
- `title` non-empty after normalization.
- Dedupe uniqueness: (`source_id`, `original_url`) and/or (`source_id`, `content_hash`).

Relationships:
- `NewsSource 1 -> many NewsItem`.

Separation invariant:
- `NewsItem` has no `is_fiction` story semantics and is never written/read by story services.
- Stories remain only in `StoryEvent`.

## Entity: StyleProfile

Purpose: current adaptive communication style for one character.

| Field | Type | Required | Notes |
|---|---|---|---|
| `id` | string (UUID) | yes | PK |
| `character_id` | string | yes | FK to `character_profiles.id`, unique/indexed |
| `initiative` | int/float | yes | Current value (corridor-bounded) |
| `verbosity` | int/float | yes | Response length |
| `formality` | int/float | yes | |
| `humor` | int/float | yes | |
| `topic_focus` | int/float | yes | Topic importance |
| `initiative_min/max` | int/float | yes | Corridor bounds |
| `verbosity_min/max` | int/float | yes | |
| `formality_min/max` | int/float | yes | |
| `humor_min/max` | int/float | yes | |
| `topic_focus_min/max` | int/float | yes | |
| `sensitivity_overrides` | JSON | no | Optional per-axis s_i adjustments, bounded; null/empty = defaults |
| `half_life_overrides` | JSON | no | Optional per-axis h_i adjustments, bounded; hours |
| `sensitivity_min/max` | JSON | no | Allowed bounds for s_i adjustments |
| `half_life_min/max` | JSON | no | Allowed bounds for h_i adjustments |
| `created_at` | datetime(tz) | yes | |
| `updated_at` | datetime(tz) | yes | |

Validation/invariants:
- For every style parameter: `min <= current <= max`.
- Reset returns current values to defaults and clears s_i/h_i overrides.
- `B_i` is not stored here and not mutated by adaptation.
- s_i/h_i overrides may be applied only within configured limits.

## Entity: StyleChangeEvent

Purpose: auditable history of style adaptation.

| Field | Type | Required | Notes |
|---|---|---|---|
| `id` | string (UUID) | yes | PK |
| `character_id` | string | yes | FK/index |
| `created_at` | datetime(tz) | yes | Event time |
| `trigger` | string | yes | `feedback_positive`, `feedback_negative`, `explicit_request`, `reset`, `system_rule` |
| `reason` | text | yes | Human-readable reason / request text summary |
| `message_id` | string | no | FK-like ref to `messages.id` for feedback |
| `parameter` | string | yes | `initiative`/`verbosity`/`formality`/`humor`/`topic_focus`/`s_i.*`/`h_i.*`/`*` (reset) |
| `old_value` | JSON/text | no | Previous value |
| `new_value` | JSON/text | no | New value |
| `applied` | bool | yes | false when blocked by corridor/invalid request |
| `meta` | JSON | no | Optional structured details (delta, corridor, request idempotency key) |

Validation rules:
- Every applied adaptation creates a row.
- Blocked/no-op requests may create a row with `applied=false` and reason (recommended for transparency) or be rejected with explicit error; API contract defines behavior.
- History ordered newest-first for UI review.

## Entity: ResponseFeedback (logical)

Purpose: user reaction to a character message.

| Field | Type | Required | Notes |
|---|---|---|---|
| `message_id` | string | yes | Target character message |
| `value` | enum | yes | `up` or `down` |
| `created_at` | datetime(tz) | yes | |
| `idempotency` | string | no | Optional key to avoid double-apply on retries |

Persistence note:
- Can be represented as `StyleChangeEvent` trigger metadata for MVP; a dedicated table is optional if needed later. Contract still exposes feedback action.

## Prompt Context Mapping

| Prompt block | Source | Notes |
|---|---|---|
| Persona | `CharacterProfile.system_prompt` (canonical, feature 003) | Unchanged |
| Current mood | `mood_states` / `MoodService` | Unchanged |
| Memory | `MemoryFact` + summary (feature 003) | Unchanged |
| Stories slot | `StoryEvent` via `StoryService` (feature 004) | Fiction only, unchanged |
| Style block (new) | `StyleProfile` | Bounded adaptive behavior; no B_i mutation |
| News slot | `NewsItem` from enabled `NewsSource`s | Real news only, links retained |

## State Transitions

### News refresh
`idle` -> `fetching(source)` -> `ok|error` per source.
- On success: update source timestamps, upsert normalized items.
- On error: keep existing items, set `last_error`, do not affect chat.

### Style feedback/request
`current profile` -> `compute delta` -> `clamp by corridor` -> `persist profile + event`.
- If already at bound: no value change; record explicit no-op/rejected outcome.

### Reset
`adapted profile` -> `defaults restored` -> `reset event recorded`.

## Migration/Compatibility Notes

- Additive tables only; existing feature 001-004 flows remain intact.
- `build_reply_messages` gains optional args; defaults preserve old behavior.
- Existing tests that don't pass news/style remain valid.
