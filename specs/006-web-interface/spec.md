# Feature Specification: Web Interface

**Feature Branch**: `[006-web-interface]`  
**Created**: 2026-12-11  
**Status**: Draft  
**Input**: User description: "Фича 006: веб-интерфейс (раздел 10 ТЗ.md, макеты в design/ по ТЗ «Ui Design Cycle»). Чат с тремя типами сообщений: пользователь, персонаж, карточки новостей со ссылкой на источник. Вымышленные истории визуально отделены от новостей. Под ответами персонажа есть 👍/👎. Панель персонажа с текущим настроением и журналом изменений. Скрываемое окошко эмоционального фона с прогресс-барами. Вкладка «Память» с просмотром и удалением фактов. Вкладка «Новости». Вкладка «Стиль общения», где видно, что изменилось и почему, и есть кнопка сброса. Настройки: провайдер LLM, RSS-источники, провайдер оценщика. Ключи не попадают в клиентский код. Состояние «печатает…» и ошибки с кнопкой «Повторить». Адаптивная вёрстка для широкого и узкого экрана. Всё сценарное из раздела 11 ТЗ проходится через UI. Использует API фич 001–005. Ограничения и пути: AGENTS.md, STRUCTURE.md."

## Clarifications

### Session 2026-12-11

- Q: After a secret credential (such as a provider key) has been saved, how should the Settings screen let a user replace it without exposing the saved secret? (FR-020, SC-006) → A: Write-only replacement: show only a configured/not configured status; never show or send back the saved secret. The user can enter a new value in a write-only field; the show/hide control may reveal only the newly typed value before save.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Hold a Conversation in the Chat (Priority: P1)

A user opens the web interface and has a conversation with the character. They see their own messages, the character's replies, and news cards as distinct message types in one conversation timeline. While the character is composing a reply, the user sees a clear "typing" indicator. If a reply fails, the user sees an error message and a visible "Retry" action that lets them request the answer again without losing their original message.

**Why this priority**: The chat is the core product surface. Without a usable conversation view, no other interface capability delivers value.

**Independent Test**: Can be fully tested by opening the interface, sending a message, observing the typing indicator and the character reply, and confirming that a simulated reply failure shows an error with a working Retry action while the original user message remains visible.

**Acceptance Scenarios**:

1. **Given** the interface is open, **When** the user sends a non-empty message, **Then** the message appears in the conversation as a user message and the character enters a visible "typing" state.
2. **Given** the character is replying, **When** the reply becomes available, **Then** the reply appears as a character message distinct from user messages and the "typing" state is cleared when the reply is complete.
3. **Given** a character reply is shown, **When** the user views that reply, **Then** they see feedback controls to mark the reply as helpful (👍) or not helpful (👎).
4. **Given** the user submitted feedback on a reply, **When** the feedback is accepted, **Then** the interface confirms the selected feedback state for that reply.
5. **Given** reply generation fails after the user message was sent, **When** the failure is shown, **Then** the user sees a clear error state and a "Retry" action, and the original user message remains visible.
6. **Given** an error state with "Retry" is shown, **When** the user chooses "Retry", **Then** the system re-requests the reply for the same message without creating a duplicate user message.
7. **Given** the conversation contains real news and character life stories, **When** the user reads the timeline, **Then** fictional stories are visually labeled and styled separately from real news cards so the two cannot be mistaken for each other.

---

### User Story 2 - See the Character's Mood and Emotional Context (Priority: P2)

A user wants to understand how the character feels and why. The interface shows a character panel with the current mood and a journal of mood changes. The user can also open a hideable emotional-background window that shows current emotion levels as progress bars.

**Why this priority**: Visible mood and its reasons are a defining product promise from the requirements and a direct acceptance scenario for the release.

**Independent Test**: Can be fully tested by causing a mood change through a conversation interaction, then confirming the current mood, the journal entry with reason, and the hideable emotional-background progress bars are all visible and understandable in the interface.

**Acceptance Scenarios**:

