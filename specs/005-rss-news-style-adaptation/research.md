# Phase 0 Research: RSS News and Style Adaptation

## Decision 1: News source and cached-item storage

- **Decision**: Add two persisted entities: `NewsSource` (configured RSS feed, city/country scope, enabled flag, last fetch status/error metadata) and `NewsItem` (normalized cached news record). Keep `NewsItem` separate from `StoryEvent` (`is_fiction=true`) and never expose through story APIs.
- **Rationale**: Matches FR-001/002/003/004/018 and STRUCTURE.md (`news.py` model/service/api). Separate source entity supports enable/disable/update and refresh status without mixing secrets into DB.
- **Alternatives considered**:
  - Store only fetched items, no source table: rejected because FR-001/008 require configurable sources and status.
  - Put RSS config into a generic settings blob: rejected for MVP because source-level status/dedup and CRUD are clearer with a dedicated table; can be bridged to full settings later.

## Decision 2: RSS fetch/normalization strategy

- **Decision**: Use `feedparser` to parse RSS/Atom feeds and `httpx` (async, explicit timeout) to fetch feed content. Normalize fields (title, summary, link, published_at, source_id, fetched_at, content_hash). Deduplicate by stable identity (`source_id + link` primary; fallback hash of normalized title+link). Skip items without a valid original link.
- **Rationale**: Satisfies FR-002/003/018 and constitution (external integrations isolatable, failure-safe). `feedparser` is in declared stack; `httpx` already present.
- **Alternatives considered**:
  - Let `feedparser` fetch URLs directly: rejected because timeout/control/error reporting are less explicit.
  - Store raw feed payloads: rejected as unnecessary scope/risk.

## Decision 3: RSS failure isolation

- **Decision**: Wrap refresh in service-level try/except per source; record per-source last error/status; return cached items on failure. Chat path never depends on a successful refresh. Refresh endpoint returns non-blocking error details; no exception propagates into message send/stream flow.
- **Rationale**: Directly satisfies FR-007/FR-019/SC-002 and ТЗ §7/§9.
- **Alternatives considered**:
  - Fail whole refresh if one source fails: rejected (partial success is more useful).
  - Background-only refresh: deferred; manual refresh endpoint is sufficient for MVP and testable.

## Decision 4: News prompt injection (feature 003 slot)

- **Decision**: Extend `build_reply_messages(...)` with an optional `news=` argument and format a `Новости (реальные, из RSS):` block. When no news are available, keep the existing empty reserved news slot. News block is inserted only in the news slot position (after stories slot, before recent history) and never merged with stories.
- **Rationale**: Satisfies FR-005/FR-006/SC-006 and preserves feature 003 contract ("reserved news slot"). Backward compatible default keeps existing tests stable.
- **Alternatives considered**:
  - Put news into memory facts: rejected (violates separation and prompt-layer contract).
  - Add news as plain user text: rejected (weak separation/traceability).

## Decision 5: Style profile and audit model

- **Decision**: Add `StyleProfile` (one per character) holding current values and corridor bounds for 5 parameters: `initiative`, `verbosity` (response length), `formality`, `humor`, `topic_focus` (topic importance). Add `StyleChangeEvent` audit rows with timestamp, trigger (`feedback_positive`, `feedback_negative`, `explicit_request`, `reset`, `system_rule`), reason, parameter name, old/new values, optional message_id/request_text. Store defaults so reset is deterministic.
- **Rationale**: Satisfies FR-009..FR-016 and ТЗ §8. Explicit audit rows make "what changed and why" reviewable.
- **Alternatives considered**:
  - Store only current values: rejected (no history/audit).
  - Encode history in JSON blob: rejected (harder to query/review/test).

## Decision 6: Style adaptation bounds and B_i/s_i/h_i rule

- **Decision**: Enforce corridor clamp for every style parameter update. `B_i` is never modified by style adaptation code. `s_i`/`h_i` adjustments are allowed only through explicit bounded fields in `StyleProfile` (per-axis min/max/current override or delta), applied as an overlay when building mood traits for evaluation/prompting; defaults come from character profile. Reset restores style values and any `s_i`/`h_i` overrides to defaults.
- **Rationale**: Directly satisfies FR-011/FR-012/SC-003 and ТЗ §8. Overlay avoids mutating immutable baseline identity (`B_i`) and keeps reset safe.
- **Alternatives considered**:
  - Mutate `CharacterProfile.s_i/h_i` in place: rejected as risky (harder to audit/reset, can blur baseline ownership).
  - Disallow s_i/h_i changes entirely: rejected because ТЗ/feature text explicitly allows them within limits.

