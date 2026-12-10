# Feature Specification: Character Memory and Prompt Assembly

**Feature Branch**: `[003-character-memory-prompt]`  
**Created**: 2026-12-10  
**Status**: Draft  
**Input**: User description: "Фича 003: память персонажа и сборка промпта (разделы 2 и 5 ТЗ.md). После каждого обмена репликами модель извлекает важные факты о пользователе, о персонаже и о его друзьях и сохраняет их в отдельное хранилище. Повторы не плодятся, а устаревший факт обновляется. Прошлые разговоры сворачиваются в краткое содержание. При ответе в промпт попадают только релевантные текущему разговору факты и краткое содержание прошлых разговоров, а не вся история целиком. Промпт собирается из отдельных блоков по слоям ТЗ: устойчивые черты, текущее настроение (из фичи 002) и память. Для таймлайна историй (фича 004) и новостей (фича 005) оставлены пустые слоты. Персона описана в одном источнике: убрать дублирование между CharacterProfile.system_prompt и character_system.txt. Если извлечение фактов или суммаризация не удались, чат продолжает работать, а ответ не задерживается из-за памяти. Факты доступны фронту через API: список и удаление. Сама вкладка «Память» относится к фиче 007. Опирается на фичи 001 и 002. Ограничения и пути: AGENTS.md, STRUCTURE.md."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Character Remembers and Uses Relevant Context (Priority: P1)

A user chats with the character across multiple exchanges and sessions. After an exchange, the system captures important facts about the user, the character, and the character's friends. When the user returns or continues the conversation, the character's replies take into account relevant remembered facts and a compact summary of past conversations, instead of relying on the full raw conversation history.

**Why this priority**: This is the core value of the feature: the character feels like a consistent acquaintance who remembers what matters. Without selective memory and context in replies, the character cannot sustain meaningful long-term conversation.

**Independent Test**: Can be fully tested by telling the character a fact about the user, starting a new session, asking something related to that fact, and confirming the reply reflects the remembered fact without replaying the entire prior conversation.

**Acceptance Scenarios**:

1. **Given** a completed exchange where the user shared an important fact about themselves, **When** the fact extraction completes, **Then** the fact is stored as a memory record attributed to the user.
2. **Given** a completed exchange that reveals an important fact about the character or one of the character's friends, **When** the fact extraction completes, **Then** the fact is stored as a memory record attributed to the correct subject (character or that friend).
3. **Given** stored memory facts and a summarized past conversation exist, **When** the character generates a reply to a new user message, **Then** the reply context includes only memory facts relevant to the current conversation and the compact summary of past conversations, not the full raw history.
4. **Given** a fact was stored in a previous session, **When** the user starts a new session and raises a related topic, **Then** the character's reply is consistent with that stored fact.
5. **Given** past conversation content has been summarized, **When** the character responds in a later conversation, **Then** the summary is available as context so the character can continue coherently without access to the full raw transcript.

---

### User Story 2 - Memory Stays Accurate and Never Blocks the Chat (Priority: P1)

As conversations continue, the memory store remains clean and trustworthy: repeated facts are not duplicated, and facts that become outdated are updated. If memory extraction or conversation summarization fails for any reason, the chat continues normally and the user still receives a reply without extra delay caused by memory processing.

**Why this priority**: Memory is only useful if it stays accurate over time. At the same time, memory is an enhancement to conversation and must not become a point of failure or latency for the core chat experience.

**Independent Test**: Can be fully tested by repeating the same fact across exchanges and confirming only one current record exists, then changing that fact and confirming it is updated; separately, by forcing extraction/summarization failure and confirming the reply is still delivered without waiting for memory processing.

**Acceptance Scenarios**:

1. **Given** a fact that is already stored, **When** the user repeats the same fact in a later exchange, **Then** the system does not create a duplicate memory record.
2. **Given** a stored fact that is no longer true, **When** a later exchange provides a newer conflicting fact for the same subject, **Then** the stored record is updated to reflect the new fact and the outdated value is no longer presented as current.
3. **Given** memory extraction fails for an exchange, **When** the user sends a message, **Then** the character reply is still produced and delivered, and the failure does not block or delay the reply.
4. **Given** conversation summarization fails, **When** the character generates a later reply, **Then** the reply is still produced using the available context, and the failure does not block or delay the reply.
5. **Given** a memory-processing failure occurred, **When** the next exchange is processed successfully, **Then** memory capture resumes normally for new exchanges.

---

### User Story 3 - User Can Review and Remove Memory Facts (Priority: P2)

A user can see which facts the system has stored about them, the character, and the character's friends, and can delete a fact they do not want kept. The memory view is available through the client interface; the dedicated Memory tab presentation is handled by a later feature.

**Why this priority**: Visibility and control build trust. Users need a way to inspect and correct what the character "remembers", but the full tab UI can come later as long as the capability is available.

**Independent Test**: Can be fully tested by creating stored facts through conversation, retrieving the list of facts through the client interface, deleting one fact, and confirming it no longer appears and is no longer used in future replies.

**Acceptance Scenarios**:

1. **Given** memory facts exist, **When** the client requests the memory list, **Then** the system returns the stored facts with enough information to identify the subject and content of each fact.
2. **Given** a stored fact exists, **When** the user deletes that fact, **Then** the fact is removed from active memory and no longer appears in the memory list.
3. **Given** a fact was deleted, **When** the character generates a later reply where that fact would previously have been relevant, **Then** the deleted fact is not used as context.

---

### Edge Cases

