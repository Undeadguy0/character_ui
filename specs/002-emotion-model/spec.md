# Feature Specification: Character Emotion Model

**Feature Branch**: `[002-emotion-model]`  
**Created**: 2026-12-08  
**Status**: Draft  
**Input**: User description: "Фича 002: эмоциональная модель персонажа (раздел 3 ТЗ.md). У персонажа есть эмоциональное состояние (радость, гнев, грусть, страх и др. по ТЗ), которое сохраняется между сессиями. После каждой реплики пользователя её эмоциональный эффект оценивается, и состояние обновляется по правилам из ТЗ, в допустимых границах. Со временем эмоции затухают к базовому уровню. Каждое изменение записывается в журнал с причиной. Текущее состояние влияет на ответ персонажа. Если оценка не удалась, чат продолжает работать, а состояние остаётся прежним. Состояние доступно фронту через API; визуализация — в фиче 007. Опирается на фичу 001. Ограничения и пути: AGENTS.md, STRUCTURE.md."

## Clarifications

### Session 2026-12-08

- Q: Should the character’s mood be updated before the reply is written, so the reply can reflect the new mood? → A: Save user message first, then evaluate/apply mood, then generate the reply using that updated mood.

### Session 2026-12-09

- Q: When the emotion evaluator fails or returns unusable data, should the character’s mood stay exactly the same for that message? → A: Leave mood unchanged (no mood-change journal entry) and show the user a visible error notice while the chat reply continues.
- Q: Which confidence threshold (c0) should the character use before a user message can change its mood at all? → A: c0 = 0.5 (the ТЗ §3 value).
- Q: How long should each emotion take to fade halfway back to its baseline (the half-life h), and what unit should store it? → A: Store half-life in hours; short-lived emotions settle in ~2–4 h, interest ~6 h, trust ~24–48 h.
- Q: Which set of change-cause labels should the emotion journal store for each entry? → A: `user_message`, `character_message`, `life_event`, `news_reaction` (plus `system` for non-conversational causes) — matching the evaluator input sources.
- Q: In what order should the mood journal be returned so the character panel can show the most relevant recent changes first? → A: Newest first (reverse chronological), with a limit for older entries.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Mood Updates After a User Message and Shapes the Reply (Priority: P1)

A user chats with the character (feature 001). After the user sends a message, the system evaluates the emotional effect of that message and updates the character's mood. The character's next reply reflects the updated emotional state (for example, tone and openness change in a way consistent with the new mood) while staying in character.

**Why this priority**: This is the core value of the feature: the character stops being emotionally flat and starts reacting to what the user says. Without a mood update that influences the reply, the emotion model delivers no visible product value.

**Independent Test**: Can be fully tested by starting a conversation, sending a message with a clear emotional meaning, and confirming that (a) the stored mood changes in the expected direction within allowed bounds and (b) the character's reply is consistent with the updated mood.

**Acceptance Scenarios**:

1. **Given** a character with a known current mood, **When** the user sends a message whose emotional effect is evaluated successfully, **Then** the relevant emotion values change according to the evaluation result and the configured mood-update rules, and the new mood is saved.
2. **Given** an emotion is already near the upper or lower bound of its allowed range, **When** an update would push it further, **Then** the resulting value remains within the allowed range and does not overflow or underflow.
3. **Given** the mood was updated for a user message before reply generation, **When** the character generates the reply to that message, **Then** the reply takes the updated mood into account as part of the character's context.
4. **Given** the user sends several messages in a row, **When** each message is evaluated, **Then** each evaluation is applied to the mood state that resulted from the previous update (including any time-based change since the last update).

---

### User Story 2 - Mood Persists Across Sessions and Returns Toward Baseline Over Time (Priority: P2)

A user returns to the chat after some time. The character's mood is not reset to a blank state: it reflects the last saved mood, adjusted for the time that has passed so that emotions have moved toward their baseline levels. The user experiences a character whose mood is continuous but naturally settles.

