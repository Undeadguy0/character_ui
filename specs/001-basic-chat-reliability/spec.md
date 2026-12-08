# Feature Specification: Basic Chat and Delivery Reliability

**Feature Branch**: `[001-basic-chat-reliability]`  
**Created**: 2026-12-08  
**Status**: Draft  
**Input**: User description: "Фича 001: базовый чат и надёжность доставки. Пользователь отправляет сообщение персонажу и видит ответ, который появляется постепенно, с индикатором «печатает…». Сообщение пользователя сохраняется до обращения к LLM и не теряется при сбое модели, сети или перезапуске сервера. При ошибке ответа в чате видно состояние ошибки и кнопка «Повторить», которая заново запрашивает ответ без дублирования сообщения пользователя. История переписки сохраняется между сессиями и загружается при открытии чата. Персонаж пока простая заглушка с системным промптом: эмоции, память, истории и новости делаются в следующих фичах. Источник: ТЗ.md, разделы про надёжность и интерфейс; ограничения и пути: AGENTS.md, STRUCTURE.md."

## Clarifications

### Session 2026-12-08

- Q: When a character reply fails partway through (after some text has already appeared), should the partial text remain visible on screen with the error and Retry button? → A: Hide the partial text when the failure happens and show only the error state plus Retry (no partial reply content visible).
- Q: If the user closes or reloads the chat page while the character's reply is still being generated, what should they see when they open the chat again? → A: Automatically restart generating the reply when the chat is opened again (no manual Retry needed for this case).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Send a Message and See a Gradual Reply (Priority: P1)

A user opens the chat, types a message, and sends it to the character. The chat
shows that the character is typing, then the character's reply appears
progressively until the full answer is visible. The character responds as a
consistent persona using a fixed character prompt (a simple stub persona for
this feature).

**Why this priority**: This is the core product value: a conversation with a
character. Without sending and receiving a visible reply, no other feature
delivers value.

**Independent Test**: Can be fully tested by opening the chat, sending one
message, and confirming that a typing indicator appears and a character reply is
fully displayed in the conversation.

**Acceptance Scenarios**:

1. **Given** the chat is open and empty, **When** the user submits a
   non-empty message, **Then** the message appears in the conversation as a user
   message and the character typing indicator becomes visible.
2. **Given** the user has sent a message, **When** the character starts
   responding, **Then** the reply text appears progressively (not only as a
   single instant block) until the complete reply is shown.
3. **Given** the character reply is fully received, **When** the user looks at
   the conversation, **Then** the typing indicator is no longer visible and the
   complete character reply remains in the conversation.
4. **Given** the user sends a message, **When** the character replies,
   **Then** the reply reflects the configured stub persona rather than a generic
   system error or empty response.

---

### User Story 2 - No Message Loss and Safe Retry on Failure (Priority: P2)

A user sends a message, but reply generation fails (generation service error,
network problem, or service restart). The user's message remains visible in the
chat.
The chat shows a clear error state for the failed reply and offers a Retry
action. Choosing Retry requests the reply again without creating a duplicate
user message.

**Why this priority**: Reliability is a core requirement of the product.
Losing user messages or duplicating them on retry breaks trust and makes the
chat unusable under real-world failures.

**Independent Test**: Can be fully tested by sending a message, forcing a reply
failure, confirming the user message remains visible with an error state and
Retry action, then retrying and confirming only one user message exists and one
successful reply is produced.

**Acceptance Scenarios**:

1. **Given** the user submits a message, **When** the system accepts it for
   processing, **Then** the user message is saved before reply generation begins.
2. **Given** a saved user message is waiting for a reply, **When** reply
   generation fails due to a generation, network, or service interruption,
   **Then** the user message remains visible, the conversation shows an error
   state for that reply, and a Retry action is available.
3. **Given** a failed reply state is shown, **When** the user chooses Retry,
   **Then** the system re-requests the character reply for the same user message
   and does not create a second copy of that user message.
4. **Given** a reply was interrupted after partial output, **When** the failure
   is shown, **Then** the partial reply text is hidden and only the error state
   and Retry action are visible for that reply; **When** the user retries,
   **Then** the conversation ends up with a single coherent character reply
   outcome for that message (either a completed retry or a visible error state)
   and no duplicated user message.
5. **Given** the service restarts after the user message was saved, **When** the
   user reopens the chat, **Then** the previously sent user message is still
   present in the conversation history.
6. **Given** reply generation was interrupted (page closed/reloaded or service
   restarted) before completion, **When** the user opens the chat again,
   **Then** the saved user message is visible and the system automatically
   restarts reply generation for that message without requiring the user to
   press Retry.

---

### User Story 3 - Resume Conversation Across Sessions (Priority: P3)

A user returns to the chat later (new browser session or after restart) and sees
the previous conversation history. They can continue the conversation from where
it left off.

**Why this priority**: Persistent history makes the chat feel continuous and
prevents context loss between visits. It also supports the reliability promise
that conversation data is not lost.

**Independent Test**: Can be fully tested by exchanging messages, closing and
reopening the chat, and confirming the previous messages are loaded in the same
order and the user can send a new message.

**Acceptance Scenarios**:

1. **Given** a conversation with existing messages, **When** the user opens the
   chat in a new session, **Then** previously saved messages are loaded and
   displayed in their original order.
2. **Given** conversation history is loaded, **When** the user sends a new
   message, **Then** the new message and its reply are appended to the existing
   conversation and are available on the next reopen.
