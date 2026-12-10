# Data Model: Character Memory and Prompt Assembly

## Entity: MemoryFact

Purpose: Store one active important fact extracted from conversation, attributable
to the user, the character, or a named friend.

| Field | Type | Required | Notes |
|---|---|---|---|
| `id` | UUID/string | yes | Primary key. |
| `character_id` | string | yes | FK/reference to `character_profiles.id` (default character for MVP). |
| `conversation_id` | string | yes | Conversation scope; default `"default"` (same convention as messages). |
| `subject_type` | enum | yes | `user` \| `character` \| `friend`. |
| `subject_name` | string | yes | Display/identity label (e.g. user name/alias, character name, friend name). |
| `fact_key` | string | yes | Normalized short key for dedupe/update (stable within subject). |
| `content` | text | yes | Current fact text. |
| `importance` | float | yes | 0..1; used for relevance/retention ranking. |
| `confidence` | float | no | 0..1 extractor confidence; optional, not required for prompt use. |
| `source_message_id` | string | no | User message id of the exchange that produced/last confirmed the fact. |
| `is_active` | bool | yes | `true` for active facts. MVP delete may hard-delete; field kept for compatibility with STRUCTURE.md. |
| `created_at` | datetime (UTC) | yes | First stored time. |
| `updated_at` | datetime (UTC) | yes | Last update/confirmation time. |
| `last_seen_at` | datetime (UTC) | yes | Last time fact was extracted/confirmed. |

**Validation rules**
- `subject_type` must be one of `user|character|friend`.
- `subject_name` and `content` must be non-empty after trimming.
- `fact_key` must be normalized non-empty slug/token.
- `importance` and `confidence` (if present) clamped/validated to `[0, 1]`.
- Active uniqueness for dedupe: (`character_id`, `conversation_id`, `subject_type`,
  normalized `subject_name`, `fact_key`) unique among active rows.

**State transitions**
- `created`: new extracted fact with no matching active key.
- `updated`: matching active key exists; update content/importance/source/timestamps.
- `deleted`: user deletes fact via API; fact removed from active memory and prompt
  selection (hard delete in MVP).

## Entity: ConversationSummary

Purpose: Compact summary of past conversation used in prompt context instead of
full raw history.

| Field | Type | Required | Notes |
|---|---|---|---|
| `id` | UUID/string | yes | Primary key. |
| `character_id` | string | yes | Character scope. |
| `conversation_id` | string | yes | Conversation scope; default `"default"`. |
| `summary_text` | text | yes | Compact Russian/neutral text summary of older conversation context. |
| `covered_until_message_id` | string | no | Last message id included in summary coverage. |
| `covered_message_count` | int | yes | Number of messages covered; >= 0. |
| `updated_at` | datetime (UTC) | yes | Last refresh time. |
| `created_at` | datetime (UTC) | yes | Creation time. |

**Validation rules**
- One active summary row per (`character_id`, `conversation_id`) for MVP.
- `summary_text` may be empty only when no past conversation exists; normally non-empty.
- `covered_message_count` >= 0.

**State transitions**
- `absent`: no past conversation summarized.
- `created`: first summary generated.
- `refreshed`: summary regenerated/extended after new completed exchanges.

## Entity: ReplyContext (runtime composition, not persisted)

Purpose: Prompt input assembled for one reply generation.

| Block | Source | Notes |
|---|---|---|
| Stable persona | `CharacterProfile` (`system_prompt`, identity/traits) | Canonical runtime source. |
| Current mood | `MoodState` (+ labels/formatting) | Feature 002; decayed/applied before prompt. |
| Memory | `MemoryFact` relevant selection + `ConversationSummary` | Only relevant facts + compact summary. |
| Stories slot | empty for feature 003 | Reserved for feature 004. |
| News slot | empty for feature 003 | Reserved for feature 005. |
| Recent messages | bounded recent completed messages | Small local window; not full raw history by default. |
| Current user message | current exchange input | The message being answered. |

## Relationships

- `CharacterProfile 1 - N MemoryFact`
- `CharacterProfile 1 - N ConversationSummary` (MVP effectively 1 per conversation)
- `Message (user/character exchange) 1 - N MemoryFact` via `source_message_id` (optional)
- `ConversationSummary` covers messages by conversation scope and `covered_until_message_id`

## Compatibility Notes

- Preserves 3-layer model from `ТЗ.md` §2: stable traits (`CharacterProfile`),
  current mood (`MoodState`), memory (`MemoryFact`, `ConversationSummary`,
  `Message` history).
- `STRUCTURE.md` names `models/memory.py`; implementation places memory models
  there (MemoryFact required by STRUCTURE; ConversationSummary added for TЗ §5
  summary requirement and documented here).
