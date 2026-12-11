# Contract: Conversations & Chat API

Replaces `/api/chat/*`.

## Conversations

### `GET /api/characters/{character_id}/conversations`
Response `200`:
```json
{"items":[{"id":"uuid","character_id":"...","title":"...","created_at":"...","updated_at":"..."}]}
```

### `POST /api/characters/{character_id}/conversations`
Creates new chat for character.

Request:
```json
{"title":"optional"}
```
Response `201`: `{"conversation": <Conversation>}`

### `PATCH /api/conversations/{conversation_id}`
Request: `{"title":"..."}`
Response `200`: `{"conversation": <Conversation>}`

### `DELETE /api/conversations/{conversation_id}`
Deletes conversation and its messages only. Character-level data remains.

Response `204`.

## Messages / Chat

### `GET /api/conversations/{conversation_id}/messages`
Response `200`:
```json
{"messages":[<MessageDTO>...]}
```
`MessageDTO` keeps existing fields (`id`, `role`, `content`, `status`, `type`, timestamps, news card fields, error, reply_to_message_id). No secrets.

### `POST /api/conversations/{conversation_id}/messages`
Persists user message before LLM.

Request:
```json
{"content":"..."}
```
Response `201`: `{"message": <MessageDTO>}`
Errors: `400 invalid_message`, `404 conversation_not_found`.

### `GET /api/conversations/{conversation_id}/messages/{message_id}/reply/stream`
SSE response (`text/event-stream`).

Event types unchanged:
- `reply.started` — `data: {"message_id","reply_message_id"}`
- `reply.chunk` — `data: {"message_id","reply_message_id","delta"}`
- `reply.completed` — `data: {"message_id","reply_message_id","content"}`
- `reply.failed` — `data: {"message_id","reply_message_id","error":{code,message}}`
- `mood.updated` (optional, existing behavior) — `data: <MoodState>`
- `evaluation.unavailable` — `data: {"message","reason_code"?}`

Errors before stream start: `404 message_not_found/conversation_not_found`, `409 reply_in_progress/reply_not_retryable` as applicable.

### `POST /api/conversations/{conversation_id}/messages/{message_id}/retry`
Accepts retry of failed reply.

Response `202`:
```json
{
  "message_id":"...",
  "status":"pending",
  "stream_url":"/api/conversations/{conversation_id}/messages/{message_id}/reply/stream"
}
```
Errors: `404/409` same semantics as before.

## Invariants

- User message is persisted before LLM call.
- No cross-conversation message leakage.
- Character mood/memory/style/stories/news resolution uses conversation's `character_id`.
- Fail-safe behavior preserved for evaluator/memory/story/news/style.