**Why this priority**: Persistence makes the character feel continuous across sessions, and time-based settling prevents one strong moment from freezing the character's mood forever. Both are required by the product definition.

**Independent Test**: Can be fully tested by producing a mood change, closing/reopening the chat after a known elapsed time, and confirming the loaded mood equals the last saved mood relaxed toward each emotion's baseline for that elapsed time.

**Acceptance Scenarios**:

1. **Given** a mood was saved during a previous session, **When** the user opens a new session, **Then** the system loads that saved mood as the starting point for the session.
2. **Given** a saved mood differs from the character's baseline and time has passed since the last mood update, **When** the mood is read for the next interaction, **Then** each emotion value has moved toward its baseline by an amount consistent with the elapsed time and that emotion's settling speed, without background processing.
3. **Given** no time has passed since the last update, **When** the mood is read, **Then** the mood values remain unchanged except for any newly applied evaluation.
4. **Given** a very long time has passed since the last update, **When** the mood is read, **Then** emotion values are close to their baseline levels and remain within the allowed range.

---

### User Story 3 - Every Mood Change Is Explainable in a Log (Priority: P2)

A user (or product reviewer) can inspect a journal of mood changes. Each entry shows when the change happened, which emotion changed, how much it changed, why it changed (the triggering user message or life event), and how confident the evaluation was.

**Why this priority**: The mood system must be transparent and debuggable. The log is also the acceptance evidence for "mood changed for a reason" required by the product scenario.

**Independent Test**: Can be fully tested by triggering one mood update, then reading the mood journal and confirming it contains a new entry with time, emotion axis, applied delta, reason, and evaluator confidence.

**Acceptance Scenarios**:

1. **Given** a user message causes a mood update, **When** the update is applied, **Then** the journal records one entry per changed emotion axis that includes time, emotion axis, applied change, reason, source of the change, and evaluator confidence.
2. **Given** several mood changes have occurred, **When** the journal is viewed, **Then** the newest entries appear first and each entry remains traceable to its cause.
3. **Given** an evaluation produces no effective change (for example, confidence is too low), **When** the evaluation completes, **Then** the system records no misleading mood-change entry and the mood values remain unchanged.

---

### User Story 4 - Evaluator Failure Does Not Break the Chat (Priority: P1)

A user sends a message while the emotion evaluator is unavailable or returns an invalid result. The chat continues normally: the character still replies, the user's message is not lost, and the character's mood remains exactly as it was before the failed evaluation.

**Why this priority**: The emotion model is an enhancement to the chat, not a single point of failure. A third-party evaluator outage must not damage the core conversation or silently corrupt mood state.

**Independent Test**: Can be fully tested by forcing the evaluator to fail during a message exchange and confirming the reply is delivered, the conversation remains usable, and the mood state and journal show no change caused by the failed evaluation.

**Acceptance Scenarios**:

1. **Given** the evaluator is unavailable, times out, or returns an invalid result, **When** a user sends a message, **Then** the character reply is still produced and shown to the user.
2. **Given** an evaluator failure occurs, **When** the system finishes handling the message, **Then** mood values are identical to the values that were current before the failed evaluation (after accounting only for normal time-based settling already due), and the user sees a non-blocking notice that the emotional assessment was unavailable.
3. **Given** an evaluator failure occurs, **When** the mood journal is inspected, **Then** there is no mood-change entry that claims a successful emotional update from that failed evaluation.
4. **Given** the evaluator fails for one message, **When** the next message is evaluated successfully, **Then** mood updates resume normally from the preserved state.

---

### Edge Cases