1. **Given** the interface is open, **When** the user views the character panel, **Then** they see the character's current mood summary.
2. **Given** a mood change has occurred, **When** the user opens the mood change journal, **Then** they see a record that includes when it happened, what changed, and the reason for the change.
3. **Given** the emotional-background window is available, **When** the user opens it, **Then** they see the current emotion levels represented as progress bars.
4. **Given** the emotional-background window is open, **When** the user hides it, **Then** the window is hidden without losing access to the rest of the conversation and can be shown again.
5. **Given** the user returns after a previous session, **When** they open the interface, **Then** the latest mood state and journal entries remain available.

---

### User Story 3 - Review Memory, News, and Communication Style (Priority: P3)

A user wants to inspect and manage what the character knows and how the character communicates. The interface provides separate tabs for Memory, News, and Communication Style. In Memory, the user can review and delete stored facts. In News, the user can see news items and open the original source. In Communication Style, the user can see what changed, why it changed, and reset adaptation.

**Why this priority**: These tabs make the character's memory, news context, and adaptation transparent and controllable, which are explicit product requirements and acceptance scenarios.

**Independent Test**: Can be fully tested by opening each tab: confirming a stored fact can be viewed and deleted in Memory, a news item can be opened from News, and a style change with reason is visible in Communication Style with a working Reset action.

**Acceptance Scenarios**:

1. **Given** the Memory tab is open and stored facts exist, **When** the user reviews the list, **Then** each fact is shown in a readable form that identifies what is remembered.
2. **Given** a fact is shown in Memory, **When** the user deletes it, **Then** the fact is removed from the list and is no longer shown after the view is refreshed or reopened.
3. **Given** the News tab is open, **When** the user views available news, **Then** news items are shown separately from fictional stories and each real news item provides a way to open its original source.
4. **Given** a news card appears in chat, **When** the user activates its source link, **Then** the original source opens.
5. **Given** the Communication Style tab is open, **When** the user reviews adaptation, **Then** they can see the current style settings, what changed, and the reason for each recorded change.
6. **Given** communication style has been adapted, **When** the user chooses Reset, **Then** adaptation returns to its default state and the interface shows the reset result.

---

### User Story 4 - Configure Providers and Sources Safely (Priority: P4)

A user with access to settings configures how the product connects to its services. In Settings, they can choose the language-model provider, manage news feed sources, and choose the emotion-evaluator provider. Sensitive credentials are never shown back to the user in readable form and never delivered into client-side code.

**Why this priority**: The product must be configurable for its required integrations while protecting secrets. This is required for operation but can be completed after the core conversation surface.

**Independent Test**: Can be fully tested by opening Settings, changing the language-model provider, news feed sources, and evaluator provider, saving, and confirming the values are applied while no secret value is exposed in the interface source or page content.

**Acceptance Scenarios**:

1. **Given** the Settings tab is open, **When** the user views it, **Then** they can see controls for the language-model provider, news feed sources, and emotion-evaluator provider.
2. **Given** the user edits provider or news-source settings, **When** they save the changes, **Then** the saved settings are used by the product and remain visible after reopening Settings.
3. **Given** a secret credential is already configured, **When** the user views Settings, **Then** the interface shows only that the secret is configured (not the stored value) and provides a write-only way to replace it; the previously saved secret is never shown or sent back to the screen.
4. **Given** a user is entering a new secret credential, **When** they use the show/hide control before saving, **Then** only the newly typed value is revealed or hidden, and the saved secret (if any) remains undisclosed.
5. **Given** a required setting is missing or invalid, **When** the user saves or uses a feature that depends on it, **Then** the interface shows a clear, actionable error without exposing secret values.

---

### Edge Cases

