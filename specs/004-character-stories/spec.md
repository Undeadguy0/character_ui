# Feature Specification: Character Life Stories

**Feature Branch**: `004-character-stories`  
**Created**: 2026-12-10  
**Status**: Draft  
**Input**: User description: "Фича 004: собственные истории персонажа (раздел 6 ТЗ.md). Между разговорами у персонажа происходят события с учётом прошедшего времени. Они генерируются при следующем обращении по времени с прошлого раза, без фоновых тиков, и пишутся в таймлайн. Новая история опирается на таймлайн, устойчивые черты и друзей персонажа и проверяется на противоречия с таймлайном. Если противоречие нужно по сюжету, оно объясняется в самой истории. События жизни меняют настроение через оценщик из фичи 002 и пишутся в журнал с причиной «событие». Насколько личную историю рассказывает персонаж, зависит от доверия, а как часто он сам поднимает темы, зависит от интереса (раздел 3). Истории помечены как вымысел и хранятся отдельно от новостей. Таймлайн подставляется в свой слот промпта из фичи 003. Если генерация или проверка истории не удалась, чат продолжает работать. Таймлайн доступен фронту через API. Отображение относится к фиче UI. Опирается на фичи 001–003. Ограничения и пути: AGENTS.md, STRUCTURE.md."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Character Lives Between Conversations (Priority: P1)

A user returns to the chat after some time has passed. Before the character replies, the system notices the elapsed time since the previous interaction and generates one or more life events that plausibly happened to the character during that gap. The events are recorded in the character's timeline so the character has a continuous life story across sessions.

**Why this priority**: This is the core value of the feature. Without off-screen life events generated on return, the character feels frozen between conversations and cannot share believable personal updates.

**Independent Test**: Can be fully tested by completing a conversation, simulating a later return after a meaningful time gap, triggering the next user interaction, and confirming that new timeline entries appear for the gap period and are available for the character's next reply.

**Acceptance Scenarios**:

1. **Given** a previous interaction timestamp exists and a meaningful amount of time has passed, **When** the user sends the next message, **Then** the system generates life events for the elapsed period and stores them in the timeline before using them in reply context.
2. **Given** a meaningful time gap has passed, **When** life events are generated, **Then** each stored event records when it happened within the gap, what happened, and that it is a fictional character story.
3. **Given** the user returns after multiple separate gaps across different days, **When** they interact again after each gap, **Then** the timeline accumulates events in chronological order and reflects the character's ongoing life.
4. **Given** no meaningful time has passed since the last interaction, **When** the user sends another message, **Then** the system does not create duplicate or filler life events for that same moment.

---

### User Story 2 - Life Events Shape Mood and Remain Safe on Failure (Priority: P1)

When a life event happens to the character, it affects the character's current mood through the same emotion evaluation mechanism used for conversation (feature 002). Each resulting mood change is recorded in the mood journal with a reason that identifies it as a life event. If story generation or story consistency checking fails, the chat still continues and the user still receives a reply.

**Why this priority**: Life events must influence how the character feels to make the character believable, and mood-journal traceability is required by the product. At the same time, story generation is an enhancement and must never break the core chat.

**Independent Test**: Can be fully tested by generating a clearly positive or negative life event on return and confirming the mood state and mood journal record a life-event-caused change; separately, by forcing story generation or checking to fail and confirming the user message still gets a normal reply.

**Acceptance Scenarios**:

1. **Given** a life event is generated, **When** the event is processed, **Then** the system evaluates its emotional impact using the emotion evaluation mechanism from feature 002 and applies the result to the current mood.
2. **Given** a life event changes mood, **When** the change is applied, **Then** the mood journal contains an entry that identifies the cause as a life event and links the change to that event.
3. **Given** story generation fails, times out, or returns unusable output, **When** the user sends a message, **Then** no broken timeline entry is stored, mood is not changed by that failed event, and the chat reply continues normally.
4. **Given** story consistency checking fails, **When** the user sends a message, **Then** the system does not store an unverified contradictory event and the chat reply continues normally.
5. **Given** life-event mood evaluation fails, **When** the event is being processed, **Then** the system follows the established emotion-evaluation failure behavior (no invented mood change) and the chat reply continues normally.

---

### User Story 3 - Stories Are Consistent with Character and Timeline (Priority: P2)

A returning user hears about events that make sense for this specific character. New stories are grounded in the character's stable traits, existing timeline, and friends/relationships. The system checks new stories against the timeline to avoid contradictions. If a contradiction is intentionally needed for a plot turn, the story itself explains the contradiction.

**Why this priority**: Consistency is what makes the character feel real over time. Contradictory stories break trust and make the timeline unusable as context.

**Independent Test**: Can be fully tested by seeding a character with known friends and timeline events, generating a new story after a time gap, and confirming the story references compatible facts and does not silently conflict with existing timeline entries.