## Decision 7: Feedback and explicit-request handling

- **Decision**: Provide explicit API actions: `POST /api/style/feedback` (message_id, value `up|down`) and `POST /api/style/requests` (text). Both routes call `StyleService` which computes bounded deltas, persists profile + audit event(s), and returns updated profile. Explicit request parsing uses deterministic keyword/rule mapping for the five supported parameters (Russian phrases like "короче", "подробнее", "более формально", "шути чаще/меньше", "задавай больше вопросов") and records a no-op/limit reason when corridor blocks change.
- **Rationale**: Testable, auditable, no LLM dependency for adaptation itself (keeps chat reliable). Satisfies FR-010/FR-013/SC-003/SC-004.
- **Alternatives considered**:
  - LLM-based style-intent extraction: rejected for MVP (adds external dependency/failure mode to adaptation path).
  - Only implicit chat detection: rejected because explicit, testable API is required by feature scope.

## Decision 8: Style prompt injection

- **Decision**: Add a dedicated `Стиль общения (адаптация):` system block to prompt builder, after memory and before story/news slots (or after mood/memory; final order documented in code/docs). Block includes current parameter values and short behavior instructions; it does not contain B_i/s_i/h_i raw internals except as behavior effects already applied. Builder keeps block stable even when defaults are active.
- **Rationale**: Satisfies FR-017 and "style goes into prompt slot/block" requirement. Separate block preserves layer separation and auditability.
- **Alternatives considered**:
  - Mix style into persona text: rejected (persona is stable identity; style is adaptive).
  - Only store style without prompt injection: rejected (would not affect replies).

## Decision 9: API surface and frontend contract

- **Decision**: Add routers:
  - `GET /api/news` (cached items), `POST /api/news/refresh`, `GET /api/news/sources`, `POST /api/news/sources`, `PATCH /api/news/sources/{id}`, `DELETE /api/news/sources/{id}`.
  - `GET /api/style` (current profile), `GET /api/style/history`, `POST /api/style/feedback`, `POST /api/style/requests`, `POST /api/style/reset`.
  Expose Pydantic schemas for frontend typing. UI rendering remains out of scope (feature 007), but contracts align with Diary mockups (NewsCard/NewsTab, Style sliders/change log/reset, feedback controls).
- **Rationale**: Satisfies FR-008/FR-016 and user request for frontend-accessible data. Keeps RSS source management close to news domain.
- **Alternatives considered**:
  - Put everything under `/api/settings`: rejected because news/style have domain behavior beyond static settings.
  - No source CRUD (env only): rejected by FR-001.

## Decision 10: Design alignment (Diary)

- **Decision**: Preserve Diary design contracts in data shapes and states: news items always carry source+published_at+original link (NewsCard); style exposes 5 parameters with corridor bounds and change log rows (`what changed`, `why`, signed delta); feedback is per-message up/down; errors are non-blocking and retryable. UI text remains Russian.
- **Rationale**: User requested plan to account for `design/` style and structure; design/STYLEGUIDE defines NewsCard/FeedbackControl/Slider/ChangeLogRow/Settings patterns.
- **Alternatives considered**:
  - Ignore design until UI feature: rejected because API/data shapes would drift from mockup needs.

## Decision 11: Testing strategy

- **Decision**: Add unit tests for news normalization/dedupe/failure isolation, style corridor clamps/B_i immutability/reset/audit, and prompt builder news+style blocks. Add integration tests for news endpoints/refresh failure safety, style feedback/request/reset/history persistence, and chat prompt inclusion / chat-not-broken-on-RSS-failure.
- **Rationale**: Constitution Principle III requires failure-scenario tests for external integrations (RSS/LLM context) and quality gates.
- **Alternatives considered**:
  - Only integration tests: rejected (slower, weaker formula/rule coverage).