- What happens when the evaluator returns confidence at or below the neutral threshold? The update has no effect on mood values and no mood-change entry is recorded.
- What happens when the evaluator returns deltas for only some emotions? Only valid provided emotion axes are considered; missing axes are treated as no change.
- What happens when the evaluator returns out-of-range or malformed data? The result is treated as an evaluation failure: mood remains unchanged and the chat continues.
- What happens when a message is evaluated while a previous mood state is missing or corrupted? The system uses the character's baseline mood as the safe starting state and records the recovery in a way that is diagnosable.
- What happens when multiple messages arrive close together? Each update uses the latest stored mood at the time it is applied; updates are not lost.
- What happens when system time jumps backward or elapsed time is negative? Elapsed time is treated as zero for settling so mood does not change in the wrong direction.
- What happens when a life event (future feature) needs to change mood? The same mood rules and journal format apply; this feature does not require a separate model.
- What happens when the evaluator is slow? The chat still completes; if evaluation cannot be completed within the allowed waiting limit, it is handled as an evaluation failure (no mood change, a visible non-blocking notice, chat continues).
- What happens when the same user message is retried, its stream reconnects, or generation auto-restarts after a reopen? The emotional assessment is not applied a second time for that message: the system recognizes that the message was already assessed and leaves mood as it is.
- What happens when only some emotions were already assessed for a message? The system treats the message as assessed once any applied journal entry exists for it, so a partial write never causes double application.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST maintain a current mood state for the character as a set of emotion values, one per supported emotion axis (at minimum: joy, anger, sadness, fear, interest, trust), each within the allowed range 0 to 1, plus the time of the last mood update.
- **FR-002**: System MUST keep stable per-emotion character traits that the mood model uses: a baseline level, sensitivity, and settling speed. These traits MUST NOT be changed by automatic mood updates. Settling speed MUST be expressed as a half-life measured in hours.
- **FR-003**: System MUST persist the current mood state so it remains available across sessions and service restarts.
- **FR-004**: System MUST evaluate the emotional effect of each user message using a replaceable emotion-evaluation capability that returns per-axis emotion deltas and a confidence value.
- **FR-005**: System MUST convert evaluator confidence into an effective weight so that low-confidence evaluations have little or no effect and only sufficiently confident evaluations change mood. The neutral-confidence threshold `c0` MUST default to 0.5 and MUST be configurable.
- **FR-006**: System MUST apply the effective emotion delta using the configured per-emotion sensitivity and a saturation rule that prevents values from leaving the allowed range.
- **FR-007**: System MUST apply time-based settling toward each emotion's baseline whenever mood is read or updated, based on elapsed time since the last update and the emotion's settling speed, without background periodic processing. When a user message is evaluated, settling MUST be applied before the evaluation result is applied so the update uses the current (time-adjusted) mood.
- **FR-008**: System MUST record every applied mood change in a mood journal entry containing at least: time, emotion axis, applied change, reason, source of change, and evaluator confidence. The source of change MUST be one of the canonical values `user_message`, `character_message`, `life_event`, `news_reaction` (or `system` for non-conversational system causes). One journal entry MUST be created per changed emotion axis for each applied evaluation event.
- **FR-009**: System MUST make the current mood state and mood journal retrievable by the client interface so downstream presentation features can display them (visual presentation is out of scope for this feature). The mood journal MUST be returned newest-first (reverse chronological), with a bounded result size.
- **FR-010**: System MUST include the current mood state in the context used to generate character replies so mood influences character behavior. For each user message, the system MUST evaluate and apply mood (after the user message is saved and before reply generation starts) so the generated reply uses that updated mood.
- **FR-011**: If the emotion evaluator fails, times out, or returns invalid data, the system MUST leave mood values unchanged, MUST NOT record a false mood-change entry, MUST still deliver the character reply flow, and MUST inform the user with a visible, non-blocking notice that the emotional assessment was unavailable.
- **FR-012**: System MUST treat a missing or invalid stored mood state as recoverable by starting from baseline values rather than failing the chat.
- **FR-013**: System MUST support the same mood-update and journaling rules for future non-message sources (such as life events) without changing the stored mood format.
- **FR-014**: System MUST keep mood-update behavior deterministic for the same inputs (same prior mood, same elapsed time, same evaluation result, same character traits).
- **FR-015**: System MUST apply the emotional assessment of a user message at most once. Retrying a failed reply, reconnecting the reply stream, or automatically restarting an interrupted reply on reopen MUST NOT apply the same message's assessment again.

