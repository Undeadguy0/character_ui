# Contract: Lore Suggestions API (009)

## Purpose

Allow explicit user-requested lore/profile update suggestions with user confirmation. No silent canon mutation.

## Routes

- `POST /api/characters/{character_id}/lore-suggestions`
  - Explicitly generates a suggestion.
  - Success (meaningful proposal): `201` with pending suggestion.
  - No meaningful changes / generation failure: `422` (or `400`) with clear detail (e.g. `no_suggestions` / `generation_failed`); **no suggestion row created**, **no profile mutation**.

- `GET /api/characters/{character_id}/lore-suggestions?status=pending|accepted|rejected` (status optional)
  - Returns newest-first suggestions for character.

- `POST /api/characters/{character_id}/lore-suggestions/{suggestion_id}/accept`
  - Applies whitelisted proposed fields transactionally.
  - Sets status `accepted`, records `decided_at`, keeps audit snapshot.
  - Returns updated suggestion (and/or updated character).

- `POST /api/characters/{character_id}/lore-suggestions/{suggestion_id}/reject`
  - Sets status `rejected`, records `decided_at`.
  - Does not mutate character profile/lore.

## Suggestion payload (response shape)

```json
{
  "id": "uuid",
  "character_id": "uuid",
  "status": "pending|accepted|rejected",
  "proposed_fields": {"lore": "...", "backstory": "..."},
  "current_fields": {"lore": "...", "backstory": "..."},
  "reason": "...",
  "created_at": "...",
  "decided_at": null
}
```

## Rules

- Character must exist (`404` otherwise).
- Only explicit POST generates suggestions; no automatic generation on chat messages.
- Accept/reject only valid for pending suggestion of that character.
- Whitelist fields only; ignore/reject unknown fields.
- Audit must preserve what was proposed and what was current at decision time.
