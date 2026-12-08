# Data Model: Basic Chat and Delivery Reliability

## Overview

This feature uses a minimal conversation model compatible with the planned
project structure (`Message` in `backend/app/models/message.py`). It introduces
only the data needed for chat, durability, streaming state, and safe retry.

## Entities

### Conversation

Represents the single chat thread shown in the UI.

| Field | Type | Required | Notes |
|---|---|---|---|
| id | identifier | yes | Single default conversation for MVP. |
| created_at | datetime | yes | Creation timestamp. |
| updated_at | datetime | yes | Updated on new message/reply state change. |

**Relationships**:
- Conversation has many `Message` records (ordered by `created_at`, tie-breaker
  by `id`).

**Validation rules**:
- Exactly one active default conversation is sufficient for this feature.

### Message

A single visible conversation entry.

| Field | Type | Required | Notes |
|---|---|---|---|
| id | identifier | yes | Unique message id; used as retry target. |
| conversation_id | identifier (FK) | yes | References Conversation. |
| role | enum | yes | `user` or `character` (future-compatible with other roles). |
| content | text | yes | Message text. May be empty only while `character` reply is `pending`/not started; user content MUST be non-empty after trim. |
| status | enum | yes | `completed`, `pending`, `failed`. |
| reply_to_message_id | identifier (FK, nullable) | yes for character replies | Links a character reply to the user message it answers. |
| error_code | string (nullable) | no | Stable machine code for failed replies; null otherwise. |
| error_message | string (nullable) | no | User-safe error text; null otherwise. |
| created_at | datetime | yes | Original creation time. |
| updated_at | datetime | yes | Last state/content update. |

**Relationships**:
- Message belongs to one Conversation.
- A user Message may have zero or more reply attempts over time, but at most one
  latest visible reply outcome.

**Validation rules**:
- User message `content` MUST reject empty/whitespace-only input (FR-013).
- User message is persisted with `status=completed` before reply generation
  starts (FR-003).
- Character reply for an in-flight generation is `status=pending`.
- Failed character reply MUST have `status=failed`, user-safe error fields, and
  no partial content exposed as final answer (FR-009, FR-017).
- Completed character reply MUST have non-empty `content` and `status=completed`.

## State Transitions

### User Message

```text
(validated input) -> completed (persisted)
```

No pending/failed state for user messages in this feature.

### Character Reply Attempt

```text
pending -> completed
pending -> failed
failed  -> pending   (manual Retry or automatic restart on reopen)
```

**Transition rules**:
- `pending -> completed`: full reply generated; final content stored; typing
  indicator stops.
- `pending -> failed`: generation/stream interrupted or provider error; partial
  buffered content is discarded (not stored as completed content); error state is
  stored.
- `failed -> pending`: retry creates/marks a new attempt for the same original
  user message; no new user message is created.
- `pending` found on chat reopen (orphaned/interrupted attempt): system
  automatically transitions by starting a new attempt (`pending`) for the same
  user message (FR-018).

## Derived/In-Memory View State (UI)

These are not required persisted fields but are required UI states:

| State | Source | UI behavior |
|---|---|---|
| typing | active `pending` reply attempt | Show "печатает…" indicator. |
| streaming | pending attempt with chunks received | Show incremental text. |
| error | latest reply attempt `failed` | Show error state + Retry; hide partial text. |
| ready | no active attempt | Enable message send. |

## Compatibility Notes

- The `Message` shape is intentionally compatible with future `STRUCTURE.md`
  expansion (`type`, `meta` can be added later without breaking this feature).
- Emotions, memory facts, stories, news cards, and style profiles are out of
  scope and require no schema in this feature.
