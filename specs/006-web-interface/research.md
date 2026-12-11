# Phase 0 Research: Web Interface

## Decision 1: Align the frontend with the chosen "Дневник" design handoff

- **Decision**: Use `design/tokens.css` as the source of visual tokens and follow `design/STYLEGUIDE.md` / `design/mockups/` for layout, component states, typography, and Russian UI copy. Replace the current placeholder "Фонарь" shell branding/tokens with the "Дневник" direction (Lora/Golos Text/IBM Plex Mono, paper/ink palette, diary layout) while keeping the Vue 3 + TypeScript + Vite stack.
- **Rationale**: The user explicitly asked to consider `design/`; `design/README.md` states "Дневник" is the chosen direction and the handoff is the contract. Constitution source priority puts `design/` above `AGENTS.md` for visual guidance but below `ТЗ.md`/`STRUCTURE.md` on conflicts.
- **Alternatives considered**:
  - Keep current "Фонарь" UI: rejected because it conflicts with the selected design handoff.
  - Introduce a UI component library: rejected as unnecessary; plain Vue components + CSS variables match the stack and the handoff.

## Decision 2: Frontend state management with Pinia stores

- **Decision**: Add `pinia` and use stores for `chat`, `mood`, `memory`, `news`, `style`, and `settings` as outlined by `STRUCTURE.md`.
- **Rationale**: The UI spans multiple tabs/panels that share loaded data and refresh triggers (chat feedback affects style, retry affects chat, settings affect news/evaluator status). Pinia is already recommended in `STRUCTURE.md` and keeps state explicit/testable.
- **Alternatives considered**:
  - Ad-hoc component-local state only: rejected for cross-tab synchronization and duplication risk.
  - Vuex/custom event bus: rejected; Pinia is the recommended modern Vue store.

## Decision 3: Reuse existing backend APIs; add only the missing settings API

- **Decision**: Reuse existing endpoints for chat (`/api/chat/*`), mood (`/api/mood*`), memory (`/api/memory*`), news (`/api/news*`), stories (`/api/stories*`), and style (`/api/style*`). Add a minimal settings backend (`model/schema/service/api`) for non-secret configuration and provider/source status, because settings UI is required by feature 006/TZ §10 but no settings API exists in code.
- **Rationale**: Spec FR-024 requires using existing capabilities from features 001-005. Settings are the only missing capability needed by the UI. Adding a narrow settings API avoids leaking secrets while enabling the Settings tab.
- **Alternatives considered**:
  - Store settings only in browser localStorage: rejected because secrets/config would enter client-delivered content and would not align with backend-owned config.
  - Add full provider-connection runtime switching in this feature: deferred where not already supported; UI will expose configured status and editable non-secret fields, with secret replacement via write-only input.

## Decision 4: Secret handling uses write-only replacement and configured-status only (clarification A)

- **Decision**: Stored secret values (LLM API key, evaluator API key/tokens) are never returned by API responses, never rendered in settings fields, and never logged. Backend settings responses expose `configured: boolean` / source metadata only. UI shows "configured/not configured" and accepts a new secret through a write-only input; a show/hide control affects only the newly typed value before submit.
- **Rationale**: Resolves spec clarification (FR-020/SC-006) and complies with TZ §9/§10 and constitution Principle IV.
- **Alternatives considered**:
  - Masked read-back (rejected by clarification): would expose secret in delivered content.
  - No show/hide while typing: secure but unnecessary usability loss.

## Decision 5: Secret storage boundary for MVP

- **Decision**: Non-secret settings (selected provider kind, display name, base URL/model identifiers where non-secret, RSS sources, evaluator provider kind/mapping config) are persisted in DB/settings records. Secret credential values are supplied via environment variables (`.env`) and are not stored in SQLite and not echoed back. The Settings UI can replace a secret by submitting a write-only value to a dedicated backend endpoint that writes only to server-side env/config storage appropriate for local deployment; if runtime replacement is not supported, the endpoint returns an explicit actionable error instructing restart/update of `.env` without exposing the value.
- **Rationale**: Meets "keys not in client code" and avoids DB secret persistence. The local single-user deployment means env-file based secret management is acceptable.
- **Alternatives considered**:
  - Persist secrets in SQLite: rejected (risk of accidental exposure/logging/backup leak).
  - Return masked secrets: rejected by clarification/TZ.