**Acceptance Scenarios**:

1. **Given** a character has stable traits, friends, and existing timeline entries, **When** a new life event is generated, **Then** the event is compatible with those traits, relationships, and prior timeline facts.
2. **Given** a newly generated story would contradict an existing timeline fact, **When** consistency checking runs, **Then** the system does not store the contradictory story as-is.
3. **Given** a plot-relevant contradiction is intentionally introduced, **When** the story is stored, **Then** the story text includes an in-story explanation that makes the contradiction understandable in context.
4. **Given** a generated story mentions a friend or relationship, **When** the story is stored, **Then** that friend or relationship matches the character's known relationships or is introduced in a way that does not conflict with existing character facts.

---

### User Story 4 - Character Shares Stories Based on Trust and Interest (Priority: P2)

The character uses life stories naturally in conversation. How personal or sensitive the shared story is depends on the current trust level: low trust yields casual, non-intimate updates, while higher trust allows more personal stories. How often the character proactively brings up their own life topics depends on the current interest level.

**Why this priority**: This connects life stories to the existing emotional model and makes disclosure feel socially believable rather than random.

**Independent Test**: Can be fully tested by placing the character in low-trust and high-trust states with available timeline events and confirming the level of personal disclosure differs; separately, by comparing low-interest and high-interest states and confirming proactive life-topic initiation differs.

**Acceptance Scenarios**:

1. **Given** timeline events exist and trust is low, **When** the character shares a life story, **Then** the shared content stays general and avoids intimate personal details.
2. **Given** timeline events exist and trust is high, **When** the character shares a life story, **Then** the character may share a more personal story while remaining consistent with the timeline.
3. **Given** interest is low, **When** the character responds, **Then** the character rarely initiates their own life topics unprompted.
4. **Given** interest is high and relevant timeline events exist, **When** the character responds, **Then** the character is more likely to proactively bring up an appropriate life event or life topic.
5. **Given** no suitable timeline event exists for proactive sharing, **When** the character responds, **Then** the character does not invent an off-timeline story on the spot and continues the conversation naturally.

---

### User Story 5 - Timeline Is Available as Context and Through the Client Interface (Priority: P3)

The character's timeline is usable by the system and visible to client applications. Timeline entries are included in the dedicated prompt slot reserved by feature 003 so replies can reflect recent life events. The timeline can be retrieved through the client interface; visual presentation of the timeline is handled by a later UI feature.

**Why this priority**: Timeline access enables both coherent replies and future UI work. The data must be available even before the dedicated timeline screen exists.

**Independent Test**: Can be fully tested by generating timeline entries, requesting the timeline through the client interface, and confirming the entries are returned; separately by confirming a reply context includes timeline content in the reserved prompt slot.

**Acceptance Scenarios**:

1. **Given** timeline entries exist, **When** the client requests the timeline, **Then** the system returns the stored entries in chronological order with enough information to identify when the event happened, what happened, and that it is fictional.
2. **Given** timeline entries exist, **When** the character reply context is assembled, **Then** the timeline is inserted into the reserved timeline prompt slot defined by feature 003.
3. **Given** no timeline entries exist, **When** the client requests the timeline or the prompt is assembled, **Then** the system returns an empty timeline/result and keeps the prompt valid without timeline content.
4. **Given** timeline entries and news items both exist, **When** the client retrieves timeline data, **Then** only life-story timeline entries are returned and news items are not mixed into the timeline.

---

### Edge Cases

