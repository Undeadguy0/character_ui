# Contract: News API

Base: `/api/news`

## GET /api/news

Returns cached real news items (never fictional stories).

Query params:
- `limit` (int, default 20, max 100)
- `character_id` (optional, default character)

Response `200`:
```json
{
  "items": [
    {
      "id": "uuid",
      "source_id": "uuid",
      "source_name": "Клопс",
      "title": "...",
      "summary": "...",
      "original_url": "https://...",
      "published_at": "2026-12-10T10:00:00Z",
      "fetched_at": "2026-12-10T10:05:00Z",
      "scope": "city"
    }
  ]
}
```

Errors:
- `500` internal only for unexpected failures; normal RSS outages do not break this endpoint (returns cached items).

## POST /api/news/refresh

Fetches enabled sources, normalizes/dedupes items, updates per-source status.

Request: empty body or `{ "source_id": "optional-uuid" }`

Response `200`:
```json
{
  "refreshed_sources": 2,
  "new_items": 3,
  "items_total": 12,
  "sources": [
    {
      "id": "uuid",
      "name": "Клопс",
      "status": "ok",
      "last_fetched_at": "...",
      "last_success_at": "...",
      "last_error": null
    }
  ]
}
```

Failure behavior:
- Per-source fetch/parse failure returns `status":"error"` for that source, keeps cached items.
- Endpoint still returns `200` with error details when at least the refresh attempt completed; `502/504` not used for upstream RSS. Unexpected internal errors use standard error schema.

## GET /api/news/sources

Lists configured RSS sources.

Response `200`:
```json
{
  "items": [
    {
      "id": "uuid",
      "character_id": "default",
      "name": "Клопс",
      "feed_url": "https://example.com/rss.xml",
      "scope": "city",
      "enabled": true,
      "last_fetched_at": null,
      "last_success_at": null,
      "last_error": null
    }
  ]
}
```

## POST /api/news/sources

Creates a source.

Request:
```json
{
  "name": "Клопс",
  "feed_url": "https://example.com/rss.xml",
  "scope": "city",
  "enabled": true
}
```

Response `201`: created source object.

Validation errors `422`: missing/invalid URL, invalid scope.

## PATCH /api/news/sources/{source_id}

Updates name/feed_url/scope/enabled.

Response `200`: updated source.
`404`: unknown source.

## DELETE /api/news/sources/{source_id}

Deletes source configuration. Cached items may be cascade-deleted (implementation choice) or retained; contract requires they no longer appear as active-source items unless explicitly requested. Preferred: delete source and its cached items.

Response `204`.

## Separation rule

No response from `/api/news/*` includes fictional story fields (`is_fiction`, story content) and no story endpoint includes news items.