### Assumptions

- This feature depends on feature 001 (basic chat and delivery reliability): messages can be sent, replies are generated, and conversation persistence already works.
- The six emotion axes defined by the product source are joy, anger, sadness, fear, interest, and trust. No additional axes are introduced in this feature.
- Baseline levels, sensitivity, and settling speed are part of stable character traits and are edited manually outside this feature; this feature only reads them.
- Evaluator provider selection/configuration details are part of system settings; this feature requires only that an evaluator can be called through a replaceable contract and that the default evaluator is Jev as defined by the product source.
- On evaluator failure the chosen safe behavior is "mood does not change", plus a visible non-blocking notice to the user (see Clarifications 2026-12-08/2026-12-09). The product source allows a simple fallback rule as an alternative; that alternative is not selected for this feature.
- The confidence threshold `c0` defaults to 0.5 and half-life is stored in hours (see Clarifications).
- The canonical journal source labels are `user_message`, `character_message`, `life_event`, `news_reaction`, and `system` (see Clarifications). Feature 002 emits only `user_message`; the remaining values are reserved for later features.
- The mood journal is presented newest-first with a bounded result size; clients that need chronological order sort the returned entries themselves (see Clarifications).
- Opposite-emotion suppression (ТЗ §3, "опционально") is not enabled in this feature; enabling it later must not change the meaning of stored mood values or journal entries.
- Mood influences replies through character context; the exact wording style is not prescribed beyond being consistent with the current mood and stable persona.
- Visual mood bars/panel and rich mood UI are delivered by feature 007; this feature provides readable mood state and journal data.
- Life events are produced by a later feature; this feature defines rules compatible with life-event updates but does not implement life-event generation.

### Key Entities *(include if feature involves data)*

- **Mood State**: The character's current emotional condition. Attributes: one value per emotion axis (0..1) and the time of the last update.
- **Emotion Trait**: Stable per-axis character parameters used by mood rules. Attributes: baseline level, sensitivity, settling speed; manually maintained.
- **Emotion Evaluation**: The result of assessing an input (user message or future life event). Attributes: per-axis proposed deltas, confidence, source/input reference.
- **Mood Change Journal Entry**: An audit record of an applied mood change. Attributes: time, emotion axis, applied delta, reason, source type, evaluator confidence, reference to triggering input/event.
- **Character Reply Context**: The information assembled for reply generation, which includes current mood state in addition to conversation and persona data.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In 100% of tested successful evaluations, the stored mood reflects the evaluated effect within the allowed range and a matching journal entry is created.
- **SC-002**: In 100% of tested evaluator-failure cases (unavailable, timeout, invalid result), the user still receives a character reply, no user message is lost, and mood values remain unchanged by that failed evaluation.
- **SC-003**: In 100% of tested session-reopen cases, the loaded mood matches the last saved mood relaxed toward baseline for the elapsed time (within an acceptable rounding tolerance).
- **SC-004**: 100% of mood journal entries created by the system contain time, emotion axis, applied change, reason, source, and evaluator confidence.
- **SC-005**: In a scripted acceptance scenario, reviewers can observe a mood change after a user message and confirm a corresponding journal entry with a reason in the same session.
- **SC-006**: In 100% of tested replies generated after a mood update, the reply-generation context includes the current mood state.
- **SC-007**: 100% of tested retry/reconnect/auto-restart cases for the same user message produce no additional mood-change journal entries and no second mood shift for that message.
- **SC-008**: In 100% of tested evaluator-failure cases, the user sees a visible non-blocking notice that the emotional assessment was unavailable, and the chat reply still completes.
