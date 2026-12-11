# Feature Specification: RSS News and Style Adaptation

**Feature Branch**: `005-rss-news-style-adaptation`  
**Created**: 2026-12-10  
**Status**: Draft  
**Input**: User description: "Фича 005: реальные новости из RSS и адаптация стиля общения (разделы 7 и 8 ТЗ.md). Новости: персонаж получает реальные новости своего города и страны из настраиваемых RSS-источников и может их обсуждать или сам поднимать как тему. У каждой новости есть ссылка на оригинал. Новости хранятся и подаются в промпт отдельно от вымышленных историй и никогда с ними не смешиваются. Сбой RSS не ломает чат. Адаптация: параметры стиля (инициатива, длина ответов, формальность, юмор, важность тем) меняются от 👍/👎 под ответами и явных просьб пользователя, но только внутри заданных коридоров. Допускается сдвиг s_i и h_i в пределах, базовые уровни B_i не меняются. Каждое изменение стиля записывается: что изменилось и почему. Адаптация сохраняется между сессиями и сбрасывается одним действием. Новости и стиль подставляются в свои слоты промпта из фичи 003. Фронту через API доступны новости, параметры стиля с историей изменений, оценка ответа, сброс адаптации и настройка RSS-источников. Отображение относится к фиче UI. Опирается на фичи 001–004. Ограничения и пути: AGENTS.md, STRUCTURE.md."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Character Discusses Real Local News (Priority: P1)

As a user chatting with the character, I want the character to know real news from their city or country and be able to discuss it naturally, so the character feels alive and connected to the real world.

**Why this priority**: This is the core value of the news feature. Without real, attributable news in conversation, the character cannot fulfill the "discuss a real news item and open its source" verification scenario and loses a key realism signal.

**Independent Test**: Can be fully tested by configuring at least one news source for the character's location, refreshing news, starting a conversation, and confirming the character can mention or discuss a stored news item and that the item includes a working link to the original source.

**Acceptance Scenarios**:

1. **Given** at least one news source is configured for the character's city or country and news have been fetched, **When** the user asks about local news or a topic covered by a fetched item, **Then** the character can discuss that real news item in conversation and the news item presented to the interface includes a link to the original source.
2. **Given** relevant fresh news items exist, **When** the character composes a reply, **Then** the character may bring up a relevant news item as a conversation topic on their own initiative, without the user asking for news first.
3. **Given** real news items and fictional character stories both exist, **When** the system prepares context for a reply and when the interface requests news data, **Then** news items are available only as real-news content, fictional stories are kept separate, and no fictional story is presented or treated as a real news item.
4. **Given** a news source is temporarily unavailable, returns invalid data, or times out, **When** the user continues chatting or the system attempts to refresh news, **Then** the chat remains usable, existing stored news remain available, and the user receives a clear, non-blocking indication that news refresh failed.

---

### User Story 2 - User Shapes Communication Style with Feedback (Priority: P2)

As a user, I want to influence how the character communicates through quick feedback and direct requests, so the character gradually adapts to my preferences without losing their personality.

**Why this priority**: Style adaptation is the second core outcome of this feature. It makes repeated conversations feel personal while preserving the character's identity through bounded changes.

**Independent Test**: Can be fully tested by recording a positive or negative rating on a character response (and/or making an explicit style request), then observing that the relevant style parameter changes within its allowed corridor, the change is recorded with reason, and future replies reflect the updated style.

**Acceptance Scenarios**:

1. **Given** a character response is shown, **When** the user marks it with positive or negative feedback, **Then** the system records the feedback for that response and adjusts one or more relevant style parameters only within their defined corridors.
2. **Given** the user makes an explicit request about communication style (for example, "be shorter", "be more formal", "joke more"), **When** the system processes the request, **Then** the relevant style parameter changes within its allowed corridor and the change is recorded with the user's request as the reason.
3. **Given** a style parameter is already at the minimum or maximum of its corridor, **When** further feedback or requests would push it beyond that limit, **Then** the parameter remains within the corridor and the system does not apply an out-of-range change.
4. **Given** adaptation is applied, **When** the system updates style-related values, **Then** base personality levels (`B_i`) remain unchanged and only allowed style parameters and permitted sensitivity/decay adjustments (`s_i`, `h_i`) within their limits may change.

---

### User Story 3 - User Reviews and Resets Style Adaptation (Priority: P3)