- What happens when the user tries to send an empty message? The send action is unavailable or the message is rejected with a clear explanation, and no empty message appears in history.
- What happens when conversation history is long? The user can still read recent messages, distinguish message types, and reach older content without losing context.
- What happens when there are no stored facts, no news items, no style changes, or no mood journal entries yet? Each tab shows an empty state that explains what will appear there.
- What happens when a news source is unavailable or a refresh fails? Previously available news remains visible when possible, and the user sees a clear error with a way to try again.
- What happens when the user deletes a memory fact that was just displayed? The item disappears and does not reappear as an active fact after refresh.
- What happens when the user triggers Retry multiple times? The same original user message is reused and no duplicate user messages are created.
- What happens when the character reply includes a fictional life story? The story is clearly marked as fiction and is not shown as a real news card or real-world source-backed news.
- What happens when the interface is used on a narrow screen? Chat, panel, tabs, and settings remain usable without hidden critical actions or overlapping content.
- What happens when the user switches theme or reopens the page? The interface remains readable and the previously saved conversation and settings remain available.
- What happens when a dependent capability is temporarily unavailable? The affected area shows an understandable error and allows the user to continue using unaffected areas.
- What happens when a secret credential is already configured and the user needs to change it? The Settings screen shows a configured status but does not display the stored value; the user replaces it by entering a new value.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST provide a web interface that lets a user hold a conversation with the character.
- **FR-002**: The conversation view MUST distinguish three message types: user messages, character messages, and news cards.
- **FR-003**: Each news card MUST show the news content and provide a link to its original source.
- **FR-004**: The system MUST visually distinguish fictional character stories from real news so users cannot confuse them.
- **FR-005**: Every character reply MUST provide feedback controls for positive (👍) and negative (👎) feedback.
- **FR-006**: The system MUST record and display the selected feedback state for a character reply after feedback is submitted.
- **FR-007**: The interface MUST show a visible "typing" state while a character reply is being generated.
- **FR-008**: The interface MUST show a clear error state and a "Retry" action when a reply cannot be completed.
- **FR-009**: Choosing "Retry" MUST re-request the failed reply without duplicating the original user message.
- **FR-010**: The interface MUST display a character panel that includes the character's current mood summary.
- **FR-011**: The interface MUST provide a mood change journal that shows, for each recorded change, the time, what changed, and the reason.
- **FR-012**: The interface MUST provide an emotional-background window that shows current emotion levels as progress bars.
- **FR-013**: The user MUST be able to show and hide the emotional-background window without losing conversation context.
- **FR-014**: The interface MUST provide a Memory tab that lists stored facts about the user/character context.
- **FR-015**: Users MUST be able to delete a stored fact from the Memory tab.
- **FR-016**: The interface MUST provide a News tab that lists available real news items separately from fictional stories.
- **FR-017**: The interface MUST provide a Communication Style tab that shows current style settings, what changed, and why each change happened.
- **FR-018**: The Communication Style tab MUST provide a Reset action that returns adaptation to its default state.
- **FR-019**: The interface MUST provide Settings for selecting the language-model provider, managing RSS news sources, and selecting the emotion-evaluator provider, including a safe way to configure or replace required secret credentials without revealing stored secrets.
- **FR-020**: The system MUST prevent secret credentials from appearing in user-visible settings fields, on-screen content, or any content delivered to the user's device. For an already saved secret, Settings MUST show only a configured/not configured status and MUST provide a write-only replacement input; the stored secret value MUST never be displayed or sent back to the screen. A show/hide control MAY reveal only the newly typed value before save.
- **FR-021**: The interface MUST preserve already visible conversation content when a dependent capability fails and MUST allow the user to retry the failed action.
- **FR-022**: The interface MUST be usable on wide and narrow screens, keeping primary actions (send, retry, feedback, tab navigation, settings save, delete fact, reset style) reachable.
- **FR-023**: The interface MUST allow a user to complete the product acceptance scenarios defined in the specification's "Product Acceptance Scenarios (from TZ Section 11)" section without using developer tools or direct data-store access.
- **FR-024**: The interface MUST use the existing conversation, character mood, memory, story, news, and style capabilities delivered by prior features rather than introducing a parallel source of truth for those domains.

### Key Entities *(include if feature involves data)*

- **Conversation Message**: A timeline item visible in chat; includes a type (user, character, or news card), content, time, and status (normal, typing, error).
- **News Card**: A conversation/timeline item representing a real news item; includes title/summary content and an original source link.
- **Fictional Story Item**: A character-life narrative shown to the user; marked as fiction and visually distinct from real news.
- **Mood Snapshot**: The current visible mood summary and the current emotion levels shown in the character panel and emotional-background window.
- **Mood Journal Entry**: A record of a mood change; includes time, affected emotion/aspect, change, and human-readable reason.
- **Memory Fact**: A stored fact the user can review and delete; includes the fact content and enough context to understand it.
- **Style Change Record**: A record of communication-style adaptation; includes what changed, why it changed, and when it changed.
- **Provider/Source Settings**: User-configurable connection settings for the language-model provider, news feed sources, and evaluator provider; sensitive credentials are stored separately from visible settings and are never read back to the screen after save (only configured/not configured status is shown).

