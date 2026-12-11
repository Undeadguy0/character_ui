# Contract: Character-Scoped Data APIs

Replaces contextless `/api/mood*`, `/api/memory*`, `/api/news*`, `/api/stories*`, `/api/style*`. `/api/settings` remains global and unchanged except unrelated refactors.

All routes below are scoped by `character_id`. Where a resource also needs conversation context (memory reads/writes), the service uses character scope per spec decision; no conversation_id is required in v1.

## Mood

### `GET /api/characters/{character_id}/mood`
Returns current mood (decayed/applied per existing rules).

### `GET /api/characters/{character_id}/mood/journal?limit=50`
Returns journal entries newest first.

## Memory

### `GET /api/characters/{character_id}/memory/facts?limit=100`
Returns active character-scope facts.

### `DELETE /api/characters/{character_id}/memory/facts/{fact_id}`
Deletes fact. `204` on success, `404` if missing.

## Stories

### `GET /api/characters/{character_id}/stories?limit=20`
Returns character timeline (fictional, character-scope).

### `POST /api/characters/{character_id}/stories/generate`
Triggers generation for character gap/context as currently designed.

## News

### `GET /api/characters/{character_id}/news/sources`
### `POST /api/characters/{character_id}/news/sources`
### `PATCH /api/characters/{character_id}/news/sources/{source_id}`
### `DELETE /api/characters/{character_id}/news/sources/{source_id}`
### `GET /api/characters/{character_id}/news?limit=...`
### `POST /api/characters/{character_id}/news/refresh`

News remains real RSS data; `is_fiction` never true for news items/cards.

## Style

### `GET /api/characters/{character_id}/style`
### `GET /api/characters/{character_id}/style/history?limit=...`
### `POST /api/characters/{character_id}/style/feedback`
### `POST /api/characters/{character_id}/style/requests`
### `POST /api/characters/{character_id}/style/reset`

Style remains per-character and bounded; B_i unchanged.

## Global Settings (unchanged)

### `GET /api/settings`
### `PUT /api/settings`
### `POST /api/settings/evaluator/test`
### `POST /api/settings/secrets`

No per-character settings.