As a user, I want to see what style changes were made and why, and be able to reset them, so I can trust and control the character's adaptation.

**Why this priority**: Transparency and reversibility are required by the product specification and prevent adaptation from feeling arbitrary or irreversible.

**Independent Test**: Can be fully tested by making at least one style change, viewing the current style parameters and change history, restarting a session to confirm persistence, then performing a single reset action and confirming parameters return to their default state while history shows the reset.

**Acceptance Scenarios**:

1. **Given** one or more style changes have occurred, **When** the user opens style information, **Then** the interface can show current style parameters and a history of changes including what changed and why.
2. **Given** style adaptation has been changed in a previous session, **When** the user starts a new session, **Then** the adapted style parameters remain in effect until explicitly reset.
3. **Given** adapted style parameters exist, **When** the user performs the reset action, **Then** all style adaptation is returned to its default state in one action and the reset is recorded as a visible change event.

---

### Edge Cases

- What happens when no news sources are configured? The system continues normal chat, shows an empty news state, and does not attempt a failing refresh.
- What happens when a news source is reachable but contains duplicate items or items missing a title/summary/link? Duplicate items do not create duplicate stored news entries; items missing a valid original link are not exposed as discussable news cards.
- What happens when all configured sources fail at the same time? The last successfully stored news remain available; chat and style features continue to work.
- What happens when fetched news are older than the freshness window or no longer relevant? They remain stored for history unless removed by a retention rule, but reply context prefers fresher, more relevant items.
- How does system handle conflicting feedback signals (e.g., repeated thumbs up/down or contradictory explicit requests)? Each change is applied in order, recorded with its reason, and clamped to corridors; the system does not oscillate outside allowed bounds.
- What happens when a user gives feedback on the same response more than once? The system records the latest feedback action as a new auditable event and applies at most one net style adjustment per feedback action without corrupting history.
- What happens when an explicit style request conflicts with current corridor limits? The system applies only the allowed portion (or no change if already at limit) and records the outcome reason.
- What happens when RSS content is in an unexpected language or encoding? The item is stored in a safe normalized form or skipped with a logged warning; it must not break chat or other news items.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST allow an authorized maintainer/user to configure one or more real-news sources for the character's city and/or country, including enabling, disabling, and updating those sources.
- **FR-002**: System MUST fetch real news from configured sources and store normalized news items with at least: source identity, title, summary (when available), original link, publication time (when available), and fetch time.
- **FR-003**: System MUST make each stored news item traceable to its original source via a direct original link.
- **FR-004**: System MUST keep real news and fictional character stories as separate content types in storage, retrieval, reply-context assembly, and interface-facing data; the system MUST NOT mix them or label one as the other.
- **FR-005**: System MUST provide the character with access to relevant stored real news during reply preparation so the character can discuss a news item or introduce it as a topic.
- **FR-006**: System MUST place news context into the dedicated news prompt slot defined by the existing prompt-assembly contract (feature 003) and MUST NOT inject news into the fictional-story slot.
- **FR-007**: System MUST continue normal chat operation when news refresh or source retrieval fails; failures MUST be visible as non-blocking errors and MUST NOT prevent message sending, reply generation, or access to previously stored news.
- **FR-008**: System MUST expose news data to the client interface, including the list of stored news items and their original links, and MUST expose news-source configuration and refresh status for interface use.
- **FR-009**: System MUST maintain a style profile with these adjustable communication parameters: initiative, response length, formality, humor, and topic importance.
- **FR-010**: System MUST update style parameters based on user feedback on character responses (positive/negative) and explicit user requests about communication style.
- **FR-011**: System MUST enforce defined corridors (minimum and maximum bounds) for every adjustable style parameter; no feedback, request, or reset bypass may move a value outside its corridor.
- **FR-012**: System MUST preserve character identity during adaptation: base personality levels (`B_i`) MUST NOT be changed by adaptation. The system MAY adjust sensitivity/decay parameters (`s_i`, `h_i`) only within their defined limits.
- **FR-013**: System MUST record every style change as an auditable event containing at least: time of change, what changed (parameter and before/after values or equivalent delta), why it changed (feedback, explicit request, or reset), and the source response/request when applicable.
- **FR-014**: System MUST persist style parameters and style-change history across sessions.
- **FR-015**: System MUST provide a single reset action that restores style adaptation to default values within the defined corridors/default profile and records the reset in history.
- **FR-016**: System MUST expose to the client interface: current style parameters, style-change history, response feedback submission, and adaptation reset.
- **FR-017**: System MUST place current style parameters into the dedicated prompt-context slot/block used by the existing prompt-assembly contract (feature 003) so replies reflect active adaptation.
- **FR-018**: System MUST prevent duplicate stored news entries for the same source item and MUST handle repeated refreshes safely.
- **FR-019**: System MUST keep news refresh and style-adaptation processing from blocking or losing user chat messages; existing message-persistence guarantees from feature 001 remain in effect.