## Decision 6: Chat renders three message types using existing chat messages plus news-card composition

- **Decision**: The chat timeline renders user and character messages from `/api/chat/messages`. Real news cards are rendered as a distinct `news_card` message type in the timeline. For existing backend compatibility, the UI will support `news_card` items when provided by API; backend chat schema/model will be extended to allow `type=news_card` metadata (source title/url/summary) when a news discussion card is inserted. Fictional stories are shown as character/story blocks with explicit "Вымысел" label and never as news cards.
- **Rationale**: TZ §10 requires three message types in chat (user, character, news cards). STRUCTURE already anticipates `news_card` in `Message.type`. This keeps a single conversation timeline.
- **Alternatives considered**:
  - Render news only in News tab: rejected (does not satisfy chat message type requirement).
  - Separate unrelated "news panel" inside chat: rejected (ambiguous; card-in-timeline is clearer).

## Decision 7: Fictional stories are visually distinct and source-linked news is distinct

- **Decision**: Story content (from `/api/stories` and any story-presenting chat block) uses a fiction badge/label (`Вымысел`) and diary styling distinct from news cards. News cards always show source name and an external link to original URL. No story item renders an external "real source" link as news.
- **Rationale**: Directly satisfies FR-004/FR-016/Scenario C/D and TZ §6/§7.
- **Alternatives considered**:
  - Same card style with small text difference: rejected (too easy to confuse).

## Decision 8: Style feedback uses existing `/api/style/feedback`; journal uses `/api/style/history`

- **Decision**: 👍/👎 on character replies calls `POST /api/style/feedback` with `message_id` and `value=up|down`. The UI reflects accepted feedback state per message. The Style tab reads `/api/style` and `/api/style/history` and provides reset via `POST /api/style/reset`.
- **Rationale**: Backend capability already exists (feature 005). This satisfies FR-005/FR-006/FR-017/FR-018.
- **Alternatives considered**:
  - Local-only feedback state: rejected (would not affect adaptation/persistence).

## Decision 9: Error/retry and typing behavior preserve feature-001 reliability semantics

- **Decision**: The UI keeps the existing SSE streaming flow (`POST /messages` -> `GET /reply/stream`, retry via `/retry` then stream). It shows "печатает…" during pending/streaming, shows clear error + Retry on failure, and never duplicates the original user message on retry. Partial failed content is not shown as a completed reply.
- **Rationale**: Preserves feature 001 invariants and satisfies FR-007/FR-008/FR-009/SC-002.
- **Alternatives considered**:
  - Replace SSE with polling: rejected (regresses streaming UX and existing contract).

## Decision 10: Responsive layout uses design breakpoints and mobile tab/sheet patterns

- **Decision**: Desktop/wide layout shows chat + character panel + tabbed side content as in `design/mockups/desktop-*.png`; narrow/mobile layout uses stacked chat-first layout with bottom tabs/sheets for character/memory/news/style/settings as in `design/mockups/phone-*.png`. Primary actions remain reachable at mobile width.
- **Rationale**: Matches design handoff and FR-022/SC-005.
- **Alternatives considered**:
  - Single desktop-only layout: rejected by TZ §10.

## Decision 11: Validation includes frontend tests and TZ §11 manual UI run

- **Decision**: Add/extend frontend unit/component tests (Vitest + Vue Test Utils) for message rendering, retry/no-dup, feedback state, tab rendering, settings secret masking behavior, and responsive-critical rendering. Keep backend pytest for any new settings/chat schema changes. Manual quickstart validates TZ §11 scenarios A-E through UI.
- **Rationale**: Constitution Principle III requires tests/quality gates; UI feature needs deterministic checks for critical states.
- **Alternatives considered**:
  - Manual testing only: rejected by quality gate.