3. **Given** there is no previous conversation, **When** the user opens the chat,
   **Then** the chat shows an empty conversation state without errors.

---

### Edge Cases

- What happens when the user tries to send an empty or whitespace-only message?
  The system does not create a saved user message and does not start reply
  generation.
- What happens when the user sends another message while a reply is still in
  progress? The system prevents conflicting duplicate submissions by keeping the
  send action unavailable until the current reply completes or fails.
- What happens when the connection is interrupted mid-reply? The user message
  remains saved; the reply shows an error state with Retry; no duplicate user
  message is created.
- What happens when Retry is used more than once? Each retry attempts a reply
  for the same original user message and never creates an additional user
  message.
- What happens when a partial character reply was shown before failure? The
  partial text is hidden when the failure is presented; the user sees only the
  error state and Retry action. On retry, the new attempt replaces the failed
  attempt outcome so the conversation does not contain duplicated or mixed reply
  fragments for the same attempt.
- What happens when the chat history contains many messages? The chat loads and
  displays the saved conversation in order without losing messages.
- What happens when the service restarts during reply generation or the user
  closes/reloads the page mid-reply? After reopen, the saved user message is
  visible and the system automatically restarts reply generation for that
  interrupted message. If that automatic restart fails, the reply shows a visible
  error state with Retry.
- What happens when the user closes or reloads the page during generation and
  returns later? The interrupted reply is not left silently missing; generation
  restarts automatically on reopen.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST allow a user to submit a non-empty text message to the
  character from the chat interface.
- **FR-002**: System MUST display each submitted user message in the
  conversation as a distinct user-authored message.
- **FR-003**: System MUST persist a user message before starting character reply
  generation.
- **FR-004**: System MUST show a visible typing indicator while the character
  reply is being generated.
- **FR-005**: System MUST display the character reply progressively as it is
  produced, so the user can read partial output before completion.
- **FR-006**: System MUST mark the reply as complete when generation finishes and
  remove the typing indicator.
- **FR-007**: System MUST preserve saved user messages and any completed
  character replies across service restarts and new user sessions.
- **FR-008**: System MUST load and display conversation history in original
  chronological order when the chat is opened.
- **FR-009**: System MUST show a user-visible error state for a reply that
  cannot be completed because of a generation, network, or service failure.
- **FR-010**: System MUST provide a Retry action for a failed reply.
- **FR-011**: System MUST perform Retry against the same original user message
  and MUST NOT create a duplicate user message.
- **FR-012**: System MUST keep the conversation usable after a failure: already
  saved messages remain visible and the user can retry or continue in a later
  session.
- **FR-018**: When the chat is opened and the latest user message has no
  completed reply (because generation was interrupted by a page close/reload or
  service restart), the system MUST automatically restart reply generation for
  that message without requiring a manual Retry action.
- **FR-013**: System MUST prevent submission of empty or whitespace-only
  messages.
- **FR-014**: System MUST prevent duplicate send/retry submissions for the same
  in-flight reply attempt.
- **FR-015**: System MUST use a fixed stub character persona for replies in this
  feature (consistent name/role/tone defined by a system prompt), without
  emotions, memory extraction, life stories, or news behavior.
- **FR-016**: System MUST distinguish message authorship in the conversation
  (user versus character) so users can follow the dialogue.
- **FR-017**: When reply generation fails after partial output, the system MUST
  hide the partial reply text and show only the error state and Retry action for
  that reply attempt.

### Assumptions

- This feature covers a single conversation context; multi-conversation
  management is out of scope.
- The stub persona is sufficient for this feature; rich personality layers,
  mood, memory, stories, and news are explicitly deferred to later features.
- "Progressively" means the user observes reply text appearing in increments
  before completion; exact chunking is not specified.
- Message history is available to the same user/environment opening the chat;
  user authentication and multi-user account separation are not specified by this
  feature.
- Retry is available for a failed reply attempt and is triggered by an explicit
  user action. The only exception is an interrupted in-progress reply detected on
  chat reopen, which is automatically restarted once.
- A partially generated reply that fails is not presented as a successful final
  answer and its partial text is not left visible; the error state with Retry
  takes precedence until a retry completes.

### Key Entities *(include if feature involves data)*

- **Conversation**: The ordered chat session history shown to the user; contains
  messages and preserves continuity across sessions.
- **Message**: A single conversation entry with author role (user or character),
  text content, creation time, and display status (in progress, completed, or
  failed).
- **Reply Attempt**: The generation outcome associated with a specific user
  message; can complete successfully, fail, or be retried without duplicating
  the original user message.
- **Character Persona (Stub)**: The fixed identity and tone instructions used to
  produce character replies in this feature.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of successfully submitted user messages remain visible in the
  conversation after a reply failure, service restart, or page reopen.
- **SC-002**: In 100% of tested failure-then-retry cases, retry produces no
  duplicate user message and results in exactly one final reply outcome for that
  user message.
- **SC-003**: Users see a typing indicator within 1 second of submitting a
  message in 95% of attempts under normal operating conditions.
- **SC-004**: Users see the first visible portion of a character reply within
  3 seconds of submission in 95% of successful attempts under normal operating
  conditions.
- **SC-005**: 95% of users can complete the primary flow (send message, receive
  complete reply, reopen chat, and see history) on the first attempt without
  assistance.
- **SC-006**: 100% of forced reply-generation failures display a visible error
  state and an available Retry action.
- **SC-007**: In 100% of tested page-reload or service-restart interruptions
  during reply generation, reopening the chat automatically restarts reply
  generation for the interrupted message without user action.