- What happens when an exchange contains no important facts? No new memory record is created, and the conversation continues normally.
- What happens when an extracted fact is ambiguous (subject unclear)? The system stores it only when the subject can be identified reliably; otherwise it skips the uncertain fact rather than saving a wrong attribution.
- What happens when extraction produces multiple facts in one exchange? Each distinct fact is processed independently, with deduplication applied to each.
- What happens when a newer fact partially overlaps an existing one? The existing record is updated so the current version is preserved without keeping conflicting duplicates.
- What happens when memory storage is temporarily unavailable during extraction? The reply is not delayed; the failure is handled safely and the chat remains usable.
- What happens when there are no past conversations to summarize? The system omits the summary block content gracefully and still builds a valid reply context.
- What happens when many facts exist but only a few relate to the current message? Only the relevant subset is included in the reply context; unrelated facts are excluded.
- What happens when a user deletes a fact that was also reflected in a past-conversation summary? The fact is removed from active memory immediately; future summaries reflect the updated state when they are regenerated.
- What happens when memory extraction or summarization takes longer than expected? Reply generation does not wait for it; memory processing completes in the background or is skipped for that turn without affecting the delivered reply.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST extract important facts from each completed exchange (a user message and the character's reply) covering, when present, information about the user, the character, and the character's friends.
- **FR-002**: System MUST store extracted facts in a dedicated memory store separate from the raw conversation transcript, with each fact attributed to its subject (user, character, or a named friend).
- **FR-003**: System MUST prevent duplicate memory records for the same fact and MUST update an existing record when a newer exchange provides a conflicting or superseding fact for the same subject.
- **FR-004**: System MUST produce a compact summary of past conversations that can be used as context for future replies without requiring the full raw transcript.
- **FR-005**: When generating a character reply, the system MUST include only memory facts relevant to the current conversation and the compact summary of past conversations; it MUST NOT include the full raw conversation history as the default reply context.
- **FR-006**: System MUST assemble the character reply context from separate blocks corresponding to the product data layers: stable character traits, current mood, and memory. The assembly MUST reserve separate empty slots for life-story timeline context and news context so those future features can be added without redefining the existing layers.
- **FR-007**: System MUST maintain the character's persona description in a single canonical source so there are no conflicting duplicates to keep in sync.
- **FR-008**: If fact extraction or conversation summarization fails, times out, or produces unusable output, the system MUST continue the chat flow, MUST deliver the character reply without waiting for memory processing, and MUST NOT corrupt existing memory records.
- **FR-009**: System MUST make stored memory facts retrievable through the client interface as a list and MUST allow a user to delete an individual memory fact through the client interface.
- **FR-010**: System MUST exclude deleted memory facts from future reply context immediately after deletion.
- **FR-011**: System MUST keep memory capture and reply generation decoupled so that memory processing never delays the user-visible reply.
- **FR-012**: System MUST document, in product documentation, how each reply-context block (stable traits, current mood, memory, and reserved future slots) influences the character's response.

### Key Entities *(include if feature involves data)*

- **Memory Fact**: A stored piece of important information extracted from conversation. Key attributes: subject (user, character, or friend), content, source exchange, creation/update time, and active status. A fact is updated in place when superseded rather than duplicated.
- **Conversation Summary**: A compact representation of earlier conversation content used to preserve continuity without keeping full raw history in reply context. Key attributes: covered conversation scope, summary content, and last updated time.
- **Reply Context**: The assembled context used to generate a character reply. Composed of separate blocks: stable character traits, current mood, memory (relevant facts plus conversation summary), and reserved empty slots for future life-story and news context.
- **Canonical Persona Description**: The single authoritative description of the character's persona and voice used by reply generation, with no competing duplicate source.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In a scripted acceptance scenario, a fact shared by the user in one session is reflected in the character's reply in a later session in at least 95% of test runs.
- **SC-002**: In a set of 20 repeated or updated-fact test exchanges, 0 duplicate active records are created for the same fact and 100% of superseded facts show the latest value as current.
- **SC-003**: When memory extraction or summarization is forced to fail, 100% of user messages still receive a character reply outcome, and the user sees the reply start with no added waiting caused by memory processing compared with normal chat.
- **SC-004**: For a reply-generation scenario with at least 30 stored facts, only facts relevant to the current conversation plus the conversation summary are included in reply context, and the full raw transcript is not included by default.
- **SC-005**: 100% of stored memory facts can be listed and individually deleted through the client interface, and a deleted fact is absent from subsequent memory lists and subsequent reply context.
- **SC-006**: Product documentation contains a clear description of every reply-context block (stable traits, current mood, memory, life-story slot, news slot) and how each influences the character's response, verifiable by review.

## Assumptions

- Features 001 (basic chat and delivery reliability) and 002 (emotion model and current mood) are available; this feature builds on their conversation flow and mood state.
- An "exchange" means one user message and the corresponding character reply.
- Fact relevance is determined by the system based on the current conversation topic and recent user message; the first version does not require manual relevance tagging by the user.
- Conversation summaries are compact and updated incrementally as conversations grow; exact summarization cadence is an implementation concern.
- Memory extraction and summarization run outside the user-visible reply path (after reply delivery or in parallel) so they do not add latency to the reply.
- The dedicated Memory tab UI is out of scope for this feature and will be delivered by feature 007; this feature provides the memory data and client-facing list/delete capability.
- Life-story timeline (feature 004) and news (feature 005) are out of scope except for reserved empty context slots in prompt assembly.
- When a fact cannot be attributed confidently to the user, the character, or a named friend, it is skipped rather than stored with a guessed subject.