- What happens when the elapsed time is very small (for example, a few seconds or minutes)? The system treats it as no meaningful gap and does not generate filler life events.
- What happens when the elapsed time is very large (days or weeks)? The system generates a plausible, bounded set of life events that summarizes the gap without creating an excessive backlog.
- What happens when there is no previous interaction timestamp (first-ever interaction)? The system does not invent a backfilled life history for a past gap and proceeds with normal chat.
- What happens when story generation produces an event that conflicts with stable traits or known friends? The event is rejected or revised before storage so the timeline remains consistent.
- What happens when a contradiction is needed for narrative continuity? The stored story includes an explicit in-story explanation; unexplained contradictions are not stored.
- What happens when mood evaluation for a life event is unavailable? The event is not allowed to create an invented mood change; chat continues and the failure is handled safely.
- What happens when the timeline prompt slot would become too large? Only the most relevant/recent timeline entries needed for the current reply are included, while the full timeline remains stored and retrievable through the client interface.
- What happens when story generation is triggered twice for the same gap (for example, repeated/retried request)? The system does not create duplicate timeline events for an already processed gap.
- What happens when a user asks about a private topic but trust is low? The character may acknowledge the topic but limits disclosure to non-intimate life-story details.
- What happens when news and life stories are available at the same time? The system keeps them as separate sources: life stories remain fictional timeline entries, and news remains verifiable sourced content.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST determine the elapsed time since the previous user interaction at the moment of the next user interaction, without using background ticks or scheduled polling.
- **FR-002**: System MUST generate character life events only when the elapsed time represents a meaningful gap and MUST record generated events in the character timeline.
- **FR-003**: Each timeline entry MUST include, at minimum: the event time or time period, event content, creation context indicating it was generated as an off-screen life event, and a fiction marker.
- **FR-004**: System MUST generate new life events using the character's existing timeline, stable traits, and known friends/relationships as grounding context.
- **FR-005**: System MUST check newly generated life events for contradictions against the existing timeline before storing them.
- **FR-006**: If a contradiction is intentionally required by a story, the stored story MUST contain an explicit in-story explanation of that contradiction; unexplained contradictory events MUST NOT be stored.
- **FR-007**: System MUST evaluate each stored life event's emotional impact through the emotion evaluation mechanism established by feature 002 and apply the resulting mood change to the current mood.
- **FR-008**: System MUST record every mood change caused by a life event in the mood journal with a reason that identifies the cause as a life event.
- **FR-009**: System MUST control life-story disclosure by current trust level: lower trust limits disclosure to non-intimate stories, while higher trust allows more personal stories.
- **FR-010**: System MUST control proactive life-topic initiation by current interest level: lower interest reduces unprompted life-topic sharing, while higher interest increases it when suitable timeline events exist.
- **FR-011**: System MUST keep fictional life stories separate from verifiable news items in storage, prompt context, and client-facing timeline retrieval.
- **FR-012**: System MUST include relevant timeline content in the dedicated timeline slot of the prompt assembly defined by feature 003.
- **FR-013**: System MUST make the timeline retrievable through a client-facing interface that returns timeline entries separately from news.
- **FR-014**: If life-event generation, consistency checking, or mood evaluation for a life event fails, the system MUST continue the chat flow, MUST deliver the character reply without blocking on story recovery, and MUST NOT persist a broken or contradictory timeline entry.
- **FR-015**: System MUST prevent duplicate timeline entries when the same elapsed gap is processed more than once.

### Assumptions

- A "meaningful gap" is a product-configurable threshold; for initial behavior, gaps shorter than a few minutes do not create life events, while longer gaps may create one or a small number of plausible events.
- For very long gaps, the system prefers a small number of plausible summary-like events over an excessive day-by-day backlog.
- The first interaction has no prior timestamp gap to process; the character's baseline backstory comes from stable traits, not auto-generated past-gap events.
- "Fiction" means the event is part of the character's invented life story and is not presented as a verifiable real-world news fact.
- Story consistency checking is performed by the system before timeline storage; the exact checking method is an implementation decision.
- The client-facing timeline interface exposes stored timeline data; timeline visualization and screen layout are out of scope for this feature (UI feature).
- Trust and interest thresholds/curves reuse the existing emotion/state model from features 002 and 003; this feature defines how those values influence story disclosure and initiative, not new emotion axes.

### Key Entities *(include if feature involves data)*

- **Life Story Event (Timeline Entry)**: A fictional event in the character's off-screen life. Key attributes: event time/period, narrative content, fiction marker, source context (generated from elapsed gap), optional related friends/subjects, optional mood-impact summary, and optional contradiction explanation.
- **Timeline**: The chronological collection of life story events for the character. It is separate from news and separate from conversation transcript.
- **Story Generation Context**: The information used to create a new event: elapsed time gap, existing timeline, stable character traits, known friends/relationships, and current mood/trust/interest signals relevant to disclosure.
- **Life-Event Mood Journal Entry**: A mood journal record caused by a life story event, including the reason categorized as a life event and the applied mood change trace.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In a test where a meaningful time gap is simulated before the next interaction, at least one new timeline entry is created for that gap in 95% of successful runs.
- **SC-002**: In consistency review scenarios with a seeded timeline, 100% of stored life events are either consistent with existing timeline facts or contain an explicit in-story explanation for an intentional contradiction.
- **SC-003**: In failure-injection scenarios (story generation failure, consistency-check failure, or life-event mood evaluation failure), 100% of user messages still receive a normal chat response and no broken timeline entry is stored.
- **SC-004**: In scenarios where a generated life event has a clear emotional direction, the mood journal records a corresponding life-event-caused change in 95% of successful runs.
- **SC-005**: In controlled trust-level scenarios, reviewers can distinguish low-trust and high-trust story disclosure correctly in at least 90% of evaluated cases.
- **SC-006**: In controlled interest-level scenarios, the character proactively raises an own life topic at least twice as often in high-interest conditions as in low-interest conditions when suitable timeline events exist.
- **SC-007**: 100% of client timeline retrieval results contain only fictional timeline entries and no verifiable news items.
