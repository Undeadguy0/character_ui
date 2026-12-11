# Data Model: Multi-Character, Conversations, and Persona Prompt Block

## Overview

Feature 008 introduces explicit character and conversation entities, character-scoped memory/story data, and lore suggestion audit records. Existing single-default data is preserved by Alembic migration.

## Entities

### CharacterProfile (existing, extended)

Represents stable character identity/traits.

| Field | Type | Null | Notes |
|---|---|---:|---|
| id | string(64) PK | no | UUID string for new characters; migrated default keeps `"default"` |
| name | string(128) | no | Required display name |
| system_prompt | text | no | Persona instructions; empty string means “use seed `character_system.txt`” at prompt-build time |
| backstory | text | yes | Short biography; default empty/null |
| lore | text | yes | World/lore/behavior notes; default empty/null |
| city | string(128) | yes | Character city |
| country | string(128) | yes | Character country |
| baseline_* (6 axes) | float | no | Existing B_i, unchanged semantics |
| sensitivity_* (6 axes) | float | no | Existing s_i |
| decay_half_life_*_hours (6 axes) | float | no | Existing h_i |
| created_at | datetime(tz) | no | |
| updated_at | datetime(tz) | no | |

**Relationships**: has many Conversations, CharacterFriends, MoodState (1:1), MemoryFacts, ConversationSummary (1:1 target), StoryEvents, NewsSources/NewsItems, StyleProfile (1:1), StyleChangeEvents, EmotionLog rows, LoreSuggestions.

**Validation**:
- `name` trimmed, non-empty.
- `system_prompt` may be empty string.
- New text fields may be empty/null.

### Conversation (new)

Represents one chat thread belonging to a character.

| Field | Type | Null | Notes |
|---|---|---:|---|
| id | string(64) PK | no | UUID string for new chats; migrated default chat keeps `"default"` |
| character_id | string(64) FK -> character_profiles.id | no | Owner character |
| title | string(256) | yes | Optional; may be derived from first user message |
| created_at | datetime(tz) | no | |
| updated_at | datetime(tz) | no | Updated on new message |

**Relationships**: belongs to CharacterProfile; has many Messages.

**Validation**:
- Character must exist.
- Deleting character cascades to conversations/messages.

### Message (existing, adjusted)

| Field | Type | Null | Notes |
|---|---|---:|---|
| id | string(36) PK | no | Existing |
| conversation_id | string(64) FK -> conversations.id | no | Was free string default `"default"` |
| role | enum | no | user/character |
| content | text | no | |
| status | enum | no | completed/pending/failed |
| message_type | enum | no | message/news_card |
| reply_to_message_id | string(36) FK -> messages.id | yes | Existing |
| error_code/message/source_name/original_url/title/summary/is_fiction | existing | yes | Existing news card/error fields |
| created_at/updated_at | datetime(tz) | no | Existing |

**Validation**:
- Conversation must belong to selected character for character-scoped operations.
- Retry/stream operate within same conversation.

### CharacterFriend (new)

Structured friend/relationship record for persona/meta and memory attribution.

| Field | Type | Null | Notes |
|---|---|---:|---|
| id | string(36) PK | no | UUID string |
| character_id | string(64) FK -> character_profiles.id | no | Owner |
| name | string(128) | no | Friend name |
| relationship | string(128) | yes | e.g. “друг”, “коллега” |
| notes | text | yes | Freeform details |
| created_at | datetime(tz) | no | |
| updated_at | datetime(tz) | no | |

**Validation**:
- `name` trimmed non-empty.
- Unique constraint recommended: (`character_id`, normalized_name) to avoid accidental duplicates (case-insensitive handling in service).

### LoreSuggestion (new)

Pending/applied/rejected lore update proposal.

| Field | Type | Null | Notes |
|---|---|---:|---|
| id | string(36) PK | no | UUID string |
| character_id | string(64) FK -> character_profiles.id | no | Target character |
| source_message_id | string(36) FK -> messages.id | yes | Optional trigger message |
| proposed_fields | JSON | no | Proposed patch (profile fields and/or friends ops) |
| current_fields | JSON | yes | Snapshot before accept |
| reason | text | yes | Why suggestion was generated |
| status | string/enum | no | `pending` / `accepted` / `rejected` |
| created_at | datetime(tz) | no | |
| decided_at | datetime(tz) | yes | Set on accept/reject |
| applied_by | string(32) | yes | `user` for accepted/rejected decisions |

