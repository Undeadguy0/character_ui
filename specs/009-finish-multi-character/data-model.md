# Data Model: Finish Multi-Character Mode (009)

This feature does not introduce new tables beyond 008. It completes usage of the 008 model and enforces character-scoped invariants.

## Entities (baseline from 008)

### CharacterProfile (`character_profiles`)
- `id` string PK
- `name` string, required, non-empty after trim
- `system_prompt` text, default ""
- `backstory` text, default ""
- `lore` text, default ""
- `city` text, default ""
- `country` text, default ""
- emotion/style tuning fields (`baseline_*`, `sensitivity_*`, `decay_*`) as existing
- timestamps

**Invariant**: no implicit runtime recreation of a deleted profile.

### Conversation (`conversations`)
- `id` string PK (UUID for new; migrated `"default"` allowed)
- `character_id` FK -> `character_profiles.id` (CASCADE)
- `title` nullable
- timestamps

**Invariant**: belongs to exactly one character.

### Message (`messages`)
- existing fields; `conversation_id` FK -> `conversations.id` (CASCADE)

**Invariant**: message history is scoped by conversation.

### CharacterFriend (`character_friends`)
- `id` string PK
- `character_id` FK -> `character_profiles.id` (CASCADE)
- `name` required
- `relationship` nullable
- `notes` nullable
- timestamps

### Character-scoped state/data
All scoped by `character_id` (CASCADE): `mood_states`, `emotion_log` (via character/mood context as implemented), `memory_facts`, `conversation_summaries`, `story_events`, `news_sources`, `news_items`, `style_profiles`, `style_change_events`, `lore_suggestions`.

**Invariant**: no cross-character reads/writes/deletes. No runtime fallback to a global default character.

### NewsSource / NewsItem (`news_sources`, `news_items`)
- `news_sources.character_id` owner
- `news_items` belong to source (and character ownership via source)

**Invariant**: RSS source management and cached news are per character.

### LoreSuggestion (`lore_suggestions`)
- `id` string PK
- `character_id` FK -> `character_profiles.id` (CASCADE)
- `source_message_id` nullable
- `proposed_fields` JSON (whitelisted fields only)
- `current_fields` JSON snapshot (for audit/diff)
- `reason` text nullable
- `status`: `pending` | `accepted` | `rejected`
- `created_at`, `decided_at` nullable

**Lifecycle**:
- Created only by explicit user request.
- `pending` -> `accepted`: apply whitelisted fields transactionally; set `decided_at`; keep audit snapshot.
- `pending` -> `rejected`: no profile mutation; set `decided_at`.
- Generation failure/no meaningful changes: **no row created**; return clear error/message.

## Validation rules

- Character name: trimmed non-empty.
- Any character/conversation-scoped access: target must exist, else not-found.
- Lore apply: only whitelisted fields; reject unknown fields.
- Deleting character cascades all related rows.
- Deleting last character is allowed (zero characters valid).

## State transitions

```text
LoreSuggestion: (not created) --explicit request + valid proposal--> pending
LoreSuggestion: pending --accept--> accepted (profile/lore updated)
LoreSuggestion: pending --reject--> rejected
LoreSuggestion: (not created) --request fails/no-op--> (not created, error/message returned)
```
