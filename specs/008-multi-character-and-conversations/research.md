# Research: Multi-Character, Conversations, and Persona Prompt Block

## Decision 1: Memory/story scope

- **Decision**: Memory facts, conversation summaries, and story events are scoped by `character_id` (shared across all chats of the same character). Messages remain scoped by `conversation_id`.
- **Rationale**: User decision (2026-12-11). Matches product expectation “the character remembers the user” as a character trait; avoids losing memory when starting a new chat with same character. Also simplifies prompt context (character-level memory block).
- **Alternatives considered**: Per-conversation scope (current Feature 003 behavior) — rejected by user because memory/stories should belong to the character. Hybrid by subject_type — rejected as ambiguous and complex.

## Decision 2: Schema migration mechanism

- **Decision**: Use Alembic for versioned migrations. Enable SQLite batch mode for table rebuilds / FK changes.
- **Rationale**: User decision (2026-12-11). Existing DB has real data (`conversation_id="default"` messages, mood/memory/stories/style/news rows) and `create_all()` cannot alter existing tables or add FKs safely.
- **Alternatives considered**: Startup SQL/script migration — workable but error-prone/reinvented. Recreate DB only — rejected because it breaks TZ §11 continuity and loses data.

## Decision 3: Reply prompt composition

- **Decision**: Build reply messages with explicit ordered blocks: (1) persona system prompt (`profile.system_prompt` or seed `character_system.txt` when empty), (2) character meta system block, (3) mood, (4) memory, (5) style, (6) stories slot, (7) news slot, (8) bounded recent history, (9) current user message. Meta block is a separate system message.
- **Rationale**: User decision (2026-12-11). Makes “what is the character’s name/bio/lore” visible and testable; keeps persona instructions separate from factual identity metadata.
- **Alternatives considered**: Merge meta into persona — mixes stable instruction and mutable facts. Require non-empty system_prompt — conflicts with accepted “name only required”.

## Decision 4: Zero-characters state

- **Decision**: System may have zero characters. Deleting last character is allowed. No bootstrap/reply path auto-creates a replacement. UI shows empty state with CTA to create character.
- **Rationale**: User decision (2026-12-11). Consistent with “user can delete Mira” and “no silent recreation”.
- **Alternatives considered**: Forbid deleting last character — safer but restrictive. Auto-create placeholder — recreates unwanted default behavior.

## Decision 5: API shape for character context

- **Decision**: Use resource-nested routes under `/api/characters/{character_id}/...` for character-scoped data and `/api/conversations/{conversation_id}/...` for chat messages/replies. Remove old `/api/chat/*` and old contextless `/api/mood|memory|news|stories|style` routes. Keep `/api/settings` global.
- **Rationale**: Makes character/conversation context explicit, avoids hidden defaults, matches spec. Prevents accidental cross-character data leaks.
- **Alternatives considered**: Keep old routes with optional query/default — preserves backward compat but keeps dangerous default path alive; rejected by spec.

## Decision 6: Conversation deletion/rename

- **Decision**: Include `PATCH /api/conversations/{conversation_id}` (rename/title) and `DELETE /api/conversations/{conversation_id}` (delete chat + messages only). Deleting a conversation does not delete character-level memory/stories/style/mood.
- **Rationale**: Minimal UI-complete chat management; consistent with “chats separate, character data shared by character”.
- **Alternatives considered**: No conversation management endpoints — leaves orphan chats/unusable UI.

## Decision 7: Friend management representation

- **Decision**: Manage friends as nested payload on character create/update (`friends` array) plus persisted `character_friends` rows; expose friends in character GET response. No separate top-level friend CRUD endpoints in v1 unless needed during implementation.
- **Rationale**: Small surface area; friends are part of character identity (TZ §2). Keeps UI simple.
- **Alternatives considered**: Separate `/friends` CRUD endpoints — more flexible but more API/UX work without product need.

## Decision 8: Lore suggestion audit storage

- **Decision**: Store audit in `lore_suggestions` row: `proposed_fields`, `current_fields` (snapshot before apply), `reason`, `status`, `created_at`, `decided_at`, `source_message_id`. Accept applies transactionally and writes snapshot; reject only updates status/time.
- **Rationale**: Minimal schema; satisfies “audit what changed and why” and UI diff/history.
- **Alternatives considered**: Separate `lore_audit_log` table — cleaner for many events but unnecessary for v1.

## Decision 9: SQLite cascade enforcement

- **Decision**: Perform explicit service-level cascade deletes inside a transaction (select/validate owner, delete child rows in dependency order) and also declare ORM/FK `ondelete="CASCADE"` where appropriate. Enable SQLite foreign key pragma on engine connections.
- **Rationale**: SQLite FK enforcement is off by default and `create_all`/existing DB behavior can be inconsistent; explicit deletes make behavior testable and predictable even in tests.
- **Alternatives considered**: Rely only on DB FK cascades — brittle without guaranteed pragma/migration state.

## Decision 10: Default character bootstrap/migration

- **Decision**: Alembic data-aware migration (or migration + one-time bootstrap step) ensures existing `default` character/profile/mood rows and existing `messages` get a `Conversation(id="default", character_id="default")`. Runtime bootstrap no longer force-creates missing default character. A dedicated “ensure character exists” check returns 404 instead.
- **Rationale**: Preserves existing data and meets “Mira remains first user character” while allowing zero-character state.
- **Alternatives considered**: Keep `ensure_default_character()` on every request — conflicts with delete-last-character decision.

## Decision 11: Frontend routing/state

- **Decision**: Keep single-page app (no Vue Router) but add a character selection state (Pinia store) and a “Characters” top-level tab/view in the existing tab shell; chat and character-scoped tabs read selected character/conversation IDs. Rehome RSS source management to the News/character context (remove global default-character assumption from Settings).
- **Rationale**: Minimal change consistent with existing frontend architecture; respects “UI in general design style” without introducing new routing dependency.
- **Alternatives considered**: Add Vue Router/screens — cleaner but larger refactor than needed.

## Decision 12: Settings scope

- **Decision**: `/api/settings` remains global. UI settings tab keeps LLM/evaluator/global app config; character-specific fields (city/country, RSS sources) move to character/news UI.
- **Rationale**: Explicitly decided in spec/DECISIONS.
- **Alternatives considered**: Per-character settings — rejected.