**Validation**:
- Only pending suggestions can be accepted/rejected.
- Accept applies only whitelisted fields (`backstory`, `lore`, `city`, `country`, `system_prompt` only if explicitly included, friend upserts/removals as structured ops) and writes audit snapshot.
- No secrets.

### MemoryFact (existing, scope changed)

| Change | Before | After |
|---|---|---|
| scope | `(character_id, conversation_id)` | `(character_id)` |
| unique active dedupe | includes `conversation_id` | `character_id + subject_type + subject_name + fact_key` (active only) |
| conversation_id column | non-null default `"default"` | removed or nullable unused; migration moves to character scope |

**Rationale**: user decision “memory per character”.

### ConversationSummary (existing, scope changed)

| Change | Before | After |
|---|---|---|
| scope | one per character+conversation | one per character |
| uniqueness | `(character_id, conversation_id)` | `(character_id)` |
| conversation_id column | non-null default `"default"` | removed or nullable unused |

### StoryEvent (existing, scope aligned)

| Change | Before | After |
|---|---|---|
| scope | `character_id` + `conversation_id` | `character_id` primary scope |
| conversation_id | stored default `"default"` | nullable/unused or removed; prompt/list uses character_id |

Stories are life events of the character and are shared across their chats.

### MoodState / EmotionLog / StyleProfile / StyleChangeEvent / NewsSource / NewsItem

No semantic scope change (already character-scoped) except explicit cascade/FK integrity and API context.

- `EmotionLog.message_id` may reference a message deleted by cascade; define FK as `SET NULL` or delete logs by explicit cascade before messages. Preferred: explicit cascade in service transaction for predictability.
- News/style rows remain character-owned.

### AppSettings (existing, unchanged)

Global single-row settings. Not per-character.

## State Transitions

### LoreSuggestion.status

```text
pending -> accepted
pending -> rejected
```

No other transitions. Accepted/rejected are terminal.

### Character/Conversation lifecycle

```text
Character: created -> active (implicit) -> deleted (hard delete + cascade)
Conversation: created -> active (implicit) -> deleted (hard delete messages)
```

No soft-delete in v1.

## Migration Plan (Alembic)

1. **Revision 008a (schema):**
   - create `conversations`, `character_friends`, `lore_suggestions`;
   - add `character_profiles.backstory/lore/city/country`;
   - rebuild `messages` to add FK `conversation_id -> conversations.id` (SQLite batch);
   - rebuild `memory_facts` / `conversation_summaries` for character-scope uniqueness and conversation_id removal/nullability;
   - rebuild `story_events` to remove conversation-scope dependency (or make nullable);
   - ensure FKs/indexes/cascades as supported.

2. **Revision 008b (data):**
   - ensure default character exists only as migration of existing default data;
   - insert `conversations` row for id=`default`, character_id=`default` when missing;
   - if messages exist with `conversation_id='default'` and no default character, preserve by creating minimum default profile/conversation only for migration consistency (data-preserving path); do not create defaults on normal runtime after migration.

3. **Runtime:**
   - remove `ensure_default_character()` call from normal reply path/startup behavior that recreates deleted defaults;
   - if no characters exist, APIs return normal empty/not-found responses and UI shows empty state.

## Cascade Delete Order (service-level, transactional)

For character delete:
1. lore_suggestions
2. style_change_events
3. style_profiles
4. news_items
5. news_sources
6. story_events
7. emotion_log
8. memory_facts
9. conversation_summaries
10. messages (by character conversations)
11. conversations
12. mood_states
13. character_friends
14. character_profiles

For conversation delete:
1. messages in conversation
2. conversation row
(Do not delete character-level memory/stories/mood/style/news.)

## Indexes / Constraints

- `conversations.character_id` index.
- `character_friends.character_id` index (+ optional unique normalized name).
- `lore_suggestions.character_id`, `status`, `created_at` index.
- `memory_facts` unique active `(character_id, subject_type, subject_name, fact_key)`.
- `conversation_summaries` unique `(character_id)`.
- Existing `story_events` character/time indexes retained.
