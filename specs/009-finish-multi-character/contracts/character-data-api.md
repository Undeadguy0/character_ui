# Contract: Character-Scoped Data APIs (009)

Replaces old contextless routes (`/api/mood*`, `/api/memory*`, `/api/news*`, `/api/stories*`, `/api/style*`). No runtime fallback to `default`. `/api/settings` remains global.

## Common rules

- All routes require existing `character_id`; missing character => `404` (`{"detail":"Character not found"}` or equivalent).
- Data is isolated by character.
- No implicit character creation.
- Memory/mood/style/stories/news are shared across chats of the same character.

## Mood

- `GET /api/characters/{character_id}/mood` -> current mood state (existing decay rules).
- `GET /api/characters/{character_id}/mood/journal?limit=50` -> newest-first entries.

## Memory

- `GET /api/characters/{character_id}/memory/facts?limit=100` -> active character-scope facts.
- `DELETE /api/characters/{character_id}/memory/facts/{fact_id}` -> `204`; missing fact/character => `404`.

## Stories

- `GET /api/characters/{character_id}/stories?limit=20` -> character timeline (fictional).
- `POST /api/characters/{character_id}/stories/generate` -> generate/return as existing behavior, but character-scoped.

## News / RSS Sources (character-owned)

- `GET /api/characters/{character_id}/news/sources`
- `POST /api/characters/{character_id}/news/sources`
- `PATCH /api/characters/{character_id}/news/sources/{source_id}`
- `DELETE /api/characters/{character_id}/news/sources/{source_id}`
- `GET /api/characters/{character_id}/news?limit=...`
- `POST /api/characters/{character_id}/news/refresh` (optional `source_id`)

Rules:
- Sources belong to character; cross-character access forbidden.
- News items remain real RSS data (never fictional).
- Refresh/fetch errors return clear error; do not break chat or other character sections.

## Style

- `GET /api/characters/{character_id}/style`
- `GET /api/characters/{character_id}/style/history?limit=...`
- `POST /api/characters/{character_id}/style/feedback`
- `POST /api/characters/{character_id}/style/requests`
- `POST /api/characters/{character_id}/style/reset`

## Removed (must not remain working)

- `/api/mood*`, `/api/memory*`, `/api/stories*`, `/api/news*`, `/api/style*` without character context.
- Any `/api/chat/*` legacy usage.
