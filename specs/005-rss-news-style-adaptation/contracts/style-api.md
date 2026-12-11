# Contract: Style Adaptation API

Base: `/api/style`

## GET /api/style

Returns current style profile (effective values + corridors).

Response `200`:
```json
{
  "character_id": "default",
  "parameters": {
    "initiative": { "value": 55, "min": 20, "max": 90, "default": 50 },
    "verbosity": { "value": 45, "min": 20, "max": 90, "default": 50 },
    "formality": { "value": 35, "min": 10, "max": 80, "default": 30 },
    "humor": { "value": 60, "min": 10, "max": 90, "default": 50 },
    "topic_focus": { "value": 50, "min": 20, "max": 90, "default": 50 }
  },
  "sensitivity_overrides": {},
  "half_life_overrides": {},
  "updated_at": "2026-12-10T12:00:00Z"
}
```

Notes:
- `B_i` is not exposed as mutable here and is never changed by this API.
- `s_i/h_i` overrides are exposed for transparency; empty means profile defaults apply.

## GET /api/style/history

Returns auditable style change history (newest first).

Query params:
- `limit` (int, default 50, max 200)
- `offset` (int, default 0)

Response `200`:
```json
{
  "items": [
    {
      "id": "uuid",
      "created_at": "2026-12-10T12:00:00Z",
      "trigger": "feedback_positive",
      "reason": "Положительная оценка ответа",
      "message_id": "uuid",
      "parameter": "humor",
      "old_value": 50,
      "new_value": 55,
      "applied": true
    }
  ],
  "total": 1
}
```

## POST /api/style/feedback

Records thumbs up/down for a character response and applies bounded style adaptation.

Request:
```json
{
  "message_id": "uuid",
  "value": "up"
}
```

`value`: `"up"` | `"down"`.

Response `200`:
```json
{
  "accepted": true,
  "message_id": "uuid",
  "value": "up",
  "applied_changes": [
    {
      "parameter": "initiative",
      "old_value": 50,
      "new_value": 55,
      "reason": "Положительная оценка ответа"
    }
  ],
  "profile": { "...": "same shape as GET /api/style" }
}
```

Errors:
- `404` message not found / not a character response.
- `422` invalid value.

Idempotency/repeat:
- Repeated feedback on same message creates a new auditable event (per spec edge case) but service must not corrupt profile; implementation may treat as no-op delta with `applied=false` for identical duplicate within a short guard window. Behavior must be documented in tests.

## POST /api/style/requests

Applies an explicit user style request.

Request:
```json
{
  "text": "Пожалуйста, отвечай короче и без шуток"
}
```

Response `200`:
```json
{
  "accepted": true,
  "request_text": "Пожалуйста, отвечай короче и без шуток",
  "applied_changes": [
    { "parameter": "verbosity", "old_value": 50, "new_value": 40, "reason": "Явная просьба пользователя: отвечай короче" },
    { "parameter": "humor", "old_value": 55, "new_value": 45, "reason": "Явная просьба пользователя: без шуток" }
  ],
  "profile": { "...": "same shape as GET /api/style" }
}
```

Notes:
- Only supported parameters change.
- Unsupported/ambiguous requests return `200` with `applied_changes=[]` and an auditable no-op event or `422` with clear message; preferred MVP: `200` + no-op audit for transparency.

## POST /api/style/reset

Resets adaptation to defaults in one action.

Request: empty body.

Response `200`:
```json
{
  "reset": true,
  "profile": { "...defaults..." },
  "event": {
    "trigger": "reset",
    "reason": "Сброс адаптации пользователем",
    "applied": true
  }
}
```

Effects:
- Style parameters return to defaults.
- `s_i/h_i` overrides return to defaults (empty).
- `B_i` unchanged.
- Reset is recorded in history.
