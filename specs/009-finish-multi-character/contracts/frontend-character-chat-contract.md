# Contract: Frontend Character/Chat UX (009)

## Required UI capabilities

- Characters screen/tab: list characters, create, edit, delete (with confirmation), select active character.
- Character panel: show selected character name, bio/backstory, lore, city/country/friends.
- Chat area: list/create/select conversations for selected character; show selected chat history; send message; streaming reply indicator.
- Data tabs (memory, news, style, stories/mood as present): scoped to selected character; no global default.
- News settings: RSS source CRUD/refresh in selected character context.
- Lore suggestions: request generation, show pending/history, accept/reject.

## Empty/error states

- No characters: show empty state with "Создать персонажа" CTA; do not call character-scoped data/chat endpoints without selection.
- No chats for character: show empty state with "Создать чат" CTA.
- Missing/deleted entity: show not-found/error state and clear invalid selection.
- Lore generation no-op/failure: show clear message; keep profile unchanged.
- News refresh/source error: show error in news context; chat remains usable.

## API client contract

- Chat uses conversation endpoints:
  - `POST /api/characters/{character_id}/conversations`
  - `GET /api/characters/{character_id}/conversations`
  - `GET /api/conversations/{conversation_id}/messages`
  - `POST /api/conversations/{conversation_id}/messages`
  - `GET {stream_url}` (SSE from create-message response)
  - `POST /api/conversations/{conversation_id}/messages/{messageId}/retry`
- Data tabs use `/api/characters/{character_id}/...` paths.
- No requests to removed `/api/chat/*` or contextless mood/memory/news/stories/style routes.

## Regression expectations

- Existing 001-006 UX behavior remains: message persists before reply, streaming/retry works, mood/memory/news/style/stories panels function, Russian UI text.