## Product Acceptance Scenarios (from TZ Section 11) *(mandatory)*

### Scenario A - Memory persists across sessions

**Acceptance Scenarios**:

1. **Given** the user tells the character a fact about themselves in chat, **When** the user starts a new session and asks about that fact, **Then** the character response reflects the remembered fact and the fact is visible in the Memory tab.

### Scenario B - Mood change is visible and explained

**Acceptance Scenarios**:

1. **Given** an interaction causes the character's mood to change, **When** the user views the character panel and journal, **Then** the updated mood is visible and the journal contains a new entry with the reason for the change.

### Scenario C - Character story is consistent and marked as fiction

**Acceptance Scenarios**:

1. **Given** the character has life-story events available, **When** the user asks for a story about a character's friend, **Then** the story shown is consistent with known character timeline information and is clearly marked as fiction.

### Scenario D - Real news can be discussed and source opened

**Acceptance Scenarios**:

1. **Given** a real news item is available, **When** the user discusses it in chat or opens it from the News tab, **Then** the news item is shown as real news (not fiction) and the user can open its original source.

### Scenario E - Style adaptation is visible and resettable

**Acceptance Scenarios**:

1. **Given** the user gives a style preference or feedback that changes communication style, **When** the user opens the Communication Style tab, **Then** they can see what changed and why; **When** they choose Reset, **Then** adaptation returns to default.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In usability verification, at least 95% of test participants can send a message and identify which items are user messages, character messages, and real news cards without assistance.
- **SC-002**: In a test run of 20 forced reply-failure cases, 100% of cases keep the original user message visible and allow recovery through the "Retry" action without creating duplicate user messages.
- **SC-003**: In end-to-end acceptance testing, 100% of the five product acceptance scenarios (A-E) are completed through the web interface without direct data-store access or developer tools.
- **SC-004**: In usability verification, at least 90% of test participants can locate the mood reason, delete a memory fact, open a news source, and reset style adaptation on their first attempt.
- **SC-005**: All primary screens (chat, character panel, Memory, News, Communication Style, Settings) pass a manual review on a narrow mobile-size viewport and a wide desktop-size viewport with no blocked primary action.
- **SC-006**: Security review finds zero cases where a configured secret credential is exposed in visible settings, on-screen content, or content delivered to the user's device, including after save/reopen; Settings shows only configured/not configured status for stored secrets.

## Assumptions

- Features 001-005 already provide the underlying conversation, mood, memory, stories, news, and communication-style capabilities and their acceptance behavior; this feature provides the user-facing web interface for them.
- The existing "Diary" design direction and mockups in `design/` are the visual reference for layout, wording style, and component states; where a mockup detail conflicts with `ТЗ.md`, `ТЗ.md` takes precedence.
- "RSS news sources" is a user-facing settings term from the product requirements; users configure source locations, while secret credentials remain protected.
- A single active character and a single primary conversation context are sufficient for this feature, consistent with the current product scope.
- Authentication/authorization and multi-user account separation are out of scope unless introduced by prior features; settings access follows the existing product access model.
- Partial replies that fail before completion are not shown as final character messages; the user sees an error state and can use Retry (consistent with the established reliability decision).

## Dependencies

- Feature 001: message sending, reply generation, conversation history, retry behavior, and failure handling.
- Feature 002: current mood state and mood change journal data.
- Feature 003: character profile/persona context and memory facts view/delete behavior.
- Feature 004: fictional character stories and timeline-consistent story presentation.
- Feature 005: real news feed items, source links, and communication-style adaptation/reset behavior.
- Design handoff in `design/` (`README.md`, `STYLEGUIDE.md`, `tokens.css`, `mockups/`) for visual and layout guidance.
