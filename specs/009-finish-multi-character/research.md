# Research: Finish Multi-Character Mode (009)

## Baseline

009 completes unfinished 008 work. Decisions 1-12 in `specs/008-multi-character-and-conversations/research.md` remain in force (character-scope memory/stories, Alembic, prompt meta block, zero-characters state, explicit context routes, conversation management, friend payload shape, lore audit storage, cascade enforcement, no silent default bootstrap, SPA state, global `/api/settings`).

## Decision 1: Character-scoped data API migration

- **Decision**: Move mood/memory/stories/news/style endpoints to `/api/characters/{character_id}/...` and require character existence before any read/write. Remove contextless routes and any runtime fallback to `default`.
- **Rationale**: Matches 008 contract and 009 FR-004/FR-006/FR-009/FR-013. Current failures on fresh DB (`/api/mood`, `/api/style` 500/FK due to missing default) are eliminated by explicit character context.
- **Alternatives considered**: Keep old routes as aliases to selected default — rejected (preserves hidden default mode and breaks isolation). Keep old routes but require query param — rejected (still ambiguous and easy to misuse).

## Decision 2: RSS sources are character-owned data

- **Decision**: Treat RSS/news sources as character-scoped resources in both API and UI. NewsTab/source management reads/writes only selected character sources; Settings remains global and does not own RSS sources.
- **Rationale**: 009 spec clarification (US1/US2/FR-004/FR-011/SC-002) and 005/008 behavior require per-character news context.
- **Alternatives considered**: Global RSS sources shared by all characters — rejected (leaks context and contradicts per-character news isolation).

## Decision 3: Lore suggestion generation failure/no-op

- **Decision**: `POST /api/characters/{character_id}/lore-suggestions` is explicit user action. If LLM is unavailable or no meaningful changes are produced, return a clear error/message (`no_suggestions`/generation failure), create no `LoreSuggestion` row, and mutate no profile/lore fields.
- **Rationale**: Spec clarification (Session 2026-12-11, FR-008). Preserves fail-safe/no-silent-change rule.
- **Alternatives considered**: Create pending error row — rejected (creates noise and ambiguous history). Create "no changes required" pending row — rejected (not an actionable proposal).

## Decision 4: Lore apply safety

- **Decision**: Accept applies only whitelisted profile fields (`name`, `system_prompt`, `backstory`, `lore`, `city`, `country` and/or structured friend changes if included) inside a transaction; record before/after audit snapshot and status transition. Reject only updates status/decided_at.
- **Rationale**: 008 contract + 009 FR-008/SC-005. Prevents prompt-injection-like overreach from model output.
- **Alternatives considered**: Apply arbitrary JSON patch — rejected (unsafe and unauditable).

## Decision 5: Frontend migration strategy

- **Decision**: Keep existing SPA shell/tabs and Pinia stores; add character selection and conversation selection state; route all data tabs and chat through selected character/conversation. Replace old `/api/chat/*` client calls with `/api/conversations/{conversation_id}/...` and new character/conversation APIs.
- **Rationale**: Minimal change consistent with existing frontend (Decision 11 in 008). Fixes broken browser chat after backend contract move.
- **Alternatives considered**: New router/pages rewrite — rejected (scope creep).

## Decision 6: Empty/selection state behavior

- **Decision**: Zero characters is a valid empty state (CTA to create character). Deleting selected character clears selection and shows empty state or remaining character; deleting selected chat selects another chat or shows "create chat" empty state. No automatic recreation.
- **Rationale**: 008/009 zero-character decision and UX safety.
- **Alternatives considered**: Auto-select/create replacement — rejected.

## Decision 7: Legacy test migration

- **Decision**: Update existing integration/unit/frontend tests to new paths/contracts while preserving behavior assertions from 001-006. Add/enable 008/009 tests for character-scoped APIs and lore suggestions.
- **Rationale**: 009 FR-013/FR-014/SC-003. Current 35 failing tests are primarily contract-path drift.
- **Alternatives considered**: Delete old tests — rejected (loses regression coverage).

## Decision 8: Dead default-context cleanup

- **Decision**: Remove runtime `DEFAULT_CHARACTER_ID`/`DEFAULT_CONVERSATION_ID` assumptions from services/routes/frontend clients. Keep migration-safe handling only where needed to read/migrate existing `default` records.
- **Rationale**: 009 FR-006/FR-010/FR-013/SC-006.
- **Alternatives considered**: Keep constants as runtime fallback — rejected.
