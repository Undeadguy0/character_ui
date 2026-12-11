# Contract: Characters & Lore Suggestions API

## Characters

### `GET /api/characters`
Returns all characters (ordered by `created_at asc` or `updated_at desc`; decide in implementation, keep stable).

Response `200`:
```json
{
  "items": [
    {
      "id": "uuid",
      "name": "Мира",
      "system_prompt": "...",
      "backstory": "...",
      "lore": "...",
      "city": "Калининград",
      "country": "Россия",
      "friends": [
        {"id":"uuid","name":"Алексей","relationship":"друг","notes":"..."}
      ],
      "created_at": "2026-12-11T10:00:00Z",
      "updated_at": "2026-12-11T10:00:00Z"
    }
  ]
}
```

### `POST /api/characters`
Creates character.

Request:
```json
{
  "name": "Мира",
  "system_prompt": "",
  "backstory": "",
  "lore": "",
  "city": "Калининград",
  "country": "Россия",
  "friends": [{"name":"Алексей","relationship":"друг","notes":""}]
}
```
Rules:
- `name` required, trimmed non-empty.
- other fields optional; omitted => null/empty.
- creates initial mood state and default style profile for character.

Response `201`: `{"character": <Character>}`

### `GET /api/characters/{character_id}`
Response `200`: `{"character": <Character>}`
Response `404`: standard error object.

### `PATCH /api/characters/{character_id}`
Partial update of profile fields/friends.

Request (any subset):
```json
{
  "name": "...",
  "system_prompt": "...",
  "backstory": "...",
  "lore": "...",
  "city": "...",
  "country": "...",
  "friends": [{"id":"...","name":"...","relationship":"...","notes":"..."}]
}
```
Rules:
- `friends` when present replaces full friend list (simple declarative update) OR uses explicit upsert semantics; implementation must document chosen semantics. Recommended: full replace for simplicity.
- no lore auto-apply side effects.

Response `200`: `{"character": <Character>}`

### `DELETE /api/characters/{character_id}`
Deletes character and all related data (conversations/messages/mood/emotion log/memory/summaries/stories/news/style/friends/lore suggestions). Requires UI confirmation; API performs delete.

Response `204` no content.
Response `404` if not found.

## Lore Suggestions

### `POST /api/characters/{character_id}/lore-suggestions`
Explicit user action only. Generates a pending suggestion from profile + recent context.

Request:
```json
{
  "source_message_id": "optional-message-id",
  "focus": "optional short user instruction"
}
```

Response `201`:
```json
{
  "suggestion": {
    "id": "uuid",
    "character_id": "uuid",
    "status": "pending",
    "reason": "почему предложено",
    "proposed_fields": {"lore":"...","city":"...","friends":[...]},
    "current_fields": {"lore":"...","city":"..."},
    "created_at": "...",
    "decided_at": null
  }
}
```

Failure mode: if LLM unavailable, return safe 503/502 error with user-safe message; do not mutate profile.

### `GET /api/characters/{character_id}/lore-suggestions`
Response `200`: `{"items":[<LoreSuggestion>...]}` newest first.

### `POST /api/characters/{character_id}/lore-suggestions/{suggestion_id}/accept`
Applies proposed fields to character/friends transactionally, stores audit snapshot, marks accepted.

Response `200`: `{"suggestion": <LoreSuggestion>, "character": <Character>}`
Conflict `409` if suggestion not pending.

### `POST /api/characters/{character_id}/lore-suggestions/{suggestion_id}/reject`
Marks rejected, no profile changes.

Response `200`: `{"suggestion": <LoreSuggestion>}`

## Errors

Use existing error envelope:
```json
{"error": {"code": "...", "message": "User-safe Russian message"}}
```
