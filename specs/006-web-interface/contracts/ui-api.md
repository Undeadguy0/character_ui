# UI API Contracts (Feature 006)

Project-relative references: `backend/app/api/*`, `backend/app/schemas/*`, `specs/006-web-interface/data-model.md`.

## General

- JSON responses use existing `ErrorResponse` envelope for errors: `{ "error": { "code": "...", "message": "..." } }`.
- Secrets are never returned in any response. Settings secret fields are write-only inputs.
- Timestamps are ISO-8601 UTC.

## Chat (existing, reused)

### POST `/api/chat/messages`
- Request: `{ "content": "string" }`
- 201: `MessageResponse` (`message.role=user`, `status=completed`)
- 400: `invalid_message`

### GET `/api/chat/messages`
- 200: `{ "messages": Message[] }` chronological.

### GET `/api/chat/messages/{message_id}/reply/stream` (SSE)
- Events:
  - `reply_started` `{ message_id, reply_message_id }`
  - `reply_chunk` `{ message_id, reply_message_id, delta }`
  - `reply_completed` `{ message_id, reply_message_id, content }`
  - `reply_failed` `{ message_id, reply_message_id, error }`
  - `evaluation_unavailable` `{ message, reason_code? }` (non-blocking)
- Errors before stream: 404 `message_not_found`, 409 `reply_conflict`.

### POST `/api/chat/messages/{message_id}/retry`
- 202: `{ "message_id", "status": "pending", "stream_url": "/api/chat/messages/{message_id}/reply/stream" }`
- 404/409/400 as existing.

### Chat message extension (planned for news cards)
- `Message.type`/timeline item may include `news_card` for real news cards in chat (TZ §10): includes `source_name`, `original_url`, `title/summary/content`, `is_fiction=false`.
- Fictional story content is not represented as `news_card`; it is labeled fiction.

## Mood (existing)

### GET `/api/mood`
- 200: `{ "mood": { "character_id", "values": {joy,anger,sadness,fear,interest,trust}, "updated_at" } }`

### GET `/api/mood/journal?limit=50`
- 200: `{ "items": EmotionLogEntry[] }` newest first.
- 400: `invalid_limit`.

## Memory (existing)

### GET `/api/memory?limit=100`
- 200: `{ "items": MemoryFact[] }`

### DELETE `/api/memory/{fact_id}`
- 204 no content.
- 404 `memory_fact_not_found`.

## News (existing)

### GET `/api/news?limit=20`
- 200: `{ "items": NewsItem[] }` (real news only, each has `original_url`).

### POST `/api/news/refresh`
- Body optional: `{ "source_id"?: string }`
- 200: refresh status (per-source statuses/errors; no secrets).

### GET/POST/PATCH/DELETE `/api/news/sources...`
- Existing source management used by Settings/News UI.
- DELETE returns 204.

## Stories (existing)

### GET `/api/stories?limit=50`
- 200: `{ "items": StoryEvent[] }` where `is_fiction=true`.

### POST `/api/stories/generate`
- 200: generation result (created/skipped/items). UI may trigger on session resume when needed.

## Style (existing)

### GET `/api/style`
- 200: style profile with parameter values/min/max/default and override maps.

### GET `/api/style/history?limit=50&offset=0`
- 200: `{ "items": StyleChangeEvent[], "total": number }`.

### POST `/api/style/feedback`
- Request: `{ "message_id": "string", "value": "up"|"down" }`
- 200: `{ accepted, message_id, value, applied_changes[], profile }`
- 404 `message_not_found`; 422 `invalid_feedback_value`.

### POST `/api/style/requests`
- Request: `{ "text": "string" }`
- 200: applied/no-op result (used when explicit style request is entered).

### POST `/api/style/reset`
- 200: reset result and defaulted profile.

## Settings (planned addition)

### GET `/api/settings`
- 200:
```json
{
  "llm": {
    "provider_kind": "openai_compatible",
    "base_url": "https://...",
    "model": "...",
    "api_key_configured": true
  },
  "evaluator": {
    "provider_kind": "jev",
    "display_name": "Jev",
    "enabled": true,
    "api_key_configured": false
  },
  "ui": {
    "secrets_write_only": true
  },
  "updated_at": "2026-12-11T00:00:00Z"
}
```
- No secret values.

### PUT `/api/settings`
- Request (non-secret fields + optional write-only secret replacement):
```json
{
  "llm": {
    "provider_kind": "openai_compatible",
    "base_url": "https://...",
    "model": "...",
    "api_key": "write-only-optional"
  },
  "evaluator": {
    "provider_kind": "http_json",
    "display_name": "My evaluator",
    "enabled": true,
    "api_key": "write-only-optional"
  }
}
```
- Rules:
  - `api_key` fields are optional; when omitted/null/empty string, stored secret is unchanged.
  - When provided, value is accepted for server-side secret configuration and never returned.
  - Response is same shape as GET (configured booleans only).
- 422 validation error for invalid non-secret fields.

### POST `/api/settings/evaluator/test` (optional, if evaluator config UI supports it)
- Runs a safe evaluator test using server-side config.
- Response includes normalized result status/confidence/deltas and user-safe error; never includes raw secret or secret-bearing headers.