### Key Entities *(include if feature involves data)*

- **News Source**: A configured real-news feed for the character's city or country. Attributes include source name/identifier, location scope (city/country), feed location, enabled state, and last refresh/result status.
- **News Item**: A normalized real-world news record fetched from a News Source. Attributes include title, summary, original link, publication time, fetch time, source reference, and deduplication identity. It is explicitly non-fictional.
- **Style Profile**: The current set of communication-style parameters for the character (initiative, response length, formality, humor, topic importance) plus their allowed corridors and any permitted adjustable sensitivity/decay parameters (`s_i`, `h_i`) within limits. Base personality levels (`B_i`) are related but immutable by this feature.
- **Style Change Event**: An auditable record of an adaptation change. Attributes include timestamp, actor/trigger (feedback, explicit request, reset, system rule), reason, affected parameter(s), previous value(s), new value(s), and related response/request identifier when available.
- **Response Feedback**: A user's evaluation of a specific character response (positive or negative) that may trigger a style change.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In a verification session with at least one configured real-news source, the character can discuss a real fetched news item and provide/open an original-source link for that item in 100% of tested cases where a relevant stored news item exists.
- **SC-002**: In 100% of tested refresh failures (unreachable source, timeout, invalid feed data), chat remains usable and previously stored news remain available without user data loss.
- **SC-003**: 100% of style changes caused by feedback or explicit requests result in parameter values that remain within configured corridors, and 0% of adaptation actions change base personality levels (`B_i`).
- **SC-004**: 100% of applied style changes create an auditable history record that includes what changed and why, and users can review this history after a session restart.
- **SC-005**: A user can reset adaptation to default style values in a single action, and the reset takes effect for the next character response.
- **SC-006**: In acceptance testing, real news items and fictional stories are never mixed: 0 news items are labeled as fiction and 0 fictional stories appear in the news list or news prompt slot.

## Assumptions

- Features 001-004 are available: reliable chat/message persistence (001), emotion model and mood state (002), prompt assembly with reserved context slots (003), and fictional story timeline (004).
- The character profile already defines city and/or country used to choose relevant news sources; this feature uses that existing location context rather than inventing a new character identity.
- "News" in this feature means real external news items from configured feeds; character life events remain "fictional stories" and are handled by the stories feature.
- Default style corridors and default style parameter values exist in product configuration/content; this feature changes values only inside those corridors.
- Feedback is captured per character response as positive or negative; the interface presentation (buttons/layout) belongs to the UI feature, while this feature provides the underlying capability and records.
- A style change may be small and incremental; the system does not need to retune every parameter on every feedback action, but it must never violate corridor or `B_i` constraints.
- News freshness/relevance selection for reply context prefers recent items; exact ranking can be tuned during implementation without changing this spec's observable outcomes.

## Dependencies

- Feature 001 (basic chat reliability): message persistence, chat flow, and non-blocking failure behavior.
- Feature 002 (emotion model): existing mood/emotion parameters (`B_i`, `s_i`, `h_i`) and mood context used by prompt assembly.
- Feature 003 (character memory and prompt assembly): dedicated prompt-context slots/blocks for news and style-related context insertion.
- Feature 004 (character stories): fictional timeline content that must remain separate from real news.
- UI feature (feature 007 by product plan): visual presentation of news tab/cards, style tab, feedback controls, and settings screens.

## Out of Scope

- Visual layout and visual design of news cards, style controls, and settings screens (UI feature).
- Full automated fact-checking of news content beyond using the original source link and source identity.
- Generating fictional stories or modifying story-timeline logic (feature 004).
- Changing the character's base personality profile (`B_i`) or rewriting the character biography.
- Social-media scraping or non-feed news ingestion unless explicitly added later.
