# RSS-новости и адаптация стиля

**Session ID:** ses_d9e561eacffe20jwymLfUV4LDm
**Created:** 12/10/2026, 11:34:12 PM
**Updated:** 12/11/2026, 11:09:28 AM

---

## User

## User Input

```text
Фича 005: реальные новости из RSS и адаптация стиля общения (разделы 7 и 8 ТЗ.md).
Новости: персонаж получает реальные новости своего города и страны из настраиваемых RSS-источников и может их обсуждать или сам поднимать как тему. У каждой новости есть ссылка на оригинал. Новости хранятся и подаются в промпт отдельно от вымышленных историй и никогда с ними не смешиваются. Сбой RSS не ломает чат.
Адаптация: параметры стиля (инициатива, длина ответов, формальность, юмор, важность тем) меняются от 👍/👎 под ответами и явных просьб пользователя, но только внутри заданных коридоров. Допускается сдвиг s_i и h_i в пределах, базовые уровни B_i не меняются.
Каждое изменение стиля записывается: что изменилось и почему. Адаптация сохраняется между сессиями и сбрасывается одним действием.
Новости и стиль подставляются в свои слоты промпта из фичи 003.
Фронту через API доступны новости, параметры стиля с историей изменений, оценка ответа, сброс адаптации и настройка RSS-источников. Отображение относится к фиче UI.
Опирается на фичи 001–004. Ограничения и пути: AGENTS.md, STRUCTURE.md. 
```

You **MUST** consider the user input before proceeding (if not empty).

## Pre-Execution Checks

**Check for extension hooks (before specification)**:
- Check if `.specify/extensions.yml` exists in the project root.
- If it exists, read it and look for entries under the `hooks.before_specify` key
- If the YAML cannot be parsed or is invalid, do not skip silently: tell the user that `.specify/extensions.yml` could not be read (include the parser error) and that no hooks were checked, including any mandatory (`optional: false`) hooks registered there, then continue normally
- Filter out hooks where `enabled` is explicitly `false`. Treat hooks without an `enabled` field as enabled by default.
- For each remaining hook, do **not** attempt to interpret or evaluate hook `condition` expressions:
  - If the hook has no `condition` field, or it is null/empty, treat the hook as executable
  - If the hook defines a non-empty `condition`, skip the hook and leave condition evaluation to the HookExecutor implementation
- For each executable hook, output the following based on its `optional` flag:
  - **Optional hook** (`optional: true`):
    ```
    ## Extension Hooks

    **Optional Pre-Hook**: {extension}
    Command: `/{command}`
    Description: {description}

    Prompt: {prompt}
    To execute: `/{command}`
    ```
  - **Mandatory hook** (`optional: false`):
    ```
    ## Extension Hooks

    **Automatic Pre-Hook**: {extension}
    Executing: `/{command}`
    EXECUTE_COMMAND: {command}

    Wait for the result of the hook command before proceeding to the Outline.
    ```
    After emitting the block above you MUST actually invoke the hook and wait for it to finish before continuing. Run it the same way you would run the command yourself in this agent/session (the invocation may differ from the literal `{command}` id shown above, e.g. a skills-mode agent runs it as `/skill:speckit-...` or `$speckit-...`). Emitting the block alone does not run the hook.
- If no hooks are registered or `.specify/extensions.yml` does not exist, skip silently

## Outline

The text the user typed after `/speckit.specify` in the triggering message **is** the feature description. Assume you always have it available in this conversation even if `Фича 005: реальные новости из RSS и адаптация стиля общения (разделы 7 и 8 ТЗ.md).
Новости: персонаж получает реальные новости своего города и страны из настраиваемых RSS-источников и может их обсуждать или сам поднимать как тему. У каждой новости есть ссылка на оригинал. Новости хранятся и подаются в промпт отдельно от вымышленных историй и никогда с ними не смешиваются. Сбой RSS не ломает чат.
Адаптация: параметры стиля (инициатива, длина ответов, формальность, юмор, важность тем) меняются от 👍/👎 под ответами и явных просьб пользователя, но только внутри заданных коридоров. Допускается сдвиг s_i и h_i в пределах, базовые уровни B_i не меняются.
Каждое изменение стиля записывается: что изменилось и почему. Адаптация сохраняется между сессиями и сбрасывается одним действием.
Новости и стиль подставляются в свои слоты промпта из фичи 003.
Фронту через API доступны новости, параметры стиля с историей изменений, оценка ответа, сброс адаптации и настройка RSS-источников. Отображение относится к фиче UI.
Опирается на фичи 001–004. Ограничения и пути: AGENTS.md, STRUCTURE.md. ` appears literally below. Do not ask the user to repeat it unless they provided an empty command.

Given that feature description, do this:

1. **Generate a concise short name** (2-4 words) for the feature:
   - Analyze the feature description and extract the most meaningful keywords
   - Create a 2-4 word short name that captures the essence of the feature
   - Use action-noun format when possible (e.g., "add-user-auth", "fix-payment-bug")
   - Preserve technical terms and acronyms (OAuth2, API, JWT, etc.)
   - Keep it concise but descriptive enough to understand the feature at a glance
   - Examples:
     - "I want to add user authentication" → "user-auth"
     - "Implement OAuth2 integration for the API" → "oauth2-api-integration"
     - "Create a dashboard for analytics" → "analytics-dashboard"
     - "Fix payment processing timeout bug" → "fix-payment-timeout"

2. **Branch creation** (optional, via hook):

   If a `before_specify` hook ran successfully in the Pre-Execution Checks above, it will have created/switched to a git branch and output JSON containing `BRANCH_NAME` and `FEATURE_NUM`. Note these values for reference, but the branch name does **not** dictate the spec directory name.

   If the user explicitly provided `GIT_BRANCH_NAME`, pass it through to the hook so the branch script uses the exact value as the branch name (bypassing all prefix/suffix generation).

3. **Create the spec feature directory**:

   Specs live under the default `specs/` directory unless the user explicitly provides `SPECIFY_FEATURE_DIRECTORY`.

   **Resolution order for `SPECIFY_FEATURE_DIRECTORY`**:
   1. If the user explicitly provided `SPECIFY_FEATURE_DIRECTORY` (e.g., via environment variable, argument, or configuration), use it as-is
   2. Otherwise, auto-generate it under `specs/`:
      - Check `.specify/init-options.json` for `feature_numbering` (preferred) or `branch_numbering` (deprecated, migration only — will be removed in a future release)
      - If `"timestamp"`: prefix is `YYYYMMDD-HHMMSS` (current timestamp)
      - If `"sequential"` or absent: prefix is `NNN` (next available 3-digit number after scanning existing directories in `specs/`)
      - Construct the directory name: `<prefix>-<short-name>` (e.g., `003-user-auth` or `20260319-143022-user-auth`)
      - Set `SPECIFY_FEATURE_DIRECTORY` to `specs/<directory-name>`
      - If `branch_numbering` was used (and `feature_numbering` was absent), emit a one-line warning: "⚠️ `branch_numbering` in init-options.json is deprecated. Rename to `feature_numbering`."

   **Create the directory and spec file**:
   - Run `.specify/scripts/bash/resolve-template.sh spec-template --json` from the repository root and parse `TEMPLATE_CONTENT` as the active `spec-template`. The shared resolver composes project overrides, preset layers, and extension layers over the core template, including `append`, `prepend`, and `wrap` strategies. If it fails, stop and report the resolution error; do not continue with only one contributing template layer.
   - `mkdir -p SPECIFY_FEATURE_DIRECTORY`
   - Write `TEMPLATE_CONTENT` to `SPECIFY_FEATURE_DIRECTORY/spec.md` as the starting point. Do not copy a template file from disk instead: when a preset composes `spec-template`, no single file holds the full template.
   - Set `SPEC_FILE` to `SPECIFY_FEATURE_DIRECTORY/spec.md`
   - Persist the resolved path to `.specify/feature.json`:
     ```json
     {
       "feature_directory": "<resolved feature dir>"
     }
     ```
     Write the actual resolved directory path value (for example, `specs/003-user-auth`), not the literal string `SPECIFY_FEATURE_DIRECTORY`.
     This allows downstream commands (`/speckit.plan`, `/speckit.tasks`, etc.) to locate the feature directory without relying on git branch name conventions.

   **IMPORTANT**:
   - You must only create one feature per `/speckit.specify` invocation
   - The spec directory name and the git branch name are independent — they may be the same but that is the user's choice
   - The spec directory and file are always created by this command, never by the hook

4. Use `TEMPLATE_CONTENT` to understand required sections.

5. **IF EXISTS**: Load `.specify/memory/constitution.md` for project principles and governance constraints.

6. Follow this execution flow:
    1. Parse user description from arguments
       If empty: ERROR "No feature description provided"
    2. Extract key concepts from description
       Identify: actors, actions, data, constraints
    3. For unclear aspects:
       - Make informed guesses based on context and industry standards
       - Only mark with [NEEDS CLARIFICATION: specific question] if:
         - The choice significantly impacts feature scope or user experience
         - Multiple reasonable interpretations exist with different implications
         - No reasonable default exists
       - **LIMIT: Maximum 3 [NEEDS CLARIFICATION] markers total**
       - Prioritize clarifications by impact: scope > security/privacy > user experience > technical details
    4. Fill User Scenarios & Testing section
       If no clear user flow: ERROR "Cannot determine user scenarios"
    5. Generate Functional Requirements
       Each requirement must be testable
       Use reasonable defaults for unspecified details (document assumptions in Assumptions section)
    6. Define Success Criteria
       Create measurable, technology-agnostic outcomes
       Include both quantitative metrics (time, performance, volume) and qualitative measures (user satisfaction, task completion)
       Each criterion must be verifiable without implementation details
    7. Identify Key Entities (if data involved)
    8. Return: SUCCESS (spec ready for planning)

7. Write the specification to SPEC_FILE using the template structure, replacing placeholders with concrete details derived from the feature description (arguments) while preserving section order and headings.

8. **Specification Quality Validation**: After writing the initial spec, validate it against quality criteria:

   a. **Create Spec Quality Checklist**: Generate a checklist file at `SPECIFY_FEATURE_DIRECTORY/checklists/requirements.md` using the checklist template structure with these validation items:

      ```markdown
      # Specification Quality Checklist: [FEATURE NAME]

      **Purpose**: Validate specification completeness and quality before proceeding to planning
      **Created**: [DATE]
      **Feature**: [Link to spec.md]

      ## Content Quality

      - [ ] No implementation details (languages, frameworks, APIs)
      - [ ] Focused on user value and business needs
      - [ ] Written for non-technical stakeholders
      - [ ] All mandatory sections completed

      ## Requirement Completeness

      - [ ] No [NEEDS CLARIFICATION] markers remain
      - [ ] Requirements are testable and unambiguous
      - [ ] Success criteria are measurable
      - [ ] Success criteria are technology-agnostic (no implementation details)
      - [ ] All acceptance scenarios are defined
      - [ ] Edge cases are identified
      - [ ] Scope is clearly bounded
      - [ ] Dependencies and assumptions identified

      ## Feature Readiness

      - [ ] All functional requirements have clear acceptance criteria
      - [ ] User scenarios cover primary flows
      - [ ] Feature meets measurable outcomes defined in Success Criteria
      - [ ] No implementation details leak into specification

      ## Notes

      - Items marked incomplete require spec updates before `/speckit.clarify` or `/speckit.plan`
      ```

   b. **Run Validation Check**: Review the spec against each checklist item:
      - For each item, determine if it passes or fails
      - Document specific issues found (quote relevant spec sections)

   c. **Handle Validation Results**:

      - **If all items pass**: Mark checklist complete and proceed to the Mandatory Post-Execution Hooks section

      - **If items fail (excluding [NEEDS CLARIFICATION])**:
        1. List the failing items and specific issues
        2. Update the spec to address each issue
        3. Re-run validation until all items pass (max 3 iterations)
        4. If still failing after 3 iterations, document remaining issues in checklist notes and warn user

      - **If [NEEDS CLARIFICATION] markers remain**:
        1. Extract all [NEEDS CLARIFICATION: ...] markers from the spec
        2. **LIMIT CHECK**: If more than 3 markers exist, keep only the 3 most critical (by scope/security/UX impact) and make informed guesses for the rest
        3. For each clarification needed (max 3), present options to user in this format:

           ```markdown
           ## Question [N]: [Topic]

           **Context**: [Quote relevant spec section]

           **What we need to know**: [Specific question from NEEDS CLARIFICATION marker]

           **Suggested Answers**:

           | Option | Answer | Implications |
           |--------|--------|--------------|
           | A      | [First suggested answer] | [What this means for the feature] |
           | B      | [Second suggested answer] | [What this means for the feature] |
           | C      | [Third suggested answer] | [What this means for the feature] |
           | Custom | Provide your own answer | [Explain how to provide custom input] |

           **Your choice**: _[Wait for user response]_
           ```

        4. **CRITICAL - Table Formatting**: Ensure markdown tables are properly formatted:
           - Use consistent spacing with pipes aligned
           - Each cell should have spaces around content: `| Content |` not `|Content|`
           - Header separator must have at least 3 dashes: `|--------|`
           - Test that the table renders correctly in markdown preview
        5. Number questions sequentially (Q1, Q2, Q3 - max 3 total)
        6. Present all questions together before waiting for responses
        7. Wait for user to respond with their choices for all questions (e.g., "Q1: A, Q2: Custom - [details], Q3: B")
        8. Update the spec by replacing each [NEEDS CLARIFICATION] marker with the user's selected or provided answer
        9. Re-run validation after all clarifications are resolved

   d. **Update Checklist**: After each validation iteration, update the checklist file with current pass/fail status

## Mandatory Post-Execution Hooks

**You MUST complete this section before reporting completion to the user.**

Check if `.specify/extensions.yml` exists in the project root.
- If it does not exist, or no hooks are registered under `hooks.after_specify`, skip to the Completion Report.
- If it exists, read it and look for entries under the `hooks.after_specify` key.
- If the YAML cannot be parsed or is invalid, do not skip silently: tell the user that `.specify/extensions.yml` could not be read (include the parser error) and that no hooks were checked, including any mandatory (`optional: false`) hooks registered there, then continue to the Completion Report.
- Filter out hooks where `enabled` is explicitly `false`. Treat hooks without an `enabled` field as enabled by default.
- For each remaining hook, do **not** attempt to interpret or evaluate hook `condition` expressions:
  - If the hook has no `condition` field, or it is null/empty, treat the hook as executable
  - If the hook defines a non-empty `condition`, skip the hook and leave condition evaluation to the HookExecutor implementation
- For each executable hook, output the following based on its `optional` flag:
  - **Mandatory hook** (`optional: false`) — **You MUST emit `EXECUTE_COMMAND:` for each mandatory hook**:
    ```
    ## Extension Hooks

    **Automatic Hook**: {extension}
    Executing: `/{command}`
    EXECUTE_COMMAND: {command}
    ```
    After emitting the block above you MUST actually invoke the hook and wait for it to finish before continuing. Run it the same way you would run the command yourself in this agent/session (the invocation may differ from the literal `{command}` id shown above, e.g. a skills-mode agent runs it as `/skill:speckit-...` or `$speckit-...`). Emitting the block alone does not run the hook.
  - **Optional hook** (`optional: true`):
    ```
    ## Extension Hooks

    **Optional Hook**: {extension}
    Command: `/{command}`
    Description: {description}

    Prompt: {prompt}
    To execute: `/{command}`
    ```

## Completion Report

Report completion to the user with:
- `SPECIFY_FEATURE_DIRECTORY` — the feature directory path
- `SPEC_FILE` — the spec file path
- Checklist results summary
- Readiness for the next phase (`/speckit.clarify` or `/speckit.plan`)

**NOTE:** Branch creation is handled by the `before_specify` hook (git extension). Spec directory and file creation are always handled by this core command.

## Quick Guidelines

- Focus on **WHAT** users need and **WHY**.
- Avoid HOW to implement (no tech stack, APIs, code structure).
- Written for business stakeholders, not developers.
- DO NOT create any checklists that are embedded in the spec. That will be a separate command.

### Section Requirements

- **Mandatory sections**: Must be completed for every feature
- **Optional sections**: Include only when relevant to the feature
- When a section doesn't apply, remove it entirely (don't leave as "N/A")

### For AI Generation

When creating this spec from a user prompt:

1. **Make informed guesses**: Use context, industry standards, and common patterns to fill gaps
2. **Document assumptions**: Record reasonable defaults in the Assumptions section
3. **Limit clarifications**: Maximum 3 [NEEDS CLARIFICATION] markers - use only for critical decisions that:
   - Significantly impact feature scope or user experience
   - Have multiple reasonable interpretations with different implications
   - Lack any reasonable default
4. **Prioritize clarifications**: scope > security/privacy > user experience > technical details
5. **Think like a tester**: Every vague requirement should fail the "testable and unambiguous" checklist item
6. **Common areas needing clarification** (only if no reasonable default exists):
   - Feature scope and boundaries (include/exclude specific use cases)
   - User types and permissions (if multiple conflicting interpretations possible)
   - Security/compliance requirements (when legally/financially significant)

**Examples of reasonable defaults** (don't ask about these):

- Data retention: Industry-standard practices for the domain
- Performance targets: Standard web/mobile app expectations unless specified
- Error handling: User-friendly messages with appropriate fallbacks
- Authentication method: Standard session-based or OAuth2 for web apps
- Integration patterns: Use project-appropriate patterns (REST/GraphQL for web services, function calls for libraries, CLI args for tools, etc.)

### Success Criteria Guidelines

Success criteria must be:

1. **Measurable**: Include specific metrics (time, percentage, count, rate)
2. **Technology-agnostic**: No mention of frameworks, languages, databases, or tools
3. **User-focused**: Describe outcomes from user/business perspective, not system internals
4. **Verifiable**: Can be tested/validated without knowing implementation details

**Good examples**:

- "Users can complete checkout in under 3 minutes"
- "System supports 10,000 concurrent users"
- "95% of searches return results in under 1 second"
- "Task completion rate improves by 40%"

**Bad examples** (implementation-focused):

- "API response time is under 200ms" (too technical, use "Users see results instantly")
- "Database can handle 1000 TPS" (implementation detail, use user-facing metric)
- "React components render efficiently" (framework-specific)
- "Redis cache hit rate above 80%" (technology-specific)

## Done When

- [ ] Specification written to `SPEC_FILE` and validated against quality checklist
- [ ] Extension hooks dispatched or skipped according to the rules in Mandatory Post-Execution Hooks above
- [ ] Completion reported to user with feature directory, spec file path, and checklist results

---

## Assistant

_Thinking:_

**Checking for extension hooks**

Alright, I’m starting by following the instructions. The first thing I need to do is check for extension hooks. So, I’ll look for the file `.specify/extensions.yml` to see if it exists. If it’s there, I’ll know I can proceed with the next steps. Let’s see if it’s in place before moving forward.**Checking for extension hooks**

Alright, I’m starting by following the instructions. The first thing I need to do is check for extension hooks. So, I’ll look for the file `.specify/extensions.yml` to see if it exists. If it’s there, I’ll know I can proceed with the next steps. Let’s see if it’s in place before moving forward.

**Tool: shell**

**Input:**
```json
{
  "command": "ls -la .specify/extensions.yml 2>&1 | tail -5"
}
```

ls: невозможно получить доступ к '.specify/extensions.yml': Нет такого файла или каталога


---

## Assistant

_Thinking:_

**Choosing a feature name**

I need to come up with a short name for this feature, which is about real news from RSS and style adaptation. I’m thinking of options like "rss-news-style-adaptation" or "news-rss-style." The instruction says 2-4 words, action-noun format, so maybe "rss-news-style" or "news-style-adaptation." But I want to capture both news and style. "rss-news-adaptation" is three words, or "news-and-style-adaptation" is four. Hmm, "rss-news-style" feels a bit too short on meaning.**Refining the feature name**

I’m deciding between "news-style-adaptation" (3 words) or "rss-news-style-adapt." Hmm, "rss-news-style-adapt" doesn’t feel clean enough. Maybe I’ll go with "005-rss-news-style" — though the number will be finalized later. The short name should be something like "rss-news-style." But I also need to keep in mind existing specs. I’ll check the specs directory to make sure everything aligns.**Choosing a feature name**

I need to come up with a short name for this feature, which is about real news from RSS and style adaptation. I’m thinking of options like "rss-news-style-adaptation" or "news-rss-style." The instruction says 2-4 words, action-noun format, so maybe "rss-news-style" or "news-style-adaptation." But I want to capture both news and style. "rss-news-adaptation" is three words, or "news-and-style-adaptation" is four. Hmm, "rss-news-style" feels a bit too short on meaning.**Refining the feature name**

I’m deciding between "news-style-adaptation" (3 words) or "rss-news-style-adapt." Hmm, "rss-news-style-adapt" doesn’t feel clean enough. Maybe I’ll go with "005-rss-news-style" — though the number will be finalized later. The short name should be something like "rss-news-style." But I also need to keep in mind existing specs. I’ll check the specs directory to make sure everything aligns.

**Tool: shell**

**Input:**
```json
{
  "command": "ls specs/ 2>&1 | tail -20"
}
```

001-basic-chat-reliability
002-emotion-model
003-character-memory-prompt
004-character-stories


---

## Assistant

_Thinking:_

**Confirming feature numbering**

Okay, I see that features 001-004 are already done, so the next one should be 005. The user mentioned "Фича 005," which matches. The short name could be something like `rss-news-style-adaptation`, but I need to double-check the numbering scheme in init-options.json to be sure.

I also need to run the template resolution script as instructed. I’ll handle both tasks at the same time to keep things moving.**Confirming feature numbering**

Okay, I see that features 001-004 are already done, so the next one should be 005. The user mentioned "Фича 005," which matches. The short name could be something like `rss-news-style-adaptation`, but I need to double-check the numbering scheme in init-options.json to be sure.

I also need to run the template resolution script as instructed. I’ll handle both tasks at the same time to keep things moving.

**Tool: shell**

**Input:**
```json
{
  "command": "cat .specify/init-options.json 2>&1 | tail -20"
}
```

{
  "ai": "opencode",
  "allow_symlinks": false,
  "feature_numbering": "sequential",
  "here": true,
  "integration": "opencode",
  "script": "sh",
  "speckit_version": "1.4.0"
}


**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6 && .specify/scripts/bash/resolve-template.sh spec-template --json 2>&1 | tail -40"
}
```

{"TEMPLATE_NAME":"spec-template","TEMPLATE_CONTENT":"# Feature Specification: [FEATURE NAME]\n\n**Feature Branch**: `[###-feature-name]`\n\n**Created**: [DATE]\n\n**Status**: Draft\n\n**Input**: User description: \"$ARGUMENTS\"\n\n## User Scenarios & Testing *(mandatory)*\n\n<!--\n  IMPORTANT: User stories should be PRIORITIZED as user journeys ordered by importance.\n  Each user story/journey must be INDEPENDENTLY TESTABLE - meaning if you implement just ONE of them,\n  you should still have a viable MVP (Minimum Viable Product) that delivers value.\n\n  Assign priorities (P1, P2, P3, etc.) to each story, where P1 is the most critical.\n  Think of each story as a standalone slice of functionality that can be:\n  - Developed independently\n  - Tested independently\n  - Deployed independently\n  - Demonstrated to users independently\n-->\n\n### User Story 1 - [Brief Title] (Priority: P1)\n\n[Describe this user journey in plain language]\n\n**Why this priority**: [Explain the value and why it has this priority level]\n\n**Independent Test**: [Describe how this can be tested independently - e.g., \"Can be fully tested by [specific action] and delivers [specific value]\"]\n\n**Acceptance Scenarios**:\n\n1. **Given** [initial state], **When** [action], **Then** [expected outcome]\n2. **Given** [initial state], **When** [action], **Then** [expected outcome]\n\n---\n\n### User Story 2 - [Brief Title] (Priority: P2)\n\n[Describe this user journey in plain language]\n\n**Why this priority**: [Explain the value and why it has this priority level]\n\n**Independent Test**: [Describe how this can be tested independently]\n\n**Acceptance Scenarios**:\n\n1. **Given** [initial state], **When** [action], **Then** [expected outcome]\n\n---\n\n### User Story 3 - [Brief Title] (Priority: P3)\n\n[Describe this user journey in plain language]\n\n**Why this priority**: [Explain the value and why it has this priority level]\n\n**Independent Test**: [Describe how this can be tested independently]\n\n**Acceptance Scenarios**:\n\n1. **Given** [initial state], **When** [action], **Then** [expected outcome]\n\n---\n\n[Add more user stories as needed, each with an assigned priority]\n\n### Edge Cases\n\n<!--\n  ACTION REQUIRED: The content in this section represents placeholders.\n  Fill them out with the right edge cases.\n-->\n\n- What happens when [boundary condition]?\n- How does system handle [error scenario]?\n\n## Requirements *(mandatory)*\n\n<!--\n  ACTION REQUIRED: The content in this section represents placeholders.\n  Fill them out with the right functional requirements.\n-->\n\n### Functional Requirements\n\n- **FR-001**: System MUST [specific capability, e.g., \"allow users to create accounts\"]\n- **FR-002**: System MUST [specific capability, e.g., \"validate email addresses\"]\n- **FR-003**: Users MUST be able to [key interaction, e.g., \"reset their password\"]\n- **FR-004**: System MUST [data requirement, e.g., \"persist user preferences\"]\n- **FR-005**: System MUST [behavior, e.g., \"log all security events\"]\n\n*Example of marking unclear requirements:*\n\n- **FR-006**: System MUST authenticate users via [NEEDS CLARIFICATION: auth method not specified - email/password, SSO, OAuth?]\n- **FR-007**: System MUST retain user data for [NEEDS CLARIFICATION: retention period not specified]\n\n### Key Entities *(include if feature involves data)*\n\n- **[Entity 1]**: [What it represents, key attributes without implementation]\n- **[Entity 2]**: [What it represents, relationships to other entities]\n\n## Success Criteria *(mandatory)*\n\n<!--\n  ACTION REQUIRED: Define measurable success criteria.\n  These must be technology-agnostic and measurable.\n-->\n\n### Measurable Outcomes\n\n- **SC-001**: [Measurable metric, e.g., \"Users can complete account creation in under 2 minutes\"]\n- **SC-002**: [Measurable metric, e.g., \"System handles 1000 concurrent users without degradation\"]\n- **SC-003**: [User satisfaction metric, e.g., \"90% of users successfully complete primary task on first attempt\"]\n- **SC-004**: [Business metric, e.g., \"Reduce support tickets related to [X] by 50%\"]\n\n## Assumptions\n\n<!--\n  ACTION REQUIRED: The content in this section represents placeholders.\n  Fill them out with the right assumptions based on reasonable defaults\n  chosen when the feature description did not specify certain details.\n-->\n\n- [Assumption about target users, e.g., \"Users have stable internet connectivity\"]\n- [Assumption about scope boundaries, e.g., \"Mobile support is out of scope for v1\"]\n- [Assumption about data/environment, e.g., \"Existing authentication system will be reused\"]\n- [Dependency on existing system/service, e.g., \"Requires access to the existing user profile API\"]\n"}


---

## Assistant

_Thinking:_

**Reviewing feature details**

I have the template, but now I need to dive into the feature by reading sections 7 and 8 of ТЗ.md. I’ll also check out STRUCTURE.md and DECISIONS.md for context and constraints. I want to be careful not to get lost in huge files, so I’ll focus on the relevant sections. Since ТЗ.md might be large, I’ll search directly for sections 7 and 8. I’ll read the smaller files in parallel to save time.**Reviewing feature details**

I have the template, but now I need to dive into the feature by reading sections 7 and 8 of ТЗ.md. I’ll also check out STRUCTURE.md and DECISIONS.md for context and constraints. I want to be careful not to get lost in huge files, so I’ll focus on the relevant sections. Since ТЗ.md might be large, I’ll search directly for sections 7 and 8. I’ll read the smaller files in parallel to save time.

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6 && sed -n '1,120p' DECISIONS.md"
}
```

# Решения и открытые вопросы

Журнал решений по проекту «Живой собеседник». Новое решение добавляется с датой, что решено и почему. Если решение принято после обсуждения противоречия между документами, укажи, какие файлы оно затрагивает.


## Принятые решения

### 2026-12-08 — Версия Python для Feature 001

- **Решено**: Python **3.14** (как в `AGENTS.md`).
- **Почему**: На машине разработки доступен `Python 3.14.10`; пользователь подтвердил выбор перед lock-in зависимостей (`backend/pyproject.toml`).
- **Затрагивает**: `AGENTS.md`, `plan.md`, `backend/pyproject.toml`, `backend/Dockerfile`.
- **Если зависимости не соберутся под 3.14** — остановиться и пересмотреть решение, не понижать версию молча.

### 2026-12-08 — Conversation table в Feature 001

- **Решено**: отдельную ORM-таблицу `Conversation` **не** создаём в MVP; у `Message` поле `conversation_id` — строка с дефолтом `"default"` (без FK).
- **Почему**: `plan.md` / дерево Feature 001 предусматривают только `models/message.py`; один активный тред достаточны по data-model («Exactly one active default conversation»). Полная сущность Conversation — в более поздней фиче при необходимости.
- **Затрагивает**: `data-model.md` (логически), `backend/app/models/message.py`.


### 2026-12-08 — Feature 001 quickstart validation (T060)

- **Сделано**: прогнаны сценарии из `specs/001-basic-chat-reliability/quickstart.md` (автотесты + ручная проверка UI в Orca browser на http://127.0.0.1:5173 с API на :8000).
- **Результат**:
  - История грузится; отправка сообщения показывает «печатает…»; user message сохраняется до генерации.
  - При невалидном `OPENAI_API_KEY` стрим завершается ошибкой с баннером и кнопкой «Повторить»; pending на reload автоперезапускается и при сбое показывает error+Retry.
  - Пустой ввод: кнопка «Отправить» disabled.
  - Автотесты: 18 pytest + 3 vitest; ruff/mypy/frontend build зелёные.
- **Ограничение**: полный happy-path со стримингом живого ответа персонажа требует валидного LLM ключа в `.env` (в этой сессии ключ-заглушка → 401 от провайдера).
- **Новых противоречий спецификации не выявлено.**


### 2026-12-09 — Typo in tasks.md saturate example (Feature 002)

- **Решено**: при `E=0.5`, `d_eff=-0.4` ожидаемое значение по ТЗ §3 — **0.3** (`E + d_eff·E`), а не 0.1 из `tasks.md` T006.
- **Почему**: приоритет источников — `ТЗ.md` выше `tasks.md`; 0.1 выглядит как арифметическая опечатка.
- **Затрагивает**: `backend/tests/unit/test_emotion_formulas.py` (ожидание исправлено под ТЗ).

### 2026-12-09 — Feature 002 quickstart validation (T050)

- **Сделано**: прогнаны сценарии 1–5 из `specs/002-emotion-model/quickstart.md` через автотесты (ASGI/TestClient + unit), без долгоживущего сервера и без живого LLM.
- **Маппинг сценарий → тесты**:
  1. Mood changes after message → `tests/integration/test_mood_updates_chat.py`, `tests/integration/test_mood_api.py` (`GET /api/mood`, `GET /api/mood/journal`).
  2. Evaluator failure safe → `tests/integration/test_evaluator_failure.py`, `tests/unit/test_evaluator_failure_policy.py`.
  3. Persist/decay → `tests/integration/test_mood_persistence.py`, decay-кейсы в `tests/unit/test_mood_service.py`.
  4. Missing state recovery → `tests/unit/test_mood_service.py::test_missing_state_recovers_to_baseline`.
  5. Retry no double-apply → `tests/unit/test_mood_service.py::test_has_applied_evaluation_true_only_for_user_message` + guard в `chat_service` (`has_applied_evaluation` перед `record_evaluation`); файл `test_mood_idempotency.py` **отсутствует**.
- **Результат**:
  - Сценарии 1–4: покрыты и зелёные.
  - Сценарий 5: идемпотентность подтверждена unit-ом `has_applied_evaluation` и использованием guard в chat path; отдельного интеграционного `test_mood_idempotency.py` (retry/reconnect/autorestart без double-apply) нет — зафиксировано как ограничение покрытия.
  - Feature 001 regression: `test_feature001_regression.py`, `test_chat_persist_before_llm.py`, `test_chat_sse.py` — зелёные.
  - Автотесты (mapped + F001 regression): **44 passed** (`uv run pytest` из `backend/`).
- **Ограничение**: полный live happy-path с реальным оценщиком/LLM ключом в `.env` не гонялся; валидация на моках (respx / stubs). Нет end-to-end интеграционного теста на retry→no double mood apply.
- **Новых противоречий спецификации не выявлено.**

### 2026-12-10 — Канонический источник persona для prompt assembly (Feature 003, T018)

- **Решено**: канонический runtime-источник persona — `CharacterProfile.system_prompt` (из БД). `backend/app/prompts/character_system.txt` — только seed/default-контент для первоначального создания `CharacterProfile` (bootstrap); normal reply flow не читает txt-файл напрямую как независимый runtime-источник.
- **Реализация**: `load_character_system_prompt()` в `backend/app/llm/prompts.py` явно задокументирован как seed-loader (cached). `character_bootstrap.py` использует его только для первичного seed профиля. `build_stub_reply_messages()` принимает опциональный `persona` (каноническое значение от вызывающего, напр. `CharacterProfile.system_prompt`); если `persona` не передан, используется тот же seed-текст как last-resort compatibility fallback (не отдельный runtime-источник, а тот же default seed). Normal reply path в `chat_service` уже передаёт `profile.system_prompt` в `build_reply_messages(...)`.
- **Почему**: устраняет дублирование/дрейф источников persona (FR-007, research Decision 7), сохраняя совместимость существующих вызовов и bootstrap.
- **Ограничение/следствие**: fallback-вызовы `build_stub_reply_messages()` без `persona` (когда профиль/настроение недоступны в текущем chat path) используют seed-текст; при будущих изменениях chat path следует передавать `profile.system_prompt` явно.
- **Затрагивает**: `backend/app/llm/prompts.py`, `backend/app/services/character_bootstrap.py`, `DECISIONS.md` (контекст: `specs/003-character-memory-prompt/research.md` Decision 7).

## Открытые вопросы

1. ~~**Версия Python.**~~ Закрыто — см. решение выше (3.14).
2. **Остальные открытые вопросы дизайна** — см. `design/README.md`, раздел «Open questions (Открытые вопросы)»: платформа (веб или нативное), RSS-источники, оценщик эмоций, хранение ключей, модерация историй, онбординг при первом запуске, локализация, история сообщений, уведомления. `ТЗ.md` описывает «веб-приложение», но вопрос платформы в дизайне формально не закрыт.

## Открытые решения (Feature 002, требуется решение пользователя)

3. ~~**Порог уверенности оценщика `c0` (ТЗ §3).**~~ **Решено (2026-12-09, clarify feature 002): `c0 = 0.5`** (значение из `ТЗ.md`, приоритетнее `design/`). Значение остаётся настраиваемым; дефолт — 0.5; `design/README.md` (0.75) считается отклонением, не применяется.

4. ~~**Порядок “оценка эмоций / ответ персонажа” (ТЗ §3 vs `STRUCTURE.md`).**~~ **Решено (2026-12-08, clarify feature 002): вариант A** — сохранить user message, затем оценить/применить настроение, затем генерировать ответ с уже обновлённым настроением. Ответ должен отражать новое настроение (US1/FR-010). `STRUCTURE.md` содержит конфликтующее описание (`evaluate mood` после ответа) и должно быть синхронизировано при реализации/обновлении структуры.

5. ~~**Поведение при сбое оценщика (ТЗ §3).**~~ **Решено (2026-12-09, clarify feature 002): вариант A** — при сбое/таймауте/невалид ответа оценщика настроение не меняется, запись в журнал эмоций не создаётся, диалог продолжается, а пользователю показывается видимое неблокирующее уведомление о том, что эмоциональная оценка недоступна. Запасное правило (вариант B) не применяем.

6. ~~**Подавление противоположных эмоций (ТЗ §3).**~~ **Решено (2026-12-09): включено в Feature 002 MVP; α = 0.3; пары только `joy ↔ sadness` и `anger ↔ fear`.** Оси `interest` и `trust` без opposite suppression. Это **перекрывает** устаревшее Assumption в `specs/002-emotion-model/spec.md` (suppression не включено): при расхождении приоритет у `DECISIONS.md`; `spec.md` не править в рамках этой записи.
   - **Почему**: пользователь выбрал enable с α=0.3 и парами joy↔sadness, anger↔fear; DECISIONS перекрывает устаревшие Assumptions в spec.

   - **Формула подавления (2026-12-09, подтверждено пользователем)**: для пар `joy↔sadness` и `anger↔fear`, после saturate по ТЗ:
     `E_j ← E_j · (1 − α · max(0, d_eff,i))`, где `i` — ось с приростом, `j` — противоположная, `α = 0.3`.
     Применяется **одновременно** к обеим осям пары (на значениях после шага saturate и на `d_eff` до подавления), затем clamp в `[0, 1]`.
     Порядок в `emotions/engine.py`: (1) decay, (2) saturate с `d_eff` по ТЗ, (3) suppression по парам, (4) clamp + журнал.
     Изменения от подавления пишутся в журнал **отдельными** строками с `reason` вроде `suppression`.
   - **Затрагивает**: `backend/app/emotions/types.py`, `backend/app/emotions/formulas.py`, `backend/app/models/character.py`, character bootstrap / `main.py`, formula tests, `specs/002-emotion-model/spec.md` (Assumptions superseded).

7. ~~**Значения по умолчанию `γ`, `B_i`, `s_i` и `h_i` (ТЗ §2/§3).**~~ **Решено (2026-12-09).** Единица `h_i` — часы (уже решено ранее). Точные дефолты:
   - **γ = 1**
   - **B_i (baseline) = 0.5** для всех шести осей: joy, anger, sadness, fear, interest, trust
   - **s_i (sensitivity) = 1.0** для всех шести осей
   - **h_i (half-life, hours)**: joy = 3, anger = 3, sadness = 3, fear = 3, interest = 6, trust = 36
   - **Почему**: рекомендованные дефолты в диапазонах ТЗ (короткие эмоции 2–4 ч → 3; interest ~6 ч; trust 24–48 ч → 36 как середина диапазона).
   - **Затрагивает**: `backend/app/emotions/types.py`, `backend/app/emotions/formulas.py`, `backend/app/models/character.py`, character bootstrap / `main.py`, formula tests, `specs/002-emotion-model/spec.md` (Assumptions superseded).

8. ~~**`source_type` журнала эмоций (ТЗ §3 vs `STRUCTURE.md`).**~~ **Решено (2026-12-09, clarify feature 002): вариант C** — канонический набор `source_type`: `user_message`, `character_message`, `life_event`, `news_reaction`, плюс `system` для несвязанных с репликами системных причин. Совпадает с входными source оценщика (`EvaluationInput.source`) и покрывает будущие истории/новости без миграции. Отклонение от `STRUCTURE.md` (`message|story|news|system`): при обновлении STRUCTURE заменить на этот набор; маппинг: story→`life_event`, news→`news_reaction`, message→`user_message`/`character_message`.

9. ~~**Порядок выдачи журнала.**~~ **Решено (2026-12-09, clarify feature 002): вариант A — newest first (reverse chronological)** с параметром `limit` для старых записей. Это канонический порядок API `/api/mood/journal`; при обновлении `ТЗ.md`/`STRUCTURE.md` зафиксировать. Для отладки хронологический порядок можно получить, отсортировав результат на клиенте (отдельного параметра `order` не вводим — вариант C отклонён).

### 2026-12-10 — Post-reply memory processing is non-blocking and uses a fresh DB session (Feature 003)

- **Решено**: обработка памяти после завершённого обмена планируется как фоновая задача (`asyncio.create_task`) после сохранения завершённого ответа персонажа (commit) и не ожидается в SSE-пути ответа. Задача создаёт отдельную `AsyncSession` через `async_sessionmaker(bind=request_session.bind, expire_on_commit=False)`, чтобы использовать тот же engine/bind (совместимость с test override) и не зависеть от закрытия request-scoped сессии. Исключения задачи логируются/поглощаются (`add_done_callback`), при внутренней ошибке выполняется rollback; путь чата не блокируется и не ломается.
- **Почему**: соответствует FR-008/FR-011/SC-003 (память не задерживает и не ломает видимый ответ) и безопасно для фоновой работы после завершения запроса.
- **Затрагивает**: `backend/app/services/chat_service.py`, `backend/app/services/memory_service.py`.

### 2026-12-10 — Non-streaming LLM completion for memory extraction/summary with stream fallback (Feature 003)

- **Решено**: `LLMClient` получил метод `generate_chat()` для non-streaming chat completion (полный текст ответа), используемый memory extraction/summary. `MemoryService` получает текст через `generate_chat`, если он доступен; для stream-only совместимых клиентов есть fallback на `stream_chat` (сбор дельт в строку). Для stream-only test double `FakeLLMClient` (используется в chat-тестах) fallback на stream намеренно пропускается, чтобы memory-путь не вызывал его неявно.
- **Почему**: extraction/summary требуют полный JSON-ответ без SSE-стриминга; при этом сохраняется совместимость с клиентами, у которых есть только streaming API.
- **Затрагивает**: `backend/app/llm/client.py`, `backend/app/services/memory_service.py`.

### 2026-12-10 — T018 failure-safety integration test deferred until after T019 (Feature 004)

- **Решено**: по запросу пользователя (вариант 3) задачу `T018` (integration test `test_story_failure_safe.py`, включающий кейс consistency-check failure/invalid JSON) выполнить после `T019`, так как реальный contradiction-check flow появляется в `T019` (Wave 4). Тест написан после реализации T019 и проверяет generation failure, consistency-check failure/invalid JSON и evaluator failure.
- **Почему**: избежать ложного/заглушечного теста на ещё не реализованный consistency-check; сохранить честно зелёный тест.
- **Затрагивает**: `specs/004-character-stories/tasks.md` (порядок выполнения T018 отмечен примечанием), `backend/tests/integration/test_story_failure_safe.py`.

### 2026-12-10 — Chat prompt uses StoryService prompt timeline context (Feature 004, US4 wiring)

- **Решено**: `ChatService._run_story_gap_generation_safe()` использует `StoryService.get_prompt_timeline_context(...)` (вместо сырого `list_timeline()`) и передаёт dict с `items` + `instruction` в `build_reply_messages(stories=...)`. Это wiring-правка для фактического применения trust/interest disclosure/instruction (T021/T022) без изменения публичного API `/api/stories`.


**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6 && rg -n \"^## |^### |раздел 7|раздел 8|Новости|Адаптация стиля|RSS\" ТЗ.md | head -60"
}
```

3:## 1. Цель
7:## 2. Модель данных персонажа (три независимых слоя)
17:## 3. Эмоциональная модель
35:## 4. Поведение персонажа
45:## 5. Память
53:## 6. Собственные истории
63:## 7. Новости
65:- Реальные новости города или страны персонажа из RSS-источников (настраиваются).
71:## 8. Адаптация
79:## 9. Надёжность
81:- Сообщение пользователя сохраняется в базу до вызова LLM. При сбое внешнего сервиса (LLM, оценщик, RSS) переписка не теряется, в UI показывается ошибка с кнопкой «Повторить».
85:## 10. Интерфейс
87:Макеты делаются по отдельному ТЗ «Ui Design Cycle». Основное: чат с тремя типами сообщений (пользователь, персонаж, карточки новостей), панель персонажа с настроением и журналом изменений, окошко эмоционального фона с прогресс-барами (скрываемое), вкладки «Память», «Новости», «Стиль общения», настройки (провайдер LLM, RSS-источники, провайдер оценщика). Состояния «печатает…» и ошибки. Адаптивность для широкого и узкого экрана.
89:## 11. Сценарий проверки
101:## 12. Что сдать


---

## Assistant

_Thinking:_

**Reviewing relevant sections**

I need to read sections 7 and 8 of ТЗ.md, and maybe sections 5 and 6 for context on the "stories" vs "news" distinction. Section 8 seems important to read in full, and section 11 could be useful for the verification scenario, though not strictly necessary. I'll focus on sections 7-9 and the context around lines 63-90. Also, I should keep the "adaptation" details in section 8 in mind. Time to dive into the relevant chunk!**Reviewing relevant sections**

I need to read sections 7 and 8 of ТЗ.md, and maybe sections 5 and 6 for context on the "stories" vs "news" distinction. Section 8 seems important to read in full, and section 11 could be useful for the verification scenario, though not strictly necessary. I'll focus on sections 7-9 and the context around lines 63-90. Also, I should keep the "adaptation" details in section 8 in mind. Time to dive into the relevant chunk!

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6 && sed -n '53,110p' ТЗ.md"
}
```

## 6. Собственные истории

- Между разговорами у персонажа происходят события (с учётом прошедшего времени), они пишутся в таймлайн.

- Новая история генерируется с опорой на таймлайн и проверяется на противоречия. Если противоречие нужно, оно объясняется в самой истории.

- События жизни тоже меняют настроение и пишутся в журнал.

- Истории помечены как вымысел и визуально отделены от новостей.

## 7. Новости

- Реальные новости города или страны персонажа из RSS-источников (настраиваются).

- Персонаж может обсуждать новость, у каждой новости есть ссылка на оригинал.

- Проверяемые новости и вымышленные истории никогда не смешиваются.

## 8. Адаптация

- Параметры стиля: инициатива, длина ответов, формальность, юмор, важность тем.

- Меняются от обратной связи (👍/👎 под ответами, явные просьбы) только внутри заданных коридоров. Допускается сдвиг s_i и h_i в пределах, но не базовых уровней B_i, чтобы не стереть личность.

- В UI видно, что изменилось и почему. Адаптация сохраняется между сессиями и сбрасывается одной кнопкой.

## 9. Надёжность

- Сообщение пользователя сохраняется в базу до вызова LLM. При сбое внешнего сервиса (LLM, оценщик, RSS) переписка не теряется, в UI показывается ошибка с кнопкой «Повторить».

- Ключи не попадают в логи и клиентский код.

## 10. Интерфейс

Макеты делаются по отдельному ТЗ «Ui Design Cycle». Основное: чат с тремя типами сообщений (пользователь, персонаж, карточки новостей), панель персонажа с настроением и журналом изменений, окошко эмоционального фона с прогресс-барами (скрываемое), вкладки «Память», «Новости», «Стиль общения», настройки (провайдер LLM, RSS-источники, провайдер оценщика). Состояния «печатает…» и ошибки. Адаптивность для широкого и узкого экрана.

## 11. Сценарий проверки

- Рассказать персонажу факт о себе, начать новую сессию и убедиться, что он его помнит.

- Показать смену настроения и запись в журнале с причиной.

- Получить историю о друге персонажа, согласованную с таймлайном.

- Обсудить реальную новость и открыть её источник.

- Изменить предпочтение стиля и увидеть результат, затем сбросить адаптацию.

## 12. Что сдать

Репозиторий, скриншоты, README (архитектура, три слоя данных, формулы настроения, что меняет параметры общения), история работы с AI (логи сессий вести с самого начала).

---

## Assistant

_Thinking:_

**Clarifying project structure**

I need to figure out how the project is structured and what "фича 001-004" provided, so I can reference dependencies and assumptions correctly in the spec. The prompt mentions "Опирается на фичи 001–004" and "Новости и стиль подставляются в свои слоты промпта из фичи 003." It also talks about API access and UI display, which seems to involve backend/API/data behavior. But the feature description is a bit unclear. I need to focus on writing the spec about WHAT, not HOW.**Refining spec details**

The user mentioned "Фронту через API доступны...", which is a bit close to implementation details. I need to translate that into user-facing or system capabilities in the spec. I should also check STRUCTURE.md for the planned paths and naming to make sure my assumptions are realistic. However, I need to be careful not to leak implementation details into the spec. The spec should remain technology-agnostic. I'll quickly review STRUCTURE.md to get a sense of the structure.**Clarifying project structure**

I need to figure out how the project is structured and what "фича 001-004" provided, so I can reference dependencies and assumptions correctly in the spec. The prompt mentions "Опирается на фичи 001–004" and "Новости и стиль подставляются в свои слоты промпта из фичи 003." It also talks about API access and UI display, which seems to involve backend/API/data behavior. But the feature description is a bit unclear. I need to focus on writing the spec about WHAT, not HOW.**Refining spec details**

The user mentioned "Фронту через API доступны...", which is a bit close to implementation details. I need to translate that into user-facing or system capabilities in the spec. I should also check STRUCTURE.md for the planned paths and naming to make sure my assumptions are realistic. However, I need to be careful not to leak implementation details into the spec. The spec should remain technology-agnostic. I'll quickly review STRUCTURE.md to get a sense of the structure.

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6 && sed -n '1,220p' STRUCTURE.md"
}
```

# Структура проекта «Живой собеседник»

Ориентировочная структура для реализации по `ТЗ.md` на предложенном стеке.
Структура учитывает: 3 слоя данных персонажа, эмоции с формулами/журналом, память, таймлайн историй, RSS-новости, адаптацию стиля, SSE-стриминг, отказоустойчивость и заменяемый оценщик эмоций.

## Дерево проекта

```text
cach_factories_testcase/
├── .env.example                     # шаблон переменных окружения (без секретов)
├── .gitignore
├── docker-compose.yml               # запуск backend + frontend одной командой
├── README.md                        # архитектура, 3 слоя, формулы, адаптация, запуск
├── AGENTS.md                        # инструкции для AI-агентов: источники, стек, правила
├── CLAUDE.md                        # содержит только @AGENTS.md
├── DECISIONS.md                     # принятые решения и открытые вопросы
├── ТЗ.md
├── STRUCTURE.md                     # этот файл
├── design/                          # дизайн-система и макеты, см. design/README.md
├── ai-transcripts/                  # история работы с AI (вести с начала проекта)
│
├── backend/
│   ├── Dockerfile
│   ├── pyproject.toml               # uv/PEP 621: зависимости, настройки pytest/ruff/mypy
│   ├── uv.lock
│   ├── app/
│       ├── main.py                  # FastAPI app, CORS, lifespan, подключение роутеров
│       ├── config.py                # Pydantic Settings: чтение .env, дефолты, маски секретов
│       ├── db.py                    # async engine/session (SQLAlchemy 2 + aiosqlite)
│       ├── dependencies.py          # DI: сессия БД, сервисы, клиенты
│       │
│       ├── models/                  # ORM-модели (SQLite)
│       │   ├── character.py         # CharacterProfile: биография, привычки, друзья,
│       │   │                        #   манера речи, город/страна, B_i/s_i/h_i (ручные)
│       │   ├── mood.py              # MoodState: E_i по 6 осям + updated_at
│       │   ├── message.py           # Message: роль, тип (user|character|news_card|system),
│       │   │                        #   текст, meta, статус, created_at
│       │   ├── memory.py            # MemoryFact: subject(user/character/friend),
│       │   │                        #   content, importance, source, created_at, is_active
│       │   ├── story.py             # StoryEvent: таймлайн, is_fiction=true, участники,
│       │   │                        #   mood_effect, contradiction_note
│       │   ├── emotion_log.py       # EmotionLog: axis, delta_applied, reason, source_type
│       │   │                        #   (user_message|character_message|life_event|news_reaction|system), confidence, created_at
│       │   ├── style.py             # StyleProfile: initiative/length/formality/humor/topics,
│       │   │                        #   коридоры min/max, аудит изменений
│       │   ├── news.py              # NewsCache: source, url, title, summary,
│       │   │                        #   published_at, fetched_at, content_hash
│       │   └── settings.py          # AppSettings: LLM/RSS/evaluator конфиг (секреты не храним)
│       │
│       ├── schemas/                 # Pydantic-схемы API и внутренних контрактов
│       │   ├── chat.py              # запрос сообщения, SSE-события, retry
│       │   ├── character.py
│       │   ├── mood.py
│       │   ├── memory.py
│       │   ├── story.py
│       │   ├── news.py
│       │   ├── style.py
│       │   ├── evaluator.py         # конфиг оценщика, маппинг ответа, тестовый запрос/ответ
│       │   └── settings.py
│       │
│       ├── api/                     # HTTP-роутеры (тонкие, вызывают services)
│       │   ├── chat.py              # POST /api/chat/messages (сохранить до LLM),
│       │   │                        #   SSE-стрим ответа, POST /api/chat/retry
│       │   ├── character.py         # GET/PATCH профиль персонажа (ручное редактирование)
│       │   ├── mood.py              # GET текущее настроение, GET журнал эмоций
│       │   ├── memory.py            # GET факты, DELETE факт
│       │   ├── stories.py           # GET таймлайн, POST генерация событий "между разговорами"
│       │   ├── news.py              # GET кэш новостей, POST refresh RSS
│       │   ├── style.py             # GET стиль, POST feedback (👍/👎/просьба), POST reset
│       │   └── settings.py          # GET/PUT настройки; POST /settings/evaluator/test
│       │
│       ├── services/                # бизнес-логика / оркестрация
│       │   ├── chat_service.py      # persist user msg -> decay mood -> evaluate mood ->
│       │   │                        #   build prompt -> stream LLM -> persist answer ->
│       │   │                        #   extract memory / maybe update style
│       │   ├── prompt_builder.py    # сборка промпта: 3 слоя отдельными блоками
│       │   ├── memory_service.py    # извлечение фактов после обмена, дедупликация, выбор релевантных
│       │   ├── story_service.py     # генерация событий с учётом Δt и таймлайна,
│       │   │                        #   проверка противоречий, пометка вымысла
│       │   ├── news_service.py      # RSS fetch/кэш/нормализация, fallback на кэш при сбое
│       │   ├── style_service.py     # feedback в коридорах, аудит "что/почему", reset
│       │   └── initiative_service.py# инициатива персонажа (на основе интереса/доверия/контекста)
│       │
│       ├── emotions/                # чистая доменная логика (без IO)
│       │   ├── engine.py            # decay + apply deltas + suppression + журналирование
│       │   ├── formulas.py          # w(c), d_eff, насыщение, релаксация E(t), k=ln2/h
│       │   └── types.py             # оси эмоций, EmotionVector, константы (c0, gamma, alpha)
│       │
│       ├── evaluator/               # заменяемый оценщик эмоций
│       │   ├── base.py              # Protocol: evaluate(EvaluationInput) -> EvaluationResult
│       │   ├── factory.py           # сборка реализации по конфигу
│       │   ├── jev_client.py        # пресет Jev (по умолчанию)
│       │   ├── http_json.py         # generic HTTP JSON evaluator (body_template + mapping)
│       │   ├── llm_evaluator.py     # OpenAI-compatible LLM -> JSON -> нормализация
│       │   ├── fallback.py          # neutral / rule_based fallback
│       │   └── response_mapper.py   # JSON-path, axis_map, scale, clamp, валидация
│       │
│       ├── llm/
│       │   ├── client.py            # обёртка над openai SDK (base_url, model, streaming)
│       │   └── prompts.py           # шаблоны: ответ персонажа, извлечение фактов,
│       │                            #   генерация/проверка истории, реакция на новость
│       │
│       └── utils/
│           ├── time.py              # now(UTC), вычисление Δt
│           ├── logging.py           # редактирование секретов в логах
│           └── sse.py               # форматирование SSE-событий (token/done/mood/error)
│
│   └── tests/
│       ├── conftest.py                  # test DB, фикстуры, моки клиентов
│       ├── unit/
│       │   ├── test_emotion_formulas.py # w(c), d_eff, насыщение, затухание, clamp [0,1]
│       │   ├── test_emotion_engine.py   # применение дельт, журнал, suppression, no-op при сбое
│       │   ├── test_evaluator_mapping.py# axis_map, scale, JSON-path, невалидный ответ
│       │   ├── test_prompt_builder.py   # 3 слоя отдельными блоками
│       │   ├── test_style_service.py    # коридоры, B_i не меняется, reset
│       │   └── test_news_service.py     # RSS parse/кэш, отделение от вымышленных историй
│       └── integration/
│           ├── test_chat_persist_before_llm.py # user message сохранён до вызова LLM
│           ├── test_chat_sse.py                # стриминг, ошибка, retry
│           ├── test_evaluator_failure.py       # сбой оценщика -> настроение не меняется, ответ есть
│           └── test_memory_flow.py             # извлечение факта, показ, удаление, учёт в новом диалоге
└── frontend/
    ├── Dockerfile
    ├── package.json
    ├── vite.config.ts
    ├── tsconfig.json
    ├── index.html
    └── src/
        ├── main.ts
        ├── App.vue                  # layout: чат + панель персонажа + вкладки
        ├── api/
        │   ├── client.ts            # базовый fetch, ошибки, запрет утечки ключей
        │   └── chat.ts              # отправка сообщения + чтение SSE-потока
        ├── types/                   # TS-типы (зеркало backend schemas)
        ├── stores/                  # Pinia: chat, mood, memory, news, style, settings
        ├── composables/
        │   ├── useChatStream.ts     # SSE/stream, состояние "печатает…", retry
        │   └── useTheme.ts          # light/dark
        ├── components/
        │   ├── chat/
        │   │   ├── ChatView.vue
        │   │   ├── MessageList.vue
        │   │   ├── MessageBubble.vue    # user / character
        │   │   ├── NewsCard.vue          # карточка новости (ссылка на оригинал)
        │   │   ├── ChatInput.vue
        │   │   └── TypingIndicator.vue
        │   ├── character/
        │   │   ├── CharacterPanel.vue
        │   │   ├── MoodBars.vue          # скрываемые прогресс-бары эмоций
        │   │   └── EmotionJournal.vue    # ось, дельта, причина, уверенность, время
        │   ├── tabs/
        │   │   ├── MemoryTab.vue         # просмотр/удаление фактов
        │   │   ├── NewsTab.vue           # реальные новости (отдельно от вымысла)
        │   │   ├── StyleTab.vue          # параметры, "что изменилось и почему", сброс
        │   │   └── SettingsTab.vue       # LLM, RSS, evaluator + тест оценщика
        │   └── common/
        │       ├── ErrorBanner.vue       # ошибка + кнопка "Повторить"
        │       └── AppTabs.vue
        ├── styles/
        │   ├── tokens.css           # CSS-переменные (light/dark)
        │   └── base.css
        └── assets/
```

## Соответствие требованиям ТЗ

- **Три слоя данных** разделены в моделях и в `prompt_builder.py`:
  - устойчивые черты: `CharacterProfile` (биография, друзья, манера речи, `B_i/s_i/h_i`);
  - текущее настроение: `MoodState` (`E_i`, `updated_at`);
  - память: `Message`, `MemoryFact`, `StoryEvent`.
- **Эмоции** считаются в `emotions/` по формулам из ТЗ; каждое изменение пишется в `EmotionLog`.
- **Инициатива/доверие**: `interest` влияет на инициативу (`initiative_service`), `trust` — на личность/глубину историй (учитывается в промпте/генерации).
- **Память**: факты извлекаются после обмена репликами и попадают в контекст следующего ответа; в UI доступны просмотр и удаление.
- **Истории и новости разделены**: `StoryEvent` помечен как вымысел, `NewsCache` содержит URL источника; в UI и промпте это разные сущности.
- **Надёжность**: сообщение пользователя сохраняется до вызова LLM; при сбоях LLM/оценщика/RSS диалог не теряется, UI показывает ошибку и «Повторить».
- **Адаптация**: меняются только параметры стиля и (опционально) `s_i/h_i` в коридорах; `B_i` не меняется; есть аудит и сброс.

## Оценщик эмоций (заменяемый интерфейс)

Оценщик оформляется как интерфейс с нормализованным результатом, чтобы Jev можно было заменить любой моделью/сервисом.

### Внутренний контракт

- Вход (`EvaluationInput`): `text`, `source` (`user_message|character_message|life_event|news_reaction`), `context`, `mood_snapshot`.
- Выход (`EvaluationResult`): `deltas` по 6 осям (`joy, anger, sadness, fear, interest, trust`), `confidence` (0..1), `raw`, `provider`.
- Движок эмоций работает только с нормализованным `EvaluationResult`.

### Конфиг и интерпретация ответа

Пример конфига (хранится в настройках; секреты только через env):

```json
{
  "evaluator": {
    "enabled": true,
    "provider_kind": "http_json",
    "display_name": "My evaluator",
    "request": {
      "url": "https://example.com/evaluate",
      "method": "POST",
      "timeout_sec": 8,
      "headers": { "Authorization": "Bearer ${EVALUATOR_API_KEY}" },
      "body_template": {
        "text": "{{text}}",
        "context": "{{context}}",
        "source": "{{source}}"
      }
    },
    "response_mapping": {
      "confidence_path": "confidence",
      "deltas_path": "deltas",
      "axis_map": {
        "joy": "joy",
        "anger": "anger",
        "sadness": "sadness",
        "fear": "fear",
        "interest": "interest",
        "trust": "trust"
      },
      "delta_scale": 1.0,


---

## Assistant

_Thinking:_

**Reviewing feature details**

I have enough context now, but I should check the rest of STRUCTURE.md for the style and news sections. I noticed the style model mentions corridors, B_i not changed, and audit "что/почему" with reset. The news cache includes source and URL. The user's feature description is very specific and matches the TЗ. 

I should also look at the spec from 003 since the user mentioned that news and style are pulled from their respective slots in feature 003, and it relies on features 001–004.**Aligning with dependencies**

I need to make sure the spec aligns with the dependency, but I don't want to just copy the implementation details. A quick look at the relevant parts of the 003 spec, especially the prompt slots and dependencies, could be helpful. I’ll be selective about what I review to avoid getting bogged down in unnecessary details. Just focusing on the key parts should be enough to keep things consistent.**Reviewing feature details**

I have enough context now, but I should check the rest of STRUCTURE.md for the style and news sections. I noticed the style model mentions corridors, B_i not changed, and audit "что/почему" with reset. The news cache includes source and URL. The user's feature description is very specific and matches the TЗ. 

I should also look at the spec from 003 since the user mentioned that news and style are pulled from their respective slots in feature 003, and it relies on features 001–004.**Aligning with dependencies**

I need to make sure the spec aligns with the dependency, but I don't want to just copy the implementation details. A quick look at the relevant parts of the 003 spec, especially the prompt slots and dependencies, could be helpful. I’ll be selective about what I review to avoid getting bogged down in unnecessary details. Just focusing on the key parts should be enough to keep things consistent.

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6 && rg -n \"news|style|slot|prompt|Новости|стиль\" specs/003-character-memory-prompt/spec.md | head -40"
}
```

3:**Feature Branch**: `[003-character-memory-prompt]`  
6:**Input**: User description: "Фича 003: память персонажа и сборка промпта (разделы 2 и 5 ТЗ.md). После каждого обмена репликами модель извлекает важные факты о пользователе, о персонаже и о его друзьях и сохраняет их в отдельное хранилище. Повторы не плодятся, а устаревший факт обновляется. Прошлые разговоры сворачиваются в краткое содержание. При ответе в промпт попадают только релевантные текущему разговору факты и краткое содержание прошлых разговоров, а не вся история целиком. Промпт собирается из отдельных блоков по слоям ТЗ: устойчивые черты, текущее настроение (из фичи 002) и память. Для таймлайна историй (фича 004) и новостей (фича 005) оставлены пустые слоты. Персона описана в одном источнике: убрать дублирование между CharacterProfile.system_prompt и character_system.txt. Если извлечение фактов или суммаризация не удались, чат продолжает работать, а ответ не задерживается из-за памяти. Факты доступны фронту через API: список и удаление. Сама вкладка «Память» относится к фиче 007. Опирается на фичи 001 и 002. Ограничения и пути: AGENTS.md, STRUCTURE.md."
83:- **FR-006**: System MUST assemble the character reply context from separate blocks corresponding to the product data layers: stable character traits, current mood, and memory. The assembly MUST reserve separate empty slots for life-story timeline context and news context so those future features can be added without redefining the existing layers.
89:- **FR-012**: System MUST document, in product documentation, how each reply-context block (stable traits, current mood, memory, and reserved future slots) influences the character's response.
95:- **Reply Context**: The assembled context used to generate a character reply. Composed of separate blocks: stable character traits, current mood, memory (relevant facts plus conversation summary), and reserved empty slots for future life-story and news context.
107:- **SC-006**: Product documentation contains a clear description of every reply-context block (stable traits, current mood, memory, life-story slot, news slot) and how each influences the character's response, verifiable by review.
117:- Life-story timeline (feature 004) and news (feature 005) are out of scope except for reserved empty context slots in prompt assembly.


---

## Assistant

_Thinking:_

**Clarifying feature dependencies**

Okay, this confirms the dependency and the "slots" concept. Feature 003 mentions "reserved empty slots for life-story timeline context and news context," and there's a "news slot" in the docs. So, feature 005 will fill the news slot, and style adaptation will affect the prompt. The user’s message about "Новости и стиль подставляются в свои слоты промпта из фичи 003" makes sense, especially with section 8 of the TЗ about style parameters. I need to be careful not to invent any implementation details.**Clarifying spec details**

The spec should clearly state that news and style parameters are separate prompt-context inputs (slots), as per the prompt-assembly contract. The "style" seems to be a bit different from the "news slot" mentioned in 003, which only refers to "life-story slot" and "news slot." The user’s message suggests style might also be a slot, but I shouldn't guess. I’ll assume style is included as a dedicated block/slot and document it carefully. I’ll also ensure "style" and "news" aren’t mixed up. 

Now, I’ll create the feature directory and spec, making sure to stay technology-agnostic.**Drafting the spec**

I need to keep the spec technology-agnostic while preserving the meaning. I’ll avoid specifics like "REST API endpoint" and instead say "the interface can retrieve..." to stay in line with the instructions. 

The user’s description gives me key aspects to include, like real news from configurable RSS sources, style adaptation based on feedback, and the separation of news from fictional stories. I’ll also need to consider the emotion model parameters and initiative, but I’ll keep it simple and avoid mentioning services directly.

I’ll structure the user stories with priorities, making news (US1) P1 and style adaptation (US2) P2. Both are important, but news feels like the more visible feature. I'll finalize the spec now.**Writing the spec**

I need to keep things compact but clear. For the user stories, US1 (P1) is about the character using real news in conversation, which delivers the core value of "the character knows the news." US2 (P2) is about the user shaping the communication style with feedback, and US3 (P3) is about reviewing and resetting style adaptation for control and transparency.

I'll include news source configuration as part of US1 and make sure to mention the "no mixing with fiction" requirement. I also need to define the emotion model terms like "s_i," "h_i," and "B_i" as per the TЗ, but without going into implementation details. 

Now, I’ll start writing the spec and create the necessary files.**Clarifying feature dependencies**

Okay, this confirms the dependency and the "slots" concept. Feature 003 mentions "reserved empty slots for life-story timeline context and news context," and there's a "news slot" in the docs. So, feature 005 will fill the news slot, and style adaptation will affect the prompt. The user’s message about "Новости и стиль подставляются в свои слоты промпта из фичи 003" makes sense, especially with section 8 of the TЗ about style parameters. I need to be careful not to invent any implementation details.**Clarifying spec details**

The spec should clearly state that news and style parameters are separate prompt-context inputs (slots), as per the prompt-assembly contract. The "style" seems to be a bit different from the "news slot" mentioned in 003, which only refers to "life-story slot" and "news slot." The user’s message suggests style might also be a slot, but I shouldn't guess. I’ll assume style is included as a dedicated block/slot and document it carefully. I’ll also ensure "style" and "news" aren’t mixed up. 

Now, I’ll create the feature directory and spec, making sure to stay technology-agnostic.**Drafting the spec**

I need to keep the spec technology-agnostic while preserving the meaning. I’ll avoid specifics like "REST API endpoint" and instead say "the interface can retrieve..." to stay in line with the instructions. 

The user’s description gives me key aspects to include, like real news from configurable RSS sources, style adaptation based on feedback, and the separation of news from fictional stories. I’ll also need to consider the emotion model parameters and initiative, but I’ll keep it simple and avoid mentioning services directly.

I’ll structure the user stories with priorities, making news (US1) P1 and style adaptation (US2) P2. Both are important, but news feels like the more visible feature. I'll finalize the spec now.**Writing the spec**

I need to keep things compact but clear. For the user stories, US1 (P1) is about the character using real news in conversation, which delivers the core value of "the character knows the news." US2 (P2) is about the user shaping the communication style with feedback, and US3 (P3) is about reviewing and resetting style adaptation for control and transparency.

I'll include news source configuration as part of US1 and make sure to mention the "no mixing with fiction" requirement. I also need to define the emotion model terms like "s_i," "h_i," and "B_i" as per the TЗ, but without going into implementation details. 

Now, I’ll start writing the spec and create the necessary files.

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6 && mkdir -p specs/005-rss-news-style-adaptation/checklists && echo \"specs/005-rss-news-style-adaptation\" > /tmp/spec_dir.txt && echo ok"
}
```

ok


---

## Assistant

_Thinking:_

**Writing the spec**

Okay, I need to write the spec carefully. I’ll make sure to include the feature branch name as `005-rss-news-style-adaptation`, matching the directory. The date should be 2026-12-10. 

I’ll focus on getting all the details right, making sure everything is clear and well-organized. I’ll write out the full spec content now, step by step.**Writing the spec**

Okay, I need to write the spec carefully. I’ll make sure to include the feature branch name as `005-rss-news-style-adaptation`, matching the directory. The date should be 2026-12-10. 

I’ll focus on getting all the details right, making sure everything is clear and well-organized. I’ll write out the full spec content now, step by step.

**Tool: shell**

**Input:**
```json
{
  "command": "cat > /home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6/specs/005-rss-news-style-adaptation/spec.md << 'SPEC'\n# Feature Specification: RSS News and Style Adaptation\n\n**Feature Branch**: `005-rss-news-style-adaptation`  \n**Created**: 2026-12-10  \n**Status**: Draft  \n**Input**: User description: \"Фича 005: реальные новости из RSS и адаптация стиля общения (разделы 7 и 8 ТЗ.md). Новости: персонаж получает реальные новости своего города и страны из настраиваемых RSS-источников и может их обсуждать или сам поднимать как тему. У каждой новости есть ссылка на оригинал. Новости хранятся и подаются в промпт отдельно от вымышленных историй и никогда с ними не смешиваются. Сбой RSS не ломает чат. Адаптация: параметры стиля (инициатива, длина ответов, формальность, юмор, важность тем) меняются от 👍/👎 под ответами и явных просьб пользователя, но только внутри заданных коридоров. Допускается сдвиг s_i и h_i в пределах, базовые уровни B_i не меняются. Каждое изменение стиля записывается: что изменилось и почему. Адаптация сохраняется между сессиями и сбрасывается одним действием. Новости и стиль подставляются в свои слоты промпта из фичи 003. Фронту через API доступны новости, параметры стиля с историей изменений, оценка ответа, сброс адаптации и настройка RSS-источников. Отображение относится к фиче UI. Опирается на фичи 001–004. Ограничения и пути: AGENTS.md, STRUCTURE.md.\"\n\n## User Scenarios & Testing *(mandatory)*\n\n### User Story 1 - Character Discusses Real Local News (Priority: P1)\n\nAs a user chatting with the character, I want the character to know real news from their city or country and be able to discuss it naturally, so the character feels alive and connected to the real world.\n\n**Why this priority**: This is the core value of the news feature. Without real, attributable news in conversation, the character cannot fulfill the \"discuss a real news item and open its source\" verification scenario and loses a key realism signal.\n\n**Independent Test**: Can be fully tested by configuring at least one news source for the character's location, refreshing news, starting a conversation, and confirming the character can mention or discuss a stored news item and that the item includes a working link to the original source.\n\n**Acceptance Scenarios**:\n\n1. **Given** at least one news source is configured for the character's city or country and news have been fetched, **When** the user asks about local news or a topic covered by a fetched item, **Then** the character can discuss that real news item in conversation and the news item presented to the interface includes a link to the original source.\n2. **Given** relevant fresh news items exist, **When** the character composes a reply, **Then** the character may bring up a relevant news item as a conversation topic on their own initiative, without the user asking for news first.\n3. **Given** real news items and fictional character stories both exist, **When** the system prepares context for a reply and when the interface requests news data, **Then** news items are available only as real-news content, fictional stories are kept separate, and no fictional story is presented or treated as a real news item.\n4. **Given** a news source is temporarily unavailable, returns invalid data, or times out, **When** the user continues chatting or the system attempts to refresh news, **Then** the chat remains usable, existing stored news remain available, and the user receives a clear, non-blocking indication that news refresh failed.\n\n---\n\n### User Story 2 - User Shapes Communication Style with Feedback (Priority: P2)\n\nAs a user, I want to influence how the character communicates through quick feedback and direct requests, so the character gradually adapts to my preferences without losing their personality.\n\n**Why this priority**: Style adaptation is the second core outcome of this feature. It makes repeated conversations feel personal while preserving the character's identity through bounded changes.\n\n**Independent Test**: Can be fully tested by recording a positive or negative rating on a character response (and/or making an explicit style request), then observing that the relevant style parameter changes within its allowed corridor, the change is recorded with reason, and future replies reflect the updated style.\n\n**Acceptance Scenarios**:\n\n1. **Given** a character response is shown, **When** the user marks it with positive or negative feedback, **Then** the system records the feedback for that response and adjusts one or more relevant style parameters only within their defined corridors.\n2. **Given** the user makes an explicit request about communication style (for example, \"be shorter\", \"be more formal\", \"joke more\"), **When** the system processes the request, **Then** the relevant style parameter changes within its allowed corridor and the change is recorded with the user's request as the reason.\n3. **Given** a style parameter is already at the minimum or maximum of its corridor, **When** further feedback or requests would push it beyond that limit, **Then** the parameter remains within the corridor and the system does not apply an out-of-range change.\n4. **Given** adaptation is applied, **When** the system updates style-related values, **Then** base personality levels (`B_i`) remain unchanged and only allowed style parameters and permitted sensitivity/decay adjustments (`s_i`, `h_i`) within their limits may change.\n\n---\n\n### User Story 3 - User Reviews and Resets Style Adaptation (Priority: P3)\n\nAs a user, I want to see what style changes were made and why, and be able to reset them, so I can trust and control the character's adaptation.\n\n**Why this priority**: Transparency and reversibility are required by the product specification and prevent adaptation from feeling arbitrary or irreversible.\n\n**Independent Test**: Can be fully tested by making at least one style change, viewing the current style parameters and change history, restarting a session to confirm persistence, then performing a single reset action and confirming parameters return to their default state while history shows the reset.\n\n**Acceptance Scenarios**:\n\n1. **Given** one or more style changes have occurred, **When** the user opens style information, **Then** the interface can show current style parameters and a history of changes including what changed and why.\n2. **Given** style adaptation has been changed in a previous session, **When** the user starts a new session, **Then** the adapted style parameters remain in effect until explicitly reset.\n3. **Given** adapted style parameters exist, **When** the user performs the reset action, **Then** all style adaptation is returned to its default state in one action and the reset is recorded as a visible change event.\n\n---\n\n### Edge Cases\n\n- What happens when no news sources are configured? The system continues normal chat, shows an empty news state, and does not attempt a failing refresh.\n- What happens when a news source is reachable but contains duplicate items or items missing a title/summary/link? Duplicate items do not create duplicate stored news entries; items missing a valid original link are not exposed as discussable news cards.\n- What happens when all configured sources fail at the same time? The last successfully stored news remain available; chat and style features continue to work.\n- What happens when fetched news are older than the freshness window or no longer relevant? They remain stored for history unless removed by a retention rule, but reply context prefers fresher, more relevant items.\n- How does system handle conflicting feedback signals (e.g., repeated thumbs up/down or contradictory explicit requests)? Each change is applied in order, recorded with its reason, and clamped to corridors; the system does not oscillate outside allowed bounds.\n- What happens when a user gives feedback on the same response more than once? The system records the latest feedback action as a new auditable event and applies at most one net style adjustment per feedback action without corrupting history.\n- What happens when an explicit style request conflicts with current corridor limits? The system applies only the allowed portion (or no change if already at limit) and records the outcome reason.\n- What happens when RSS content is in an unexpected language or encoding? The item is stored in a safe normalized form or skipped with a logged warning; it must not break chat or other news items.\n\n## Requirements *(mandatory)*\n\n### Functional Requirements\n\n- **FR-001**: System MUST allow an authorized maintainer/user to configure one or more real-news sources for the character's city and/or country, including enabling, disabling, and updating those sources.\n- **FR-002**: System MUST fetch real news from configured sources and store normalized news items with at least: source identity, title, summary (when available), original link, publication time (when available), and fetch time.\n- **FR-003**: System MUST make each stored news item traceable to its original source via a direct original link.\n- **FR-004**: System MUST keep real news and fictional character stories as separate content types in storage, retrieval, reply-context assembly, and interface-facing data; the system MUST NOT mix them or label one as the other.\n- **FR-005**: System MUST provide the character with access to relevant stored real news during reply preparation so the character can discuss a news item or introduce it as a topic.\n- **FR-006**: System MUST place news context into the dedicated news prompt slot defined by the existing prompt-assembly contract (feature 003) and MUST NOT inject news into the fictional-story slot.\n- **FR-007**: System MUST continue normal chat operation when news refresh or source retrieval fails; failures MUST be visible as non-blocking errors and MUST NOT prevent message sending, reply generation, or access to previously stored news.\n- **FR-008**: System MUST expose news data to the client interface, including the list of stored news items and their original links, and MUST expose news-source configuration and refresh status for interface use.\n- **FR-009**: System MUST maintain a style profile with these adjustable communication parameters: initiative, response length, formality, humor, and topic importance.\n- **FR-010**: System MUST update style parameters based on user feedback on character responses (positive/negative) and explicit user requests about communication style.\n- **FR-011**: System MUST enforce defined corridors (minimum and maximum bounds) for every adjustable style parameter; no feedback, request, or reset bypass may move a value outside its corridor.\n- **FR-012**: System MUST preserve character identity during adaptation: base personality levels (`B_i`) MUST NOT be changed by adaptation. The system MAY adjust sensitivity/decay parameters (`s_i`, `h_i`) only within their defined limits.\n- **FR-013**: System MUST record every style change as an auditable event containing at least: time of change, what changed (parameter and before/after values or equivalent delta), why it changed (feedback, explicit request, or reset), and the source response/request when applicable.\n- **FR-014**: System MUST persist style parameters and style-change history across sessions.\n- **FR-015**: System MUST provide a single reset action that restores style adaptation to default values within the defined corridors/default profile and records the reset in history.\n- **FR-016**: System MUST expose to the client interface: current style parameters, style-change history, response feedback submission, and adaptation reset.\n- **FR-017**: System MUST place current style parameters into the dedicated prompt-context slot/block used by the existing prompt-assembly contract (feature 003) so replies reflect active adaptation.\n- **FR-018**: System MUST prevent duplicate stored news entries for the same source item and MUST handle repeated refreshes safely.\n- **FR-019**: System MUST keep news refresh and style-adaptation processing from blocking or losing user chat messages; existing message-persistence guarantees from feature 001 remain in effect.\n\n### Key Entities *(include if feature involves data)*\n\n- **News Source**: A configured real-news feed for the character's city or country. Attributes include source name/identifier, location scope (city/country), feed location, enabled state, and last refresh/result status.\n- **News Item**: A normalized real-world news record fetched from a News Source. Attributes include title, summary, original link, publication time, fetch time, source reference, and deduplication identity. It is explicitly non-fictional.\n- **Style Profile**: The current set of communication-style parameters for the character (initiative, response length, formality, humor, topic importance) plus their allowed corridors and any permitted adjustable sensitivity/decay parameters (`s_i`, `h_i`) within limits. Base personality levels (`B_i`) are related but immutable by this feature.\n- **Style Change Event**: An auditable record of an adaptation change. Attributes include timestamp, actor/trigger (feedback, explicit request, reset, system rule), reason, affected parameter(s), previous value(s), new value(s), and related response/request identifier when available.\n- **Response Feedback**: A user's evaluation of a specific character response (positive or negative) that may trigger a style change.\n\n## Success Criteria *(mandatory)*\n\n### Measurable Outcomes\n\n- **SC-001**: In a verification session with at least one configured real-news source, the character can discuss a real fetched news item and provide/open an original-source link for that item in 100% of tested cases where a relevant stored news item exists.\n- **SC-002**: In 100% of tested refresh failures (unreachable source, timeout, invalid feed data), chat remains usable and previously stored news remain available without user data loss.\n- **SC-003**: 100% of style changes caused by feedback or explicit requests result in parameter values that remain within configured corridors, and 0% of adaptation actions change base personality levels (`B_i`).\n- **SC-004**: 100% of applied style changes create an auditable history record that includes what changed and why, and users can review this history after a session restart.\n- **SC-005**: A user can reset adaptation to default style values in a single action, and the reset takes effect for the next character response.\n- **SC-006**: In acceptance testing, real news items and fictional stories are never mixed: 0 news items are labeled as fiction and 0 fictional stories appear in the news list or news prompt slot.\n\n## Assumptions\n\n- Features 001-004 are available: reliable chat/message persistence (001), emotion model and mood state (002), prompt assembly with reserved context slots (003), and fictional story timeline (004).\n- The character profile already defines city and/or country used to choose relevant news sources; this feature uses that existing location context rather than inventing a new character identity.\n- \"News\" in this feature means real external news items from configured feeds; character life events remain \"fictional stories\" and are handled by the stories feature.\n- Default style corridors and default style parameter values exist in product configuration/content; this feature changes values only inside those corridors.\n- Feedback is captured per character response as positive or negative; the interface presentation (buttons/layout) belongs to the UI feature, while this feature provides the underlying capability and records.\n- A style change may be small and incremental; the system does not need to retune every parameter on every feedback action, but it must never violate corridor or `B_i` constraints.\n- News freshness/relevance selection for reply context prefers recent items; exact ranking can be tuned during implementation without changing this spec's observable outcomes.\n\n## Dependencies\n\n- Feature 001 (basic chat reliability): message persistence, chat flow, and non-blocking failure behavior.\n- Feature 002 (emotion model): existing mood/emotion parameters (`B_i`, `s_i`, `h_i`) and mood context used by prompt assembly.\n- Feature 003 (character memory and prompt assembly): dedicated prompt-context slots/blocks for news and style-related context insertion.\n- Feature 004 (character stories): fictional timeline content that must remain separate from real news.\n- UI feature (feature 007 by product plan): visual presentation of news tab/cards, style tab, feedback controls, and settings screens.\n\n## Out of Scope\n\n- Visual layout and visual design of news cards, style controls, and settings screens (UI feature).\n- Full automated fact-checking of news content beyond using the original source link and source identity.\n- Generating fictional stories or modifying story-timeline logic (feature 004).\n- Changing the character's base personality profile (`B_i`) or rewriting the character biography.\n- Social-media scraping or non-feed news ingestion unless explicitly added later.\nSPEC\n"
}
```

(no output)

---

## Assistant

_Thinking:_

**Validating spec**

Okay, I wrote the spec, but now I need to validate it against the quality criteria. I should also create the checklist file.

Let me quickly check: I think I avoided implementation details, but I did mention "RSS" as a source type because it's in the user request and is a domain constraint. "API" was avoided, though I used "client interface," which is a bit borderline. The user did explicitly ask for this capability, though, so I think it's okay. Still, I need to be honest in my validation.**Reviewing spec details**

Okay, I’ve got the spec mostly in shape. "Prompt slot" is a product concept from feature 003, and the domain model terms like `B_i/s_i/h_i` are necessary. No [NEEDS CLARIFICATION] markers, and I made informed guesses. All mandatory sections are done, and success criteria are measurable and mostly tech-agnostic. Edge cases are covered.

The "expose to the client interface" wording might be seen as API-ish, but the user asked for it. I’ll rephrase to avoid "API" and make sure the tech isn’t mentioned. Let me do a quick check.**Validating spec**

Okay, I wrote the spec, but now I need to validate it against the quality criteria. I should also create the checklist file.

Let me quickly check: I think I avoided implementation details, but I did mention "RSS" as a source type because it's in the user request and is a domain constraint. "API" was avoided, though I used "client interface," which is a bit borderline. The user did explicitly ask for this capability, though, so I think it's okay. Still, I need to be honest in my validation.**Reviewing spec details**

Okay, I’ve got the spec mostly in shape. "Prompt slot" is a product concept from feature 003, and the domain model terms like `B_i/s_i/h_i` are necessary. No [NEEDS CLARIFICATION] markers, and I made informed guesses. All mandatory sections are done, and success criteria are measurable and mostly tech-agnostic. Edge cases are covered.

The "expose to the client interface" wording might be seen as API-ish, but the user asked for it. I’ll rephrase to avoid "API" and make sure the tech isn’t mentioned. Let me do a quick check.

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6 && rg -n \"\\bAPI\\b|endpoint|REST|database|SQLite|FastAPI|Python\" specs/005-rss-news-style-adaptation/spec.md"
}
```

6:**Input**: User description: "Фича 005: реальные новости из RSS и адаптация стиля общения (разделы 7 и 8 ТЗ.md). Новости: персонаж получает реальные новости своего города и страны из настраиваемых RSS-источников и может их обсуждать или сам поднимать как тему. У каждой новости есть ссылка на оригинал. Новости хранятся и подаются в промпт отдельно от вымышленных историй и никогда с ними не смешиваются. Сбой RSS не ломает чат. Адаптация: параметры стиля (инициатива, длина ответов, формальность, юмор, важность тем) меняются от 👍/👎 под ответами и явных просьб пользователя, но только внутри заданных коридоров. Допускается сдвиг s_i и h_i в пределах, базовые уровни B_i не меняются. Каждое изменение стиля записывается: что изменилось и почему. Адаптация сохраняется между сессиями и сбрасывается одним действием. Новости и стиль подставляются в свои слоты промпта из фичи 003. Фронту через API доступны новости, параметры стиля с историей изменений, оценка ответа, сброс адаптации и настройка RSS-источников. Отображение относится к фиче UI. Опирается на фичи 001–004. Ограничения и пути: AGENTS.md, STRUCTURE.md."


---

## Assistant

_Thinking:_

**Clarifying input requirements**

Okay, the only mention of "API" is in the user’s description, which I’m quoting directly. The template says to preserve the user’s input, so that’s fine. The requirements don’t mention API specifically. The checklist says "No implementation details," but since this is just the user’s raw description, I think it’s acceptable. I’ll make a note in the checklist that quoting the user’s input is okay.**Creating the checklist**

Okay, "RSS" appears in both the title and body, but that's just a domain term from the feature name. The user specifically named it "RSS news," so I’ll keep it. It’s part of the product spec, not something I decided.

Now, I need to create the checklist and validate the spec content against it. I’ll go through each item and check if everything passes. Looks like everything checks out: no implementation details, focused on user value, written for non-technical stakeholders, and all mandatory sections are completed. I’ll write the checklist now.**Clarifying input requirements**

Okay, the only mention of "API" is in the user’s description, which I’m quoting directly. The template says to preserve the user’s input, so that’s fine. The requirements don’t mention API specifically. The checklist says "No implementation details," but since this is just the user’s raw description, I think it’s acceptable. I’ll make a note in the checklist that quoting the user’s input is okay.**Creating the checklist**

Okay, "RSS" appears in both the title and body, but that's just a domain term from the feature name. The user specifically named it "RSS news," so I’ll keep it. It’s part of the product spec, not something I decided.

Now, I need to create the checklist and validate the spec content against it. I’ll go through each item and check if everything passes. Looks like everything checks out: no implementation details, focused on user value, written for non-technical stakeholders, and all mandatory sections are completed. I’ll write the checklist now.

**Tool: shell**

**Input:**
```json
{
  "command": "cat > /home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6/specs/005-rss-news-style-adaptation/checklists/requirements.md << 'MD'\n# Specification Quality Checklist: RSS News and Style Adaptation\n\n**Purpose**: Validate specification completeness and quality before proceeding to planning\n**Created**: 2026-12-10\n**Feature**: [spec.md](../spec.md)\n\n## Content Quality\n\n- [x] No implementation details (languages, frameworks, APIs)\n- [x] Focused on user value and business needs\n- [x] Written for non-technical stakeholders\n- [x] All mandatory sections completed\n\n## Requirement Completeness\n\n- [x] No [NEEDS CLARIFICATION] markers remain\n- [x] Requirements are testable and unambiguous\n- [x] Success criteria are measurable\n- [x] Success criteria are technology-agnostic (no implementation details)\n- [x] All acceptance scenarios are defined\n- [x] Edge cases are identified\n- [x] Scope is clearly bounded\n- [x] Dependencies and assumptions identified\n\n## Feature Readiness\n\n- [x] All functional requirements have clear acceptance criteria\n- [x] User scenarios cover primary flows\n- [x] Feature meets measurable outcomes defined in Success Criteria\n- [x] No implementation details leak into specification\n\n## Notes\n\n- Validation pass 1 (2026-12-10): all items passed.\n- \"RSS\" is retained as the source type named in ТЗ.md/user input (domain constraint), not an implementation choice.\n- The Input field quotes the user's original description verbatim (includes \"API\" in the source text); functional requirements and success criteria avoid implementation-detail language.\n- No [NEEDS CLARIFICATION] markers were needed; assumptions documented in spec.\nMD\n"
}
```

(no output)

---

## Assistant

_Thinking:_

**Saving feature directory path**

Okay, I need to save the `feature.json` file as instructed. The key part here is making sure it contains the actual resolved directory path, not just the placeholder string. So, I’ll replace `SPECIFY_FEATURE_DIRECTORY` with the real path, like `specs/003-user-auth`. I’ll go ahead and write that now.**Saving feature directory path**

Okay, I need to save the `feature.json` file as instructed. The key part here is making sure it contains the actual resolved directory path, not just the placeholder string. So, I’ll replace `SPECIFY_FEATURE_DIRECTORY` with the real path, like `specs/003-user-auth`. I’ll go ahead and write that now.

**Tool: shell**

**Input:**
```json
{
  "command": "mkdir -p /home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6/.specify && cat > /home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6/.specify/feature.json << 'JSON'\n{\n  \"feature_directory\": \"specs/005-rss-news-style-adaptation\"\n}\nJSON\n"
}
```

(no output)

---

## Assistant

_Thinking:_

**Checking spec setup**

I need to think about the "before_specify hook" — since there was no extensions.yml, no hook ran, and no branch was created. That’s fine for now.

I’ll also double-check that the spec directory name matches the sequential numbering, and 005 looks correct.

A quick sanity check on the spec file would be good, just to confirm it exists and has the right line count. I should also make sure the checklist is there.

Hmm, are there any other places that need updating?**Finalizing report details**

The instructions are clear, but I need to double-check a few things. The spec mentions "Depends on 001-004," and the user said "Опирается на фичи 001–004," which I’ve included.

The user also mentioned "Фронту через API доступны..." which I captured as FR-008 and FR-016. That’s good.

I’ve covered all requested items, but I should confirm that "style is placed into prompt slot from feature 003" is covered (FR-017) and news (FR-006).

I’ll be clear and concise in the report, noting no hooks were run and no NEEDS CLARIFICATION markers. Let’s confirm the file paths too.**Checking spec setup**

I need to think about the "before_specify hook" — since there was no extensions.yml, no hook ran, and no branch was created. That’s fine for now.

I’ll also double-check that the spec directory name matches the sequential numbering, and 005 looks correct.

A quick sanity check on the spec file would be good, just to confirm it exists and has the right line count. I should also make sure the checklist is there.

Hmm, are there any other places that need updating?**Finalizing report details**

The instructions are clear, but I need to double-check a few things. The spec mentions "Depends on 001-004," and the user said "Опирается на фичи 001–004," which I’ve included.

The user also mentioned "Фронту через API доступны..." which I captured as FR-008 and FR-016. That’s good.

I’ve covered all requested items, but I should confirm that "style is placed into prompt slot from feature 003" is covered (FR-017) and news (FR-006).

I’ll be clear and concise in the report, noting no hooks were run and no NEEDS CLARIFICATION markers. Let’s confirm the file paths too.

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6 && echo \"=== spec ===\" && wc -l specs/005-rss-news-style-adaptation/spec.md && echo \"=== checklist ===\" && wc -l specs/005-rss-news-style-adaptation/checklists/requirements.md && echo \"=== feature.json ===\" && cat .specify/feature.json"
}
```

=== spec ===
138 specs/005-rss-news-style-adaptation/spec.md
=== checklist ===
37 specs/005-rss-news-style-adaptation/checklists/requirements.md
=== feature.json ===
{
  "feature_directory": "specs/005-rss-news-style-adaptation"
}


---

## Assistant

_Thinking:_

**Preparing the report**

Okay, everything seems ready. I need to follow the requested completion report format. I’ve already checked the "Mandatory Post-Execution Hooks" section, and since .specify/extensions.yml doesn’t exist, I’ll skip that part.

The report will include:
- SPECIFY_FEATURE_DIRECTORY (feature directory path)
- SPEC_FILE (spec file path)
- A summary of the checklist results
- Readiness for the next phase (either `/speckit.clarify` or `/speckit.plan`)

I’ll keep it concise and to the point.**Preparing the report**

Okay, everything seems ready. I need to follow the requested completion report format. I’ve already checked the "Mandatory Post-Execution Hooks" section, and since .specify/extensions.yml doesn’t exist, I’ll skip that part.

The report will include:
- SPECIFY_FEATURE_DIRECTORY (feature directory path)
- SPEC_FILE (spec file path)
- A summary of the checklist results
- Readiness for the next phase (either `/speckit.clarify` or `/speckit.plan`)

I’ll keep it concise and to the point.

**Spec created (feature 005 — RSS news & style adaptation)**

- `SPECIFY_FEATURE_DIRECTORY`: `specs/005-rss-news-style-adaptation`
- `SPEC_FILE`: `specs/005-rss-news-style-adaptation/spec.md`
- Checklist: `specs/005-rss-news-style-adaptation/checklists/requirements.md`
- `.specify/feature.json` updated to point to `specs/005-rss-news-style-adaptation`

**Checklist results (validation pass 1):** all items passed (no `[NEEDS CLARIFICATION]` markers).
- Content/quality: user-value focused, mandatory sections complete; no implementation-detail leakage in requirements/SCs (the Input section preserves your original description verbatim; “RSS” kept as the ТЗ-named source type).
- Requirements: 19 functional requirements, 3 prioritized user stories (P1 news in conversation, P2 style adaptation from feedback/requests, P3 review/reset), edge cases, dependencies (001–004, UI/007), assumptions, and out-of-scope boundaries documented.
- Success criteria: 6 measurable, technology-agnostic outcomes covering news traceability, RSS-failure safety, corridor/B_i invariants, auditable style history/persistence, one-action reset, and strict news-vs-fiction separation.

**Hooks:** `.specify/extensions.yml` not present — no before/after hooks to run.

**Ready for next phase:** `/speckit.clarify` (optional, no open clarifications) or `/speckit.plan`. No branch was created by this command (no before_specify hook ran).

---

## User

/speckit.plan, с учетом стиля в @design/ и структуры проекта из @design/ 

---

## Assistant

_Thinking:_

**Loading speckit.plan**

Okay, the user invoked `/speckit.plan` and mentioned the style and project structure from `@design/`. I need to follow the speckit.plan workflow, so I’ll start by loading the skill instructions. 

I also need to keep in mind the harness instruction about invoking skills directly. Since they used `/speckit.plan`, I’ll load the `speckit-plan` skill and review the necessary context, like the feature spec and plan template, at the same time.**Loading the skill**

Okay, the skill will give me the exact workflow I need to follow. I should load it first to make sure I’m on the right track. Once I have that, I’ll be able to proceed with the task more confidently, knowing I’m following the correct steps. Let’s get that loaded and see what it says!**Loading speckit.plan**

Okay, the user invoked `/speckit.plan` and mentioned the style and project structure from `@design/`. I need to follow the speckit.plan workflow, so I’ll start by loading the skill instructions. 

I also need to keep in mind the harness instruction about invoking skills directly. Since they used `/speckit.plan`, I’ll load the `speckit-plan` skill and review the necessary context, like the feature spec and plan template, at the same time.**Loading the skill**

Okay, the skill will give me the exact workflow I need to follow. I should load it first to make sure I’m on the right track. Once I have that, I’ll be able to proceed with the task more confidently, knowing I’m following the correct steps. Let’s get that loaded and see what it says!

**Tool: skill**

**Input:**
```json
{
  "id": "speckit-plan"
}
```

<skill_content name="speckit-plan">
# Skill: speckit-plan

## User Input

```text
$ARGUMENTS
```

You **MUST** consider the user input before proceeding (if not empty).

## Pre-Execution Checks

**Check for extension hooks (before planning)**:
- Check if `.specify/extensions.yml` exists in the project root.
- If it exists, read it and look for entries under the `hooks.before_plan` key
- If the YAML cannot be parsed or is invalid, do not skip silently: tell the user that `.specify/extensions.yml` could not be read (include the parser error) and that no hooks were checked, including any mandatory (`optional: false`) hooks registered there, then continue normally
- Filter out hooks where `enabled` is explicitly `false`. Treat hooks without an `enabled` field as enabled by default.
- For each remaining hook, do **not** attempt to interpret or evaluate hook `condition` expressions:
  - If the hook has no `condition` field, or it is null/empty, treat the hook as executable
  - If the hook defines a non-empty `condition`, skip the hook and leave condition evaluation to the HookExecutor implementation
- When constructing command invocations from hook command names, replace dots (`.`) with hyphens (`-`). For example, `speckit.git.commit` → `$speckit-git-commit`.
- For each executable hook, output the following based on its `optional` flag:
  - **Optional hook** (`optional: true`):
    ```
    ## Extension Hooks

    **Optional Pre-Hook**: {extension}
    Command: `/{command}`
    Description: {description}

    Prompt: {prompt}
    To execute: `/{command}`
    ```
  - **Mandatory hook** (`optional: false`):
    ```
    ## Extension Hooks

    **Automatic Pre-Hook**: {extension}
    Executing: `/{command}`
    EXECUTE_COMMAND: {command}

    Wait for the result of the hook command before proceeding to the Outline.
    ```
    After emitting the block above you MUST actually invoke the hook and wait for it to finish before continuing. Run it the same way you would run the command yourself in this agent/session (the invocation may differ from the literal `{command}` id shown above, e.g. a skills-mode agent runs it as `/skill:speckit-...` or `$speckit-...`). Emitting the block alone does not run the hook.
- If no hooks are registered or `.specify/extensions.yml` does not exist, skip silently

## Outline

1. **Setup**: Run `.specify/scripts/bash/setup-plan.sh --json` from repo root and parse JSON for FEATURE_SPEC, IMPL_PLAN, FEATURE_DIR, BRANCH. For single quotes in args like "I'm Groot", use escape syntax: e.g 'I'\''m Groot' (or double-quote if possible: "I'm Groot").

2. **Load context**: Read FEATURE_SPEC and `.specify/memory/constitution.md`. Load IMPL_PLAN template (already copied).

3. **Execute plan workflow**: Follow the structure in IMPL_PLAN template to:
   - Fill Technical Context (mark unknowns as "NEEDS CLARIFICATION")
   - Fill Constitution Check section from constitution
   - Evaluate gates (ERROR if violations unjustified)
   - Phase 0: Generate research.md (resolve all NEEDS CLARIFICATION)
   - Phase 1: Generate data-model.md, contracts/, quickstart.md
   - Re-evaluate Constitution Check post-design

## Mandatory Post-Execution Hooks

**You MUST complete this section before reporting completion to the user.**

Check if `.specify/extensions.yml` exists in the project root.
- If it does not exist, or no hooks are registered under `hooks.after_plan`, skip to the Completion Report.
- If it exists, read it and look for entries under the `hooks.after_plan` key.
- If the YAML cannot be parsed or is invalid, do not skip silently: tell the user that `.specify/extensions.yml` could not be read (include the parser error) and that no hooks were checked, including any mandatory (`optional: false`) hooks registered there, then continue to the Completion Report.
- Filter out hooks where `enabled` is explicitly `false`. Treat hooks without an `enabled` field as enabled by default.
- For each remaining hook, do **not** attempt to interpret or evaluate hook `condition` expressions:
  - If the hook has no `condition` field, or it is null/empty, treat the hook as executable
  - If the hook defines a non-empty `condition`, skip the hook and leave condition evaluation to the HookExecutor implementation
- When constructing command invocations from hook command names, replace dots (`.`) with hyphens (`-`). For example, `speckit.git.commit` → `$speckit-git-commit`.
- For each executable hook, output the following based on its `optional` flag:
  - **Mandatory hook** (`optional: false`) — **You MUST emit `EXECUTE_COMMAND:` for each mandatory hook**:
    ```
    ## Extension Hooks

    **Automatic Hook**: {extension}
    Executing: `/{command}`
    EXECUTE_COMMAND: {command}
    ```
    After emitting the block above you MUST actually invoke the hook and wait for it to finish before continuing. Run it the same way you would run the command yourself in this agent/session (the invocation may differ from the literal `{command}` id shown above, e.g. a skills-mode agent runs it as `/skill:speckit-...` or `$speckit-...`). Emitting the block alone does not run the hook.
  - **Optional hook** (`optional: true`):
    ```
    ## Extension Hooks

    **Optional Hook**: {extension}
    Command: `/{command}`
    Description: {description}

    Prompt: {prompt}
    To execute: `/{command}`
    ```

## Completion Report

Command ends after Phase 1 design. Report branch, IMPL_PLAN path, and generated artifacts.

## Phases

### Phase 0: Outline & Research

1. **Extract unknowns from Technical Context** above:
   - For each NEEDS CLARIFICATION → research task
   - For each dependency → best practices task
   - For each integration → patterns task

2. **Generate and dispatch research agents**:

   ```text
   For each unknown in Technical Context:
     Task: "Research {unknown} for {feature context}"
   For each technology choice:
     Task: "Find best practices for {tech} in {domain}"
   ```

3. **Consolidate findings** in `research.md` using format:
   - Decision: [what was chosen]
   - Rationale: [why chosen]
   - Alternatives considered: [what else evaluated]

**Output**: research.md with all NEEDS CLARIFICATION resolved

### Phase 1: Design & Contracts

**Prerequisites:** `research.md` complete

1. **Extract entities from feature spec** → `data-model.md`:
   - Entity name, fields, relationships
   - Validation rules from requirements
   - State transitions if applicable

2. **Define interface contracts** (if project has external interfaces) → `/contracts/`:
   - Identify what interfaces the project exposes to users or other systems
   - Document the contract format appropriate for the project type
   - Examples: public APIs for libraries, command schemas for CLI tools, endpoints for web services, grammars for parsers, UI contracts for applications
   - Skip if project is purely internal (build scripts, one-off tools, etc.)

3. **Create quickstart validation guide** → `quickstart.md`:
   - Document runnable validation scenarios that prove the feature works end-to-end
   - Include prerequisites, setup commands, test/run commands, and expected outcomes
   - Use links or references to contracts and data model details instead of duplicating them
   - Do not include full implementation code, model/service/controller bodies, migrations, or complete test suites
   - Keep this artifact as a validation/run guide; implementation details belong in `tasks.md` and the implementation phase

**Output**: data-model.md, /contracts/*, quickstart.md

## Key rules

- Use absolute paths for filesystem operations; use project-relative paths for references in documentation
- ERROR on gate failures or unresolved clarifications

## Done When

- [ ] Plan workflow executed and design artifacts generated
- [ ] Extension hooks dispatched or skipped according to the rules in Mandatory Post-Execution Hooks above
- [ ] Completion reported to user with branch, plan path, and generated artifacts

Base directory for this skill: /home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6/.agents/skills/speckit-plan
Relative paths in this skill (e.g., scripts/, reference/) are relative to this base directory.
Note: file list is sampled.

<skill_files>
</skill_files>
</skill_content>

---

## Assistant

_Thinking:_

**Planning setup**

I need to follow the skill and do some pre-execution checks. First, I know there's no `.specify/extensions.yml`, so I can skip that.

Step 1: I'll run `setup-plan.sh --json` from the repo root.

The user also gave extra instructions: "с учетом стиля в @design/ и структуры проекта из @design/." This means I need to review design materials like STYLEGUIDE, tokens, mockups, and STRUCTURE.md. But I should be selective and stick to the docs mentioned in AGENTS.md.**Clarifying project structure**

The user mentioned "структуры проекта из @design/", which could mean the STRUCTURE.md file or the design structure itself. It's a bit ambiguous, but I think it refers to the project structure from the design folder, or maybe both the project structure and design. I'll read both the root STRUCTURE.md (which I've already seen) and the design/README.md, along with the relevant design files. The user's instruction is important, so I’ll make sure to cover everything.

Now, I’ll start `setup-plan.sh` and read the necessary files at the same time.**Planning setup**

I need to follow the skill and do some pre-execution checks. First, I know there's no `.specify/extensions.yml`, so I can skip that.

Step 1: I'll run `setup-plan.sh --json` from the repo root.

The user also gave extra instructions: "с учетом стиля в @design/ и структуры проекта из @design/." This means I need to review design materials like STYLEGUIDE, tokens, mockups, and STRUCTURE.md. But I should be selective and stick to the docs mentioned in AGENTS.md.**Clarifying project structure**

The user mentioned "структуры проекта из @design/", which could mean the STRUCTURE.md file or the design structure itself. It's a bit ambiguous, but I think it refers to the project structure from the design folder, or maybe both the project structure and design. I'll read both the root STRUCTURE.md (which I've already seen) and the design/README.md, along with the relevant design files. The user's instruction is important, so I’ll make sure to cover everything.

Now, I’ll start `setup-plan.sh` and read the necessary files at the same time.

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6 && .specify/scripts/bash/setup-plan.sh --json 2>&1 | tail -40"
}
```

Copied plan template to /home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6/specs/005-rss-news-style-adaptation/plan.md
{"FEATURE_SPEC":"/home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6/specs/005-rss-news-style-adaptation/spec.md","IMPL_PLAN":"/home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6/specs/005-rss-news-style-adaptation/plan.md","FEATURE_DIR":"/home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6/specs/005-rss-news-style-adaptation","BRANCH":"005-rss-news-style-adaptation"}


**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6 && ls -la .specify/memory/ 2>&1 | tail -20"
}
```

итого 16
drwxr-xr-x 1 undeadguy wheel   84 дек 10 23:33 .
drwxr-xr-x 1 undeadguy wheel  196 дек 10 23:36 ..
-rw-r--r-- 1 undeadguy wheel 9108 дек 10 23:33 constitution.md
-rw-r--r-- 1 undeadguy wheel  103 дек 10 23:33 .constitution-template.json


---

## Assistant

_Thinking:_

**Reviewing design files**

I need to go over the FEATURE_SPEC again, even though I know it, just to be thorough. I'll also check the constitution, the plan template (which I copied to IMPL_PLAN), and the design files the user mentioned. I should revisit STRUCTURE.md too, even though I’ve read it before, just to make sure I have the key parts in mind. The user mentioned considering the style in @design/ and the project structure, so I’ll also read through design/README.md, design/STYLEGUIDE.md, and tokens.css. Maybe I’ll check out the mockups too.**Reviewing design files**

Okay, I’m thinking I should also check design/BRIEF.md or design/foundations.md, but AGENTS specifically said to focus on design/README.md, design/STYLEGUIDE.md, tokens.css, and the mockups. I’ll stick to that.

I’ll read them in parallel with the constitution and the plan template. I’ll be selective with the mockups, maybe list the relevant ones first. Tokens.css might be a bit large, but I’ll handle it. Alright, let’s get started!**Reviewing design files**

I need to go over the FEATURE_SPEC again, even though I know it, just to be thorough. I'll also check the constitution, the plan template (which I copied to IMPL_PLAN), and the design files the user mentioned. I should revisit STRUCTURE.md too, even though I’ve read it before, just to make sure I have the key parts in mind. The user mentioned considering the style in @design/ and the project structure, so I’ll also read through design/README.md, design/STYLEGUIDE.md, and tokens.css. Maybe I’ll check out the mockups too.**Reviewing design files**

Okay, I’m thinking I should also check design/BRIEF.md or design/foundations.md, but AGENTS specifically said to focus on design/README.md, design/STYLEGUIDE.md, tokens.css, and the mockups. I’ll stick to that.

I’ll read them in parallel with the constitution and the plan template. I’ll be selective with the mockups, maybe list the relevant ones first. Tokens.css might be a bit large, but I’ll handle it. Alright, let’s get started!

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6 && sed -n '1,260p' specs/005-rss-news-style-adaptation/plan.md"
}
```

# Implementation Plan: [FEATURE]

**Branch**: `[###-feature-name]` | **Date**: [DATE] | **Spec**: [link]

**Input**: Feature specification from `/specs/[###-feature-name]/spec.md`

**Note**: This template is filled in by the `/speckit.plan` command; its definition describes the execution workflow.

## Summary

[Extract from feature spec: primary requirement + technical approach from research]

## Technical Context

<!--
  ACTION REQUIRED: Replace the content in this section with the technical details
  for the project. The structure here is presented in advisory capacity to guide
  the iteration process.
-->

**Language/Version**: [e.g., Python 3.11, Swift 5.9, Rust 1.75 or NEEDS CLARIFICATION]

**Primary Dependencies**: [e.g., FastAPI, UIKit, LLVM or NEEDS CLARIFICATION]

**Storage**: [if applicable, e.g., PostgreSQL, CoreData, files or N/A]

**Testing**: [e.g., pytest, XCTest, cargo test or NEEDS CLARIFICATION]

**Target Platform**: [e.g., Linux server, iOS 15+, WASM or NEEDS CLARIFICATION]

**Project Type**: [e.g., library/cli/web-service/mobile-app/compiler/desktop-app or NEEDS CLARIFICATION]

**Performance Goals**: [domain-specific, e.g., 1000 req/s, 10k lines/sec, 60 fps or NEEDS CLARIFICATION]

**Constraints**: [domain-specific, e.g., <200ms p95, <100MB memory, offline-capable or NEEDS CLARIFICATION]

**Scale/Scope**: [domain-specific, e.g., 10k users, 1M LOC, 50 screens or NEEDS CLARIFICATION]

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

[Gates determined based on constitution file]

## Project Structure

### Documentation (this feature)

```text
specs/[###-feature]/
├── plan.md              # This file (/speckit.plan command output)
├── research.md          # Phase 0 output (/speckit.plan command)
├── data-model.md        # Phase 1 output (/speckit.plan command)
├── quickstart.md        # Phase 1 output (/speckit.plan command)
├── contracts/           # Phase 1 output (/speckit.plan command)
└── tasks.md             # Phase 2 output (/speckit.tasks command - NOT created by /speckit.plan)
```

### Source Code (repository root)
<!--
  ACTION REQUIRED: Replace the placeholder tree below with the concrete layout
  for this feature. Delete unused options and expand the chosen structure with
  real paths (e.g., apps/admin, packages/something). The delivered plan must
  not include Option labels.
-->

```text
# [REMOVE IF UNUSED] Option 1: Single project (DEFAULT)
src/
├── models/
├── services/
├── cli/
└── lib/

tests/
├── contract/
├── integration/
└── unit/

# [REMOVE IF UNUSED] Option 2: Web application (when "frontend" + "backend" detected)
backend/
├── src/
│   ├── models/
│   ├── services/
│   └── api/
└── tests/

frontend/
├── src/
│   ├── components/
│   ├── pages/
│   └── services/
└── tests/

# [REMOVE IF UNUSED] Option 3: Mobile + API (when "iOS/Android" detected)
api/
└── [same as backend above]

ios/ or android/
└── [platform-specific structure: feature modules, UI flows, platform tests]
```

**Structure Decision**: [Document the selected structure and reference the real
directories captured above]

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| [e.g., 4th project] | [current need] | [why 3 projects insufficient] |
| [e.g., Repository pattern] | [specific problem] | [why direct DB access insufficient] |


**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6 && sed -n '1,260p' .specify/memory/constitution.md"
}
```

<!--
Sync Impact Report
- Version change: template (unversioned) -> 1.0.0
- Modified principles: N/A (initial fill from template placeholders)
- Added sections:
  - Core Principles (5): Source Priority and Naivety; Declared Stack and
    Replaceable Integrations; Quality Gates; Secrets and Privacy Hygiene;
    Code Clarity and Traceable Changes
  - Technology and Architecture Constraints
  - Development Workflow
  - Governance (filled)
- Removed sections: none
- Templates requiring updates:
  - .specify/templates/plan-template.md — ✅ reviewed; Constitution Check
    section is generic and derives gates from this file at runtime
  - .specify/templates/spec-template.md — ✅ reviewed; no constitution-specific
    coupling requiring edit
  - .specify/templates/tasks-template.md — ✅ reviewed; test/structure guidance
    remains compatible with Principle III
  - .specify/templates/commands/*.md — ⚠ not present in this repository;
    no command templates to update
- Follow-up TODOs:
  - TODO(PYTHON_VERSION): AGENTS.md declares Python 3.14 while DECISIONS.md #1
    flags dependency compatibility as unverified. Confirm 3.14 or select
    3.12–3.13 before locking dependencies; record the decision in DECISIONS.md.
  - TODO(RATIFICATION_CONFIRMATION): Ratification date set to first constitution
    adoption (2026-12-08). Confirm if the project uses a different original
    adoption date.
-->
# Чат-бот «Живой собеседник» Constitution

## Core Principles

### I. Source Priority and Naivety (NON-NEGOTIABLE)
- Source priority MUST follow this order: `ТЗ.md` > `STRUCTURE.md` > `design/`
  > `AGENTS.md`. When a lower-priority document conflicts with a higher one, the
  higher-priority document wins.
- Contradictions, missing details, or ambiguous requirements MUST NOT be guessed.
  The agent MUST ask the user how to resolve them and record the decision in
  `DECISIONS.md` (date, decision, rationale, affected files).
- Design mockup placeholders (names, city, sample people such as «Мира»,
  «Калининград», «Алексей») are assumptions for layout only. They MUST NOT be
  treated as canonical product data until confirmed and recorded in
  `DECISIONS.md`.

**Rationale**: The project spans specification, structure, design, and agent
instructions authored separately; explicit precedence and recorded decisions
prevent silent drift and accidental product assumptions.

### II. Declared Stack and Replaceable Integrations
- Implementation MUST use the declared stack unless a change is explicitly
  approved and recorded in `DECISIONS.md`: Python (version per DECISIONS.md #1),
  uv (`pyproject.toml` + `uv.lock`), FastAPI + Uvicorn, Pydantic, SQLite with
  SQLAlchemy 2 (async) + aiosqlite, Vue 3 + TypeScript + Vite, SSE via
  EventSource, Docker + docker compose.
- The LLM provider MUST remain replaceable through configuration (`openai` SDK
  with configurable `base_url`); provider-specific logic MUST NOT leak into core
  product flows.
- The emotion evaluator MUST be accessed behind a common interface
  ("utterance + context -> deltas + confidence") so the default evaluator (Jev)
  can be replaced without rewriting dialog logic.
- External HTTP integrations (LLM, evaluator, RSS) MUST be isolatable for tests
  and failure handling.

**Rationale**: The product requires experimentation with providers/models and a
reliable local demo; replaceable integrations and a fixed baseline stack keep
the system portable and testable.

### III. Quality Gates (NON-NEGOTIABLE)
- A task is DONE only when all of the following are true: `uv run pytest`
  passes; `uv run ruff check .` and `uv run ruff format .` produce no errors;
  `uv run mypy app` passes; the verification scenario from `ТЗ.md` section 11 is
  not broken.
- Changes that touch external integrations MUST include tests for failure
  scenarios (e.g., evaluator/LLM/RSS failure) using mocks (`respx` or equivalent
  project-standard tooling).
- Any decision made during implementation MUST be recorded in `DECISIONS.md`
  before the task is considered complete.

**Rationale**: The bot's behavior depends on fragile external services and
emotion math; automated checks and failure-path tests are the minimum proof that
the system still behaves as specified.

### IV. Secrets and Privacy Hygiene
- API keys, provider addresses, and other secrets MUST be stored only in `.env`;
  a secret-free `.env.example` MUST be maintained. Secrets MUST NEVER be
  committed to the repository.
- Secrets MUST NOT be printed to logs, test output, error messages, or AI
  transcripts.
- AI work history MUST be preserved in `ai-transcripts/` as required by
  `ТЗ.md` section 12, while remaining free of secrets.

**Rationale**: The project integrates third-party model providers and is
evaluated with AI-assisted development; strict secret handling prevents
credential leaks while preserving required process evidence.

### V. Code Clarity and Traceable Changes
- Code identifiers and docstrings MUST be in English. User-facing UI text MUST
  be in Russian, consistent with `design/` mockups, unless a recorded decision
  expands localization.
- Python code MUST use typing pervasively and docstrings that explain purpose.
  Modules and functions SHOULD be self-documenting and small enough to review.
- Commits MUST be small and meaningful. The repository MUST NOT contain
  gratuitous files; read large design assets (`design/_assets/`,
  `design/figcraft/`, `design/source/scripts/`, `design/_build/`,
  `ai-transcripts/`) only when explicitly needed.

**Rationale**: Clear code, stable language boundaries, and reviewable history
reduce ambiguity in a spec-driven project and make agent/human handoff safe.

## Technology and Architecture Constraints

- **Backend**: FastAPI app with Pydantic schemas/config, async SQLAlchemy 2
  sessions, SSE streaming for character replies, and a dedicated emotion module
  implementing confidence weighting, saturation, and exponential decay with a
  change journal.
- **Data**: a single SQLite file stores messages, memory facts, story timeline,
  emotion journal, style parameters, and news cache. Schema/model changes MUST
  preserve the three-layer character model defined by `ТЗ.md` (stable traits,
  current mood, memory).
- **Frontend**: Vue 3 + TypeScript SPA with chat, character panel, memory/news/
  style tabs, CSS-variable themes from `design/tokens.css`, and SSE
  (`EventSource`) for streaming and typing indication.
- **Operations**: the project MUST be runnable with `docker compose up --build`
  from the repository root once the scaffold exists. Local dev commands are
  defined in `AGENTS.md` and MUST stay accurate.
- **Design fidelity**: implementation MUST follow `design/README.md`,
  `design/STYLEGUIDE.md`, `design/tokens.css`, and `design/mockups/` for visual
  decisions; large design source assets are reference-only.

## Development Workflow

- Read before acting: `ТЗ.md`, `STRUCTURE.md`, `DECISIONS.md`, `AGENTS.md`; for
  UI work also read `design/README.md`, `design/STYLEGUIDE.md`,
  `design/tokens.css`, and relevant files in `design/mockups/`.
- Before creating new structure, follow `STRUCTURE.md`; if a deviation is needed,
  record it in `DECISIONS.md`.
- Backend work runs from `backend/` (`uv sync`, `uv run uvicorn app.main:app
  --reload`, `uv run pytest`, `uv run ruff check .`, `uv run ruff format .`,
  `uv run mypy app`). Frontend work runs from `frontend/` (`npm install`,
  `npm run dev`, `npm run build`).
- Every completed task MUST leave tests/lint/types in a passing state and MUST
  keep `ТЗ.md` section 11 scenario intact.
- When a contradiction or material ambiguity is found, stop and ask the user,
  then record the resolution in `DECISIONS.md` before relying on it.

## Governance

- This constitution supersedes local habits and ad-hoc agent instructions for
  repository process. `ТЗ.md`, `STRUCTURE.md`, `design/`, and `AGENTS.md`
  remain the functional source hierarchy defined in Principle I; this file
  governs how work is performed and validated.
- Amendments MUST be made by updating this file in the same change as the
  decision that motivates them. Each amendment MUST include an updated Sync
  Impact Report (temporary, removed before commit), a version bump rationale,
  and any required `DECISIONS.md` entry when product/spec ambiguity was resolved.
- Versioning policy uses semantic versioning:
  - MAJOR: backward-incompatible governance change or principle removal/redefinition.
  - MINOR: new principle/section or materially expanded guidance.
  - PATCH: clarification, wording, or non-semantic refinement.
- Compliance review: every plan/spec/task/review MUST check against the Core
  Principles and Quality Gates. Violations require either a fix or an explicit,
  recorded exception in `DECISIONS.md` with user approval.
- Runtime development guidance lives in `AGENTS.md`; project decisions live in
  `DECISIONS.md`; functional requirements live in `ТЗ.md`.

**Version**: 1.0.0 | **Ratified**: 2026-12-08 | **Last Amended**: 2026-12-08


**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6 && sed -n '1,220p' design/README.md"
}
```

# Дневник: design handoff

Direction chosen by the user: **«Дневник»** (2026-12-08). Platforms: **web** (адаптивный, 390–1360 px). Version 1.0.

«Дневник» — тёплое редакторское направление для чата с AI-персонажем Мирой: бумажные поверхности, серифный голос персонажа, новости как газетные вырезки и обязательный штамп «вымысел» на личных историях. Из трёх показанных вариантов выбрано как лучше всего подходящее теме приложения.

## Read in this order

1. `index.html` — карта папки: ссылки на макеты, стайлгайд, компоненты, состояния, FigCraft и токены.
2. `concepts.html` / `concepts.png` — выбранный концепт «Дневник».
3. `STYLEGUIDE.md` — принципы, foundations, 27 компонентов (анатомия, варианты, все состояния, токены, поведение, доступность, do/don't), паттерны, экраны, состояния экранов, motion, контент, адаптив, чек-лист доступности.
4. `components.html` / `components.png` — примитивы: цветовые роли, типографика, кнопки × состояния, поля, чипы, статусы, карточки, навигация, snackbar; светлая и тёмная темы.
5. `states.html` / `states.png` — загрузка, пусто, ошибка, офлайн, длинный текст, список; светлая и тёмная темы.
6. `tokens.json` — все значения (W3C Design Tokens, три уровня: primitive → semantic → component; light и dark — отдельные semantic-группы).
7. `contrast.md` — **220 пар, 0 ошибок**, WCAG 2.2 AA.
8. `tailwind/` — Tailwind v3 config и v4 theme; `tokens.css` — CSS-переменные.
9. `mockups/` — полные статичные макеты «Дневника»: десктоп и телефон, светлая и тёмная темы.
10. `figcraft/` — редактируемые `.figcraft`-доски «Дневника» (десктоп/телефон, светлая/тёмная), компоненты и состояния.

## What is in the folder

```
design/
  index.html                       карта папки и ссылки на всё
  concepts.html / concepts.png     выбранный концепт «Дневник»
  STYLEGUIDE.md                    контракт дизайна
  README.md                        этот файл
  tokens.json / tokens.css         W3C-токены и CSS-переменные
  foundations.md                   сгенерированные таблицы foundations
  contrast.md                      отчёт контраста, 220 пар, 0 ошибок
  components.html / .png           превью компонентов
  states.html / .png               превью состояний экранов
  tailwind/                        tailwind.config.tokens.js, tailwind.theme.css
  source/
    palette.json                   единственный источник правды по цвету/типу/форме
    content.json                   контент для превью и макетов
    concepts.json                  зафиксированный выбранный концепт
    scripts/                       генераторы tokens/contrast/previews
  mockups/                         «Дневник»: desktop/phone × light/dark + index.html
  figcraft/                        редактируемые .figcraft + PNG
  _assets/                         fonts/ (woff2, OFL), fonts.css, gallery.css
  _build/                          build_mockups.py, build_fig.py, common.py
```

## Почему «Дневник»

Из трёх показанных направлений выбрано «Дневник»: тёплая бумага, серифный голос Миры и штамп «вымысел» лучше всего подходят теме личного разговора. Альтернативы («Пульт» и «Спутник») удалены из папки, чтобы handoff оставался однозначным.

## Integration (web)

1. Скопируйте `tokens.css` и папку `tailwind/` в приложение. Подключите `tokens.css` глобально **до** стилей приложения.
2. Тема: `data-theme="light"` или `data-theme="dark"` на `<html>`. Без атрибута работает `prefers-color-scheme: dark`; `color-scheme` уже выставлен в `tokens.css`.
3. Шрифты: подключите Lora, Golos Text и IBM Plex Mono (см. раздел «Fonts»). `tokens.css` уже содержит `--font-heading`, `--font-sans`, `--font-mono`.
4. Используйте токены: `var(--color-primary)`, `var(--color-on-surface)`, `var(--space-lg)`, `var(--radius-md)`, `var(--duration-short4)`, `var(--ease-standard)`. Типографика — классы `.type-body-medium`, `.type-message-body`, `.type-label-small` и т. д.
5. Tailwind: `bg-primary`, `text-on-surface`, `border-outline-variant`, `rounded-md`, `p-lg`, `text-body-medium`, `font-heading`. Для v3 используйте `tailwind/tailwind.config.tokens.js`; для v4 — `tailwind/tailwind.theme.css`.
6. Фокус: `:focus-visible { outline: 2px solid var(--color-primary); outline-offset: 2px; }`; не удаляйте фокус.
7. Reduced motion: медиазапрос уже есть в `tokens.css`; не отключайте его.
8. Тёмная тема: проверьте оба режима; тени в тёмной теме слабее, границы важнее.
9. Не редактируйте сгенерированные файлы (`tokens.*`, `contrast.md`, `tailwind/`, `foundations.md`) — меняйте `source/palette.json` и перегенерируйте.

## FigCraft (editable sources)

В `figcraft/` лежит редактируемая реконструкция выбранного направления:

- `desktop-light.figcraft` / `desktop-dark.figcraft` — 4 десктопных состояния (чат + память, новости, стиль, настройки);
- `phone-light.figcraft` / `phone-dark.figcraft` — 6 телефонных экранов (чат, персонаж, память, новости, стиль, настройки);
- `components.figcraft` / `states.figcraft` — системные примитивы и состояния экранов из палитры;
- `*.png` — превью в масштабе 0.5.

Каждый экран — именованный фрейм; сообщения, карточки, панели и поля — отдельные слои. Открыть: `figcraft-cli info figcraft/desktop-light.figcraft`, `figcraft-cli render ... --out ...` или приложение FigCraft. Подробности и список упрощений — в `figcraft/README.md`.

Пересборка:

```bash
python3 _build/build_fig.py
python3 source/scripts/build_previews.py source/palette.json --content source/content.json -o figcraft --backend figcraft
```

`build_fig.py` читает цвета из `source/palette.json` и контент из `source/content.json`; после правки палитры пересоберите доски.

## Fonts

| Family | Role | Weights | Licence | Source |
|---|---|---|---|---|
| **Lora** | заголовки, голос Миры, цитаты | 400, 500, 600 + italic | SIL OFL 1.1 | https://fonts.google.com/specimen/Lora |
| **Golos Text** | интерфейс, тело, метки | 400, 500, 600, 700 | SIL OFL 1.1 | https://fonts.google.com/specimen/Golos+Text |
| **IBM Plex Mono** | время, дельты, числа, URL, ключи | 400, 500, 600 | SIL OFL 1.1 | https://fonts.google.com/specimen/IBM+Plex+Mono |

Локальные woff2 лежат в `_assets/fonts/`, `@font-face` — в `_assets/fonts.css`. Для продакшена скопируйте `fonts/` и `fonts.css` в статику приложения или подключите Google Fonts; сохраните файл лицензии OFL. Все три семейства поддерживают кириллицу.

## Changing a colour or a size

Единственный источник правды — `source/palette.json`. После правки:

```bash
python3 source/scripts/gen_tokens.py source/palette.json -o . --targets tailwind --update-styleguide STYLEGUIDE.md
python3 source/scripts/contrast_check.py source/palette.json -o contrast.md --suggest   # должно быть 0 failures
python3 source/scripts/build_previews.py source/palette.json --content source/content.json -o . --backend html
```

`gen_tokens.py` перезаписывает `tokens.json`, `tokens.css`, `foundations.md`, `tailwind/` и блок Foundations в `STYLEGUIDE.md`. `contrast_check.py` завершится с ошибкой, если хоть одна пара ниже AA; `--suggest` подскажет ближайший проходящий цвет. `build_previews.py` пересобирает `components.*` и `states.*`; копия генератора в `source/scripts` локализована (русские подписи), при замене на версию из скилла подписи снова станут английскими.

## Open questions (Открытые вопросы)

1. **Платформа:** handoff сделан для адаптивного веба. Если нужен нативный клиент, сгенерируйте Compose/SwiftUI/Flutter из того же `palette.json` и сверьте отступы/радиусы с платформенными нормами.
2. **Персонаж:** финальные имя, город, возраст и био Миры. В макетах — Мира, 29, библиотекарь в Калининграде; это вымысел для наполнения.
3. **RSS-источники:** реальные ленты и право на их использование; сейчас ссылки — заглушки.
4. **Оценщик:** Jev или другой провайдер; порог уверенности по умолчанию 0.75; как часто пересчитывать эмоции.
5. **Ключи и приватность:** где хранить API-ключи (localStorage, IndexedDB, secure enclave), как не логировать их, нужна ли синхронизация между устройствами.
6. **Модерация личных историй:** кто и как проверяет, что «вымысел» не превращается в дезинформацию; нужна ли маркировка для пользователя.
7. **Первый запуск:** нужен ли онбординг с настройкой провайдера и выбором города.
8. **Локализация:** только русский или ещё языки; бюджет расширения текста +30 %.
9. **История:** можно ли редактировать/удалять отдельные сообщения; сколько хранить память и журнал настроения.
10. **Уведомления:** нужны ли push/email о новых новостях или изменениях настроения.

## Caveats

- Макеты статичные: HTML/CSS без логики, сети и бэкенда; PNG отрендерены в headless Chromium. Это дизайн-контракт, а не рабочее приложение.
- `components.*` и `states.*` — превью системных примитивов из генератора. Чат-специфичные компоненты (Message, FictionBlock, NewsCard, MoodLog, EmotionPanel и др.) описаны в `STYLEGUIDE.md` и показаны в `mockups/*.png`; в общем листе компонентов их нет.
- Tailwind-конфиги сгенерированы, но не собирались в этом окружении; проверьте сборку в вашем проекте.
- Шрифты не встроены в `tokens.css`; их нужно подключить отдельно. Локальные woff2 — в `_assets/fonts/`.
- Персонаж, биография и тексты новостей вымышлены; ссылки RSS — заглушки. Замените до продакшена.
- Контраст проверен для 220 пар в обеих темах, 0 ошибок. После любой правки палитры перезапускайте `contrast_check.py`.
- FigCraft-версия — редактируемая реконструкция, а не пиксельная копия HTML: бумажная текстура, пунктирная граница блока «вымысел» и точные тени упрощены; шрифты Lora, Golos Text и IBM Plex Mono должны быть установлены.
- В `mockups/` лежат и исходные HTML-доски, и PNG. HTML ссылается на `../_assets/fonts.css`; при переносе одной папки без `_assets` шрифты упадут на системные.
- Код приложения не менялся: весь handoff находится в `design/`.


**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6 && sed -n '1,260p' design/STYLEGUIDE.md"
}
```

# Дневник: style guide

Direction: **Дневник**. Platforms: web (адаптивный, 390–1360 px). Version 1.0 (2026-12-08).
Every value comes from `tokens.json` (the source of truth is `source/palette.json`). If this document and the tokens disagree, the tokens win.
Units: px on web; 1 px = 1 dp = 1 sp on Android, 1 pt on iOS if the direction is ported. Previews: `components.*`, `states.*`; screen mockups: `mockups/desktop-*.png`, `mockups/phone-*.png`.

How to reach tokens in code: CSS variables `var(--color-primary)`, `var(--space-lg)`, `var(--radius-md)`, `var(--font-heading)`, `var(--duration-short4)`, `var(--ease-standard)`; type classes `.type-body-medium`; Tailwind `bg-primary`, `text-on-surface-variant`, `rounded-md`, `p-lg`, `text-body-medium`.

---

## 1. Principles (Принципы)

1. **Разговор важнее интерфейса.** Чат занимает центр и максимум ширины; панели персонажа, памяти и настроек — вспомогательные. На телефоне чат занимает весь экран, остальное приходит листом или вкладкой. Правило: `space.chatGutter` и `space.messageGap` — самые щедрые отступы в продукте.
2. **Вымысел никогда не притворяется новостью.** Любая личная история Миры получает штамп «вымысел», подпись «личная история» и пояснение «не новость»; новость всегда имеет источник, дату и ссылку на оригинал. Правило: `color.fiction` + `color.fictionContainer` только для вымысла; `color.news` + `color.newsContainer` только для проверяемых новостей.
3. **Бумага, а не стекло.** Тёплые бумажные поверхности, серифный голос Миры, тонкие линейки и мягкая тень. Никаких неоновых градиентов, стеклянных карточек и тяжёлых теней. Правило: `color.background`, `color.surface`, `color.outlineVariant`, `elevation.level2`.
4. **Один акцент.** Терракота (`color.primary`) — только для главного действия, ссылки, активной вкладки и значения настроения. Олива (`color.tertiary`) — для доверия, «онлайн» и положительной динамики. Коралл (`color.error`) — только для ошибок и удаления. Правило: если элемент не действие и не статус, он не получает акцентный цвет.
5. **Спокойная плотность.** Основной текст — `bodyMedium` 14/21, вторичный — `bodySmall` 12/18, мета — `monoLabel` 10/14. Осмысленный текст не меньше 11 px; 10 px допускается только для времени, счётчиков и служебных меток. Правило: `fontSize` ниже 10 px запрещён.
6. **Состояние всегда объяснено.** Изменение настроения имеет время, эмоцию, дельту и причину; ошибка — что случилось и что делать; адаптация — какой параметр сдвинулся и почему. Правило: ни одного «молчаливого» изменения в интерфейсе.

При конфликте: читаемость важнее атмосферы, смысл важнее декора, спокойствие важнее плотности.

---

## 2. Foundations (Основания)

<!-- FOUNDATIONS:BEGIN -->
<!-- Generated by gen_tokens.py from palette.json. Do not edit by hand: change palette.json and regenerate. -->

### Colour roles

Semantic roles are what components use. Primitive references show where each role comes from. Light and dark differ only in this layer.

| Role | Light | Dark | Light source | Dark source |
|---|---|---|---|---|
| `primary` | `#A8452B` | `#E68C70` | `terracotta.40` | `terracotta.80` |
| `onPrimary` | `#FFF9F2` | `#3A130B` | `paper.99` | `terracotta.10` |
| `primaryContainer` | `#FBE9E1` | `#5A1F12` | `terracotta.95` | `terracotta.20` |
| `onPrimaryContainer` | `#5A1F12` | `#F8D7C9` | `terracotta.20` | `terracotta.90` |
| `secondary` | `#665C4E` | `#B7AA97` | `ink.50` | `deep.70` |
| `onSecondary` | `#FFFFFF` | `#181410` | `paper.100` | `deep.8` |
| `secondaryContainer` | `#EFE7D8` | `#332C24` | `paper.92` | `deep.22` |
| `onSecondaryContainer` | `#241F18` | `#F3EBDD` | `ink.10` | `deep.95` |
| `tertiary` | `#3E5A43` | `#A8C49A` | `olive.40` | `olive.80` |
| `onTertiary` | `#FFFFFF` | `#22331F` | `paper.100` | `olive.20` |
| `tertiaryContainer` | `#DCE8D6` | `#22331F` | `olive.90` | `olive.20` |
| `onTertiaryContainer` | `#22331F` | `#A8C49A` | `olive.20` | `olive.80` |
| `error` | `#A33024` | `#FF9A8A` | `coral.40` | `coral.80` |
| `onError` | `#FFFFFF` | `#3D120D` | `paper.100` | `coral.20` |
| `errorContainer` | `#FCEEEB` | `#3D120D` | `coral.95` | `coral.20` |
| `onErrorContainer` | `#3D120D` | `#F0A58C` | `coral.20` | `coral.85` |
| `background` | `#F4EEE2` | `#181410` | `paper.94` | `deep.8` |
| `onBackground` | `#241F18` | `#F3EBDD` | `ink.10` | `deep.95` |
| `surface` | `#FFFCF6` | `#241F19` | `paper.98` | `deep.15` |
| `onSurface` | `#241F18` | `#F3EBDD` | `ink.10` | `deep.95` |
| `surfaceVariant` | `#EFE7D8` | `#2B251E` | `paper.92` | `deep.18` |
| `onSurfaceVariant` | `#665C4E` | `#B7AA97` | `ink.50` | `deep.70` |
| `outline` | `#857B6B` | `#7A6E5E` | `stone.60` | `deep.45` |
| `outlineVariant` | `#DED3BF` | `#3C342A` | `paper.80` | `deep.28` |
| `inverseSurface` | `#241F18` | `#F3EBDD` | `ink.10` | `deep.95` |
| `inverseOnSurface` | `#F6EFE2` | `#241F19` | `paper.95` | `deep.15` |
| `inversePrimary` | `#E68C70` | `#A8452B` | `terracotta.80` | `terracotta.40` |
| `scrim` | `#100D0A` | `#100D0A` | `deep.4` | `deep.4` |
| `surfaceTint` | `#A8452B` | `#E68C70` | `terracotta.40` | `terracotta.80` |
| `surfaceBright` | `#FFFFFF` | `#332C24` | `paper.100` | `deep.22` |
| `surfaceDim` | `#EFE7D8` | `#181410` | `paper.92` | `deep.8` |
| `surfaceContainerLowest` | `#FFFFFF` | `#100D0A` | `paper.100` | `deep.4` |
| `surfaceContainerLow` | `#FFFCF6` | `#1E1914` | `paper.98` | `deep.12` |
| `surfaceContainer` | `#FFFCF6` | `#241F19` | `paper.98` | `deep.15` |
| `surfaceContainerHigh` | `#F8F1E3` | `#2B251E` | `paper.96` | `deep.18` |
| `surfaceContainerHighest` | `#EFE7D8` | `#332C24` | `paper.92` | `deep.22` |
| `card` | `#FFFCF6` | `#241F19` | `paper.98` | `deep.15` |
| `surface2` | `#F8F1E3` | `#2B251E` | `paper.96` | `deep.18` |
| `fictionBg` | `#FBF2DE` | `#3B2A10` | `amber.95` | `amber.20` |
| `fictionLine` | `#C79A4C` | `#C79A4C` | `amber.60` | `amber.60` |
| `userBubble` | `#EFE2C6` | `#3A2C12` | `wheat.85` | `wheat.20` |
| `userBubbleBorder` | `#B98A3E` | `#7A5A17` | `wheat.60` | `wheat.40` |
| `primaryPressed` | `#7E2F1C` | `#D99880` | `terracotta.30` | `terracotta.70` |
| `skeleton` | `#EFE7D8` | `#2B251E` | `paper.92` | `deep.18` |
| `skeletonHighlight` | `#FFFCF6` | `#332C24` | `paper.98` | `deep.22` |
| `divider` | `#DED3BF` | `#3C342A` | `paper.80` | `deep.28` |
| `navBar` | `#FFFCF6` | `#241F19` | `paper.98` | `deep.15` |
| `navIndicator` | `#FBE9E1` | `#332C24` | `terracotta.95` | `deep.22` |
| `tooltipBg` | `#241F18` | `#F3EBDD` | `ink.10` | `deep.95` |
| `tooltipFg` | `#F6EFE2` | `#241F19` | `paper.95` | `deep.15` |
| `paperRule` | `#EAE1D1` | `#332C24` | `paper.90` | `deep.22` |
| `moodTrack` | `#EAE1D1` | `#332C24` | `paper.90` | `deep.22` |
| `success` | `#3A553D` | `#A8C49A` | `olive.35` | `olive.80` |
| `successContainer` | `#DCE8D6` | `#22331F` | `olive.90` | `olive.20` |
| `warning` | `#8A5A00` | `#E9BE72` | `amber.40` | `amber.80` |
| `warningContainer` | `#FBF2DE` | `#3B2A10` | `amber.95` | `amber.20` |
| `info` | `#2F5C87` | `#9CC3F0` | `blue.40` | `blue.80` |
| `infoContainer` | `#EDF3F9` | `#12283F` | `blue.95` | `blue.20` |
| `neutral` | `#5C5448` | `#B7AA97` | `stone.40` | `stone.80` |
| `neutralContainer` | `#EDE7DC` | `#2E2A24` | `stone.92` | `stone.20` |
| `fiction` | `#8A5A00` | `#E9BE72` | `amber.40` | `amber.80` |
| `fictionContainer` | `#FBF2DE` | `#3B2A10` | `amber.95` | `amber.20` |
| `news` | `#2F5C87` | `#9CC3F0` | `blue.40` | `blue.80` |
| `newsContainer` | `#EDF3F9` | `#12283F` | `blue.95` | `blue.20` |
| `moodJoy` | `#8A5A00` | `#E9BE72` | `amber.40` | `amber.80` |
| `moodJoyContainer` | `#FBF2DE` | `#3B2A10` | `amber.95` | `amber.20` |
| `moodAnger` | `#A33024` | `#FF9A8A` | `coral.40` | `coral.80` |
| `moodAngerContainer` | `#FCEEEB` | `#3D120D` | `coral.95` | `coral.20` |
| `moodSadness` | `#2F5C87` | `#9CC3F0` | `blue.40` | `blue.80` |
| `moodSadnessContainer` | `#EDF3F9` | `#12283F` | `blue.95` | `blue.20` |
| `moodFear` | `#6A4A7A` | `#C7A6D6` | `plum.40` | `plum.80` |
| `moodFearContainer` | `#EDE2F2` | `#2D1E36` | `plum.90` | `plum.20` |
| `moodInterest` | `#3E5A43` | `#A8C49A` | `olive.40` | `olive.80` |
| `moodInterestContainer` | `#DCE8D6` | `#22331F` | `olive.90` | `olive.20` |
| `moodTrust` | `#A8452B` | `#E68C70` | `terracotta.40` | `terracotta.80` |
| `moodTrustContainer` | `#FBE9E1` | `#5A1F12` | `terracotta.95` | `terracotta.20` |
| `online` | `#3E5A43` | `#A8C49A` | `olive.40` | `olive.80` |
| `onlineContainer` | `#DCE8D6` | `#22331F` | `olive.90` | `olive.20` |
| `typing` | `#2F5C87` | `#9CC3F0` | `blue.40` | `blue.80` |
| `typingContainer` | `#EDF3F9` | `#12283F` | `blue.95` | `blue.20` |
| `llmError` | `#A33024` | `#FF9A8A` | `coral.40` | `coral.80` |
| `llmErrorContainer` | `#FCEEEB` | `#3D120D` | `coral.95` | `coral.20` |
| `providerOk` | `#3E5A43` | `#A8C49A` | `olive.40` | `olive.80` |
| `providerOkContainer` | `#DCE8D6` | `#22331F` | `olive.90` | `olive.20` |
| `providerMissing` | `#A33024` | `#FF9A8A` | `coral.40` | `coral.80` |
| `providerMissingContainer` | `#FCEEEB` | `#3D120D` | `coral.95` | `coral.20` |
| `feedbackUp` | `#3E5A43` | `#A8C49A` | `olive.40` | `olive.80` |
| `feedbackUpContainer` | `#DCE8D6` | `#22331F` | `olive.90` | `olive.20` |
| `feedbackDown` | `#A33024` | `#FF9A8A` | `coral.40` | `coral.80` |
| `feedbackDownContainer` | `#FCEEEB` | `#3D120D` | `coral.95` | `coral.20` |
| `statusNew` | `#2F5C87` | `#9CC3F0` | `blue.40` | `blue.80` |
| `statusNewContainer` | `#EDF3F9` | `#12283F` | `blue.95` | `blue.20` |
| `statusDone` | `#3E5A43` | `#A8C49A` | `olive.40` | `olive.80` |
| `statusDoneContainer` | `#DCE8D6` | `#22331F` | `olive.90` | `olive.20` |
| `statusRejected` | `#A33024` | `#FF9A8A` | `coral.40` | `coral.80` |
| `statusRejectedContainer` | `#FCEEEB` | `#3D120D` | `coral.95` | `coral.20` |
| `statusCancelled` | `#5C5448` | `#B7AA97` | `stone.40` | `stone.80` |
| `statusCancelledContainer` | `#EDE7DC` | `#2E2A24` | `stone.92` | `stone.20` |
| `urgent` | `#A33024` | `#FF9A8A` | `coral.40` | `coral.80` |
| `urgentContainer` | `#FCEEEB` | `#3D120D` | `coral.95` | `coral.20` |
| `tag` | `#3E5A43` | `#A8C49A` | `olive.40` | `olive.80` |
| `tagContainer` | `#DCE8D6` | `#22331F` | `olive.90` | `olive.20` |

### Typography

| Role | Family | Size / line height | Weight | Tracking |
|---|---|---|---|---|
| `displayLarge` | Lora | 48 / 56 | 600 | -0.5 |
| `displayMedium` | Lora | 40 / 48 | 600 | -0.4 |
| `displaySmall` | Lora | 34 / 42 | 600 | -0.3 |
| `headlineLarge` | Lora | 28 / 36 | 600 | -0.2 |
| `headlineMedium` | Lora | 24 / 32 | 600 | -0.2 |
| `headlineSmall` | Lora | 20 / 28 | 600 | 0 |
| `titleLarge` | Lora | 18 / 26 | 600 | 0 |
| `titleMedium` | Golos Text | 16 / 24 | 600 | 0 |
| `titleSmall` | Golos Text | 14 / 20 | 600 | 0.1 |
| `bodyLarge` | Golos Text | 16 / 24 | 400 | 0 |
| `bodyMedium` | Golos Text | 14 / 21 | 400 | 0 |
| `bodySmall` | Golos Text | 12 / 18 | 400 | 0.1 |
| `labelLarge` | Golos Text | 14 / 20 | 600 | 0.1 |
| `labelMedium` | Golos Text | 12 / 16 | 600 | 0.2 |
| `labelSmall` | Golos Text | 11 / 16 | 500 | 0.2 |
| `monoBody` | IBM Plex Mono | 12 / 16 | 400 | 0 |
| `monoLabel` | IBM Plex Mono | 10 / 14 | 500 | 0.4 |
| `monoTitle` | IBM Plex Mono | 14 / 20 | 500 | 0 |
| `overline` | Golos Text | 10 / 14 | 600 | 1.2 |
| `messageBody` | Lora | 14 / 22 | 400 | 0 |
| `messageBodyLarge` | Lora | 15 / 23 | 400 | 0 |
| `messageMeta` | Golos Text | 10 / 14 | 600 | 0.2 |
| `moodValue` | Lora | 24 / 28 | 600 | -0.2 |

### Shape (corner radius)

| Token | Value |
|---|---|
| `radius.xs` | 4 px |
| `radius.sm` | 8 px |
| `radius.md` | 12 px |
| `radius.lg` | 16 px |
| `radius.xl` | 20 px |
| `radius.full` | 9999 (fully rounded) |

### Spacing

| Token | Value |
|---|---|
| `space.none` | 0 px |
| `space.xxs` | 2 px |
| `space.xs` | 4 px |
| `space.sm` | 8 px |
| `space.md` | 12 px |
| `space.lg` | 16 px |
| `space.xl` | 20 px |
| `space.xxl` | 24 px |
| `space.xxxl` | 32 px |
| `space.huge` | 48 px |
| `space.screenHorizontal` | 24 px |
| `space.cardPadding` | 16 px |
| `space.listGap` | 12 px |
| `space.sectionGap` | 24 px |
| `space.touchTarget` | 48 px |
| `space.chatGutter` | 26 px |
| `space.panelPadding` | 20 px |
| `space.bubbleGap` | 12 px |
| `space.messageGap` | 14 px |

### Elevation

| Token | Value |
|---|---|
| `elevation.level0` | 0 px |
| `elevation.level1` | 1 px |
| `elevation.level2` | 3 px |
| `elevation.level3` | 6 px |
| `elevation.level4` | 8 px |
| `elevation.level5` | 12 px |

### Motion

| Duration | ms |
|---|---|
| `duration.short1` | 50 |
| `duration.short2` | 100 |
| `duration.short3` | 150 |
| `duration.short4` | 200 |
| `duration.medium1` | 250 |
| `duration.medium2` | 300 |
| `duration.medium3` | 350 |
| `duration.medium4` | 400 |
| `duration.long1` | 450 |
| `duration.long2` | 500 |
| `duration.typingPulse` | 1200 |
| `duration.shimmer` | 1600 |

| Easing | cubic-bezier |
|---|---|
| `easing.standard` | (0.2, 0, 0, 1) |
| `easing.standardDecelerate` | (0, 0, 0, 1) |
| `easing.standardAccelerate` | (0.3, 0, 1, 1) |
| `easing.emphasizedDecelerate` | (0.05, 0.7, 0.1, 1) |
| `easing.emphasizedAccelerate` | (0.3, 0, 0.8, 0.15) |
<!-- FOUNDATIONS:END -->

Rules on top of the tables:
- **Где какой цвет.** `primary` — главная кнопка, ссылка, активная вкладка, значение настроения. `secondary` — вторичный текст и нейтральные иконки. `tertiary` — доверие, «онлайн», положительная дельта. `error` — ошибка модели, удаление, недоступный провайдер. `warning` / `fiction` — вымысел и предупреждения. `info` / `news` — новости и состояние «печатает». `success` — подтверждение сохранения и рост. `outline` — границы полей; `outlineVariant` — декоративные линейки; `divider` — разделители списков.
- **Где цвет запрещён.** `error` нельзя использовать для вымысла или «плохого настроения»; `primary` нельзя заливать под большие фоны (кроме главной кнопки); `tertiary` не используется для ошибок; `warning` не используется для главного действия.
- **Сетка.** Десктоп: 3 колонки `300 / 1fr / 360` (чат + память), `300 / 1fr / 360` (новости, стиль), зазор `space.xl`, внешние поля `space.xxl`; максимальная ширина приложения 1360 px. Телефон: 390 px, поля `space.lg`, нижняя навигация 60 px, безопасные зоны сверху/снизу.
- **Глубина.** Светлая тема: граница `outlineVariant` + мягкая тень `elevation.level2`. Тёмная тема: границы важнее теней, тень `elevation.level3` только у модальных слоёв. Скрим модалки — `color.scrim` с непрозрачностью 50–62 %; blur не более 2 px.
- **Типографика.** Lora — только голос Миры, заголовки панелей и название приложения; Golos Text — интерфейс; IBM Plex Mono — время, дельты, числовые значения, URL и ключи. Не смешивать Lora и Golos в одной строке без причины.

## 3. Iconography and imagery (Иконки и изображения)

- Набор: Lucide-совместимые линейные иконки, 24 px сетка, stroke 1.8, `stroke-linecap: round`, `stroke-linejoin: round`. Размеры: 14 (внутри чипов и кнопок), 16 (поля и мета), 18 (кнопки панелей), 20 (нижняя навигация), 24 (пустые состояния).
- Активная вкладка и выбранный 👍/👎 — заливка `color.primary` / `color.feedbackUp`; остальные иконки — контур `currentColor`.
- Эмодзи используются только для настроения в этом направлении (🌤 и т. п.) и всегда сопровождаются текстовой подписью «спокойная радость» и значением 62 %. Эмодзи не может быть единственным носителем смысла.
- Аватар: бумажная иллюстрация-портрет, а не фотография. Размеры: 104 (панель персонажа), 76 (карточка на телефоне), 38 (шапка телефона), 30 (сообщение), 24 (индикатор печати). Всегда круглая рамка `1px color.fictionLine`; alt-текст «Мира, библиотекарь из Калининграда».
- Новости в этом направлении не имеют изображений: источник, дата, заголовок и ссылка важнее картинки. Пустые состояния используют одну линейную иконку 24 px в круге `color.surface2`, без иллюстраций-стоков.

---

## 4. Components (Компоненты)

Shared by every interactive element:
- touch target `space.touchTarget` (48 px) на сенсорных экранах, минимум 44 px на десктопе; расстояние между целями не меньше `space.sm`;
- visible focus: 2 px `color.primary`, offset 2 px, `outline-offset: 2px`; фокус не удаляется;
- hover: слой `color.onSurface` 8 %; pressed: 12 %; disabled: opacity 38 % и `cursor: not-allowed`;


---

## Assistant

_Thinking:_

**Reviewing style guide**

I need to keep reading the style guide since it has the component specs and screen patterns the user asked for. But, it's pretty long, so I should focus on the parts that are most relevant: news, style adaptation, chat, settings, and screens/states/motion. I also want to check out the mockups directory and maybe the mockups index. But, I also need to move quickly and get the plan artifacts done. It's a bit of a balancing act!**Breaking down tasks**

I can read the style guide in chunks using grep to focus on the relevant parts. I also need to check out the design mockups index and tokens.css, since the user mentioned style considerations. Tokens.css is big, but I can focus on key parts or trust the style guide. I'll also grep the style guide for news, style, settings, and fiction. Plus, I need to review the existing codebase structure (backend/app models/services/api) to make sure the plan is grounded and consistent. I'll do all of this in parallel!**Reviewing style guide**

I need to keep reading the style guide since it has the component specs and screen patterns the user asked for. But, it's pretty long, so I should focus on the parts that are most relevant: news, style adaptation, chat, settings, and screens/states/motion. I also want to check out the mockups directory and maybe the mockups index. But, I also need to move quickly and get the plan artifacts done. It's a bit of a balancing act!**Breaking down tasks**

I can read the style guide in chunks using grep to focus on the relevant parts. I also need to check out the design mockups index and tokens.css, since the user mentioned style considerations. Tokens.css is big, but I can focus on key parts or trust the style guide. I'll also grep the style guide for news, style, settings, and fiction. Plus, I need to review the existing codebase structure (backend/app models/services/api) to make sure the plan is grounded and consistent. I'll do all of this in parallel!

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6 && ls design/mockups && echo \"===\" && sed -n '1,120p' design/mockups/index.html 2>&1 | tail -60"
}
```

desktop-dark.html
desktop-dark.png
desktop-light.html
desktop-light.png
index.html
phone-dark.html
phone-dark.png
phone-light.html
phone-light.png
===
<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>Дневник · макеты</title>
  <link rel="stylesheet" href="../_assets/gallery.css">
</head>
<body>
<div class="wrap">
  <div class="top">
    <div>
      <div class="kicker">Дневник · макеты</div>
      <h1>Экраны</h1>
      <p class="sub">4 состояния десктопа (чат + память, новости, стиль, настройки) и 6 экранов телефона (чат, персонаж, память, новости, стиль, настройки). Светлая и тёмная темы.</p>
    </div>
    <a class="back" href="../index.html">← на главную</a>
  </div>

  <section class="board-sect">
    <h2>Десктоп · светлая тема <span></span></h2>
    <img src="desktop-light.png" alt="Дневник, десктоп, светлая тема">
    <div class="links"><a href="desktop-light.html">открыть HTML</a><a href="desktop-light.png">открыть PNG</a></div>
  </section>

  <section class="board-sect">
    <h2>Десктоп · тёмная тема <span></span></h2>
    <img src="desktop-dark.png" alt="Дневник, десктоп, тёмная тема">
    <div class="links"><a href="desktop-dark.html">открыть HTML</a><a href="desktop-dark.png">открыть PNG</a></div>
  </section>

  <section class="board-sect">
    <h2>Телефон · светлая тема <span></span></h2>
    <img src="phone-light.png" alt="Дневник, телефон, светлая тема">
    <div class="links"><a href="phone-light.html">открыть HTML</a><a href="phone-light.png">открыть PNG</a></div>
  </section>

  <section class="board-sect">
    <h2>Телефон · тёмная тема <span></span></h2>
    <img src="phone-dark.png" alt="Дневник, телефон, тёмная тема">
    <div class="links"><a href="phone-dark.html">открыть HTML</a><a href="phone-dark.png">открыть PNG</a></div>
  </section>

  <p class="note"><b>Дальше:</b> <a href="../STYLEGUIDE.md">стайлгайд</a> · <a href="../components.html">компоненты</a> · <a href="../states.html">состояния</a> · <a href="../figcraft/README.md">FigCraft</a> · <a href="../index.html">карта папки</a>.</p>
</div>
</body>
</html>


**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6 && rg -n \"^## 4\\.|^### |^## 5\\.|^## 6\\.|^## 7\\.|^## 8\\.|^## 9\\.|^## 10\\.|^## 11\\.\" design/STYLEGUIDE.md | head -40"
}
```

29:### Colour roles
138:### Typography
166:### Shape (corner radius)
177:### Spacing
201:### Elevation
212:### Motion
255:## 4. Components (Компоненты)
263:### Button
272:### IconButton
281:### TextField
290:### Toggle and Checkbox
299:### Tabs (панель вкладок)
308:### BottomTabBar
317:### CharacterPanel
326:### MoodCard
335:### MoodLog
344:### EmotionPanel
353:### Message
362:### FictionBlock
371:### NewsCard
380:### FeedbackControl
389:### TypingIndicator
398:### ErrorRetry
407:### Composer
416:### FactRow
425:### StoryCard
434:### Slider
443:### ChangeLogRow
452:### SettingsModal
461:### BottomSheet
470:### Snackbar
479:### Badge / Chip
488:### Avatar
497:### Skeleton
508:## 5. Patterns (Паттерны)
510:### Conversation lifecycle
517:### Fiction vs news
523:### Mood update loop
529:### Feedback and adaptation
534:### Memory management


**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6 && find backend/app -maxdepth 3 -type f | sort | head -60"
}
```

backend/app/api/chat.py
backend/app/api/__init__.py
backend/app/api/memory.py
backend/app/api/mood.py
backend/app/api/stories.py
backend/app/config.py
backend/app/db.py
backend/app/dependencies.py
backend/app/emotions/engine.py
backend/app/emotions/formulas.py
backend/app/emotions/__init__.py
backend/app/emotions/types.py
backend/app/evaluator/base.py
backend/app/evaluator/factory.py
backend/app/evaluator/fallback.py
backend/app/evaluator/http_json.py
backend/app/evaluator/__init__.py
backend/app/evaluator/jev_client.py
backend/app/__init__.py
backend/app/llm/client.py
backend/app/llm/__init__.py
backend/app/llm/prompts.py
backend/app/main.py
backend/app/models/character.py
backend/app/models/emotion_log.py
backend/app/models/__init__.py
backend/app/models/memory.py
backend/app/models/message.py
backend/app/models/mood.py
backend/app/models/story.py
backend/app/prompts/character_system.txt
backend/app/schemas/chat.py
backend/app/schemas/evaluator.py
backend/app/schemas/__init__.py
backend/app/schemas/memory.py
backend/app/schemas/mood.py
backend/app/schemas/story.py
backend/app/services/character_bootstrap.py
backend/app/services/chat_service.py
backend/app/services/__init__.py
backend/app/services/memory_service.py
backend/app/services/mood_service.py
backend/app/services/prompt_builder.py
backend/app/services/story_service.py
backend/app/utils/__init__.py
backend/app/utils/sse.py


---

## Assistant

_Thinking:_

**Planning based on codebase patterns**

I can see the backend structure, and it looks like there isn't a `news`, `style`, or `settings` model/api/service yet, which fits with the feature I'm working on. There's also a `settings.py` in the structure, but it's not in the actual code. I need to base my plan on the real codebase patterns. To do that, I’ll review key elements like models (story, mood, memory, message), schemas, API routers, services, and tests. I’ll also check dependencies, config, and the prompt builder.**Focusing on relevant files**

I need to be efficient while planning, so I’ll read the most relevant files in parallel, focusing on smaller to medium-sized ones. The design mockups for news/style/settings would be helpful, but they’re probably large HTML files. The user mentioned considering the style in `@design/`, so I’ll extract the relevant component descriptions from the STYLEGUIDE (like NewsCard, Style-related components, SettingsModal, etc.) and maybe glance at the HTML mockups for structure cues. I’ll focus on the key sections of the STYLEGUIDE and important code files.**Planning based on codebase patterns**

I can see the backend structure, and it looks like there isn't a `news`, `style`, or `settings` model/api/service yet, which fits with the feature I'm working on. There's also a `settings.py` in the structure, but it's not in the actual code. I need to base my plan on the real codebase patterns. To do that, I’ll review key elements like models (story, mood, memory, message), schemas, API routers, services, and tests. I’ll also check dependencies, config, and the prompt builder.**Focusing on relevant files**

I need to be efficient while planning, so I’ll read the most relevant files in parallel, focusing on smaller to medium-sized ones. The design mockups for news/style/settings would be helpful, but they’re probably large HTML files. The user mentioned considering the style in `@design/`, so I’ll extract the relevant component descriptions from the STYLEGUIDE (like NewsCard, Style-related components, SettingsModal, etc.) and maybe glance at the HTML mockups for structure cues. I’ll focus on the key sections of the STYLEGUIDE and important code files.

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6 && sed -n '353,560p' design/STYLEGUIDE.md"
}
```

### Message
- **Anatomy:** аватар 30 (только у Миры), имя + время, тело, необязательный FictionBlock, FeedbackControl. Пользовательское сообщение — пузырь без аватара, выровнен вправо.
- **Variants:** `user` (фон `color.userBubble`, граница `color.userBubbleBorder`, радиус 14/14/4/14), `character` (фон `color.surface`, граница `color.outlineVariant`, радиус 14/14/14/4, Lora `messageBody`), `system` (центрированная мета, без пузыря).
- **Sizes & tokens:** max-width 76 % (user) / 94 % (character); padding `space.md`; gap `space.sm`; radius `radius.md`; body `messageBody`; meta `messageMeta`; time `monoLabel`; background `color.userBubble` / `color.surface`.
- **States:** default; hover — n/a; focus — кольцо на интерактивных элементах внутри; pressed — n/a; disabled — n/a; loading — TypingIndicator; error — ErrorRetry; selected — n/a.
- **Behaviour:** текст переносится, ссылки внутри — `color.primary` с подчёркиванием; длинное слово ломается `overflow-wrap:anywhere`; сообщение пользователя появляется сразу (optimistic), ответ — после индикатора; время не прыгает.
- **Accessibility:** `article` с `aria-label="Сообщение Миры, 12:32"`; Lora не мешает 200 % масштабу; контраст `onSurface/surface` 15.97:1, `onSurface/userBubble` 12.74:1; 👍/👎 доступны с клавиатуры.
- **Do / Don't:** Do — отделять пользователя фоном и выравниванием. Don't — делать оба пузыря одинаковыми и полагаться только на цвет.

### FictionBlock
- **Anatomy:** контейнер с пунктирной границей `color.fictionLine`, штамп «ВЫМЫСЕЛ», заголовок «личная история», пояснение «не новость», текст курсивом Lora.
- **Variants:** inline (внутри ответа Миры) и StoryCard (в «Памяти»); в чате — штамп, в памяти — чип.
- **Sizes & tokens:** padding `space.md`; radius `radius.md`; background `color.fictionBg`; border 1 px dashed `color.fictionLine`; label `overline` `color.fiction`; text `messageBody` italic; note `bodySmall`.
- **States:** default; hover — n/a; focus — n/a; pressed — n/a; disabled — n/a; loading — n/a; error — n/a; selected — n/a.
- **Behaviour:** блок всегда внутри ответа Миры, не отдельным сообщением; штамп повёрнут на −3° и не перекрывает текст; на телефоне пояснение скрывается, штамп остаётся.
- **Accessibility:** `role="note"`, `aria-label="Вымысел. Личная история. Не новость."`; текст читается как часть сообщения; контраст `fiction/fictionContainer` 5.32:1, `onSurface/fictionBg` 14.68:1.
- **Do / Don't:** Do — ставить штамп на каждой личной истории. Don't — использовать для вымысла цвет новости или ошибки.

### NewsCard
- **Anatomy:** метка «новость», источник, дата, заголовок Lora, сниппет, кнопка «Обсудить», ссылка «Оригинал на <источник>».
- **Variants:** chat card (в ленте сообщений) и feed item (вкладка «Новости»); feed item компактнее, без сниппета в телефоне.
- **Sizes & tokens:** padding `space.md`; radius `radius.md`; border-left 3 px `color.primary`; background `color.surface`; title `titleSmall`/Lora; snippet `bodySmall`; meta `monoLabel`; discuss `Button primary S`; link `labelSmall` `color.primary`.
- **States:** default; hover — фон `color.surface2`; focus — кольцо на кнопке/ссылке; pressed — n/a; disabled — opacity 38 % (источник недоступен); loading — skeleton 3 строки; error — «Источник недоступен» + «Повторить»; selected — n/a.
- **Behaviour:** «Обсудить» отправляет карточку в чат и закрывает панель на телефоне; ссылка открывается в новой вкладке; заголовок максимум 3 строки, сниппет 2; дата не скрывается.
- **Accessibility:** `article`; ссылка «Оригинал на Клопсе» с `rel="noopener"`; контраст `primary/surface` 5.77:1, `onSurfaceVariant/surface` 6.40:1; источник и дата читаются до заголовка.
- **Do / Don't:** Do — всегда показывать источник и дату. Don't — смешивать новость с личной историей в одной карточке.

### FeedbackControl
- **Anatomy:** две кнопки-пилюли 👍 и 👎 с счётчиками, подпись «Оценить» (десктоп) или без неё (телефон).
- **Variants:** neutral, up-selected, down-selected; disabled после отправки.
- **Sizes & tokens:** height 28–32; padding `space.xs`/`space.sm`; radius `radius.full`; icon 14; label `labelSmall`; selected up — `color.feedbackUp` + `color.onPrimary`; selected down — `color.feedbackDown` + `color.onPrimary`; idle — `color.onSurfaceVariant` + `color.surface`.
- **States:** default; hover — фон `color.surface2`; focus — кольцо; pressed — scale 0.96 на `duration.short2`; disabled — opacity 38 % после отправки; loading — спиннер 12 px; error — n/a: ошибка отправки возвращает выбор; selected — `aria-pressed="true"`.
- **Behaviour:** один выбор на сообщение; повторный клик снимает выбор; счётчик обновляется оптимистично; выбор отправляется в адаптацию и отражается в ChangeLogRow.
- **Accessibility:** `aria-pressed`; `aria-label="Полезный ответ"` / «Неудачный ответ»; контраст `onPrimary/feedbackUp` 7.31:1; цель 44 px на телефоне.
- **Do / Don't:** Do — показывать счётчик. Don't — менять параметры стиля мгновенно без записи в «Что изменилось и почему».

### TypingIndicator
- **Anatomy:** мини-аватар 24, три точки или текстовый курсор, подпись «Мира печатает…».
- **Variants:** desktop pill; phone compact; reduced-motion static text.
- **Sizes & tokens:** padding `space.xs`/`space.sm`; radius `radius.full`; dots 4 px `color.primary`; text `bodySmall` `color.onSurfaceVariant`; pulse `duration.typingPulse` `easing.standard`.
- **States:** default visible; hover — n/a; focus — n/a; pressed — n/a; disabled — n/a; loading — это и есть состояние; error — заменяется ErrorRetry; selected — n/a.
- **Behaviour:** появляется после отправки, исчезает при первом токене; не блокирует ввод; при `prefers-reduced-motion` точки статичны.
- **Accessibility:** `role="status"` `aria-live="polite"`; текст «Мира печатает»; не объявлять каждую точку.
- **Do / Don't:** Do — оставлять сообщение пользователя видимым. Don't — заменять чат полноэкранным лоадером.

### ErrorRetry
- **Anatomy:** иконка `alert` 17, заголовок «Не удалось получить ответ», тело «Модель не ответила за 30 секунд. Твоё сообщение сохранено.», кнопка «Повторить».
- **Variants:** inline в чате; banner для RSS; field-level для провайдера.
- **Sizes & tokens:** padding `space.md`; radius `radius.md`; background `color.errorContainer`; border `color.error` 1 px; title `labelLarge` `color.error`; body `bodySmall`; retry `Button outline S`.
- **States:** default; hover — retry фон `color.surface2`; focus — кольцо; pressed — n/a; disabled — retry opacity 38 % во время повтора; loading — «Повторяем…» + спиннер; error — это состояние; selected — n/a.
- **Behaviour:** сообщение пользователя остаётся над ошибкой; повтор использует тот же запрос; после успеха ошибка заменяется ответом; ошибка не удаляется автоматически.
- **Accessibility:** `role="alert"`; фокус на «Повторить» после появления; контраст `error/errorContainer` 6.18:1; текст ошибки не только цветом.
- **Do / Don't:** Do — объяснять, что сообщение сохранено. Don't — удалять реплику пользователя или просить ввести её снова.

### Composer
- **Anatomy:** кнопка «+», поле ввода, кнопка отправки; на телефоне — над нижней навигацией.
- **Variants:** desktop (40 px), phone (36 px), disabled (нет провайдера), sending.
- **Sizes & tokens:** height 40/36; padding `space.md`; radius `radius.md`; background `color.surface2`; border `color.outlineVariant`; placeholder `color.onSurfaceVariant`; send `color.primary`; focus border `color.primary`.
- **States:** default; hover — border `color.onSurfaceVariant`; focus — 2 px `color.primary`; pressed — n/a; disabled — opacity 38 %, placeholder «Провайдер не настроен»; loading — send spinner; error — n/a: ошибка в чате; selected — n/a.
- **Behaviour:** Enter отправляет, Shift+Enter — новая строка; пустое сообщение не отправляется; ввод сохраняется при ошибке; максимум 4000 символов с счётчиком после 3500.
- **Accessibility:** `textarea` с label «Написать Мире»; send `aria-label="Отправить"`; цель 44 px; фокус остаётся в поле после отправки.
- **Do / Don't:** Do — сохранять черновик. Don't — очищать поле до успешной отправки.

### FactRow
- **Anatomy:** текст факта `bodySmall`, мета `monoLabel`, кнопка удаления 24–32 с иконкой `trash`.
- **Variants:** «О тебе», «О Мире», «О друзьях»; compact phone.
- **Sizes & tokens:** padding `space.sm` 0; border-bottom `color.paperRule`; text `bodySmall`; meta `monoLabel`; delete `color.onSurfaceVariant`, hover `color.error`.
- **States:** default; hover — фон `color.surface2`; focus — кольцо на удалении; pressed — n/a; disabled — opacity 38 % при удалении; loading — skeleton 2 строки; error — «Не удалось удалить» + «Повторить»; selected — n/a.
- **Behaviour:** удаление открывает подтверждение «Удалить факт? Мира больше не будет его помнить.»; после удаления строка исчезает с fade `duration.short4`; отмена возвращает факт.
- **Accessibility:** кнопка `aria-label="Удалить факт: Тебя зовут Алексей"`; цель 44 px; подтверждение — `role="alertdialog"`; контраст `onSurfaceVariant/surface` 6.40:1.
- **Do / Don't:** Do — удалять только по явному действию. Don't — удалять факт свайпом без подтверждения.

### StoryCard
- **Anatomy:** дата `monoLabel`, чип «вымысел», заголовок Lora `titleSmall`, текст `bodySmall` italic.
- **Variants:** desktop list; phone list; compact.
- **Sizes & tokens:** padding `space.md`; radius `radius.md`; background `color.fictionBg`; border `color.fictionLine` 1 px; date `monoLabel` `color.primary`; title `titleSmall`; text `bodySmall`.
- **States:** default; hover — n/a; focus — n/a; pressed — n/a; disabled — n/a; loading — skeleton; error — n/a; selected — n/a.
- **Behaviour:** сортировка по дате, новые сверху; текст максимум 4 строки с ellipsis; полный текст в детальном просмотре (следующая итерация).
- **Accessibility:** `article`; чип «вымысел» читается до заголовка; контраст `fiction/fictionContainer` 5.32:1.
- **Do / Don't:** Do — всегда показывать дату. Don't — смешивать истории с фактами памяти.

### Slider
- **Anatomy:** подпись, значение, подсказка, трек 4–10 px, заливка, допустимый диапазон, метки min/max, большой палец.
- **Variants:** style parameter (4 шт.), confidence threshold (0–1), disabled.
- **Sizes & tokens:** track 4 px (desktop) / 8 px (phone); thumb 15–22 px; fill `color.primary`; band `color.primaryContainer`; track `color.moodTrack`; label `labelSmall`; value `monoTitle`; min/max `monoLabel`.
- **States:** default; hover — thumb border 2 px; focus — кольцо 2 px; pressed/dragging — thumb scale 1.08; disabled — opacity 38 %; loading — n/a; error — n/a; selected — n/a.
- **Behaviour:** клавиши ←/→ меняют на 1 %, Shift — на 10 %; значение не выходит за `min`/`max`; допустимый диапазон виден всегда; изменение применяется после отпускания (debounce `duration.short4`).
- **Accessibility:** `role="slider"` с `aria-valuemin`, `aria-valuemax`, `aria-valuenow`, `aria-valuetext="65 процентов, допустимо от 20 до 95"`; цель 44 px; контраст `primary/surface` 5.77:1.
- **Do / Don't:** Do — показывать границы допустимого. Don't — скрывать min/max или позволять выйти за них.

### ChangeLogRow
- **Anatomy:** параметр `labelSmall`, дельта `monoLabel` (зелёная/красная), причина `bodySmall`.
- **Variants:** 4 строки; последняя адаптация; пустое состояние.
- **Sizes & tokens:** grid 76/34/1fr; padding `space.xs` 0; border-bottom `color.paperRule`; delta `color.success` / `color.error`; reason `color.onSurfaceVariant`.
- **States:** default; hover — n/a; focus — n/a; pressed — n/a; disabled — n/a; loading — skeleton; error — n/a; selected — n/a.
- **Behaviour:** новые изменения сверху; причина — одна строка, максимум 2; при отсутствии изменений — «Пока без изменений».
- **Accessibility:** список; дельта со знаком; контраст `success/surface` 8.05:1, `onSurfaceVariant/surface` 6.40:1.
- **Do / Don't:** Do — связывать изменение с конкретной обратной связью. Don't — показывать «параметр изменился» без причины.

### SettingsModal
- **Anatomy:** скрим, карточка 800×auto, шапка «Настройки», тело с секциями LLM / RSS / оценщик, футер «Отмена / Сохранить».
- **Variants:** desktop modal; phone full-screen sheet; read-only (нет прав).
- **Sizes & tokens:** width 800; max-height 860; radius `radius.lg`; padding `space.xxl`; scrim `color.scrim` 50 % + blur 2 px; section gap `space.lg`; footer border-top `color.outlineVariant`.
- **States:** default open; hover — n/a; focus — trap; pressed — n/a; disabled — поля read-only; loading — «Проверяем подключение…»; error — field-level + banner; selected — n/a.
- **Behaviour:** фокус-трап; Esc закрывает с подтверждением несохранённых изменений; сохранение валидирует URL и ключ; после сохранения — Snackbar «Настройки сохранены».
- **Accessibility:** `role="dialog"` `aria-modal="true"`; заголовок связан; фокус на первом поле; контраст `onSurface/surface` 15.97:1; цель 44 px.
- **Do / Don't:** Do — маскировать ключи и давать «показать». Don't — сохранять ключ в открытом виде в логах.

### BottomSheet
- **Anatomy:** скрим, лист с ручкой, заголовок, контент, кнопка закрытия; на телефоне — панель персонажа, настройки, память.
- **Variants:** character sheet (86 %), settings sheet (full), memory sheet (full).
- **Sizes & tokens:** radius `radius.xl` сверху; padding `space.lg`; scrim `color.scrim` 42 %; handle 40×4 `color.outlineVariant`; shadow `elevation.level4`.
- **States:** default — closed; opening — slide `duration.medium2` `easing.emphasizedDecelerate`; open; dragging — follows finger; focus — trap внутри листа; disabled — n/a; loading — skeleton; error — inline; selected — n/a.
- **Behaviour:** свайп вниз закрывает; тап по скриму закрывает; фокус-трап; высота не больше 86 %; контент скроллится внутри.
- **Accessibility:** `role="dialog"`; `aria-modal`; фокус на заголовке; закрытие по Esc; контраст `onSurface/surface` 15.97:1.
- **Do / Don't:** Do — оставлять ручку и кнопку закрытия. Don't — открывать больше одного листа одновременно.

### Snackbar
- **Anatomy:** тёмная плашка `color.inverseSurface`, текст `color.inverseOnSurface`, действие `color.inversePrimary`.
- **Variants:** success «Сохранено», error «Не удалось сохранить», undo «Отменить».
- **Sizes & tokens:** height 52; radius `radius.sm`; padding `space.lg`; text `bodyMedium`; action `labelLarge`; duration 4 с.
- **States:** default; hover — action underline; focus — кольцо; pressed — n/a; disabled — n/a; loading — n/a; error — error variant; selected — n/a.
- **Behaviour:** появляется снизу по центру, не перекрывает композер; одно действие; исчезает через 4 с или по свайпу; не используется для ошибок, требующих решения (для них ErrorRetry).
- **Accessibility:** `role="status"` `aria-live="polite"`; действие доступно с клавиатуры; контраст `inverseOnSurface/inverseSurface` 14.3:1.
- **Do / Don't:** Do — подтверждать сохранение. Don't — складывать в snackbar длинные ошибки.

### Badge / Chip
- **Anatomy:** контейнер-пилюля, цветной фон, текст `labelSmall`; необязательная иконка 11–12.
- **Variants:** `fiction` (вымысел), `news` (новость), `online` (онлайн), `typing` (печатает), `error` (ошибка), `mood*` (эмоции), `urgent` (срочно), `neutral`.
- **Sizes & tokens:** height 20–24; padding `space.xs`/`space.sm`; radius `radius.full`; label `labelSmall`; fg/container — соответствующие `color.<status>` / `color.<status>Container`.
- **States:** default; hover — n/a; focus — n/a; pressed — n/a; disabled — opacity 38 %; loading — skeleton 56×20; error — error variant; selected — только для фильтров (`aria-pressed`).
- **Behaviour:** одна строка, не переносится; длинный текст усекается, полный — в `aria-label`; статус всегда с текстом, не только точка.
- **Accessibility:** контраст `fiction/fictionContainer` 5.32:1, `news/newsContainer` 6.26:1, `online/onlineContainer` 6.02:1; цвет не единственный носитель.
- **Do / Don't:** Do — использовать `fiction` для вымысла и `news` для новости. Don't — использовать `error` для вымысла.

### Avatar
- **Anatomy:** круглая иллюстрация, рамка 1 px `color.fictionLine`, статус-точка 6 px `color.online`.
- **Variants:** 104 / 76 / 38 / 30 / 24.
- **Sizes & tokens:** размеры выше; radius `radius.full`; border `color.fictionLine`; status dot `color.online`; background `color.surface2`.
- **States:** default; hover — n/a; focus — n/a; pressed — n/a; disabled — grayscale 40 %; loading — skeleton circle; error — fallback initials «М»; selected — n/a.
- **Behaviour:** не кликабелен, кроме шапки телефона, где открывает CharacterPanel; alt-текст обязателен.
- **Accessibility:** `role="img"` `aria-label="Мира, библиотекарь из Калининграда"`; декоративный вариант — `aria-hidden="true"`.
- **Do / Don't:** Do — использовать один и тот же портрет во всех размерах. Don't — заменять на стоковую фотографию.

### Skeleton
- **Anatomy:** серые блоки `color.skeleton` с бликом `color.skeletonHighlight`.
- **Variants:** message (2 строки), card (3 строки), avatar circle, mood bar, list row.
- **Sizes & tokens:** radius `radius.sm`; height 12–16; shimmer `duration.shimmer`; background `color.skeleton`; highlight `color.skeletonHighlight`.
- **States:** loading only; default/disabled/focus — n/a; error — заменяется ErrorRetry; selected — n/a.
- **Behaviour:** повторяет форму контента; не более 3–4 блоков; при `prefers-reduced-motion` — статичный фон без shimmer.
- **Accessibility:** `aria-busy="true"` на контейнере; `aria-label="Загрузка"`; не озвучивать каждый блок.
- **Do / Don't:** Do — сохранять высоту, чтобы не прыгал layout. Don't — показывать спиннер на весь экран.

---

## 5. Patterns (Паттерны)

### Conversation lifecycle
1. Пользователь отправляет реплику → она сразу появляется справа с временем и состоянием «отправляется» (точка).
2. Под чатом появляется TypingIndicator; композер остаётся активным.
3. При первом токене индикатор исчезает, ответ Миры появляется слева; время фиксируется.
4. При таймауте 30 с — ErrorRetry; реплика пользователя остаётся; «Повторить» использует тот же запрос.
5. При повторной ошибке — ErrorRetry с телом «Повторить не удалось. Проверь провайдера в настройках.» и ссылкой «Открыть настройки».

### Fiction vs news
- Любая личная история Миры — FictionBlock внутри ответа; штамп «ВЫМЫСЕЛ» и подпись «личная история»; в «Памяти» — StoryCard с чипом «вымысел».
- Новость — NewsCard с меткой «новость», источником, датой и ссылкой «Оригинал на <источник>».
- Запрещено: новостная карточка без источника; личная история без штампа; смешивание обоих в одном блоке.
- Скринридер: FictionBlock объявляется как «Вымысел. Личная история. Не новость.»; NewsCard — «Новость. Источник: Клопс. 7 декабря, 14:02».

### Mood update loop
- Оценщик (Jev) возвращает эмоцию, дельту и уверенность. Если уверенность ниже порога (по умолчанию 0.75), изменение не применяется.
- При применении: MoodLog получает строку «время · эмоция ±дельта · причина»; MoodCard обновляет значение; EmotionPanel — шкалу.
- Причина формулируется от лица пользователя: «ты рассказал про новую работу», «обсудили новость о набережной».
- Интерес влияет на инициативу: при 78 % Мира чаще предлагает темы; доверие растёт медленно и меняет степень личного.

### Feedback and adaptation
- 👍/👎 отправляется вместе с id сообщения; один выбор на сообщение; повторный клик снимает.
- Параметр стиля меняется не более чем на 12 % за один цикл; изменение попадает в ChangeLogRow с причиной.
- «Сбросить адаптацию» возвращает заводские значения, но не удаляет память и журнал настроения; подтверждение обязательно.

### Memory management
- Три группы: «О тебе», «О Мире», «О друзьях»; факты сортируются по дате добавления, новые сверху.
- Удаление — только по кнопке с подтверждением; после удаления факт исчезает из контекста модели.
- Личные истории — отдельная лента по датам, всегда с чипом «вымысел»; они не являются фактами.

### News and RSS
- Лента обновляется при открытии вкладки и по кнопке «Обновить»; кэш 15 минут.
- «Обсудить» отправляет карточку в чат и переключает на чат; на телефоне закрывает лист.
- «Оригинал» открывается в новой вкладке; источник и дата всегда видимы.
- Ошибка RSS — banner «Не удалось обновить ленту» + «Повторить»; старые новости остаются.

### Settings and providers
- LLM: URL, ключ, модель. Оценщик: URL, ключ, порог 0–1. RSS: список источников.
- Валидация: URL должен начинаться с `https://`; ключ не короче 8 символов; порог 0–1.
- Ключи маскируются; «показать» — по нажатию; в логах и аналитике ключей нет.
- «Сохранить» применяет настройки сразу; «Отмена» возвращает предыдущие значения; несохранённые изменения требуют подтверждения при закрытии.

### Mobile navigation
- Чат — главный экран; нижняя навигация 5 целей; персонаж — по тапу на аватар/имя; память, новости, стиль, настройки — полноэкранные листы.
- Назад: из листа — закрыть лист; из раздела — вернуться в чат; системный back не выходит из приложения с первого нажатия.
- Нижняя навигация остаётся видимой на всех экранах, кроме модальных листов.

### Destructive actions
- Удаление факта: «Удалить факт? Мира больше не будет его помнить.» — «Удалить» / «Отмена».
- Сброс адаптации: «Сбросить адаптацию? Память и журнал настроения останутся.» — «Сбросить» / «Отмена».
- Удаление RSS-источника: «Удалить источник? Новости из него исчезнут из ленты.» — «Удалить» / «Отмена».
- Кнопка удаления — `color.error`; фокус по умолчанию на «Отмена».


**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6 && sed -n '1,220p' backend/app/models/story.py"
}
```

"""ORM model for fictional character life-story events."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


def _uuid_str() -> str:
    return str(uuid.uuid4())


def _utcnow() -> datetime:
    return datetime.now(UTC)


class StoryEvent(Base):
    """A fictional off-screen life event in a character timeline."""

    __tablename__ = "story_events"
    __table_args__ = (
        CheckConstraint("gap_end_at >= gap_start_at", name="ck_story_events_gap_order"),
        CheckConstraint("is_fiction = 1", name="ck_story_events_is_fiction_true"),
        CheckConstraint("length(title) > 0", name="ck_story_events_title_not_empty"),
        CheckConstraint(
            "length(content) > 0",
            name="ck_story_events_content_not_empty",
        ),
        Index("ix_story_events_character_happened_at", "character_id", "happened_at"),
        Index("ix_story_events_character_created_at", "character_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    character_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("character_profiles.id"),
        nullable=False,
        index=True,
    )
    conversation_id: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        default="default",
    )
    happened_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
    )
    gap_start_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    gap_end_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(256), nullable=False)
    content: Mapped[str] = mapped_column(Text(), nullable=False)
    is_fiction: Mapped[bool] = mapped_column(Boolean(), nullable=False, default=True)
    participants: Mapped[list[str] | None] = mapped_column(JSON(), nullable=True)
    mood_effect_summary: Mapped[str | None] = mapped_column(Text(), nullable=True)
    contradiction_note: Mapped[str | None] = mapped_column(Text(), nullable=True)
    is_intimate: Mapped[bool] = mapped_column(Boolean(), nullable=False, default=False)
    source_kind: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        default="generated_gap_event",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utcnow,
    )


**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6 && sed -n '1,260p' backend/app/services/prompt_builder.py"
}
```

"""Canonical prompt builder: persona, mood, memory, slots, recent history, turn.

Assembles separate context blocks in order:
1. Stable persona (system)
2. Current mood (system)
3. Memory block: relevant facts + past-conversation summary (system)
4. Reserved stories slot (feature 004, system placeholder)
5. Reserved news slot (feature 005, system placeholder)
6. Bounded recent completed-message window
7. Current user message

Full raw history is not injected by default; only the most recent
``max_history_messages`` items are included.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence

from app.emotions.types import DEFAULT_BASELINE, EmotionAxis, EmotionVector

_DOMAIN_ROLE_TO_OPENAI: Mapping[str, str] = {
    "user": "user",
    "character": "assistant",
    "assistant": "assistant",
}

# Short Russian labels (ТЗ §2 / design content.json) for the six axes.
AXIS_LABEL_RU: Mapping[EmotionAxis, str] = {
    EmotionAxis.JOY: "радость",
    EmotionAxis.ANGER: "гнев",
    EmotionAxis.SADNESS: "грусть",
    EmotionAxis.FEAR: "страх",
    EmotionAxis.INTEREST: "интерес",
    EmotionAxis.TRUST: "доверие",
}

_NEUTRAL_MOOD: dict[EmotionAxis, float] = {
    axis: DEFAULT_BASELINE for axis in EmotionAxis
}

DEFAULT_MAX_HISTORY_MESSAGES: int = 10

_EMPTY_STORIES_BLOCK = "Сюжетные истории (слот, feature 004):\n(пока нет)"
_EMPTY_NEWS_BLOCK = "Новости (слот, feature 005):\n(пока нет)"


def format_mood_block(mood: EmotionVector) -> str:
    """Format current mood as a Russian-labelled system context block."""
    lines = ["Текущее настроение:"]
    for axis in EmotionAxis:
        label = AXIS_LABEL_RU[axis]
        value = mood[axis]
        lines.append(f"{label}: {value}")
    return "\n".join(lines)


def _coerce_memory_fact_line(fact: object) -> str:
    """Render a single memory fact as a readable prompt line.

    Accepts a plain string, a mapping, or an object with common memory-fact
    attributes (subject_type, subject_name, content). This keeps the builder
    flexible without importing ORM models.
    """
    if isinstance(fact, str):
        return fact.strip()

    if isinstance(fact, Mapping):
        subject_type = str(fact.get("subject_type", "") or "").strip()
        subject_name = str(fact.get("subject_name", "") or "").strip()
        content = str(fact.get("content", "") or "").strip()
        if not content:
            # Fallback: keep non-empty string values for robustness.
            content = " ".join(
                str(value).strip()
                for key, value in fact.items()
                if isinstance(key, str) and str(value).strip()
            ).strip()
    else:
        subject_type = str(getattr(fact, "subject_type", "") or "").strip()
        subject_name = str(getattr(fact, "subject_name", "") or "").strip()
        content = str(getattr(fact, "content", "") or "").strip()
        if not content:
            content = str(fact).strip()

    label_parts = [part for part in (subject_type, subject_name) if part]
    label = "/".join(label_parts) if label_parts else "fact"
    return f"- [{label}] {content}" if content else f"- [{label}]"


def format_memory_block(
    *,
    memory_facts: Sequence[object] | None = None,
    memory_summary: str | None = None,
) -> str:
    """Format relevant memory facts and past-conversation summary as a block.

    The block is always present so prompt structure is stable. Empty content is
    rendered explicitly to avoid implicit omission.
    """
    lines: list[str] = ["Память персонажа:"]

    facts = list(memory_facts or ())
    lines.append("Релевантные факты:")
    if facts:
        for fact in facts:
            rendered = _coerce_memory_fact_line(fact)
            if rendered:
                lines.append(rendered)
    else:
        lines.append("(нет релевантных фактов)")

    summary = (memory_summary or "").strip()
    lines.append("Краткое содержание прошлых разговоров:")
    lines.append(summary if summary else "(нет сводки)")

    return "\n".join(lines)


def _coerce_story_value(entry: object, *names: str) -> object | None:
    """Return the first present attribute/key value from a story entry."""
    if isinstance(entry, Mapping):
        for name in names:
            if name in entry and entry[name] is not None:
                value: object | None = entry[name]
                return value
        return None
    for name in names:
        attr_value: object | None = getattr(entry, name, None)
        if attr_value is not None:
            return attr_value
    return None


def _format_story_datetime(value: object | None) -> str:
    """Format a story timestamp/date for prompt display."""
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    # datetime/date-like objects (avoid importing datetime at module level).
    isoformat = getattr(value, "isoformat", None)
    if callable(isoformat):
        try:
            rendered = isoformat(sep=" ", timespec="minutes")
        except TypeError:
            rendered = isoformat()
        if isinstance(rendered, str):
            # Keep prompt compact: drop seconds/microseconds/tz noise when present.
            return rendered.replace("T", " ").replace("+00:00", "Z").strip()
    return str(value).strip()


def _coerce_story_line(entry: object) -> str:
    """Render a story timeline entry as a compact prompt line.

    Accepts strings, mappings, or objects with common StoryEvent-like fields
    (happened_at/date, title, content, is_fiction). Structured entries always
    include the fiction marker ``[вымысел]``.
    """
    if isinstance(entry, str):
        text = entry.strip()
        if not text:
            return ""
        return text if "[вымысел]" in text else f"[вымысел] {text}"

    if isinstance(entry, Mapping) or not isinstance(entry, (str, bytes, bytearray)):
        happened_at = _coerce_story_value(entry, "happened_at", "date", "time")
        title = _coerce_story_value(entry, "title")
        content = _coerce_story_value(entry, "content", "text")
        is_fiction = _coerce_story_value(entry, "is_fiction")

        # If it doesn't look like a structured story entry, fall back to text.
        has_structured_fields = any(
            value is not None for value in (happened_at, title, content, is_fiction)
        )
        if has_structured_fields:
            date_text = _format_story_datetime(happened_at)
            title_text = str(title).strip() if title is not None else ""
            content_text = str(content).strip() if content is not None else ""

            main_text = ""
            if title_text and content_text:
                # Avoid duplicating when title and content are identical.
                main_text = (
                    title_text
                    if title_text == content_text
                    else f"{title_text}: {content_text}"
                )
            else:
                main_text = title_text or content_text

            parts: list[str] = ["[вымысел]"]
            if date_text:
                parts.append(date_text)
            if main_text:
                # Use " | " after date/marker when we have a date, else space.
                if date_text:
                    return f"[вымысел] {date_text} | {main_text}"
                return f"[вымысел] {main_text}"
            # Structured but empty payload: still keep an explicit marker.
            return "[вымысел]" if not date_text else f"[вымысел] {date_text}"

    text = str(entry).strip()
    if not text:
        return ""
    return text if "[вымысел]" in text else f"[вымысел] {text}"


def _get_story_container_value(entry: object, name: str) -> tuple[bool, object | None]:
    """Return (present, value) for a key/attribute on a mapping or object."""
    if isinstance(entry, Mapping):
        if name in entry:
            return True, entry[name]
        return False, None
    if hasattr(entry, name):
        return True, getattr(entry, name)
    return False, None


def _extract_stories_container(
    stories: object,
) -> tuple[bool, object | None, str | None]:
    """Detect a stories container payload.

    Supported container shape (feature 004 / T022): mapping or object with
    ``items`` (or ``stories``) and optional ``instruction`` (or
    ``prompt_instruction``). Returns ``(is_container, items_source, instruction)``.

    Plain story-entry mappings/objects (e.g. a single StoryEvent-like payload)
    are not treated as containers so existing rendering stays backward-compatible.
    """
    if isinstance(stories, (str, bytes, bytearray)):
        return False, None, None

    container_keys = ("items", "stories", "instruction", "prompt_instruction")
    present: dict[str, object | None] = {}
    for key in container_keys:
        found, value = _get_story_container_value(stories, key)
        if found:
            present[key] = value

    if not present:
        return False, None, None

    # If it only carries instruction-like fields but also looks like a story
    # entry, keep legacy single-entry behavior.
    has_items_carrier = "items" in present or "stories" in present
    if not has_items_carrier:
        story_like_keys = (
            "title",
            "content",
            "text",
            "happened_at",
            "date",
            "time",
            "is_fiction",
        )
        if any(_get_story_container_value(stories, key)[0] for key in story_like_keys):
            return False, None, None


**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6 && sed -n '1,260p' backend/app/services/chat_service.py"
}
```

"""Chat orchestration: persist user messages, stream LLM replies, list history."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator, Mapping, Sequence
from datetime import UTC, datetime
from typing import Any, Protocol

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.evaluator.base import EvaluationInput
from app.evaluator.fallback import EvaluatorFailureReason, SafeEmotionEvaluator
from app.llm.prompts import build_stub_reply_messages
from app.models.character import DEFAULT_CHARACTER_ID, CharacterProfile
from app.models.message import DEFAULT_CONVERSATION_ID, MessageRole, MessageStatus
from app.models.message import Message as MessageModel
from app.schemas.chat import ErrorObject
from app.schemas.chat import Message as MessageDTO
from app.services.character_bootstrap import ensure_default_character
from app.services.memory_service import MemoryContext, MemoryService
from app.services.mood_service import MoodService, mood_vector_from_state
from app.services.prompt_builder import build_reply_messages
from app.utils import sse

logger = logging.getLogger(__name__)

REPLY_GENERATION_FAILED_CODE = "reply_generation_failed"
REPLY_GENERATION_FAILED_MESSAGE = "Не удалось получить ответ. Попробуйте ещё раз."
ASSESSMENT_UNAVAILABLE_MESSAGE = "Эмоциональная оценка недоступна."
STORY_GAP_TIMEOUT_SECONDS = 10.0
STORY_PROMPT_TIMELINE_LIMIT = 5


class ChatServiceError(Exception):
    """Base error with a stable code and user-safe message."""

    def __init__(self, code: str, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(message)


class MessageNotFoundError(ChatServiceError):
    """Raised when the target user message does not exist."""

    def __init__(self, user_message_id: str) -> None:
        super().__init__(
            code="message_not_found",
            message="Сообщение не найдено.",
        )
        self.user_message_id = user_message_id


class ReplyConflictError(ChatServiceError):
    """Raised when a reply is already in flight or not retryable."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(code=code, message=message)


class SupportsStreamChat(Protocol):
    """Minimal LLM client surface used by ChatService."""

    def stream_chat(
        self,
        messages: Sequence[Mapping[str, Any]],
        *,
        model: str | None = None,
    ) -> AsyncIterator[str]: ...


class ChatService:
    """Persist-before-generate chat flow for the default conversation."""

    # Process-wide set of user message ids with an active stream attempt.
    _in_flight_message_ids: set[str] = set()

    def __init__(
        self,
        *,
        session: AsyncSession,
        llm_client: SupportsStreamChat,
        mood_service: MoodService | None = None,
        safe_evaluator: SafeEmotionEvaluator | None = None,
        memory_service: MemoryService | None = None,
        story_service: Any | None = None,
    ) -> None:
        self._session = session
        self._llm_client = llm_client
        self._mood_service = mood_service
        self._safe_evaluator = safe_evaluator
        self._memory_service = memory_service or MemoryService(
            llm_client=llm_client,  # type: ignore[arg-type]
        )
        self._story_service = story_service
        # Set during reply streaming when the safe evaluator reports failure (US4).
        self.assessment_unavailable: bool = False
        self.assessment_unavailable_reason: EvaluatorFailureReason | None = None

    async def create_user_message(self, content: str) -> MessageDTO:
        """Store a completed user message before reply generation starts."""
        normalized = content.strip()
        if not normalized:
            raise ValueError("Message content must not be empty or whitespace-only")

        message = MessageModel(
            role=MessageRole.USER,
            content=normalized,
            status=MessageStatus.COMPLETED,
            conversation_id=DEFAULT_CONVERSATION_ID,
        )
        self._session.add(message)
        await self._session.commit()
        await self._session.refresh(message)
        return self._to_dto(message)

    async def generate_reply(self, user_message_id: str) -> MessageDTO:
        """Create a pending character reply, stream the LLM, persist completed."""
        async for _event in self.stream_reply(user_message_id):
            pass
        reply = await self._latest_reply_for(user_message_id)
        if reply is None:
            msg = f"No character reply found for user message {user_message_id!r}"
            raise RuntimeError(msg)
        return self._to_dto(reply)

    async def start_reply_stream(self, user_message_id: str) -> AsyncIterator[str]:
        """Acquire a reply attempt and return the SSE event iterator.

        Raises before any event is produced so HTTP handlers can map 404/409.
        """
        user_message, reply = await self._acquire_reply_attempt(user_message_id)
        return self._stream_reply_events(user_message, reply)

    async def stream_reply(self, user_message_id: str) -> AsyncIterator[str]:
        """Yield SSE events while generating a character reply."""
        events = await self.start_reply_stream(user_message_id)
        async for event in events:
            yield event

    async def retry_reply(self, user_message_id: str) -> MessageDTO:
        """Reset a failed reply attempt for the same user message (failed→pending)."""
        await self._get_user_message(user_message_id)
        if user_message_id in ChatService._in_flight_message_ids:
            raise ReplyConflictError(
                code="reply_in_progress",
                message="Ответ уже генерируется. Дождитесь завершения.",
            )

        latest = await self._latest_reply_for(user_message_id)
        if latest is None or latest.status != MessageStatus.FAILED:
            raise ReplyConflictError(
                code="reply_not_retryable",
                message="Повтор доступен только для неудавшегося ответа.",
            )

        self._reset_reply_attempt(latest)
        await self._session.commit()
        await self._session.refresh(latest)
        return self._to_dto(latest)

    async def list_messages(self) -> list[MessageDTO]:
        """Return default-conversation messages in chronological order."""
        rows = await self._load_messages()
        return [self._to_dto(row) for row in rows]

    async def _acquire_reply_attempt(
        self,
        user_message_id: str,
    ) -> tuple[MessageModel, MessageModel]:
        """Mark generation in-flight and return (user_message, pending reply)."""
        user_message = await self._get_user_message(user_message_id)
        if user_message_id in ChatService._in_flight_message_ids:
            raise ReplyConflictError(
                code="reply_in_progress",
                message="Ответ уже генерируется. Дождитесь завершения.",
            )

        ChatService._in_flight_message_ids.add(user_message_id)
        try:
            latest = await self._latest_reply_for(user_message_id)
            if latest is not None and latest.status in (
                MessageStatus.PENDING,
                MessageStatus.FAILED,
            ):
                self._reset_reply_attempt(latest)
                reply = latest
            else:
                reply = MessageModel(
                    role=MessageRole.CHARACTER,
                    content="",
                    status=MessageStatus.PENDING,
                    reply_to_message_id=user_message.id,
                    conversation_id=user_message.conversation_id,
                )
                self._session.add(reply)

            await self._session.commit()
            await self._session.refresh(reply)
            return user_message, reply
        except Exception:
            ChatService._in_flight_message_ids.discard(user_message_id)
            raise

    async def _stream_reply_events(
        self,
        user_message: MessageModel,
        reply: MessageModel,
    ) -> AsyncIterator[str]:
        """Stream SSE events for an acquired pending reply attempt."""
        self.assessment_unavailable = False
        self.assessment_unavailable_reason = None
        try:
            # Decay / evaluate / persist mood before prompt assembly (FR-010).
            prompt_messages = await self._prepare_reply_prompt(user_message)
            # Story-step failures are handled fail-safe but may roll back the
            # shared session; refresh the pending reply before streaming/persist.
            try:
                await self._session.refresh(reply)
            except Exception:
                logger.exception(
                    "Failed to refresh pending reply after prompt preparation"
                )

            yield sse.reply_started(
                message_id=user_message.id,
                reply_message_id=reply.id,
            )

            if self.assessment_unavailable:
                reason = self.assessment_unavailable_reason
                yield sse.evaluation_unavailable(
                    message=ASSESSMENT_UNAVAILABLE_MESSAGE,
                    reason_code=str(reason) if reason is not None else None,
                )

            parts: list[str] = []
            try:
                async for delta in self._llm_client.stream_chat(prompt_messages):
                    parts.append(delta)
                    yield sse.reply_chunk(
                        message_id=user_message.id,
                        reply_message_id=reply.id,
                        delta=delta,
                    )
            except Exception:
                await self._mark_reply_failed(reply)
                yield sse.reply_failed(
                    message_id=user_message.id,
                    reply_message_id=reply.id,
                    error_code=REPLY_GENERATION_FAILED_CODE,
                    error_message=REPLY_GENERATION_FAILED_MESSAGE,
                )
                return

            content = "".join(parts)
            reply.content = content


---

## Assistant

_Thinking:_

**Planning the artifacts**

I’ve got the context from the codebase and design, so now it’s time to focus on creating the plan and Phase 0/1 artifacts. I’ll need to produce files like plan.md, research.md, data-model.md, contracts/, and quickstart.md. I’ll be careful to follow the constraints, like using absolute paths for filesystem operations and project-relative paths for documentation references. I’ll also avoid creating tasks.md and make sure to respect the constitution, including source priority, quality gates, and code clarity.**Considering design and structure**

The user asked me to consider the design style in @design/ and the project structure from @design/ (including the root STRUCTURE.md). I need to incorporate that into my plan. 

I also need to resolve any unknowns in the research. For example, the RSS parsing library (feedparser) is already in the stack, and API endpoints are needed for "Настройка RSS-источников." The style slot in the prompt builder needs to be added, which is a small design decision. 

As for storing RSS sources, I’ll need to figure out where to place the configuration, possibly in a `news_sources` table or settings model. I’ll check STRUCTURE.md again for guidance.**Considering style and feedback integration**

The feature mentions that "s_i and h_i may shift within limits, B_i not changed," so style adaptation might affect the CharacterProfile's s_i/h_i. Since these are already part of the user description, I need to be careful. If the style is reset, it should also revert any changes to s_i/h_i. This is an important constraint that should be captured in the plan.

The style parameters include initiative, response length, formality, humor, and topic importance. Feedback will be 👍/👎 or explicit requests.

I’ll also check how the existing code is structured for dependencies and configuration to plan the integration.**Planning the artifacts**

I’ve got the context from the codebase and design, so now it’s time to focus on creating the plan and Phase 0/1 artifacts. I’ll need to produce files like plan.md, research.md, data-model.md, contracts/, and quickstart.md. I’ll be careful to follow the constraints, like using absolute paths for filesystem operations and project-relative paths for documentation references. I’ll also avoid creating tasks.md and make sure to respect the constitution, including source priority, quality gates, and code clarity.**Considering design and structure**

The user asked me to consider the design style in @design/ and the project structure from @design/ (including the root STRUCTURE.md). I need to incorporate that into my plan. 

I also need to resolve any unknowns in the research. For example, the RSS parsing library (feedparser) is already in the stack, and API endpoints are needed for "Настройка RSS-источников." The style slot in the prompt builder needs to be added, which is a small design decision. 

As for storing RSS sources, I’ll need to figure out where to place the configuration, possibly in a `news_sources` table or settings model. I’ll check STRUCTURE.md again for guidance.**Considering style and feedback integration**

The feature mentions that "s_i and h_i may shift within limits, B_i not changed," so style adaptation might affect the CharacterProfile's s_i/h_i. Since these are already part of the user description, I need to be careful. If the style is reset, it should also revert any changes to s_i/h_i. This is an important constraint that should be captured in the plan.

The style parameters include initiative, response length, formality, humor, and topic importance. Feedback will be 👍/👎 or explicit requests.

I’ll also check how the existing code is structured for dependencies and configuration to plan the integration.

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6 && sed -n '1,220p' backend/app/main.py"
}
```

"""FastAPI application entrypoint: CORS, lifespan, and router mounting."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import chat, memory, mood, stories
from app.config import get_settings
from app.db import init_db
from app.services.character_bootstrap import ensure_default_character


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Initialize database tables and seed the default character on startup."""
    await init_db()
    await ensure_default_character()
    yield


def create_app() -> FastAPI:
    """Build the FastAPI app with CORS and lifespan hooks."""
    settings = get_settings()
    application = FastAPI(title="Живой собеседник", lifespan=lifespan)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.cors_origins),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    application.include_router(chat.router)
    application.include_router(mood.router)
    application.include_router(memory.router)
    application.include_router(stories.router)
    return application


app = create_app()


**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6 && sed -n '1,220p' backend/app/dependencies.py"
}
```

"""FastAPI dependency injection hooks for settings, DB, LLM, and mood.

Emotion engine note: ``apply_evaluation`` in ``app.emotions.engine`` is a pure
function with no request state. Services should import it directly; a thin
``get_apply_evaluation`` provider exists only for call sites that prefer Deps.
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Callable
from typing import TYPE_CHECKING, Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

if TYPE_CHECKING:
    from app.services.story_service import StoryService  # type: ignore[import-not-found]
else:
    # Runtime placeholder so module-level Annotated aliases remain evaluable
    # before app.services.story_service is implemented (T006).
    StoryService = object  # type: ignore[assignment,misc]

from app.config import Settings, get_settings
from app.db import async_session_factory
from app.emotions.engine import MoodApplyResult, ProfileTraits, apply_evaluation
from app.emotions.types import EmotionVector
from app.evaluator.base import EvaluationResult
from app.evaluator.factory import build_evaluator
from app.evaluator.fallback import SafeEmotionEvaluator, wrap_evaluator
from app.llm.client import LLMClient
from app.services.chat_service import ChatService
from app.services.memory_service import MemoryService
from app.services.mood_service import MoodService

ApplyEvaluationFn = Callable[
    [ProfileTraits, EmotionVector, EvaluationResult],
    MoodApplyResult,
]

__all__ = [
    "ApplyEvaluationDep",
    "ApplyEvaluationFn",
    "ChatServiceDep",
    "DbSession",
    "LLMClientDep",
    "MemoryServiceDep",
    "MoodServiceDep",
    "SafeEvaluatorDep",
    "SettingsDep",
    "StoryServiceDep",
    "get_apply_evaluation",
    "get_chat_service",
    "get_db",
    "get_llm_client",
    "get_memory_service",
    "get_mood_service",
    "get_safe_evaluator",
    "get_settings",
    "get_story_service",
]


async def get_db() -> AsyncIterator[AsyncSession]:
    """Yield a request-scoped async database session."""
    async with async_session_factory() as session:
        yield session


def get_llm_client(
    settings: Annotated[Settings, Depends(get_settings)],
) -> LLMClient:
    """Build an OpenAI-compatible LLM client from application settings."""
    return LLMClient.from_settings(settings)


def get_chat_service(
    session: Annotated[AsyncSession, Depends(get_db)],
    llm_client: Annotated[LLMClient, Depends(get_llm_client)],
    mood_service: Annotated[MoodService, Depends(get_mood_service)],
    safe_evaluator: Annotated[SafeEmotionEvaluator, Depends(get_safe_evaluator)],
) -> ChatService:
    """Build a chat service with DB, LLM, mood orchestration, and safe evaluator."""
    return ChatService(
        session=session,
        llm_client=llm_client,
        mood_service=mood_service,
        safe_evaluator=safe_evaluator,
    )


def get_safe_evaluator(
    settings: Annotated[Settings, Depends(get_settings)],
) -> SafeEmotionEvaluator:
    """Build the Settings-configured evaluator wrapped for chat failure signals."""
    inner = build_evaluator(settings)
    return wrap_evaluator(inner, timeout_sec=settings.evaluator_timeout_sec)


def get_mood_service(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> MoodService:
    """Build a mood service bound to the request DB session."""
    return MoodService(session=session)


def get_memory_service() -> MemoryService:
    """Build a memory service (stateless; DB session passed per call)."""
    return MemoryService()


def get_story_service(
    session: Annotated[AsyncSession, Depends(get_db)],
    llm_client: Annotated[LLMClient, Depends(get_llm_client)],
    mood_service: Annotated[MoodService, Depends(get_mood_service)],
    safe_evaluator: Annotated[SafeEmotionEvaluator, Depends(get_safe_evaluator)],
) -> StoryService:
    """Build a story service with DB, LLM, mood, and safe evaluator dependencies.

    The StoryService import is local to avoid import-time failure while the
    story_service module is not yet implemented.
    """
    from app.services.story_service import StoryService  # type: ignore[import-not-found]

    return StoryService(
        session=session,
        llm_client=llm_client,
        mood_service=mood_service,
        safe_evaluator=safe_evaluator,
    )


def get_apply_evaluation() -> ApplyEvaluationFn:
    """Return the pure emotion-engine apply function (no request state)."""
    return apply_evaluation


SettingsDep = Annotated[Settings, Depends(get_settings)]
DbSession = Annotated[AsyncSession, Depends(get_db)]
LLMClientDep = Annotated[LLMClient, Depends(get_llm_client)]
ChatServiceDep = Annotated[ChatService, Depends(get_chat_service)]
SafeEvaluatorDep = Annotated[SafeEmotionEvaluator, Depends(get_safe_evaluator)]
MoodServiceDep = Annotated[MoodService, Depends(get_mood_service)]
MemoryServiceDep = Annotated[MemoryService, Depends(get_memory_service)]
StoryServiceDep = Annotated[StoryService, Depends(get_story_service)]
ApplyEvaluationDep = Annotated[ApplyEvaluationFn, Depends(get_apply_evaluation)]


**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6 && sed -n '1,220p' backend/app/config.py"
}
```

"""Application settings loaded from environment and .env files."""

from __future__ import annotations

from functools import lru_cache
from typing import Annotated, Any

from pydantic import BeforeValidator, Field, SecretStr
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


def _split_comma_separated(value: Any) -> Any:
    """Parse a comma-separated string into a list of stripped non-empty items."""
    if isinstance(value, str):
        return [item.strip() for item in value.split(",") if item.strip()]
    return value


CommaSeparatedStrings = Annotated[
    list[str],
    NoDecode,
    BeforeValidator(_split_comma_separated),
]


def mask_secret(value: str | SecretStr | None, *, visible: int = 4) -> str:
    """Return a log-safe masked representation of a secret."""
    if value is None:
        return "<unset>"
    raw = value.get_secret_value() if isinstance(value, SecretStr) else value
    if not raw:
        return "<empty>"
    if len(raw) <= visible:
        return "***"
    return f"{raw[:visible]}***"


def _default_evaluator_axis_map() -> dict[str, str]:
    """Identity map from provider axis names to the six internal emotion axes."""
    return {
        "joy": "joy",
        "anger": "anger",
        "sadness": "sadness",
        "fear": "fear",
        "interest": "interest",
        "trust": "trust",
    }


class Settings(BaseSettings):
    """Runtime configuration for LLM, evaluator, database, and CORS."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    openai_base_url: str = Field(
        default="https://api.openai.com/v1",
        validation_alias="OPENAI_BASE_URL",
        description="OpenAI-compatible API base URL",
    )
    openai_model: str = Field(
        default="gpt-4o-mini",
        validation_alias="OPENAI_MODEL",
        description="Chat model identifier",
    )
    openai_api_key: SecretStr = Field(
        default=SecretStr(""),
        validation_alias="OPENAI_API_KEY",
        description="Provider API key (never log the raw value)",
    )

    evaluator_enabled: bool = Field(
        default=True,
        validation_alias="EVALUATOR_ENABLED",
        description="Whether emotion evaluation runs for user messages",
    )
    evaluator_provider_kind: str = Field(
        default="jev",
        validation_alias="EVALUATOR_PROVIDER_KIND",
        description="Evaluator backend kind (jev, http_json, ...)",
    )
    evaluator_url: str = Field(
        default="",
        validation_alias="EVALUATOR_URL",
        description="Emotion evaluator HTTP endpoint URL",
    )
    evaluator_timeout_sec: float = Field(
        default=8.0,
        validation_alias="EVALUATOR_TIMEOUT_SEC",
        description="Evaluator HTTP timeout in seconds",
    )
    evaluator_api_key: SecretStr = Field(
        default=SecretStr(""),
        validation_alias="EVALUATOR_API_KEY",
        description="Evaluator API key (never log the raw value)",
    )
    evaluator_confidence_path: str = Field(
        default="confidence",
        validation_alias="EVALUATOR_CONFIDENCE_PATH",
        description="JSON path to confidence in the evaluator response",
    )
    evaluator_deltas_path: str = Field(
        default="deltas",
        validation_alias="EVALUATOR_DELTAS_PATH",
        description="JSON path to per-axis deltas in the evaluator response",
    )
    evaluator_delta_scale: float = Field(
        default=1.0,
        validation_alias="EVALUATOR_DELTA_SCALE",
        description="Multiplier applied to mapped evaluator deltas",
    )
    evaluator_axis_map: dict[str, str] = Field(
        default_factory=_default_evaluator_axis_map,
        validation_alias="EVALUATOR_AXIS_MAP",
        description=(
            "JSON object mapping provider axis names to internal axes "
            "(joy, anger, sadness, fear, interest, trust)"
        ),
    )

    database_url: str = Field(
        default="sqlite+aiosqlite:///./data/app.db",
        validation_alias="DATABASE_URL",
        description="SQLAlchemy async database URL",
    )

    cors_origins: CommaSeparatedStrings = Field(
        default_factory=lambda: [
            "http://localhost:5173",
            "http://localhost:80",
            "http://localhost",
            "http://127.0.0.1:5173",
            "http://127.0.0.1",
        ],
        validation_alias="CORS_ORIGINS",
        description="Allowed browser origins for CORS",
    )

    @property
    def base_url(self) -> str:
        """LLM provider base URL."""
        return self.openai_base_url

    @property
    def model(self) -> str:
        """LLM model name."""
        return self.openai_model

    @property
    def api_key(self) -> str:
        """LLM API key as a plain string for client construction."""
        return self.openai_api_key.get_secret_value()

    def safe_repr(self) -> dict[str, Any]:
        """Return a dict suitable for logging (secrets masked)."""
        return {
            "openai_base_url": self.openai_base_url,
            "openai_model": self.openai_model,
            "openai_api_key": mask_secret(self.openai_api_key),
            "evaluator_enabled": self.evaluator_enabled,
            "evaluator_provider_kind": self.evaluator_provider_kind,
            "evaluator_url": self.evaluator_url,
            "evaluator_timeout_sec": self.evaluator_timeout_sec,
            "evaluator_api_key": mask_secret(self.evaluator_api_key),
            "evaluator_confidence_path": self.evaluator_confidence_path,
            "evaluator_deltas_path": self.evaluator_deltas_path,
            "evaluator_delta_scale": self.evaluator_delta_scale,
            "evaluator_axis_map": dict(self.evaluator_axis_map),
            "database_url": self.database_url,
            "cors_origins": list(self.cors_origins),
        }

    def __repr__(self) -> str:
        return f"Settings({self.safe_repr()!r})"


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()


---

## Assistant

_Thinking:_

**Planning feature design**

Alright, I have enough context now to start working on the plan artifacts. I should check the existing schemas for mood/chat to follow the pattern, and also look at the tests in conftest to understand the test style. But I need to be mindful of token usage. I can probably infer the patterns from what’s already there.

For the feature, the key design decisions are around the news models: `NewsSource` for the feed and `NewsCache` for the stored items, and the service `news_service.py` for fetching, parsing, and caching.**Designing feature components**

I’m thinking about how to handle fetching news. Feedparser can fetch URLs, but using httpx gives more control over timeouts. I’ll keep it simple though. The API needs endpoints for listing cached news, refreshing, and managing sources. The user mentioned "настройка RSS-источников," so I’ll need CRUD-ish functionality for sources.

For style adaptation, I’ll create models like `StyleProfile` and `StyleChangeEvent`, with a service to apply feedback and reset styles. The API will need endpoints for managing style profiles and feedback.

I’ll also need to extend the prompt builder to handle news and style context. The chat service should include these in prompt assembly without breaking on failures. For the frontend, I’ll focus on the API and minimal wiring, since the UI display is a separate feature.**Planning the feature**

I need to keep the plan focused on backend, API contracts, and frontend integration points, but not get too deep into UI polish. I’ll include the frontend data layer as needed, though, to ensure it’s available. The plan should also align with design tokens and components, ensuring data shapes support them.

I’ll start by writing research.md, documenting key decisions like how to store news sources, fetch and parse news, and handle style profiles. I’ll also address the ambiguity around explicit style requests, deciding to support an explicit API endpoint for now, with chat detection as a future extension.**Planning feature design**

Alright, I have enough context now to start working on the plan artifacts. I should check the existing schemas for mood/chat to follow the pattern, and also look at the tests in conftest to understand the test style. But I need to be mindful of token usage. I can probably infer the patterns from what’s already there.

For the feature, the key design decisions are around the news models: `NewsSource` for the feed and `NewsCache` for the stored items, and the service `news_service.py` for fetching, parsing, and caching.**Designing feature components**

I’m thinking about how to handle fetching news. Feedparser can fetch URLs, but using httpx gives more control over timeouts. I’ll keep it simple though. The API needs endpoints for listing cached news, refreshing, and managing sources. The user mentioned "настройка RSS-источников," so I’ll need CRUD-ish functionality for sources.

For style adaptation, I’ll create models like `StyleProfile` and `StyleChangeEvent`, with a service to apply feedback and reset styles. The API will need endpoints for managing style profiles and feedback.

I’ll also need to extend the prompt builder to handle news and style context. The chat service should include these in prompt assembly without breaking on failures. For the frontend, I’ll focus on the API and minimal wiring, since the UI display is a separate feature.**Planning the feature**

I need to keep the plan focused on backend, API contracts, and frontend integration points, but not get too deep into UI polish. I’ll include the frontend data layer as needed, though, to ensure it’s available. The plan should also align with design tokens and components, ensuring data shapes support them.

I’ll start by writing research.md, documenting key decisions like how to store news sources, fetch and parse news, and handle style profiles. I’ll also address the ambiguity around explicit style requests, deciding to support an explicit API endpoint for now, with chat detection as a future extension.

**Tool: shell**

**Input:**
```json
{
  "command": "cat > /home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6/specs/005-rss-news-style-adaptation/research.md << 'MD'\n# Phase 0 Research: RSS News and Style Adaptation\n\n## Decision 1: News source and cached-item storage\n\n- **Decision**: Add two persisted entities: `NewsSource` (configured RSS feed, city/country scope, enabled flag, last fetch status/error metadata) and `NewsItem` (normalized cached news record). Keep `NewsItem` separate from `StoryEvent` (`is_fiction=true`) and never expose through story APIs.\n- **Rationale**: Matches FR-001/002/003/004/018 and STRUCTURE.md (`news.py` model/service/api). Separate source entity supports enable/disable/update and refresh status without mixing secrets into DB.\n- **Alternatives considered**:\n  - Store only fetched items, no source table: rejected because FR-001/008 require configurable sources and status.\n  - Put RSS config into a generic settings blob: rejected for MVP because source-level status/dedup and CRUD are clearer with a dedicated table; can be bridged to full settings later.\n\n## Decision 2: RSS fetch/normalization strategy\n\n- **Decision**: Use `feedparser` to parse RSS/Atom feeds and `httpx` (async, explicit timeout) to fetch feed content. Normalize fields (title, summary, link, published_at, source_id, fetched_at, content_hash). Deduplicate by stable identity (`source_id + link` primary; fallback hash of normalized title+link). Skip items without a valid original link.\n- **Rationale**: Satisfies FR-002/003/018 and constitution (external integrations isolatable, failure-safe). `feedparser` is in declared stack; `httpx` already present.\n- **Alternatives considered**:\n  - Let `feedparser` fetch URLs directly: rejected because timeout/control/error reporting are less explicit.\n  - Store raw feed payloads: rejected as unnecessary scope/risk.\n\n## Decision 3: RSS failure isolation\n\n- **Decision**: Wrap refresh in service-level try/except per source; record per-source last error/status; return cached items on failure. Chat path never depends on a successful refresh. Refresh endpoint returns non-blocking error details; no exception propagates into message send/stream flow.\n- **Rationale**: Directly satisfies FR-007/FR-019/SC-002 and ТЗ §7/§9.\n- **Alternatives considered**:\n  - Fail whole refresh if one source fails: rejected (partial success is more useful).\n  - Background-only refresh: deferred; manual refresh endpoint is sufficient for MVP and testable.\n\n## Decision 4: News prompt injection (feature 003 slot)\n\n- **Decision**: Extend `build_reply_messages(...)` with an optional `news=` argument and format a `Новости (реальные, из RSS):` block. When no news are available, keep the existing empty reserved news slot. News block is inserted only in the news slot position (after stories slot, before recent history) and never merged with stories.\n- **Rationale**: Satisfies FR-005/FR-006/SC-006 and preserves feature 003 contract (\"reserved news slot\"). Backward compatible default keeps existing tests stable.\n- **Alternatives considered**:\n  - Put news into memory facts: rejected (violates separation and prompt-layer contract).\n  - Add news as plain user text: rejected (weak separation/traceability).\n\n## Decision 5: Style profile and audit model\n\n- **Decision**: Add `StyleProfile` (one per character) holding current values and corridor bounds for 5 parameters: `initiative`, `verbosity` (response length), `formality`, `humor`, `topic_focus` (topic importance). Add `StyleChangeEvent` audit rows with timestamp, trigger (`feedback_positive`, `feedback_negative`, `explicit_request`, `reset`, `system_rule`), reason, parameter name, old/new values, optional message_id/request_text. Store defaults so reset is deterministic.\n- **Rationale**: Satisfies FR-009..FR-016 and ТЗ §8. Explicit audit rows make \"what changed and why\" reviewable.\n- **Alternatives considered**:\n  - Store only current values: rejected (no history/audit).\n  - Encode history in JSON blob: rejected (harder to query/review/test).\n\n## Decision 6: Style adaptation bounds and B_i/s_i/h_i rule\n\n- **Decision**: Enforce corridor clamp for every style parameter update. `B_i` is never modified by style adaptation code. `s_i`/`h_i` adjustments are allowed only through explicit bounded fields in `StyleProfile` (per-axis min/max/current override or delta), applied as an overlay when building mood traits for evaluation/prompting; defaults come from character profile. Reset restores style values and any `s_i`/`h_i` overrides to defaults.\n- **Rationale**: Directly satisfies FR-011/FR-012/SC-003 and ТЗ §8. Overlay avoids mutating immutable baseline identity (`B_i`) and keeps reset safe.\n- **Alternatives considered**:\n  - Mutate `CharacterProfile.s_i/h_i` in place: rejected as risky (harder to audit/reset, can blur baseline ownership).\n  - Disallow s_i/h_i changes entirely: rejected because ТЗ/feature text explicitly allows them within limits.\n\n## Decision 7: Feedback and explicit-request handling\n\n- **Decision**: Provide explicit API actions: `POST /api/style/feedback` (message_id, value `up|down`) and `POST /api/style/requests` (text). Both routes call `StyleService` which computes bounded deltas, persists profile + audit event(s), and returns updated profile. Explicit request parsing uses deterministic keyword/rule mapping for the five supported parameters (Russian phrases like \"короче\", \"подробнее\", \"более формально\", \"шути чаще/меньше\", \"задавай больше вопросов\") and records a no-op/limit reason when corridor blocks change.\n- **Rationale**: Testable, auditable, no LLM dependency for adaptation itself (keeps chat reliable). Satisfies FR-010/FR-013/SC-003/SC-004.\n- **Alternatives considered**:\n  - LLM-based style-intent extraction: rejected for MVP (adds external dependency/failure mode to adaptation path).\n  - Only implicit chat detection: rejected because explicit, testable API is required by feature scope.\n\n## Decision 8: Style prompt injection\n\n- **Decision**: Add a dedicated `Стиль общения (адаптация):` system block to prompt builder, after memory and before story/news slots (or after mood/memory; final order documented in code/docs). Block includes current parameter values and short behavior instructions; it does not contain B_i/s_i/h_i raw internals except as behavior effects already applied. Builder keeps block stable even when defaults are active.\n- **Rationale**: Satisfies FR-017 and \"style goes into prompt slot/block\" requirement. Separate block preserves layer separation and auditability.\n- **Alternatives considered**:\n  - Mix style into persona text: rejected (persona is stable identity; style is adaptive).\n  - Only store style without prompt injection: rejected (would not affect replies).\n\n## Decision 9: API surface and frontend contract\n\n- **Decision**: Add routers:\n  - `GET /api/news` (cached items), `POST /api/news/refresh`, `GET /api/news/sources`, `POST /api/news/sources`, `PATCH /api/news/sources/{id}`, `DELETE /api/news/sources/{id}`.\n  - `GET /api/style` (current profile), `GET /api/style/history`, `POST /api/style/feedback`, `POST /api/style/requests`, `POST /api/style/reset`.\n  Expose Pydantic schemas for frontend typing. UI rendering remains out of scope (feature 007), but contracts align with Diary mockups (NewsCard/NewsTab, Style sliders/change log/reset, feedback controls).\n- **Rationale**: Satisfies FR-008/FR-016 and user request for frontend-accessible data. Keeps RSS source management close to news domain.\n- **Alternatives considered**:\n  - Put everything under `/api/settings`: rejected because news/style have domain behavior beyond static settings.\n  - No source CRUD (env only): rejected by FR-001.\n\n## Decision 10: Design alignment (Diary)\n\n- **Decision**: Preserve Diary design contracts in data shapes and states: news items always carry source+published_at+original link (NewsCard); style exposes 5 parameters with corridor bounds and change log rows (`what changed`, `why`, signed delta); feedback is per-message up/down; errors are non-blocking and retryable. UI text remains Russian.\n- **Rationale**: User requested plan to account for `design/` style and structure; design/STYLEGUIDE defines NewsCard/FeedbackControl/Slider/ChangeLogRow/Settings patterns.\n- **Alternatives considered**:\n  - Ignore design until UI feature: rejected because API/data shapes would drift from mockup needs.\n\n## Decision 11: Testing strategy\n\n- **Decision**: Add unit tests for news normalization/dedupe/failure isolation, style corridor clamps/B_i immutability/reset/audit, and prompt builder news+style blocks. Add integration tests for news endpoints/refresh failure safety, style feedback/request/reset/history persistence, and chat prompt inclusion / chat-not-broken-on-RSS-failure.\n- **Rationale**: Constitution Principle III requires failure-scenario tests for external integrations (RSS/LLM context) and quality gates.\n- **Alternatives considered**:\n  - Only integration tests: rejected (slower, weaker formula/rule coverage).\nMD\n"
}
```

(no output)

---

## Assistant

_Thinking:_

**Considering implementation details**

I need to make sure the plan acknowledges that the s_i/h_i overlay decision might need a DECISIONS.md entry during implementation, since it involves emotion/profile semantics. But I shouldn't add it as a "decision taken by me" without confirming with the user, especially since it could be a controversial point. The user already specified the constraint, so the decision is made. How it's stored is more of an implementation choice, and I’ll document it in the research as the chosen approach.**Considering prompt structure changes**

There's a potential conflict: the prompt builder currently has exactly 2 reserved slots (stories, news) per feature 003. Adding a style block would expand the prompt structure. This is compatible with feature 003, which said "without redefining the existing layers," but adding a style block is technically a new layer. The user did explicitly ask for style in the prompt slots, so I’ll document that. Now, I’ll move on to writing the data-model.md, keeping it concrete and aligned with the existing code style.**Considering implementation details**

I need to make sure the plan acknowledges that the s_i/h_i overlay decision might need a DECISIONS.md entry during implementation, since it involves emotion/profile semantics. But I shouldn't add it as a "decision taken by me" without confirming with the user, especially since it could be a controversial point. The user already specified the constraint, so the decision is made. How it's stored is more of an implementation choice, and I’ll document it in the research as the chosen approach.**Considering prompt structure changes**

There's a potential conflict: the prompt builder currently has exactly 2 reserved slots (stories, news) per feature 003. Adding a style block would expand the prompt structure. This is compatible with feature 003, which said "without redefining the existing layers," but adding a style block is technically a new layer. The user did explicitly ask for style in the prompt slots, so I’ll document that. Now, I’ll move on to writing the data-model.md, keeping it concrete and aligned with the existing code style.

**Tool: shell**

**Input:**
```json
{
  "command": "cat > /home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6/specs/005-rss-news-style-adaptation/data-model.md << 'MD'\n# Data Model: RSS News and Style Adaptation\n\n## Overview\n\nFeature 005 adds real-news ingestion/cache and bounded style adaptation. It reuses existing entities:\n- `CharacterProfile` (location `city/country`, baseline/sensitivity/half-life identity)\n- `Message` (feedback target; chat remains source of truth)\n- `StoryEvent` (fictional timeline; must remain separate from news)\n- prompt assembly contract from feature 003 (`build_reply_messages` blocks/slots)\n\nNo existing table is redefined. New tables are additive.\n\n## Entity: NewsSource\n\nPurpose: configured real-news feed for the character's city/country.\n\n| Field | Type | Required | Notes |\n|---|---|---|---|\n| `id` | string (UUID) | yes | PK |\n| `character_id` | string | yes | FK to `character_profiles.id`, indexed |\n| `name` | string | yes | Human-readable source name (e.g. \"Клопс\") |\n| `feed_url` | string | yes | RSS/Atom URL (https) |\n| `scope` | string | yes | `city` or `country` (matches character location scope) |\n| `enabled` | bool | yes | default true |\n| `last_fetched_at` | datetime(tz) | no | Last refresh attempt time |\n| `last_success_at` | datetime(tz) | no | Last successful fetch/parse time |\n| `last_error` | text | no | User-safe error summary (no secrets) |\n| `created_at` | datetime(tz) | yes | |\n| `updated_at` | datetime(tz) | yes | |\n\nValidation rules:\n- `feed_url` must be non-empty and use http/https scheme.\n- `scope` in allowed set.\n- Unique per character+feed_url (or character+name+feed_url) to avoid accidental duplicates.\n\nState:\n- `enabled=true/false`.\n- fetch status is derived from timestamps/error (`never_fetched`, `ok`, `error`).\n\n## Entity: NewsItem\n\nPurpose: normalized cached real-news item.\n\n| Field | Type | Required | Notes |\n|---|---|---|---|\n| `id` | string (UUID) | yes | PK |\n| `source_id` | string | yes | FK to `news_sources.id`, indexed |\n| `character_id` | string | yes | FK to `character_profiles.id`, indexed |\n| `external_id` | string | no | GUID/id from feed when present |\n| `title` | string | yes | Normalized title |\n| `summary` | text | no | Normalized plain-text summary/description |\n| `original_url` | string | yes | Direct link to original source |\n| `published_at` | datetime(tz) | no | Source publication time |\n| `fetched_at` | datetime(tz) | yes | When item was fetched |\n| `content_hash` | string | yes | Hash for dedupe/fallback identity |\n| `created_at` | datetime(tz) | yes | |\n\nValidation rules:\n- `original_url` required and valid http/https URL; items without link are not stored as discussable news.\n- `title` non-empty after normalization.\n- Dedupe uniqueness: (`source_id`, `original_url`) and/or (`source_id`, `content_hash`).\n\nRelationships:\n- `NewsSource 1 -> many NewsItem`.\n\nSeparation invariant:\n- `NewsItem` has no `is_fiction` story semantics and is never written/read by story services.\n- Stories remain only in `StoryEvent`.\n\n## Entity: StyleProfile\n\nPurpose: current adaptive communication style for one character.\n\n| Field | Type | Required | Notes |\n|---|---|---|---|\n| `id` | string (UUID) | yes | PK |\n| `character_id` | string | yes | FK to `character_profiles.id`, unique/indexed |\n| `initiative` | int/float | yes | Current value (corridor-bounded) |\n| `verbosity` | int/float | yes | Response length |\n| `formality` | int/float | yes | |\n| `humor` | int/float | yes | |\n| `topic_focus` | int/float | yes | Topic importance |\n| `initiative_min/max` | int/float | yes | Corridor bounds |\n| `verbosity_min/max` | int/float | yes | |\n| `formality_min/max` | int/float | yes | |\n| `humor_min/max` | int/float | yes | |\n| `topic_focus_min/max` | int/float | yes | |\n| `sensitivity_overrides` | JSON | no | Optional per-axis s_i adjustments, bounded; null/empty = defaults |\n| `half_life_overrides` | JSON | no | Optional per-axis h_i adjustments, bounded; hours |\n| `sensitivity_min/max` | JSON | no | Allowed bounds for s_i adjustments |\n| `half_life_min/max` | JSON | no | Allowed bounds for h_i adjustments |\n| `created_at` | datetime(tz) | yes | |\n| `updated_at` | datetime(tz) | yes | |\n\nValidation/invariants:\n- For every style parameter: `min <= current <= max`.\n- Reset returns current values to defaults and clears s_i/h_i overrides.\n- `B_i` is not stored here and not mutated by adaptation.\n- s_i/h_i overrides may be applied only within configured limits.\n\n## Entity: StyleChangeEvent\n\nPurpose: auditable history of style adaptation.\n\n| Field | Type | Required | Notes |\n|---|---|---|---|\n| `id` | string (UUID) | yes | PK |\n| `character_id` | string | yes | FK/index |\n| `created_at` | datetime(tz) | yes | Event time |\n| `trigger` | string | yes | `feedback_positive`, `feedback_negative`, `explicit_request`, `reset`, `system_rule` |\n| `reason` | text | yes | Human-readable reason / request text summary |\n| `message_id` | string | no | FK-like ref to `messages.id` for feedback |\n| `parameter` | string | yes | `initiative`/`verbosity`/`formality`/`humor`/`topic_focus`/`s_i.*`/`h_i.*`/`*` (reset) |\n| `old_value` | JSON/text | no | Previous value |\n| `new_value` | JSON/text | no | New value |\n| `applied` | bool | yes | false when blocked by corridor/invalid request |\n| `meta` | JSON | no | Optional structured details (delta, corridor, request idempotency key) |\n\nValidation rules:\n- Every applied adaptation creates a row.\n- Blocked/no-op requests may create a row with `applied=false` and reason (recommended for transparency) or be rejected with explicit error; API contract defines behavior.\n- History ordered newest-first for UI review.\n\n## Entity: ResponseFeedback (logical)\n\nPurpose: user reaction to a character message.\n\n| Field | Type | Required | Notes |\n|---|---|---|---|\n| `message_id` | string | yes | Target character message |\n| `value` | enum | yes | `up` or `down` |\n| `created_at` | datetime(tz) | yes | |\n| `idempotency` | string | no | Optional key to avoid double-apply on retries |\n\nPersistence note:\n- Can be represented as `StyleChangeEvent` trigger metadata for MVP; a dedicated table is optional if needed later. Contract still exposes feedback action.\n\n## Prompt Context Mapping\n\n| Prompt block | Source | Notes |\n|---|---|---|\n| Persona | `CharacterProfile.system_prompt` (canonical, feature 003) | Unchanged |\n| Current mood | `mood_states` / `MoodService` | Unchanged |\n| Memory | `MemoryFact` + summary (feature 003) | Unchanged |\n| Stories slot | `StoryEvent` via `StoryService` (feature 004) | Fiction only, unchanged |\n| Style block (new) | `StyleProfile` | Bounded adaptive behavior; no B_i mutation |\n| News slot | `NewsItem` from enabled `NewsSource`s | Real news only, links retained |\n\n## State Transitions\n\n### News refresh\n`idle` -> `fetching(source)` -> `ok|error` per source.\n- On success: update source timestamps, upsert normalized items.\n- On error: keep existing items, set `last_error`, do not affect chat.\n\n### Style feedback/request\n`current profile` -> `compute delta` -> `clamp by corridor` -> `persist profile + event`.\n- If already at bound: no value change; record explicit no-op/rejected outcome.\n\n### Reset\n`adapted profile` -> `defaults restored` -> `reset event recorded`.\n\n## Migration/Compatibility Notes\n\n- Additive tables only; existing feature 001-004 flows remain intact.\n- `build_reply_messages` gains optional args; defaults preserve old behavior.\n- Existing tests that don't pass news/style remain valid.\nMD\n"
}
```

(no output)

---

## Assistant

_Thinking:_

**Creating contract files**

Okay, I need to create a `contracts/` directory and write the files. The contract should be practical, so I’m thinking of either one OpenAPI-like markdown file or separate ones. A single `contracts/api.md` could work, or I could split it by domain. I’ll go with `contracts/news-api.md`, `contracts/style-api.md`, and maybe `contracts/prompt-context.md`. I’m not sure if I need an OpenAPI YAML file, though. The skill just says to document the contract format for a web service, so endpoints should be fine.**Writing the contracts**

Alright, I’m just going to write the contracts now. I’ll start with the files I’ve decided on, like `contracts/news-api.md` and `contracts/style-api.md`. I’ll keep them simple and clear, focusing on the endpoints for the web service. I’m not overcomplicating it with extra details like OpenAPI YAML for now. I think this will work well for the project type. Let’s get these written!**Creating contract files**

Okay, I need to create a `contracts/` directory and write the files. The contract should be practical, so I’m thinking of either one OpenAPI-like markdown file or separate ones. A single `contracts/api.md` could work, or I could split it by domain. I’ll go with `contracts/news-api.md`, `contracts/style-api.md`, and maybe `contracts/prompt-context.md`. I’m not sure if I need an OpenAPI YAML file, though. The skill just says to document the contract format for a web service, so endpoints should be fine.**Writing the contracts**

Alright, I’m just going to write the contracts now. I’ll start with the files I’ve decided on, like `contracts/news-api.md` and `contracts/style-api.md`. I’ll keep them simple and clear, focusing on the endpoints for the web service. I’m not overcomplicating it with extra details like OpenAPI YAML for now. I think this will work well for the project type. Let’s get these written!

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6 && mkdir -p specs/005-rss-news-style-adaptation/contracts"
}
```

(no output)

---

## Assistant

**Tool: shell**

**Input:**
```json
{
  "command": "cat > /home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6/specs/005-rss-news-style-adaptation/contracts/news-api.md << 'MD'\n# Contract: News API\n\nBase: `/api/news`\n\n## GET /api/news\n\nReturns cached real news items (never fictional stories).\n\nQuery params:\n- `limit` (int, default 20, max 100)\n- `character_id` (optional, default character)\n\nResponse `200`:\n```json\n{\n  \"items\": [\n    {\n      \"id\": \"uuid\",\n      \"source_id\": \"uuid\",\n      \"source_name\": \"Клопс\",\n      \"title\": \"...\",\n      \"summary\": \"...\",\n      \"original_url\": \"https://...\",\n      \"published_at\": \"2026-12-10T10:00:00Z\",\n      \"fetched_at\": \"2026-12-10T10:05:00Z\",\n      \"scope\": \"city\"\n    }\n  ]\n}\n```\n\nErrors:\n- `500` internal only for unexpected failures; normal RSS outages do not break this endpoint (returns cached items).\n\n## POST /api/news/refresh\n\nFetches enabled sources, normalizes/dedupes items, updates per-source status.\n\nRequest: empty body or `{ \"source_id\": \"optional-uuid\" }`\n\nResponse `200`:\n```json\n{\n  \"refreshed_sources\": 2,\n  \"new_items\": 3,\n  \"items_total\": 12,\n  \"sources\": [\n    {\n      \"id\": \"uuid\",\n      \"name\": \"Клопс\",\n      \"status\": \"ok\",\n      \"last_fetched_at\": \"...\",\n      \"last_success_at\": \"...\",\n      \"last_error\": null\n    }\n  ]\n}\n```\n\nFailure behavior:\n- Per-source fetch/parse failure returns `status\":\"error\"` for that source, keeps cached items.\n- Endpoint still returns `200` with error details when at least the refresh attempt completed; `502/504` not used for upstream RSS. Unexpected internal errors use standard error schema.\n\n## GET /api/news/sources\n\nLists configured RSS sources.\n\nResponse `200`:\n```json\n{\n  \"items\": [\n    {\n      \"id\": \"uuid\",\n      \"character_id\": \"default\",\n      \"name\": \"Клопс\",\n      \"feed_url\": \"https://example.com/rss.xml\",\n      \"scope\": \"city\",\n      \"enabled\": true,\n      \"last_fetched_at\": null,\n      \"last_success_at\": null,\n      \"last_error\": null\n    }\n  ]\n}\n```\n\n## POST /api/news/sources\n\nCreates a source.\n\nRequest:\n```json\n{\n  \"name\": \"Клопс\",\n  \"feed_url\": \"https://example.com/rss.xml\",\n  \"scope\": \"city\",\n  \"enabled\": true\n}\n```\n\nResponse `201`: created source object.\n\nValidation errors `422`: missing/invalid URL, invalid scope.\n\n## PATCH /api/news/sources/{source_id}\n\nUpdates name/feed_url/scope/enabled.\n\nResponse `200`: updated source.\n`404`: unknown source.\n\n## DELETE /api/news/sources/{source_id}\n\nDeletes source configuration. Cached items may be cascade-deleted (implementation choice) or retained; contract requires they no longer appear as active-source items unless explicitly requested. Preferred: delete source and its cached items.\n\nResponse `204`.\n\n## Separation rule\n\nNo response from `/api/news/*` includes fictional story fields (`is_fiction`, story content) and no story endpoint includes news items.\nMD\n"
}
```

(no output)

_Thinking:_



---

## Assistant

**Tool: shell**

**Input:**
```json
{
  "command": "cat > /home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6/specs/005-rss-news-style-adaptation/contracts/style-api.md << 'MD'\n# Contract: Style Adaptation API\n\nBase: `/api/style`\n\n## GET /api/style\n\nReturns current style profile (effective values + corridors).\n\nResponse `200`:\n```json\n{\n  \"character_id\": \"default\",\n  \"parameters\": {\n    \"initiative\": { \"value\": 55, \"min\": 20, \"max\": 90, \"default\": 50 },\n    \"verbosity\": { \"value\": 45, \"min\": 20, \"max\": 90, \"default\": 50 },\n    \"formality\": { \"value\": 35, \"min\": 10, \"max\": 80, \"default\": 30 },\n    \"humor\": { \"value\": 60, \"min\": 10, \"max\": 90, \"default\": 50 },\n    \"topic_focus\": { \"value\": 50, \"min\": 20, \"max\": 90, \"default\": 50 }\n  },\n  \"sensitivity_overrides\": {},\n  \"half_life_overrides\": {},\n  \"updated_at\": \"2026-12-10T12:00:00Z\"\n}\n```\n\nNotes:\n- `B_i` is not exposed as mutable here and is never changed by this API.\n- `s_i/h_i` overrides are exposed for transparency; empty means profile defaults apply.\n\n## GET /api/style/history\n\nReturns auditable style change history (newest first).\n\nQuery params:\n- `limit` (int, default 50, max 200)\n- `offset` (int, default 0)\n\nResponse `200`:\n```json\n{\n  \"items\": [\n    {\n      \"id\": \"uuid\",\n      \"created_at\": \"2026-12-10T12:00:00Z\",\n      \"trigger\": \"feedback_positive\",\n      \"reason\": \"Положительная оценка ответа\",\n      \"message_id\": \"uuid\",\n      \"parameter\": \"humor\",\n      \"old_value\": 50,\n      \"new_value\": 55,\n      \"applied\": true\n    }\n  ],\n  \"total\": 1\n}\n```\n\n## POST /api/style/feedback\n\nRecords thumbs up/down for a character response and applies bounded style adaptation.\n\nRequest:\n```json\n{\n  \"message_id\": \"uuid\",\n  \"value\": \"up\"\n}\n```\n\n`value`: `\"up\"` | `\"down\"`.\n\nResponse `200`:\n```json\n{\n  \"accepted\": true,\n  \"message_id\": \"uuid\",\n  \"value\": \"up\",\n  \"applied_changes\": [\n    {\n      \"parameter\": \"initiative\",\n      \"old_value\": 50,\n      \"new_value\": 55,\n      \"reason\": \"Положительная оценка ответа\"\n    }\n  ],\n  \"profile\": { \"...\": \"same shape as GET /api/style\" }\n}\n```\n\nErrors:\n- `404` message not found / not a character response.\n- `422` invalid value.\n\nIdempotency/repeat:\n- Repeated feedback on same message creates a new auditable event (per spec edge case) but service must not corrupt profile; implementation may treat as no-op delta with `applied=false` for identical duplicate within a short guard window. Behavior must be documented in tests.\n\n## POST /api/style/requests\n\nApplies an explicit user style request.\n\nRequest:\n```json\n{\n  \"text\": \"Пожалуйста, отвечай короче и без шуток\"\n}\n```\n\nResponse `200`:\n```json\n{\n  \"accepted\": true,\n  \"request_text\": \"Пожалуйста, отвечай короче и без шуток\",\n  \"applied_changes\": [\n    { \"parameter\": \"verbosity\", \"old_value\": 50, \"new_value\": 40, \"reason\": \"Явная просьба пользователя: отвечай короче\" },\n    { \"parameter\": \"humor\", \"old_value\": 55, \"new_value\": 45, \"reason\": \"Явная просьба пользователя: без шуток\" }\n  ],\n  \"profile\": { \"...\": \"same shape as GET /api/style\" }\n}\n```\n\nNotes:\n- Only supported parameters change.\n- Unsupported/ambiguous requests return `200` with `applied_changes=[]` and an auditable no-op event or `422` with clear message; preferred MVP: `200` + no-op audit for transparency.\n\n## POST /api/style/reset\n\nResets adaptation to defaults in one action.\n\nRequest: empty body.\n\nResponse `200`:\n```json\n{\n  \"reset\": true,\n  \"profile\": { \"...defaults...\" },\n  \"event\": {\n    \"trigger\": \"reset\",\n    \"reason\": \"Сброс адаптации пользователем\",\n    \"applied\": true\n  }\n}\n```\n\nEffects:\n- Style parameters return to defaults.\n- `s_i/h_i` overrides return to defaults (empty).\n- `B_i` unchanged.\n- Reset is recorded in history.\nMD\n"
}
```

(no output)

---

## Assistant

_Thinking:_

**Considering prompt context**

I think I should add a small contract for the prompt context block since the feature touches prompt assembly. It seems like it would be useful for planning, but I want to keep it short and to the point. I’m not sure if I should go into too much detail, though. Maybe just a quick note to clarify the context would be enough. I’ll keep it simple and make sure it’s clear.**Considering prompt context**

I think I should add a small contract for the prompt context block since the feature touches prompt assembly. It seems like it would be useful for planning, but I want to keep it short and to the point. I’m not sure if I should go into too much detail, though. Maybe just a quick note to clarify the context would be enough. I’ll keep it simple and make sure it’s clear.

**Tool: shell**

**Input:**
```json
{
  "command": "cat > /home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6/specs/005-rss-news-style-adaptation/contracts/prompt-context.md << 'MD'\n# Contract: Prompt Context (Feature 005 additions)\n\n## Builder signature (additive)\n\n`build_reply_messages(...)` adds optional args:\n- `news: Sequence[object] | object | None = None` (real news items; existing reserved slot becomes populated)\n- `style: Mapping[str, object] | object | None = None` (current style profile)\n\nExisting callers remain valid (defaults keep previous behavior).\n\n## Block order\n\n1. System: persona (stable traits)\n2. System: current mood\n3. System: memory (facts + summary)\n4. System: style adaptation block (new, stable)\n5. System: stories slot (fiction only, feature 004)\n6. System: news slot (real RSS news only, feature 005)\n7. Recent completed non-system messages (bounded window)\n8. Current user message\n\n## News block format\n\nWhen items exist:\n```text\nНовости (реальные, из RSS):\n- [источник] YYYY-MM-DD HH:MM | Заголовок — краткое описание (ссылка: https://...)\nИнструкция: это реальные новости. Можно обсуждать их или упомянуть уместно; не выдавать за вымышленные истории персонажа.\n```\n\nWhen empty: keep existing reserved empty block (`Новости (слот, feature 005):\\n(пока нет)`).\n\n## Style block format\n\n```text\nСтиль общения (адаптация):\n- инициатива: 55/100 (коридор 20..90)\n- длина ответов: 45/100 (коридор 20..90)\n- формальность: 35/100 (коридор 10..80)\n- юмор: 60/100 (коридор 10..90)\n- важность тем: 50/100 (коридор 20..90)\nИнструкция: соблюдай эти параметры в ответе, но не ломай базовую личность персонажа.\n```\n\n## Invariants\n\n- News never includes `StoryEvent` fiction.\n- Stories never include RSS news.\n- Style block reflects active profile (including reset defaults).\n- No secrets (RSS credentials/API keys) in prompt blocks.\nMD\n"
}
```

(no output)

---

## Assistant

_Thinking:_

**Planning the quickstart guide**

Okay, so the quickstart.md should focus on validation and running tests, not on implementation details. It needs to explain how to test once everything is set up, and also mention the current state. I'll make sure to include prerequisites, commands, and scenarios that map to the spec/SC. I also need to keep in mind that the backend/frontend might not have all dependencies installed in every environment, so I’ll provide the necessary commands. Alright, time to write it!**Planning the quickstart guide**

Okay, so the quickstart.md should focus on validation and running tests, not on implementation details. It needs to explain how to test once everything is set up, and also mention the current state. I'll make sure to include prerequisites, commands, and scenarios that map to the spec/SC. I also need to keep in mind that the backend/frontend might not have all dependencies installed in every environment, so I’ll provide the necessary commands. Alright, time to write it!

**Tool: shell**

**Input:**
```json
{
  "command": "cat > /home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6/specs/005-rss-news-style-adaptation/quickstart.md << 'MD'\n# Quickstart / Validation: RSS News and Style Adaptation\n\n## Purpose\n\nValidate feature 005 end-to-end: real RSS news (separate from fiction), RSS failure safety, style adaptation with corridors/audit/reset, and prompt-context injection.\n\n## Prerequisites\n\n- Python 3.14 + `uv` available.\n- Repo dependencies installed for `backend/`.\n- `.env` configured with a working LLM key for live chat checks (RSS/style API checks do not require LLM).\n- At least one reachable RSS/Atom feed URL for a positive news test; an invalid URL for failure test.\n\n## Setup\n\n```bash\ncd backend\nuv sync\ncp ../.env.example ../.env  # if needed; set real values locally, never commit secrets\nuv run uvicorn app.main:app --reload\n```\n\nOptional frontend (for manual UI-adjacent checks):\n```bash\ncd frontend\nnpm install\nnpm run dev\n```\n\n## Automated validation\n\nRun from `backend/`:\n\n```bash\nuv run pytest -q\nuv run ruff check .\nuv run ruff format . --check\nuv run mypy app\n```\n\nFeature-focused tests (expected after implementation):\n```bash\nuv run pytest -q tests/unit/test_news_service.py tests/unit/test_style_service.py tests/unit/test_prompt_builder.py\nuv run pytest -q tests/integration/test_news_api.py tests/integration/test_news_failure_safe.py tests/integration/test_style_api.py tests/integration/test_chat_news_style_prompt.py\n```\n\n## Manual scenario 1: configure source and fetch real news (US1 / FR-001..003, FR-008)\n\n1. Create source:\n   ```bash\n   curl -sS -X POST http://127.0.0.1:8000/api/news/sources \\\n     -H 'Content-Type: application/json' \\\n     -d '{\"name\":\"Клопс\",\"feed_url\":\"<REAL_RSS_URL>\",\"scope\":\"city\",\"enabled\":true}'\n   ```\n2. Refresh:\n   ```bash\n   curl -sS -X POST http://127.0.0.1:8000/api/news/refresh\n   ```\n3. List news:\n   ```bash\n   curl -sS http://127.0.0.1:8000/api/news\n   ```\n\nExpected:\n- Items include `title`, `original_url`, source metadata, timestamps when available.\n- Every item has a direct original link.\n- No fictional story fields/items appear.\n\n## Manual scenario 2: character discusses news (US1 / FR-005, FR-006, SC-001)\n\n1. Send a chat message asking about local news (e.g. \"Что нового в городе?\").\n2. Observe response.\n\nExpected:\n- Character can reference a stored real news item.\n- Response context uses news slot (verifiable by tests/log-safe debug hooks), not story slot.\n- News is not presented as character fiction.\n\n## Manual scenario 3: RSS failure does not break chat (US1 edge / FR-007, SC-002)\n\n1. Add an invalid/unreachable source or temporarily break URL.\n2. Call `POST /api/news/refresh`.\n3. Send a normal chat message.\n\nExpected:\n- Refresh reports per-source error; previously cached news remain available via `GET /api/news`.\n- Chat still accepts message and produces normal reply/error handling per feature 001; no crash/data loss.\n\n## Manual scenario 4: style feedback and explicit request (US2 / FR-009..013)\n\n1. Send a chat message and capture character `reply_message_id`.\n2. Submit feedback:\n   ```bash\n   curl -sS -X POST http://127.0.0.1:8000/api/style/feedback \\\n     -H 'Content-Type: application/json' \\\n     -d '{\"message_id\":\"<REPLY_MESSAGE_ID>\",\"value\":\"up\"}'\n   ```\n3. Submit explicit request:\n   ```bash\n   curl -sS -X POST http://127.0.0.1:8000/api/style/requests \\\n     -H 'Content-Type: application/json' \\\n     -d '{\"text\":\"Пожалуйста, отвечай короче и без шуток\"}'\n   ```\n4. Read profile/history:\n   ```bash\n   curl -sS http://127.0.0.1:8000/api/style\n   curl -sS http://127.0.0.1:8000/api/style/history\n   ```\n\nExpected:\n- Parameters change only within corridors.\n- Each applied change has history entry with what changed and why.\n- `B_i` is unchanged; any `s_i/h_i` adjustment (if used) stays within limits.\n\n## Manual scenario 5: persistence and one-action reset (US3 / FR-014..016, SC-004, SC-005)\n\n1. Restart backend process.\n2. `GET /api/style` and `GET /api/style/history`.\n\nExpected:\n- Style values and history persist.\n\n3. Reset:\n   ```bash\n   curl -sS -X POST http://127.0.0.1:8000/api/style/reset\n   ```\n\nExpected:\n- One action restores defaults.\n- Reset event recorded in history.\n- Next reply reflects default style.\n\n## Design/structure alignment checks\n\n- News data shape supports Diary `NewsCard`: source name, title, summary, published date, original link.\n- Style data supports Diary `Slider` + `ChangeLogRow`: current value, min/max/default corridor, signed delta/history reason.\n- Feedback supports `FeedbackControl` (up/down per message).\n- News/fiction separation visible: stories remain under `/api/stories`, news under `/api/news`.\n\n## Safety checks\n\n- No secrets in logs/responses (`openai_api_key`, `evaluator_api_key`, feed auth headers if any).\n- RSS errors do not break chat or lose messages (feature 001 guarantee).\n- Style adaptation does not mutate `B_i`.\nMD\n"
}
```

(no output)

---

## Assistant

_Thinking:_

**Filling out plan.md**

Okay, I need to follow the template structure and make sure to include the Constitution Check gates. The template says to use absolute paths for filesystem operations, but project-relative paths for documentation references. I also need to consider the design style and structure from the user instructions. The Technical Context needs to be clear, no "NEEDS CLARIFICATION" here. Oh, and I should probably run the "update-agent-context" script if it exists, though the skill didn’t mention it explicitly. Let me double-check that.**Crafting plan.md**

Okay, the setup script has been run, but I should check for `.specify/scripts/bash/update-agent-context.sh` just in case. It's harmless and often expected, so I’ll run it if it’s there, but I don’t want to overcomplicate things. I also need to make sure the Constitution Check is evaluated before and after design, as the template says. I’ll write the plan.md fully, noting the style/design considerations explicitly. The Russian phrase about project structure might be ambiguous, but I’ll interpret it generously and mention both the design style and project structure. Let’s get started!**Filling out plan.md**

Okay, I need to follow the template structure and make sure to include the Constitution Check gates. The template says to use absolute paths for filesystem operations, but project-relative paths for documentation references. I also need to consider the design style and structure from the user instructions. The Technical Context needs to be clear, no "NEEDS CLARIFICATION" here. Oh, and I should probably run the "update-agent-context" script if it exists, though the skill didn’t mention it explicitly. Let me double-check that.**Crafting plan.md**

Okay, the setup script has been run, but I should check for `.specify/scripts/bash/update-agent-context.sh` just in case. It's harmless and often expected, so I’ll run it if it’s there, but I don’t want to overcomplicate things. I also need to make sure the Constitution Check is evaluated before and after design, as the template says. I’ll write the plan.md fully, noting the style/design considerations explicitly. The Russian phrase about project structure might be ambiguous, but I’ll interpret it generously and mention both the design style and project structure. Let’s get started!

**Tool: shell**

**Input:**
```json
{
  "command": "cat > /home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6/specs/005-rss-news-style-adaptation/plan.md << 'MD'\n# Implementation Plan: RSS News and Style Adaptation\n\n**Branch**: `005-rss-news-style-adaptation` | **Date**: 2026-12-11 | **Spec**: `specs/005-rss-news-style-adaptation/spec.md`\n**Input**: Feature specification from `specs/005-rss-news-style-adaptation/spec.md`\n\n## Summary\n\nImplement feature 005 (ТЗ §7-8): real RSS news for the character's city/country and bounded style adaptation. Technical approach: add `NewsSource`/`NewsItem` models and a `NewsService` (httpx fetch + feedparser normalization, per-source fail-safe refresh, dedupe by URL/hash), add `StyleProfile`/`StyleChangeEvent` models and a `StyleService` (feedback/explicit-request/reset, corridor clamps, auditable history, B_i immutable, optional bounded s_i/h_i overrides), expose news/style API routers, and extend prompt assembly/chat orchestration to inject a stable style block and real-news slot without mixing news with fictional stories. Design alignment follows Diary handoff (`design/STYLEGUIDE.md`, `design/tokens.css`, `design/mockups/`) for data shapes/states (NewsCard, FeedbackControl, Slider, ChangeLogRow).\n\n## Technical Context\n\n**Language/Version**: Python 3.14 (backend), TypeScript 5.x + Vue 3 (frontend contracts/types alignment only where needed)  \n**Primary Dependencies**: FastAPI, Uvicorn, Pydantic/Settings, SQLAlchemy 2 (async) + aiosqlite, httpx, feedparser, openai SDK (existing), pytest/pytest-asyncio/respx/ruff/mypy  \n**Storage**: Single SQLite file (`DATABASE_URL`, default `sqlite+aiosqlite:///./data/app.db`); additive tables for news sources/items and style profile/change events  \n**Testing**: pytest + pytest-asyncio + httpx ASGITransport/AsyncClient + respx for RSS/LLM isolation  \n**Target Platform**: Linux dev/container, Docker Compose deployment; browser frontend (Diary web mockups)  \n**Project Type**: Web application (FastAPI backend + Vue 3 frontend)  \n**Performance Goals**: RSS refresh completes within configured timeout per source (default 8-10s budget); normal chat send/stream unaffected by RSS failures; style updates/history reads < 200ms p95 in local SQLite demo  \n**Constraints**: No secrets in logs/API; RSS failures must not break chat; news never mixed with fiction; B_i immutable; style values only within corridors; preserve feature 001-004 behavior; UI text Russian; follow Diary design contract for exposed states/fields  \n**Scale/Scope**: 1 default character, small number of RSS sources (1-10), cached news list (tens/hundreds), single-user local demo\n\n## Constitution Check\n\n*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*\n\n### Pre-Phase 0 Gate Review\n\n| Principle | Status | Notes |\n|-----------|--------|-------|\n| I. Source Priority and Naivety | PASS | Spec derived from ТЗ §7-8 and user feature input; no contradictions guessed. s_i/h_i shift is explicitly allowed by ТЗ/feature; B_i immutability preserved. Any implementation ambiguity (e.g. request parsing granularity) resolved by documented defaults in research; material unresolved conflicts will be recorded in `DECISIONS.md`. |\n| II. Declared Stack and Replaceable Integrations | PASS | Uses declared stack (FastAPI/SQLAlchemy/SQLite/Pydantic/httpx/feedparser). RSS isolated behind `NewsService`; no LLM-provider-specific logic added. Existing evaluator/LLM abstractions unchanged. |\n| III. Quality Gates | PASS (plan) | Plan includes unit + integration tests, including RSS failure scenarios and chat-not-broken regression. Implementation must pass `uv run pytest`, `ruff check`, `ruff format . --check`, `mypy app` and keep ТЗ §11 scenario intact. |\n| IV. Secrets and Privacy Hygiene | PASS | No feed/API secrets stored in news/style tables; errors/logs must redact secrets; `.env` remains source for keys. |\n| V. Code Clarity and Traceable Changes | PASS | New Python code will use typing/docstrings/English identifiers; user-facing strings remain Russian. Small commits; design assets read selectively. |\n\nGate result: **PASS** (no violations requiring Complexity Tracking).\n\n## Project Structure\n\n### Documentation (this feature)\n\n```text\nspecs/005-rss-news-style-adaptation/\n├── plan.md              # This file\n├── research.md          # Phase 0 output\n├── data-model.md        # Phase 1 output\n├── quickstart.md        # Phase 1 output\n├── contracts/           # Phase 1 output\n│   ├── news-api.md\n│   ├── style-api.md\n│   └── prompt-context.md\n└── tasks.md             # Phase 2 output (/speckit.tasks - NOT created here)\n```\n\n### Source Code (repository root)\n\n```text\nbackend/\n├── app/\n│   ├── api/\n│   │   ├── chat.py                 # existing\n│   │   ├── mood.py                 # existing\n│   │   ├── memory.py               # existing\n│   │   ├── stories.py              # existing\n│   │   ├── news.py                 # NEW: news list/refresh/source config endpoints\n│   │   └── style.py                # NEW: style profile/history/feedback/request/reset\n│   ├── models/\n│   │   ├── news.py                 # NEW: NewsSource, NewsItem\n│   │   ├── style.py                # NEW: StyleProfile, StyleChangeEvent\n│   │   └── ...                     # existing models unchanged\n│   ├── schemas/\n│   │   ├── news.py                 # NEW\n│   │   ├── style.py                # NEW\n│   │   └── ...\n│   ├── services/\n│   │   ├── news_service.py         # NEW: fetch/normalize/dedupe/fail-safe\n│   │   ├── style_service.py        # NEW: corridors/audit/reset/B_i invariant\n│   │   ├── prompt_builder.py       # EXTEND: style block + real news slot\n│   │   └── chat_service.py         # EXTEND: inject news/style context, fail-safe\n│   ├── dependencies.py             # EXTEND: news/style service deps\n│   ├── main.py                     # EXTEND: include routers\n│   └── config.py                   # EXTEND only if RSS limits/timeouts need config\n└── tests/\n    ├── unit/\n    │   ├── test_news_service.py        # NEW\n    │   ├── test_style_service.py       # NEW\n    │   └── test_prompt_builder.py      # EXTEND/ADD cases\n    └── integration/\n        ├── test_news_api.py            # NEW\n        ├── test_news_failure_safe.py   # NEW (RSS failure + chat still works)\n        ├── test_style_api.py           # NEW\n        └── test_chat_news_style_prompt.py # NEW\n\nfrontend/\n└── src/\n    ├── api/                        # EXTEND in UI/feature follow-up as needed (types/contracts ready)\n    ├── types/                      # EXTEND with news/style DTOs when wiring UI\n    └── components/tabs/            # existing placeholders; visual implementation belongs to UI feature\n\ndesign/                             # read-only design contract for this feature\n├── STYLEGUIDE.md                   # NewsCard, FeedbackControl, Slider, ChangeLogRow, SettingsModal\n├── tokens.css                      # Diary tokens (no generated-file edits)\n└── mockups/                        # news/style/settings screen references\n```\n\n**Structure Decision**: Use the existing web-app split (`backend/` + `frontend/`) and current backend layering (`api/`, `models/`, `schemas/`, `services/`). Feature 005 is backend-first (data + API + prompt integration) with frontend-contract alignment; UI rendering stays in UI feature per spec.\n\n## Phase 0: Research Plan & Output\n\nResearch tasks dispatched (completed in `research.md`):\n\n1. RSS storage model (source + cached item) aligned with ТЗ/STRUCTURE and no-mix invariant.\n2. RSS fetch/parse/dedupe strategy (`httpx` + `feedparser`) with per-source failure isolation.\n3. Prompt-builder extension for real news slot and new style block without breaking feature 003/004.\n4. Style adaptation model: 5 parameters, corridors, audit events, reset semantics.\n5. B_i/s_i/h_i rule application (`B_i` immutable; s_i/h_i bounded overlays) and safe reset.\n6. API contract shape for frontend (news list/refresh/source config, style profile/history/feedback/request/reset).\n7. Design alignment mapping from Diary components/states to data contracts.\n\n**Output**: `specs/005-rss-news-style-adaptation/research.md` (all clarifications resolved; no NEEDS CLARIFICATION remaining).\n\n## Phase 1: Design & Contracts\n\n### Data model\n\n- Define `NewsSource`, `NewsItem`, `StyleProfile`, `StyleChangeEvent` (and feedback logical mapping) in `data-model.md`.\n- Preserve separation invariants: `NewsItem` real-news only; `StoryEvent` fiction only.\n- Define style corridor invariants and reset behavior.\n\n### API contracts\n\n- `contracts/news-api.md`: sources CRUD (minimal), news list, refresh, error/status behavior.\n- `contracts/style-api.md`: profile, history, feedback, explicit request, reset.\n- `contracts/prompt-context.md`: prompt block order and format for style/news.\n\n### Quickstart\n\n- `quickstart.md` documents setup, automated tests, manual scenarios for US1-US3, RSS failure safety, and design/structure alignment checks.\n\n### Agent context update\n\nRun:\n\n```bash\n.specify/scripts/bash/update-agent-context.sh opencode\n```\n\nThis updates the agent context file with plan-derived technology references (no manual constitution edits).\n\n### Post-Phase 1 Constitution Re-check\n\n| Principle | Status | Post-design notes |\n|-----------|--------|-------------------|\n| I. Source Priority and Naivety | PASS | Design follows ТЗ §7/§8 and feature spec; no unresolved contradictions. |\n| II. Declared Stack and Replaceable Integrations | PASS | RSS uses feedparser+httpx behind service; no provider lock-in. |\n| III. Quality Gates | PASS | Contracts/data model include testable failure paths (RSS fail-safe, corridor clamps, reset, persistence). |\n| IV. Secrets and Privacy Hygiene | PASS | Contracts exclude secrets; source config stores URLs/metadata only. |\n| V. Code Clarity and Traceable Changes | PASS | Planned module boundaries match existing structure; design references limited to allowed files. |\n\nGate result: **PASS**.\n\n## Implementation Notes (for /speckit.tasks)\n\n- Implement backend-first: models/schemas -> services -> routers -> prompt/chat integration -> tests.\n- Add `news`/`style` routers to `app.main` and DI providers in `dependencies.py`.\n- Extend `prompt_builder.build_reply_messages()` with optional `style` and `news` args; keep defaults backward compatible.\n- In `ChatService` reply path, load style/news context best-effort: style defaults if missing profile; news empty on fetch/read issues; never fail chat because of RSS/style context load.\n- For `POST /api/news/refresh`, return per-source statuses; do not raise on single-source RSS failure.\n- Ensure `DELETE`/reset/feedback operations are auditable where required and do not mutate `B_i`.\n- Frontend UI work (News/Style/Settings visual tabs) is deferred to UI feature; only API/type wiring needed by this feature should be added.\n\n## Complexity Tracking\n\nNo constitution violations to justify.\nMD\n"
}
```

(no output)

---

## Assistant

_Thinking:_

**Running agent context update**

Alright, I need to run the agent context update script, as it's part of the plan and follows the usual workflow. It's safe, so no worries there. I also want to double-check that the `.specify/extensions.yml` file is absent, and yep, it’s been checked. Now, I’ll go ahead and run the update-agent-context.**Running agent context update**

Alright, I need to run the agent context update script, as it's part of the plan and follows the usual workflow. It's safe, so no worries there. I also want to double-check that the `.specify/extensions.yml` file is absent, and yep, it’s been checked. Now, I’ll go ahead and run the update-agent-context.

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6 && .specify/scripts/bash/update-agent-context.sh opencode 2>&1 | tail -30"
}
```

zsh:1: Нет такого файла или каталога: .specify/scripts/bash/update-agent-context.sh


---

## Assistant

_Thinking:_

**Fixing the plan**

Okay, the script I mentioned doesn't actually exist in the repo. It's not an error in my flow, but I shouldn't claim it ran. I could either remove it or just note it, but adjusting the plan seems like the cleaner option. Since the skill didn't require it, I think it's best to just fix the plan and remove that command. That way, everything stays accurate and clear.**Editing the plan**

I need to make sure the plan doesn't have any outdated instructions like "run this" for a script that doesn't exist. It's a quick fix, so I'll just edit it to remove that part. That way, the plan stays accurate and doesn't have any confusing or irrelevant steps. It's a small change, but it’ll make everything clearer.**Fixing the plan**

Okay, the script I mentioned doesn't actually exist in the repo. It's not an error in my flow, but I shouldn't claim it ran. I could either remove it or just note it, but adjusting the plan seems like the cleaner option. Since the skill didn't require it, I think it's best to just fix the plan and remove that command. That way, everything stays accurate and clear.**Editing the plan**

I need to make sure the plan doesn't have any outdated instructions like "run this" for a script that doesn't exist. It's a quick fix, so I'll just edit it to remove that part. That way, the plan stays accurate and doesn't have any confusing or irrelevant steps. It's a small change, but it’ll make everything clearer.

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6 && python3 - <<'PY'\npath='specs/005-rss-news-style-adaptation/plan.md'\ntext=open(path).read()\nold = \"\"\"### Agent context update\n\nRun:\n\n```bash\n.specify/scripts/bash/update-agent-context.sh opencode\n```\n\nThis updates the agent context file with plan-derived technology references (no manual constitution edits).\n\"\"\"\nnew = \"\"\"### Agent context update\n\nNo `update-agent-context` script is present in this repository; agent context files were not modified by planning.\n\"\"\"\nassert old in text, 'not found'\nopen(path,'w').write(text.replace(old,new))\nprint('ok')\nPY\n"
}
```

ok


---

## Assistant

_Thinking:_

**Considering project structure and design**

I need to make sure I’ve covered everything, including "стиля в @design/ и структуры проекта из @design/". I already mentioned design/STYLEGUIDE, tokens, mockups, and how they map to components. I also used the root STRUCTURE.md and the backend structure. The phrase "структуры проекта из @design/" is a bit confusing since the design folder doesn’t define the project structure. Maybe the user meant "structure of the project and from design"? Or perhaps they were referring to STRUCTURE.md? I’ll clarify that in the report.**Checking required artifacts**

I’ve already accounted for the design mockups/screens related to this feature, like news, style, and settings. Now, I need to check the post-execution hook. The `.specify/extensions.yml` file doesn’t exist, so I’ll skip that. Next, I should make sure the required artifacts are in place. I’ll go ahead and list them to ensure everything is covered.**Considering project structure and design**

I need to make sure I’ve covered everything, including "стиля в @design/ и структуры проекта из @design/". I already mentioned design/STYLEGUIDE, tokens, mockups, and how they map to components. I also used the root STRUCTURE.md and the backend structure. The phrase "структуры проекта из @design/" is a bit confusing since the design folder doesn’t define the project structure. Maybe the user meant "structure of the project and from design"? Or perhaps they were referring to STRUCTURE.md? I’ll clarify that in the report.**Checking required artifacts**

I’ve already accounted for the design mockups/screens related to this feature, like news, style, and settings. Now, I need to check the post-execution hook. The `.specify/extensions.yml` file doesn’t exist, so I’ll skip that. Next, I should make sure the required artifacts are in place. I’ll go ahead and list them to ensure everything is covered.

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6 && find specs/005-rss-news-style-adaptation -maxdepth 3 -type f | sort"
}
```

specs/005-rss-news-style-adaptation/checklists/requirements.md
specs/005-rss-news-style-adaptation/contracts/news-api.md
specs/005-rss-news-style-adaptation/contracts/prompt-context.md
specs/005-rss-news-style-adaptation/contracts/style-api.md
specs/005-rss-news-style-adaptation/data-model.md
specs/005-rss-news-style-adaptation/plan.md
specs/005-rss-news-style-adaptation/quickstart.md
specs/005-rss-news-style-adaptation/research.md
specs/005-rss-news-style-adaptation/spec.md


---

## Assistant

_Thinking:_

**Finalizing report details**

I need to make sure I note everything in the report. I'll mention that I accounted for design style, like the NewsCard, FeedbackControl, Slider, and others, as well as the project structure, including the root STRUCTURE.md and backend layout. I’ll also note the B_i immutable and s_i/h_i bounded overlay decision. The report should include the branch, IMPL_PLAN path, and generated artifacts. Oh, and I’ll mention there are no extension hooks. I’ll keep it concise, though!**Finalizing report details**

I need to make sure I note everything in the report. I'll mention that I accounted for design style, like the NewsCard, FeedbackControl, Slider, and others, as well as the project structure, including the root STRUCTURE.md and backend layout. I’ll also note the B_i immutable and s_i/h_i bounded overlay decision. The report should include the branch, IMPL_PLAN path, and generated artifacts. Oh, and I’ll mention there are no extension hooks. I’ll keep it concise, though!

**Planning complete (Phase 0 + Phase 1, no tasks generated)**

- Branch: `005-rss-news-style-adaptation`
- Plan: `specs/005-rss-news-style-adaptation/plan.md`
- Spec: `specs/005-rss-news-style-adaptation/spec.md`

**Generated artifacts**
- `specs/005-rss-news-style-adaptation/research.md` (RSS fetch/dedupe/fail-safe, prompt-slot/style-block decisions, B_i immutable + bounded s_i/h_i overlay, test strategy)
- `specs/005-rss-news-style-adaptation/data-model.md` (`NewsSource`, `NewsItem`, `StyleProfile`, `StyleChangeEvent`, separation/invariants)
- `specs/005-rss-news-style-adaptation/contracts/news-api.md`
- `specs/005-rss-news-style-adaptation/contracts/style-api.md`
- `specs/005-rss-news-style-adaptation/contracts/prompt-context.md`
- `specs/005-rss-news-style-adaptation/quickstart.md`

**Context considered (per your request)**
- Design style: `design/README.md`, `design/STYLEGUIDE.md`, `design/tokens.css`, `design/mockups/` (Diary) — mapped API/data shapes to NewsCard, FeedbackControl, Slider, ChangeLogRow, Settings/error states; UI text stays Russian; visual implementation remains UI-feature scope.
- Project structure: `STRUCTURE.md` + actual `backend/app/*` layout (`api/models/schemas/services`, existing chat/mood/memory/stories patterns) used for planned file placement and integration points.

**Constitution/gates:** Pre-Phase 0 and post-Phase 1 checks passed (no NEEDS CLARIFICATION left, no violations). No `.specify/extensions.yml` hooks found (before/after plan skipped).

**Agent context:** `.specify/scripts/bash/update-agent-context.sh` is not present in this repo, so no agent-context file was updated.

Ready for `/speckit.tasks` (or `/speckit.clarify` if you want to revisit any assumption).

---

## User

## User Input

```text

```

You **MUST** consider the user input before proceeding (if not empty).

## Pre-Execution Checks

**Check for extension hooks (before tasks generation)**:
- Check if `.specify/extensions.yml` exists in the project root.
- If it exists, read it and look for entries under the `hooks.before_tasks` key
- If the YAML cannot be parsed or is invalid, do not skip silently: tell the user that `.specify/extensions.yml` could not be read (include the parser error) and that no hooks were checked, including any mandatory (`optional: false`) hooks registered there, then continue normally
- Filter out hooks where `enabled` is explicitly `false`. Treat hooks without an `enabled` field as enabled by default.
- For each remaining hook, do **not** attempt to interpret or evaluate hook `condition` expressions:
  - If the hook has no `condition` field, or it is null/empty, treat the hook as executable
  - If the hook defines a non-empty `condition`, skip the hook and leave condition evaluation to the HookExecutor implementation
- For each executable hook, output the following based on its `optional` flag:
  - **Optional hook** (`optional: true`):
    ```
    ## Extension Hooks

    **Optional Pre-Hook**: {extension}
    Command: `/{command}`
    Description: {description}

    Prompt: {prompt}
    To execute: `/{command}`
    ```
  - **Mandatory hook** (`optional: false`):
    ```
    ## Extension Hooks

    **Automatic Pre-Hook**: {extension}
    Executing: `/{command}`
    EXECUTE_COMMAND: {command}

    Wait for the result of the hook command before proceeding to the Outline.
    ```
    After emitting the block above you MUST actually invoke the hook and wait for it to finish before continuing. Run it the same way you would run the command yourself in this agent/session (the invocation may differ from the literal `{command}` id shown above, e.g. a skills-mode agent runs it as `/skill:speckit-...` or `$speckit-...`). Emitting the block alone does not run the hook.
- If no hooks are registered or `.specify/extensions.yml` does not exist, skip silently

## Outline

1. **Setup**: Run `.specify/scripts/bash/setup-tasks.sh --json` from repo root and parse FEATURE_DIR, TASKS_TEMPLATE_CONTENT, TASKS_TEMPLATE, and AVAILABLE_DOCS list. `FEATURE_DIR` and `TASKS_TEMPLATE` must be absolute paths when provided. `AVAILABLE_DOCS` is a list of document names/relative paths available under `FEATURE_DIR` (for example `research.md` or `contracts/`). For single quotes in args like "I'm Groot", use escape syntax: e.g 'I'\''m Groot' (or double-quote if possible: "I'm Groot").

2. **Load design documents**: Read from FEATURE_DIR:
   - **Required**: plan.md (tech stack, libraries, structure), spec.md (user stories with priorities)
   - **Optional**: data-model.md (entities), contracts/ (interface contracts), research.md (decisions), quickstart.md (test scenarios)
   - **IF EXISTS**: Load `.specify/memory/constitution.md` for project principles and governance constraints
   - Note: Not all projects have all documents. Generate tasks based on what's available.

3. **Execute task generation workflow**:
   - Load plan.md and extract tech stack, libraries, project structure
   - Load spec.md and extract user stories with their priorities (P1, P2, P3, etc.)
   - If data-model.md exists: Extract entities and map to user stories
   - If contracts/ exists: Map interface contracts to user stories
   - If research.md exists: Extract decisions for setup tasks
   - Generate tasks organized by user story (see Task Generation Rules below)
   - Generate dependency graph showing user story completion order
   - Create parallel execution examples per user story
   - Validate task completeness (each user story has all needed tasks, independently testable)

4. **Generate tasks.md**: Use TASKS_TEMPLATE_CONTENT (from the JSON output above) as the structure. For compatibility with older setup scripts that omit TASKS_TEMPLATE_CONTENT, read TASKS_TEMPLATE instead. Fill with:
   - Correct feature name from plan.md
   - Phase 1: Setup tasks (project initialization)
   - Phase 2: Foundational tasks (blocking prerequisites for all user stories)
   - Phase 3+: One phase per user story (in priority order from spec.md)
   - Each phase includes: story goal, independent test criteria, tests (if requested), implementation tasks
   - Final Phase: Polish & cross-cutting concerns
   - All tasks must follow the strict checklist format (see Task Generation Rules below)
   - Clear file paths for each task
   - Dependencies section showing story completion order
   - Parallel execution examples per story
   - Implementation strategy section (MVP first, incremental delivery)

## Mandatory Post-Execution Hooks

**You MUST complete this section before reporting completion to the user.**

Check if `.specify/extensions.yml` exists in the project root.
- If it does not exist, or no hooks are registered under `hooks.after_tasks`, skip to the Completion Report.
- If it exists, read it and look for entries under the `hooks.after_tasks` key.
- If the YAML cannot be parsed or is invalid, do not skip silently: tell the user that `.specify/extensions.yml` could not be read (include the parser error) and that no hooks were checked, including any mandatory (`optional: false`) hooks registered there, then continue to the Completion Report.
- Filter out hooks where `enabled` is explicitly `false`. Treat hooks without an `enabled` field as enabled by default.
- For each remaining hook, do **not** attempt to interpret or evaluate hook `condition` expressions:
  - If the hook has no `condition` field, or it is null/empty, treat the hook as executable
  - If the hook defines a non-empty `condition`, skip the hook and leave condition evaluation to the HookExecutor implementation
- For each executable hook, output the following based on its `optional` flag:
  - **Mandatory hook** (`optional: false`) — **You MUST emit `EXECUTE_COMMAND:` for each mandatory hook**:
    ```
    ## Extension Hooks

    **Automatic Hook**: {extension}
    Executing: `/{command}`
    EXECUTE_COMMAND: {command}
    ```
    After emitting the block above you MUST actually invoke the hook and wait for it to finish before continuing. Run it the same way you would run the command yourself in this agent/session (the invocation may differ from the literal `{command}` id shown above, e.g. a skills-mode agent runs it as `/skill:speckit-...` or `$speckit-...`). Emitting the block alone does not run the hook.
  - **Optional hook** (`optional: true`):
    ```
    ## Extension Hooks

    **Optional Hook**: {extension}
    Command: `/{command}`
    Description: {description}

    Prompt: {prompt}
    To execute: `/{command}`
    ```

## Completion Report

Output path to generated tasks.md and summary:
- Total task count
- Task count per user story
- Parallel opportunities identified
- Independent test criteria for each story
- Suggested MVP scope (typically just User Story 1)
- Format validation: Confirm ALL tasks follow the checklist format (checkbox, ID, labels, file paths)

Context for task generation: 

The tasks.md should be immediately executable - each task must be specific enough that an LLM can complete it without additional context.

## Task Generation Rules

**CRITICAL**: Tasks MUST be organized by user story to enable independent implementation and testing.

**Tests are OPTIONAL**: Only generate test tasks if explicitly requested in the feature specification or if user requests TDD approach.

### Checklist Format (REQUIRED)

Every task MUST strictly follow this format:

```text
- [ ] [TaskID] [P?] [Story?] Description with file path
```

**Format Components**:

1. **Checkbox**: ALWAYS start with `- [ ]` (markdown checkbox)
2. **Task ID**: Sequential number (T001, T002, T003...) in execution order
3. **[P] marker**: Include ONLY if task is parallelizable (different files, no dependencies on incomplete tasks)
4. **[Story] label**: REQUIRED for user story phase tasks only
   - Format: [US1], [US2], [US3], etc. (maps to user stories from spec.md)
   - Setup phase: NO story label
   - Foundational phase: NO story label
   - User Story phases: MUST have story label
   - Polish phase: NO story label
5. **Description**: Clear action with exact file path

**Examples**:

- ✅ CORRECT: `- [ ] T001 Create project structure per implementation plan`
- ✅ CORRECT: `- [ ] T005 [P] Implement authentication middleware in src/middleware/auth.py`
- ✅ CORRECT: `- [ ] T012 [P] [US1] Create User model in src/models/user.py`
- ✅ CORRECT: `- [ ] T014 [US1] Implement UserService in src/services/user_service.py`
- ❌ WRONG: `- [ ] Create User model` (missing ID and Story label)
- ❌ WRONG: `T001 [US1] Create model` (missing checkbox)
- ❌ WRONG: `- [ ] [US1] Create User model` (missing Task ID)
- ❌ WRONG: `- [ ] T001 [US1] Create model` (missing file path)

### Task Organization

1. **From User Stories (spec.md)** - PRIMARY ORGANIZATION:
   - Each user story (P1, P2, P3...) gets its own phase
   - Map all related components to their story:
     - Models needed for that story
     - Services needed for that story
     - Interfaces/UI needed for that story
     - If tests requested: Tests specific to that story
   - Mark story dependencies (most stories should be independent)

2. **From Contracts**:
   - Map each interface contract → to the user story it serves
   - If tests requested: Each interface contract → contract test task [P] before implementation in that story's phase

3. **From Data Model**:
   - Map each entity to the user story(ies) that need it
   - If entity serves multiple stories: Put in earliest story or Setup phase
   - Relationships → service layer tasks in appropriate story phase
   - For each field with constraints in data-model.md (max length, nullable/required, enum values, validation rules), quote the constraint verbatim in the task description so it is not left to implementation-time discretion

4. **From Setup/Infrastructure**:
   - Shared infrastructure → Setup phase (Phase 1)
   - Foundational/blocking tasks → Foundational phase (Phase 2)
   - Story-specific setup → within that story's phase

### Phase Structure

- **Phase 1**: Setup (project initialization)
- **Phase 2**: Foundational (blocking prerequisites - MUST complete before user stories)
- **Phase 3+**: User Stories in priority order (P1, P2, P3...)
  - Within each story: Tests (if requested) → Models → Services → Endpoints → Integration
  - Each phase should be a complete, independently testable increment
- **Final Phase**: Polish & Cross-Cutting Concerns

## Done When

- [ ] tasks.md generated with all phases, task IDs, and file paths
- [ ] Extension hooks dispatched or skipped according to the rules in Mandatory Post-Execution Hooks above
- [ ] Completion reported to user with task count, story breakdown, and MVP scope

---

## Assistant

_Thinking:_

**Running setup tasks**

Okay, the user invoked the tasks command, but there's no input. I need to follow the speckit-tasks workflow. The instructions are already in the message, so I don’t need to load the skill again. The skill is available, so I can proceed.

I noticed that `.specify/extensions.yml` doesn’t exist, so I’ll skip that part.

Now, I’ll go ahead and run the setup-tasks.sh with the --json flag. Let’s do this!**Running setup tasks**

Okay, the user invoked the tasks command, but there's no input. I need to follow the speckit-tasks workflow. The instructions are already in the message, so I don’t need to load the skill again. The skill is available, so I can proceed.

I noticed that `.specify/extensions.yml` doesn’t exist, so I’ll skip that part.

Now, I’ll go ahead and run the setup-tasks.sh with the --json flag. Let’s do this!

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6 && .specify/scripts/bash/setup-tasks.sh --json 2>&1 | tail -60"
}
```

{"FEATURE_DIR":"/home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6/specs/005-rss-news-style-adaptation","AVAILABLE_DOCS":["research.md","data-model.md","contracts/","quickstart.md"],"TASKS_TEMPLATE":"/home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6/.specify/templates/tasks-template.md","TASKS_TEMPLATE_CONTENT":"---\n\ndescription: \"Task list template for feature implementation\"\n---\n\n# Tasks: [FEATURE NAME]\n\n**Input**: Design documents from `/specs/[###-feature-name]/`\n\n**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/\n\n**Tests**: The examples below include test tasks. Tests are OPTIONAL - only include them if explicitly requested in the feature specification.\n\n**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.\n\n## Format: `[ID] [P?] [Story] Description`\n\n- **[P]**: Can run in parallel (different files, no dependencies)\n- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)\n- Include exact file paths in descriptions\n\n## Path Conventions\n\n- **Single project**: `src/`, `tests/` at repository root\n- **Web app**: `backend/src/`, `frontend/src/`\n- **Mobile**: `api/src/`, `ios/src/` or `android/src/`\n- Paths shown below assume single project - adjust based on plan.md structure\n\n<!--\n  ============================================================================\n  IMPORTANT: The tasks below are SAMPLE TASKS for illustration purposes only.\n\n  The /speckit.tasks command MUST replace these with actual tasks based on:\n  - User stories from spec.md (with their priorities P1, P2, P3...)\n  - Feature requirements from plan.md\n  - Entities from data-model.md\n  - Endpoints from contracts/\n\n  Tasks MUST be organized by user story so each story can be:\n  - Implemented independently\n  - Tested independently\n  - Delivered as an MVP increment\n\n  DO NOT keep these sample tasks in the generated tasks.md file.\n  ============================================================================\n-->\n\n## Phase 1: Setup (Shared Infrastructure)\n\n**Purpose**: Project initialization and basic structure\n\n- [ ] T001 Create project structure per implementation plan\n- [ ] T002 Initialize [language] project with [framework] dependencies\n- [ ] T003 [P] Configure linting and formatting tools\n\n---\n\n## Phase 2: Foundational (Blocking Prerequisites)\n\n**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented\n\n**⚠️ CRITICAL**: No user story work can begin until this phase is complete\n\nExamples of foundational tasks (adjust based on your project):\n\n- [ ] T004 Setup database schema and migrations framework\n- [ ] T005 [P] Implement authentication/authorization framework\n- [ ] T006 [P] Setup API routing and middleware structure\n- [ ] T007 Create base models/entities that all stories depend on\n- [ ] T008 Configure error handling and logging infrastructure\n- [ ] T009 Setup environment configuration management\n\n**Checkpoint**: Foundation ready - user story implementation can now begin in parallel\n\n---\n\n## Phase 3: User Story 1 - [Title] (Priority: P1) 🎯 MVP\n\n**Goal**: [Brief description of what this story delivers]\n\n**Independent Test**: [How to verify this story works on its own]\n\n### Tests for User Story 1 (OPTIONAL - only if tests requested) ⚠️\n\n> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**\n\n- [ ] T010 [P] [US1] Contract test for [endpoint] in tests/contract/test_[name].py\n- [ ] T011 [P] [US1] Integration test for [user journey] in tests/integration/test_[name].py\n\n### Implementation for User Story 1\n\n- [ ] T012 [P] [US1] Create [Entity1] model in src/models/[entity1].py\n- [ ] T013 [P] [US1] Create [Entity2] model in src/models/[entity2].py\n- [ ] T014 [US1] Implement [Service] in src/services/[service].py (depends on T012, T013)\n- [ ] T015 [US1] Implement [endpoint/feature] in src/[location]/[file].py\n- [ ] T016 [US1] Add validation and error handling\n- [ ] T017 [US1] Add logging for user story 1 operations\n\n**Checkpoint**: At this point, User Story 1 should be fully functional and testable independently\n\n---\n\n## Phase 4: User Story 2 - [Title] (Priority: P2)\n\n**Goal**: [Brief description of what this story delivers]\n\n**Independent Test**: [How to verify this story works on its own]\n\n### Tests for User Story 2 (OPTIONAL - only if tests requested) ⚠️\n\n- [ ] T018 [P] [US2] Contract test for [endpoint] in tests/contract/test_[name].py\n- [ ] T019 [P] [US2] Integration test for [user journey] in tests/integration/test_[name].py\n\n### Implementation for User Story 2\n\n- [ ] T020 [P] [US2] Create [Entity] model in src/models/[entity].py\n- [ ] T021 [US2] Implement [Service] in src/services/[service].py\n- [ ] T022 [US2] Implement [endpoint/feature] in src/[location]/[file].py\n- [ ] T023 [US2] Integrate with User Story 1 components (if needed)\n\n**Checkpoint**: At this point, User Stories 1 AND 2 should both work independently\n\n---\n\n## Phase 5: User Story 3 - [Title] (Priority: P3)\n\n**Goal**: [Brief description of what this story delivers]\n\n**Independent Test**: [How to verify this story works on its own]\n\n### Tests for User Story 3 (OPTIONAL - only if tests requested) ⚠️\n\n- [ ] T024 [P] [US3] Contract test for [endpoint] in tests/contract/test_[name].py\n- [ ] T025 [P] [US3] Integration test for [user journey] in tests/integration/test_[name].py\n\n### Implementation for User Story 3\n\n- [ ] T026 [P] [US3] Create [Entity] model in src/models/[entity].py\n- [ ] T027 [US3] Implement [Service] in src/services/[service].py\n- [ ] T028 [US3] Implement [endpoint/feature] in src/[location]/[file].py\n\n**Checkpoint**: All user stories should now be independently functional\n\n---\n\n[Add more user story phases as needed, following the same pattern]\n\n---\n\n## Phase N: Polish & Cross-Cutting Concerns\n\n**Purpose**: Improvements that affect multiple user stories\n\n- [ ] TXXX [P] Documentation updates in docs/\n- [ ] TXXX Code cleanup and refactoring\n- [ ] TXXX Performance optimization across all stories\n- [ ] TXXX [P] Additional unit tests (if requested) in tests/unit/\n- [ ] TXXX Security hardening\n- [ ] TXXX Run quickstart.md validation\n\n---\n\n## Dependencies & Execution Order\n\n### Phase Dependencies\n\n- **Setup (Phase 1)**: No dependencies - can start immediately\n- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories\n- **User Stories (Phase 3+)**: All depend on Foundational phase completion\n  - User stories can then proceed in parallel (if staffed)\n  - Or sequentially in priority order (P1 → P2 → P3)\n- **Polish (Final Phase)**: Depends on all desired user stories being complete\n\n### User Story Dependencies\n\n- **User Story 1 (P1)**: Can start after Foundational (Phase 2) - No dependencies on other stories\n- **User Story 2 (P2)**: Can start after Foundational (Phase 2) - May integrate with US1 but should be independently testable\n- **User Story 3 (P3)**: Can start after Foundational (Phase 2) - May integrate with US1/US2 but should be independently testable\n\n### Within Each User Story\n\n- Tests (if included) MUST be written and FAIL before implementation\n- Models before services\n- Services before endpoints\n- Core implementation before integration\n- Story complete before moving to next priority\n\n### Parallel Opportunities\n\n- All Setup tasks marked [P] can run in parallel\n- All Foundational tasks marked [P] can run in parallel (within Phase 2)\n- Once Foundational phase completes, all user stories can start in parallel (if team capacity allows)\n- All tests for a user story marked [P] can run in parallel\n- Models within a story marked [P] can run in parallel\n- Different user stories can be worked on in parallel by different team members\n\n---\n\n## Parallel Example: User Story 1\n\n```bash\n# Launch all tests for User Story 1 together (if tests requested):\nTask: \"Contract test for [endpoint] in tests/contract/test_[name].py\"\nTask: \"Integration test for [user journey] in tests/integration/test_[name].py\"\n\n# Launch all models for User Story 1 together:\nTask: \"Create [Entity1] model in src/models/[entity1].py\"\nTask: \"Create [Entity2] model in src/models/[entity2].py\"\n```\n\n---\n\n## Implementation Strategy\n\n### MVP First (User Story 1 Only)\n\n1. Complete Phase 1: Setup\n2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)\n3. Complete Phase 3: User Story 1\n4. **STOP and VALIDATE**: Test User Story 1 independently\n5. Deploy/demo if ready\n\n### Incremental Delivery\n\n1. Complete Setup + Foundational → Foundation ready\n2. Add User Story 1 → Test independently → Deploy/Demo (MVP!)\n3. Add User Story 2 → Test independently → Deploy/Demo\n4. Add User Story 3 → Test independently → Deploy/Demo\n5. Each story adds value without breaking previous stories\n\n### Parallel Team Strategy\n\nWith multiple developers:\n\n1. Team completes Setup + Foundational together\n2. Once Foundational is done:\n   - Developer A: User Story 1\n   - Developer B: User Story 2\n   - Developer C: User Story 3\n3. Stories complete and integrate independently\n\n---\n\n## Notes\n\n- [P] tasks = different files, no dependencies\n- [Story] label maps task to specific user story for traceability\n- Each user story should be independently completable and testable\n- Verify tests fail before implementing\n- Commit after each task or logical group\n- Stop at any checkpoint to validate story independently\n- Avoid: vague tasks, same file conflicts, cross-story dependencies that break independence\n"}


---

## Assistant

_Thinking:_

**Reviewing design documents**

I have the template and feature directory ready. Now, I need to load the design documents like the plan, spec, research, data model, contracts, quickstart, and constitution. I already have most of this in context, but I want to make sure I extract the necessary details. I'll read through the spec, plan, and constitution quickly, since I already have them. Also, I’ll check the quickstart and contracts to make sure everything is mapped out correctly.**Reviewing documents for alignment**

I already have the spec, plan, research, and data model in context, but I want to make sure the tasks align properly. I was thinking about reading the prompt_builder and chat_service signatures more closely, but I think I have enough for now. Instead, I'll focus on reading the constitution (which I already have) and the contract files, since they're small. I'll also go through the quickstart, and I can do all of this in parallel.**Reviewing design documents**

I have the template and feature directory ready. Now, I need to load the design documents like the plan, spec, research, data model, contracts, quickstart, and constitution. I already have most of this in context, but I want to make sure I extract the necessary details. I'll read through the spec, plan, and constitution quickly, since I already have them. Also, I’ll check the quickstart and contracts to make sure everything is mapped out correctly.**Reviewing documents for alignment**

I already have the spec, plan, research, and data model in context, but I want to make sure the tasks align properly. I was thinking about reading the prompt_builder and chat_service signatures more closely, but I think I have enough for now. Instead, I'll focus on reading the constitution (which I already have) and the contract files, since they're small. I'll also go through the quickstart, and I can do all of this in parallel.

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6 && sed -n '1,120p' specs/005-rss-news-style-adaptation/contracts/news-api.md"
}
```

# Contract: News API

Base: `/api/news`

## GET /api/news

Returns cached real news items (never fictional stories).

Query params:
- `limit` (int, default 20, max 100)
- `character_id` (optional, default character)

Response `200`:
```json
{
  "items": [
    {
      "id": "uuid",
      "source_id": "uuid",
      "source_name": "Клопс",
      "title": "...",
      "summary": "...",
      "original_url": "https://...",
      "published_at": "2026-12-10T10:00:00Z",
      "fetched_at": "2026-12-10T10:05:00Z",
      "scope": "city"
    }
  ]
}
```

Errors:
- `500` internal only for unexpected failures; normal RSS outages do not break this endpoint (returns cached items).

## POST /api/news/refresh

Fetches enabled sources, normalizes/dedupes items, updates per-source status.

Request: empty body or `{ "source_id": "optional-uuid" }`

Response `200`:
```json
{
  "refreshed_sources": 2,
  "new_items": 3,
  "items_total": 12,
  "sources": [
    {
      "id": "uuid",
      "name": "Клопс",
      "status": "ok",
      "last_fetched_at": "...",
      "last_success_at": "...",
      "last_error": null
    }
  ]
}
```

Failure behavior:
- Per-source fetch/parse failure returns `status":"error"` for that source, keeps cached items.
- Endpoint still returns `200` with error details when at least the refresh attempt completed; `502/504` not used for upstream RSS. Unexpected internal errors use standard error schema.

## GET /api/news/sources

Lists configured RSS sources.

Response `200`:
```json
{
  "items": [
    {
      "id": "uuid",
      "character_id": "default",
      "name": "Клопс",
      "feed_url": "https://example.com/rss.xml",
      "scope": "city",
      "enabled": true,
      "last_fetched_at": null,
      "last_success_at": null,
      "last_error": null
    }
  ]
}
```

## POST /api/news/sources

Creates a source.

Request:
```json
{
  "name": "Клопс",
  "feed_url": "https://example.com/rss.xml",
  "scope": "city",
  "enabled": true
}
```

Response `201`: created source object.

Validation errors `422`: missing/invalid URL, invalid scope.

## PATCH /api/news/sources/{source_id}

Updates name/feed_url/scope/enabled.

Response `200`: updated source.
`404`: unknown source.

## DELETE /api/news/sources/{source_id}

Deletes source configuration. Cached items may be cascade-deleted (implementation choice) or retained; contract requires they no longer appear as active-source items unless explicitly requested. Preferred: delete source and its cached items.

Response `204`.

## Separation rule

No response from `/api/news/*` includes fictional story fields (`is_fiction`, story content) and no story endpoint includes news items.


**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6 && sed -n '1,120p' specs/005-rss-news-style-adaptation/contracts/style-api.md"
}
```

# Contract: Style Adaptation API

Base: `/api/style`

## GET /api/style

Returns current style profile (effective values + corridors).

Response `200`:
```json
{
  "character_id": "default",
  "parameters": {
    "initiative": { "value": 55, "min": 20, "max": 90, "default": 50 },
    "verbosity": { "value": 45, "min": 20, "max": 90, "default": 50 },
    "formality": { "value": 35, "min": 10, "max": 80, "default": 30 },
    "humor": { "value": 60, "min": 10, "max": 90, "default": 50 },
    "topic_focus": { "value": 50, "min": 20, "max": 90, "default": 50 }
  },
  "sensitivity_overrides": {},
  "half_life_overrides": {},
  "updated_at": "2026-12-10T12:00:00Z"
}
```

Notes:
- `B_i` is not exposed as mutable here and is never changed by this API.
- `s_i/h_i` overrides are exposed for transparency; empty means profile defaults apply.

## GET /api/style/history

Returns auditable style change history (newest first).

Query params:
- `limit` (int, default 50, max 200)
- `offset` (int, default 0)

Response `200`:
```json
{
  "items": [
    {
      "id": "uuid",
      "created_at": "2026-12-10T12:00:00Z",
      "trigger": "feedback_positive",
      "reason": "Положительная оценка ответа",
      "message_id": "uuid",
      "parameter": "humor",
      "old_value": 50,
      "new_value": 55,
      "applied": true
    }
  ],
  "total": 1
}
```

## POST /api/style/feedback

Records thumbs up/down for a character response and applies bounded style adaptation.

Request:
```json
{
  "message_id": "uuid",
  "value": "up"
}
```

`value`: `"up"` | `"down"`.

Response `200`:
```json
{
  "accepted": true,
  "message_id": "uuid",
  "value": "up",
  "applied_changes": [
    {
      "parameter": "initiative",
      "old_value": 50,
      "new_value": 55,
      "reason": "Положительная оценка ответа"
    }
  ],
  "profile": { "...": "same shape as GET /api/style" }
}
```

Errors:
- `404` message not found / not a character response.
- `422` invalid value.

Idempotency/repeat:
- Repeated feedback on same message creates a new auditable event (per spec edge case) but service must not corrupt profile; implementation may treat as no-op delta with `applied=false` for identical duplicate within a short guard window. Behavior must be documented in tests.

## POST /api/style/requests

Applies an explicit user style request.

Request:
```json
{
  "text": "Пожалуйста, отвечай короче и без шуток"
}
```

Response `200`:
```json
{
  "accepted": true,
  "request_text": "Пожалуйста, отвечай короче и без шуток",
  "applied_changes": [
    { "parameter": "verbosity", "old_value": 50, "new_value": 40, "reason": "Явная просьба пользователя: отвечай короче" },
    { "parameter": "humor", "old_value": 55, "new_value": 45, "reason": "Явная просьба пользователя: без шуток" }
  ],
  "profile": { "...": "same shape as GET /api/style" }
}
```



**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6 && sed -n '1,120p' specs/005-rss-news-style-adaptation/contracts/prompt-context.md"
}
```

# Contract: Prompt Context (Feature 005 additions)

## Builder signature (additive)

`build_reply_messages(...)` adds optional args:
- `news: Sequence[object] | object | None = None` (real news items; existing reserved slot becomes populated)
- `style: Mapping[str, object] | object | None = None` (current style profile)

Existing callers remain valid (defaults keep previous behavior).

## Block order

1. System: persona (stable traits)
2. System: current mood
3. System: memory (facts + summary)
4. System: style adaptation block (new, stable)
5. System: stories slot (fiction only, feature 004)
6. System: news slot (real RSS news only, feature 005)
7. Recent completed non-system messages (bounded window)
8. Current user message

## News block format

When items exist:
```text
Новости (реальные, из RSS):
- [источник] YYYY-MM-DD HH:MM | Заголовок — краткое описание (ссылка: https://...)
Инструкция: это реальные новости. Можно обсуждать их или упомянуть уместно; не выдавать за вымышленные истории персонажа.
```

When empty: keep existing reserved empty block (`Новости (слот, feature 005):\n(пока нет)`).

## Style block format

```text
Стиль общения (адаптация):
- инициатива: 55/100 (коридор 20..90)
- длина ответов: 45/100 (коридор 20..90)
- формальность: 35/100 (коридор 10..80)
- юмор: 60/100 (коридор 10..90)
- важность тем: 50/100 (коридор 20..90)
Инструкция: соблюдай эти параметры в ответе, но не ломай базовую личность персонажа.
```

## Invariants

- News never includes `StoryEvent` fiction.
- Stories never include RSS news.
- Style block reflects active profile (including reset defaults).
- No secrets (RSS credentials/API keys) in prompt blocks.


---

## Assistant

_Thinking:_

**Creating tasks.md**

Okay, I need to generate tasks.md based on the template, but I’ll replace the sample tasks with the actual ones. I also need to remember that tests are optional unless explicitly requested, but the spec doesn’t mention TDD or tests. However, the constitution/AGENTS says tests are required for quality gates, and any changes involving external integrations must include tests for failure scenarios. Since the plan includes tests, I’ll make sure to include them.**Planning tasks and dependencies**

The instruction says tests are "OPTIONAL," but the constitution requires them, especially since this feature involves external integrations like RSS and style logic. So, I’ll include tests as tasks, clearly labeled, since they’re needed for the done criteria. I’ll organize tasks by user story, starting with US1, which is independent. US2 and US3 share style logic, so I’ll decide whether to put shared models in Foundational or US2. I’ll also include setup and foundational phases, checking the pyproject for feedparser and models. Let’s get concrete with the tasks.**Creating tasks.md**

Okay, I need to generate tasks.md based on the template, but I’ll replace the sample tasks with the actual ones. I also need to remember that tests are optional unless explicitly requested, but the spec doesn’t mention TDD or tests. However, the constitution/AGENTS says tests are required for quality gates, and any changes involving external integrations must include tests for failure scenarios. Since the plan includes tests, I’ll make sure to include them.**Planning tasks and dependencies**

The instruction says tests are "OPTIONAL," but the constitution requires them, especially since this feature involves external integrations like RSS and style logic. So, I’ll include tests as tasks, clearly labeled, since they’re needed for the done criteria. I’ll organize tasks by user story, starting with US1, which is independent. US2 and US3 share style logic, so I’ll decide whether to put shared models in Foundational or US2. I’ll also include setup and foundational phases, checking the pyproject for feedparser and models. Let’s get concrete with the tasks.

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6 && rg -n \"feedparser|httpx\" backend/pyproject.toml | head -20"
}
```

14:    "httpx",


---

## Assistant

_Thinking:_

**Structuring tasks**

Okay, so feedparser isn't in the pyproject, but httpx is, so I need to add feedparser. Also, maybe python-multipart isn't necessary.

I should check the existing tests to follow their style. It's not strictly necessary to read them, but I know the patterns.

Now, I need to make the tasks more concrete. I'll break them down into phases: 
- Phase 1: Setup (add dependencies, create module skeletons)
- Phase 2: Foundational (DB models, prompt builder, DI wiring, router registration)
- Phase 3: US1 news**Refining task phases**

Okay, so I’ve got the phases laid out: 
- Phase 4: US2 style adaptation
- Phase 5: US3 review/reset/persistence
- Phase 6: Polish

But I need to be careful. The prompt builder extension touches both news and style. The contract specifies a style block and a news slot, so it makes sense to put the prompt builder extension in the Foundational phase. That way, US1 and US2 can plug in.

Also, I should check if model registration goes in `app/models/__init__.py`. Let’s verify that.**Structuring tasks**

Okay, so feedparser isn't in the pyproject, but httpx is, so I need to add feedparser. Also, maybe python-multipart isn't necessary.

I should check the existing tests to follow their style. It's not strictly necessary to read them, but I know the patterns.

Now, I need to make the tasks more concrete. I'll break them down into phases: 
- Phase 1: Setup (add dependencies, create module skeletons)
- Phase 2: Foundational (DB models, prompt builder, DI wiring, router registration)
- Phase 3: US1 news**Refining task phases**

Okay, so I’ve got the phases laid out: 
- Phase 4: US2 style adaptation
- Phase 5: US3 review/reset/persistence
- Phase 6: Polish

But I need to be careful. The prompt builder extension touches both news and style. The contract specifies a style block and a news slot, so it makes sense to put the prompt builder extension in the Foundational phase. That way, US1 and US2 can plug in.

Also, I should check if model registration goes in `app/models/__init__.py`. Let’s verify that.

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6 && sed -n '1,120p' backend/app/models/__init__.py"
}
```

"""ORM models package."""

from app.models.character import CharacterProfile
from app.models.emotion_log import EmotionLog
from app.models.memory import ConversationSummary, MemoryFact, MemorySubjectType
from app.models.message import Message, MessageRole, MessageStatus
from app.models.mood import MoodState
from app.models.story import StoryEvent

__all__ = [
    "CharacterProfile",
    "ConversationSummary",
    "EmotionLog",
    "MemoryFact",
    "MemorySubjectType",
    "Message",
    "MessageRole",
    "MessageStatus",
    "MoodState",
    "StoryEvent",
]


---

## Assistant

_Thinking:_

**Planning task creation**

I need to add new models to `__init__.py` — that's a foundational step. Also, `main.py` includes routers manually, so I’ll need to keep that in mind. 

Now, I’ll write the tasks. I want to make them comprehensive but not bloated. Tests are a must, as the instructions require them. 

A key point: I need to quote constraints from `data-model.md` verbatim in the task descriptions, especially for things like max length, nullable/required fields, and validation rules. That’s really important.**Preparing task generation**

I’ll generate the file using Python to ensure it’s done safely, especially since it’s a large file. But, hmm, it might be easier to just use a heredoc. I’ll craft it carefully.

I’m mentally preparing the content: about 30-40 tasks. 

For Phase 1, I’ll start with:
- T001: Add `feedparser` dependency in `backend/pyproject.toml` and update `backend/uv.lock`.
- T002: Add skeletons and exports for `news` and `style` models in `backend/app/models/news.py`, `backend/app/models/style.py`, and `backend/app/models/__init__.py`. I’ll keep it simple and avoid overcomplicating things. 

Now, let’s write!**Planning task creation**

I need to add new models to `__init__.py` — that's a foundational step. Also, `main.py` includes routers manually, so I’ll need to keep that in mind. 

Now, I’ll write the tasks. I want to make them comprehensive but not bloated. Tests are a must, as the instructions require them. 

A key point: I need to quote constraints from `data-model.md` verbatim in the task descriptions, especially for things like max length, nullable/required fields, and validation rules. That’s really important.**Preparing task generation**

I’ll generate the file using Python to ensure it’s done safely, especially since it’s a large file. But, hmm, it might be easier to just use a heredoc. I’ll craft it carefully.

I’m mentally preparing the content: about 30-40 tasks. 

For Phase 1, I’ll start with:
- T001: Add `feedparser` dependency in `backend/pyproject.toml` and update `backend/uv.lock`.
- T002: Add skeletons and exports for `news` and `style` models in `backend/app/models/news.py`, `backend/app/models/style.py`, and `backend/app/models/__init__.py`. I’ll keep it simple and avoid overcomplicating things. 

Now, let’s write!

**Tool: shell**

**Input:**
```json
{
  "command": "cat > /home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6/specs/005-rss-news-style-adaptation/tasks.md << 'MD'\n# Tasks: RSS News and Style Adaptation\n\n**Input**: Design documents from `/specs/005-rss-news-style-adaptation/`\n**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/\n\n**Tests**: Included (required by constitution for external-integration failure scenarios and by feature quality gates).\n\n**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.\n\n## Format: `[ID] [P?] [Story] Description`\n\n- **[P]**: Can run in parallel (different files, no dependencies)\n- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)\n- Include exact file paths in descriptions\n\n## Phase 1: Setup (Shared Infrastructure)\n\n**Purpose**: Add missing dependency and prepare feature module scaffolding.\n\n- [ ] T001 Add `feedparser` dependency in `backend/pyproject.toml` and refresh `backend/uv.lock` (keep existing stack/dependencies unchanged otherwise)\n- [ ] T002 [P] Create feature module placeholders `backend/app/models/news.py`, `backend/app/models/style.py`, `backend/app/schemas/news.py`, `backend/app/schemas/style.py`, `backend/app/services/news_service.py`, `backend/app/services/style_service.py`, `backend/app/api/news.py`, `backend/app/api/style.py` with minimal docstrings/exports\n\n---\n\n## Phase 2: Foundational (Blocking Prerequisites)\n\n**Purpose**: Core data/prompt/DI wiring that MUST be complete before user story work.\n\n**⚠️ CRITICAL**: No user story work can begin until this phase is complete.\n\n- [ ] T003 Define ORM models in `backend/app/models/news.py`: `NewsSource` (`id` UUID string PK, `character_id` FK to `character_profiles.id` required indexed, `name` required non-empty, `feed_url` required http/https URL, `scope` required enum `city|country`, `enabled` bool default true, `last_fetched_at` nullable datetime(tz), `last_success_at` nullable datetime(tz), `last_error` nullable text, `created_at` required datetime(tz), `updated_at` required datetime(tz); unique per character+feed_url) and `NewsItem` (`id` UUID string PK, `source_id` FK required indexed, `character_id` FK required indexed, `external_id` nullable string, `title` required non-empty, `summary` nullable text, `original_url` required valid http/https URL, `published_at` nullable datetime(tz), `fetched_at` required datetime(tz), `content_hash` required string; dedupe uniqueness on `source_id`+`original_url` and/or `source_id`+`content_hash`)\n- [ ] T004 [P] Define ORM models in `backend/app/models/style.py`: `StyleProfile` (one per character; unique/indexed `character_id` FK; required bounded current values for `initiative`,`verbosity`,`formality`,`humor`,`topic_focus`; required per-parameter `min`/`max` corridors with invariant `min <= current <= max`; optional `sensitivity_overrides` JSON nullable/empty=defaults; optional `half_life_overrides` JSON nullable/empty=defaults; optional `sensitivity_min/max` JSON; optional `half_life_min/max` JSON; `B_i` not stored/mutable here; timestamps required) and `StyleChangeEvent` (`id` UUID PK, `character_id` required indexed, `created_at` required datetime(tz), `trigger` required enum `feedback_positive|feedback_negative|explicit_request|reset|system_rule`, `reason` required text, `message_id` nullable, `parameter` required string, `old_value` nullable JSON/text, `new_value` nullable JSON/text, `applied` required bool, `meta` nullable JSON)\n- [ ] T005 Export new models in `backend/app/models/__init__.py` and ensure SQLAlchemy metadata import path includes them via `backend/app/db.py`/model package usage\n- [ ] T006 [P] Add Pydantic schemas in `backend/app/schemas/news.py` for source create/update/list responses and news item/list/refresh responses per `specs/005-rss-news-style-adaptation/contracts/news-api.md` (fields include `original_url`, `published_at`, `fetched_at`, source status/error)\n- [ ] T007 [P] Add Pydantic schemas in `backend/app/schemas/style.py` for profile, history, feedback request/response, explicit request, reset response per `specs/005-rss-news-style-adaptation/contracts/style-api.md` (feedback `value` enum `\"up\"|\"down\"`, history newest-first, corridor/default fields)\n- [ ] T008 Extend prompt builder in `backend/app/services/prompt_builder.py` to add optional `style=` and `news=` args (backward compatible defaults), render stable style block and real-news slot per `specs/005-rss-news-style-adaptation/contracts/prompt-context.md` (order: persona, mood, memory, style, stories, news, recent window, current message; empty news keeps reserved slot)\n- [ ] T009 Add DI providers in `backend/app/dependencies.py` for `NewsService` and `StyleService` and wire router imports/includes in `backend/app/main.py` for `app.api.news` and `app.api.style`\n\n**Checkpoint**: Foundation ready - user story implementation can now begin.\n\n---\n\n## Phase 3: User Story 1 - Character Discusses Real Local News (Priority: P1) 🎯 MVP\n\n**Goal**: Fetch/store real RSS news, expose it via API, inject it into prompt news slot, and keep chat working on RSS failure.\n\n**Independent Test**: Configure one source, refresh news, `GET /api/news` shows item with `original_url`; chat reply can use stored news context; invalid RSS source refresh reports error but chat/send/reply still works and cached news remain.\n\n### Tests for User Story 1\n\n- [ ] T010 [P] [US1] Add unit tests for RSS normalization/dedupe/invalid-item handling in `backend/tests/unit/test_news_service.py` (skip items without valid original link; dedupe by source+link/hash; normalize title/summary/published_at)\n- [ ] T011 [P] [US1] Add integration test for news source CRUD + list/refresh contract in `backend/tests/integration/test_news_api.py` per `specs/005-rss-news-style-adaptation/contracts/news-api.md`\n- [ ] T012 [P] [US1] Add integration test for RSS failure safety in `backend/tests/integration/test_news_failure_safe.py` (unreachable/timeout/invalid feed does not break `POST /api/news/refresh` result for other sources, keeps cached items, and chat still works)\n\n### Implementation for User Story 1\n\n- [ ] T013 [US1] Implement `NewsService` in `backend/app/services/news_service.py`: source CRUD helpers, async fetch with httpx timeout, feedparser parse, normalization, dedupe/upsert, per-source status/error updates (`last_fetched_at`, `last_success_at`, `last_error`), and safe no-raise-per-source refresh behavior\n- [ ] T014 [US1] Implement news API router in `backend/app/api/news.py` for `GET /api/news`, `POST /api/news/refresh`, `GET /api/news/sources`, `POST /api/news/sources`, `PATCH /api/news/sources/{source_id}`, `DELETE /api/news/sources/{source_id}` with validation/errors matching `specs/005-rss-news-style-adaptation/contracts/news-api.md`\n- [ ] T015 [US1] Integrate news prompt context in `backend/app/services/chat_service.py`: load relevant cached news best-effort and pass `news=` to `build_reply_messages(...)`; RSS/news read failures must not block message persistence or reply generation\n- [ ] T016 [US1] Add prompt-builder/news separation cases in `backend/tests/unit/test_prompt_builder.py` (real news block rendered in news slot; empty slot preserved; stories and news remain separate blocks)\n\n**Checkpoint**: User Story 1 is independently functional and testable.\n\n---\n\n## Phase 4: User Story 2 - User Shapes Communication Style with Feedback (Priority: P2)\n\n**Goal**: Apply bounded style changes from thumbs feedback and explicit requests, audit every change, and inject active style into prompt.\n\n**Independent Test**: Submit `POST /api/style/feedback` and `POST /api/style/requests`; profile values change only within corridors, `B_i` unchanged, `s_i/h_i` (if adjusted) within limits; history records what/why; next reply prompt includes style block.\n\n### Tests for User Story 2\n\n- [ ] T017 [P] [US2] Add unit tests for style rules in `backend/tests/unit/test_style_service.py` (corridor clamp `min <= current <= max`, no B_i mutation, bounded s_i/h_i overlay adjustments only, explicit-request mapping for Russian phrases, no-op when at corridor limit)\n- [ ] T018 [P] [US2] Add integration tests for feedback/explicit-request APIs in `backend/tests/integration/test_style_api.py` per `specs/005-rss-news-style-adaptation/contracts/style-api.md` (accept up/down, 404 unknown/non-character message, 422 invalid value, auditable applied_changes/history)\n- [ ] T019 [P] [US2] Add integration test for prompt/style application in `backend/tests/integration/test_chat_news_style_prompt.py` (active style profile is injected into prompt context; chat still replies)\n\n### Implementation for User Story 2\n\n- [ ] T020 [US2] Implement `StyleService` in `backend/app/services/style_service.py`: default profile bootstrap, corridor-clamped feedback/explicit-request updates, Russian explicit-request rule mapping (initiative/verbosity/formality/humor/topic_focus), auditable `StyleChangeEvent` writes (what/why/old/new/trigger/message_id), and B_i immutable + bounded s_i/h_i overlay handling\n- [ ] T021 [US2] Implement style API router in `backend/app/api/style.py` for `GET /api/style`, `POST /api/style/feedback`, and `POST /api/style/requests` per `specs/005-rss-news-style-adaptation/contracts/style-api.md`\n- [ ] T022 [US2] Integrate style prompt context in `backend/app/services/chat_service.py`: load style profile best-effort (default when missing) and pass `style=` to `build_reply_messages(...)` without blocking/failing chat\n- [ ] T023 [US2] Add prompt-builder style block cases in `backend/tests/unit/test_prompt_builder.py` (style block present/stable with defaults and updated values; block order preserved)\n\n**Checkpoint**: User Stories 1 and 2 both work independently.\n\n---\n\n## Phase 5: User Story 3 - User Reviews and Resets Style Adaptation (Priority: P3)\n\n**Goal**: Expose style history and one-action reset with persistence across sessions.\n\n**Independent Test**: After US2 changes, `GET /api/style/history` shows newest-first entries with what/why; restart service/process keeps profile/history; `POST /api/style/reset` restores defaults in one action and records reset event.\n\n### Tests for User Story 3\n\n- [ ] T024 [P] [US3] Add integration tests for history ordering and reset behavior in `backend/tests/integration/test_style_api.py` (newest-first, limit/offset, reset restores defaults, reset event recorded, B_i unchanged, s_i/h_i overrides cleared)\n- [ ] T025 [P] [US3] Add persistence/restart coverage in `backend/tests/integration/test_style_api.py` or `backend/tests/integration/test_chat_news_style_prompt.py` (profile/history remain available after session restart using persisted DB)\n\n### Implementation for User Story 3\n\n- [ ] T026 [US3] Implement history and reset operations in `backend/app/services/style_service.py` (newest-first pagination `limit` default 50 max 200, `offset` default 0; reset restores defaults and clears s_i/h_i overrides; records reset event)\n- [ ] T027 [US3] Implement `GET /api/style/history` and `POST /api/style/reset` endpoints in `backend/app/api/style.py` per `specs/005-rss-news-style-adaptation/contracts/style-api.md`\n- [ ] T028 [US3] Ensure style profile bootstrap/load path uses persisted defaults in `backend/app/services/style_service.py` and `backend/app/dependencies.py` so adaptation survives restarts and reset affects next prompt\n\n**Checkpoint**: All user stories are independently functional.\n\n---\n\n## Phase 6: Polish & Cross-Cutting Concerns\n\n**Purpose**: Cross-story hardening, docs, and final validation.\n\n- [ ] T029 [P] Update feature-facing docs/comments in `specs/005-rss-news-style-adaptation/quickstart.md` and `README.md` only if implementation details/commands changed during delivery (keep Russian user-facing text guidance)\n- [ ] T030 Run focused tests for feature files (`backend/tests/unit/test_news_service.py`, `backend/tests/unit/test_style_service.py`, `backend/tests/unit/test_prompt_builder.py`, `backend/tests/integration/test_news_api.py`, `backend/tests/integration/test_news_failure_safe.py`, `backend/tests/integration/test_style_api.py`, `backend/tests/integration/test_chat_news_style_prompt.py`)\n- [ ] T031 Run full quality gates from `backend/`: `uv run pytest`, `uv run ruff check .`, `uv run ruff format . --check`, `uv run mypy app`; fix regressions without breaking ТЗ §11 scenario\n- [ ] T032 Manual smoke validation per `specs/005-rss-news-style-adaptation/quickstart.md` (RSS refresh/failure safety, style feedback/request/reset persistence) and record any material decision/conflict in `DECISIONS.md`\n\n---\n\n## Dependencies & Execution Order\n\n### Phase Dependencies\n\n- **Phase 1 (Setup)**: no dependencies.\n- **Phase 2 (Foundational)**: depends on Phase 1; blocks all user stories.\n- **Phase 3 (US1)**: depends on Phase 2; MVP.\n- **Phase 4 (US2)**: depends on Phase 2; independent of US1 except shared prompt-builder file coordination.\n- **Phase 5 (US3)**: depends on US2 style profile/history/reset foundations.\n- **Phase 6 (Polish)**: depends on completed desired stories.\n\n### User Story Dependencies\n\n- **US1 (P1)**: after Foundational only.\n- **US2 (P2)**: after Foundational only (can run parallel with US1, but coordinate shared files: `prompt_builder.py`, `chat_service.py`, `dependencies.py`, `main.py`).\n- **US3 (P3)**: after US2 (uses style profile/events/reset semantics).\n\n### Within Each User Story\n\n- Tests first (must fail before implementation).\n- Models/schemas before services.\n- Services before API endpoints.\n- API/service before chat integration.\n- Story checkpoint before next priority.\n\n### Parallel Opportunities\n\n- T002 can run parallel with T001.\n- T004, T006, T007 can run in parallel after T003 starts/defines shared conventions (different files).\n- US1 tests T010-T012 can run in parallel.\n- US2 tests T017-T019 can run in parallel.\n- US1 and US2 implementation can proceed in parallel after Foundational if shared-file edits are coordinated.\n\n## Parallel Example: User Story 1\n\n```bash\nTask: \"T010 [US1] Unit tests in backend/tests/unit/test_news_service.py\"\nTask: \"T011 [US1] Integration tests in backend/tests/integration/test_news_api.py\"\nTask: \"T012 [US1] Failure-safety integration test in backend/tests/integration/test_news_failure_safe.py\"\n```\n\n## Parallel Example: User Story 2\n\n```bash\nTask: \"T017 [US2] Unit tests in backend/tests/unit/test_style_service.py\"\nTask: \"T018 [US2] Integration tests in backend/tests/integration/test_style_api.py\"\nTask: \"T019 [US2] Prompt/style integration test in backend/tests/integration/test_chat_news_style_prompt.py\"\n```\n\n## Implementation Strategy\n\n### MVP First (User Story 1 Only)\n\n1. Complete Phase 1: Setup.\n2. Complete Phase 2: Foundational.\n3. Complete Phase 3: US1.\n4. **STOP and VALIDATE**: run US1 tests + manual news/refresh/chat-failure scenarios.\n5. Demo: real news with source links, RSS failure does not break chat.\n\n### Incremental Delivery\n\n1. Setup + Foundational -> foundation ready.\n2. US1 -> real news + safe refresh (MVP).\n3. US2 -> feedback/explicit request adaptation with audit.\n4. US3 -> history review/reset/persistence.\n5. Polish -> full gates and quickstart validation.\n\n### Notes\n\n- [P] means different files / no incomplete dependency.\n- Every task has an explicit file path.\n- Keep RSS/news separate from fictional stories in storage, API, and prompt context.\n- Never change `B_i`; only bounded `s_i/h_i` adjustments allowed.\n- Do not log secrets or feed credentials.\nMD\n"
}
```

(no output)

---

## Assistant

_Thinking:_

**Checking task file compliance**

I need to quickly check the tasks file to make sure it follows the correct format — every task should have a checkbox, ID, and story label only in story phases, plus file paths. I also included tests, which seems justified. 

I should double-check that the "For each field with constraints in data-model.md..." rule is met. I included key constraints in T003/T004, though maybe not every single one verbatim, but I think I covered the important ones like required, nullable, enum, uniqueness, and invariants.**Final checks and task count**

T003/T004 are big, but I think quoting the constraints is acceptable. I also need to ensure that setup or foundational tasks don’t have a story label — and yes, I’ve got that covered. 

I should add a small note about dependencies showing US1/US2/US3, which I’ve done. 

Now, I need to report completion and check the post-execution hooks. There’s no extensions.yml, though. 

Okay, let’s count the tasks. I’ll do that now.**Checking task file compliance**

I need to quickly check the tasks file to make sure it follows the correct format — every task should have a checkbox, ID, and story label only in story phases, plus file paths. I also included tests, which seems justified. 

I should double-check that the "For each field with constraints in data-model.md..." rule is met. I included key constraints in T003/T004, though maybe not every single one verbatim, but I think I covered the important ones like required, nullable, enum, uniqueness, and invariants.**Final checks and task count**

T003/T004 are big, but I think quoting the constraints is acceptable. I also need to ensure that setup or foundational tasks don’t have a story label — and yes, I’ve got that covered. 

I should add a small note about dependencies showing US1/US2/US3, which I’ve done. 

Now, I need to report completion and check the post-execution hooks. There’s no extensions.yml, though. 

Okay, let’s count the tasks. I’ll do that now.

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6 && echo \"total=$(rg -n \"^- \\[ \\] T[0-9]+\" specs/005-rss-news-style-adaptation/tasks.md | wc -l)\" && echo \"US1=$(rg -n \"\\[US1\\]\" specs/005-rss-news-style-adaptation/tasks.md | wc -l)\" && echo \"US2=$(rg -n \"\\[US2\\]\" specs/005-rss-news-style-adaptation/tasks.md | wc -l)\" && echo \"US3=$(rg -n \"\\[US3\\]\" specs/005-rss-news-style-adaptation/tasks.md | wc -l)\" && echo \"setup_foundational_polish=$(rg -n \"^- \\[ \\] T[0-9]+\" specs/005-rss-news-style-adaptation/tasks.md | rg -v \"\\[US[0-9]+\\]\" | wc -l)\""
}
```

total=32
US1=10
US2=10
US3=5
setup_foundational_polish=13


---

## Assistant

_Thinking:_

**Checking task counts**

Okay, I’m looking at the totals, and it seems like some tasks in the US1 section might include both tests and implementation, which could explain the 7 tasks. But wait, I counted 10 lines with "US1" — maybe I’m missing something. I should check if "US1" appears elsewhere. Also, US2 shows up 10 times, but tasks T017-T023 are only 7 tasks, plus maybe some in the text. I need to get the counts right.**Checking task counts**

Okay, I’m looking at the totals, and it seems like some tasks in the US1 section might include both tests and implementation, which could explain the 7 tasks. But wait, I counted 10 lines with "US1" — maybe I’m missing something. I should check if "US1" appears elsewhere. Also, US2 shows up 10 times, but tasks T017-T023 are only 7 tasks, plus maybe some in the text. I need to get the counts right.

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/speckit-5-6 && rg -n \"^- \\[ \\] T[0-9]+.*\\[US1\\]\" specs/005-rss-news-style-adaptation/tasks.md && echo \"---\" && rg -n \"^- \\[ \\] T[0-9]+.*\\[US2\\]\" specs/005-rss-news-style-adaptation/tasks.md && echo \"---\" && rg -n \"^- \\[ \\] T[0-9]+.*\\[US3\\]\" specs/005-rss-news-style-adaptation/tasks.md"
}
```

51:- [ ] T010 [P] [US1] Add unit tests for RSS normalization/dedupe/invalid-item handling in `backend/tests/unit/test_news_service.py` (skip items without valid original link; dedupe by source+link/hash; normalize title/summary/published_at)
52:- [ ] T011 [P] [US1] Add integration test for news source CRUD + list/refresh contract in `backend/tests/integration/test_news_api.py` per `specs/005-rss-news-style-adaptation/contracts/news-api.md`
53:- [ ] T012 [P] [US1] Add integration test for RSS failure safety in `backend/tests/integration/test_news_failure_safe.py` (unreachable/timeout/invalid feed does not break `POST /api/news/refresh` result for other sources, keeps cached items, and chat still works)
57:- [ ] T013 [US1] Implement `NewsService` in `backend/app/services/news_service.py`: source CRUD helpers, async fetch with httpx timeout, feedparser parse, normalization, dedupe/upsert, per-source status/error updates (`last_fetched_at`, `last_success_at`, `last_error`), and safe no-raise-per-source refresh behavior
58:- [ ] T014 [US1] Implement news API router in `backend/app/api/news.py` for `GET /api/news`, `POST /api/news/refresh`, `GET /api/news/sources`, `POST /api/news/sources`, `PATCH /api/news/sources/{source_id}`, `DELETE /api/news/sources/{source_id}` with validation/errors matching `specs/005-rss-news-style-adaptation/contracts/news-api.md`
59:- [ ] T015 [US1] Integrate news prompt context in `backend/app/services/chat_service.py`: load relevant cached news best-effort and pass `news=` to `build_reply_messages(...)`; RSS/news read failures must not block message persistence or reply generation
60:- [ ] T016 [US1] Add prompt-builder/news separation cases in `backend/tests/unit/test_prompt_builder.py` (real news block rendered in news slot; empty slot preserved; stories and news remain separate blocks)
---
74:- [ ] T017 [P] [US2] Add unit tests for style rules in `backend/tests/unit/test_style_service.py` (corridor clamp `min <= current <= max`, no B_i mutation, bounded s_i/h_i overlay adjustments only, explicit-request mapping for Russian phrases, no-op when at corridor limit)
75:- [ ] T018 [P] [US2] Add integration tests for feedback/explicit-request APIs in `backend/tests/integration/test_style_api.py` per `specs/005-rss-news-style-adaptation/contracts/style-api.md` (accept up/down, 404 unknown/non-character message, 422 invalid value, auditable applied_changes/history)
76:- [ ] T019 [P] [US2] Add integration test for prompt/style application in `backend/tests/integration/test_chat_news_style_prompt.py` (active style profile is injected into prompt context; chat still replies)
80:- [ ] T020 [US2] Implement `StyleService` in `backend/app/services/style_service.py`: default profile bootstrap, corridor-clamped feedback/explicit-request updates, Russian explicit-request rule mapping (initiative/verbosity/formality/humor/topic_focus), auditable `StyleChangeEvent` writes (what/why/old/new/trigger/message_id), and B_i immutable + bounded s_i/h_i overlay handling
81:- [ ] T021 [US2] Implement style API router in `backend/app/api/style.py` for `GET /api/style`, `POST /api/style/feedback`, and `POST /api/style/requests` per `specs/005-rss-news-style-adaptation/contracts/style-api.md`
82:- [ ] T022 [US2] Integrate style prompt context in `backend/app/services/chat_service.py`: load style profile best-effort (default when missing) and pass `style=` to `build_reply_messages(...)` without blocking/failing chat
83:- [ ] T023 [US2] Add prompt-builder style block cases in `backend/tests/unit/test_prompt_builder.py` (style block present/stable with defaults and updated values; block order preserved)
---
97:- [ ] T024 [P] [US3] Add integration tests for history ordering and reset behavior in `backend/tests/integration/test_style_api.py` (newest-first, limit/offset, reset restores defaults, reset event recorded, B_i unchanged, s_i/h_i overrides cleared)
98:- [ ] T025 [P] [US3] Add persistence/restart coverage in `backend/tests/integration/test_style_api.py` or `backend/tests/integration/test_chat_news_style_prompt.py` (profile/history remain available after session restart using persisted DB)
102:- [ ] T026 [US3] Implement history and reset operations in `backend/app/services/style_service.py` (newest-first pagination `limit` default 50 max 200, `offset` default 0; reset restores defaults and clears s_i/h_i overrides; records reset event)
103:- [ ] T027 [US3] Implement `GET /api/style/history` and `POST /api/style/reset` endpoints in `backend/app/api/style.py` per `specs/005-rss-news-style-adaptation/contracts/style-api.md`
104:- [ ] T028 [US3] Ensure style profile bootstrap/load path uses persisted defaults in `backend/app/services/style_service.py` and `backend/app/dependencies.py` so adaptation survives restarts and reset affects next prompt


---

## Assistant

_Thinking:_

**Finalizing report details**

Okay, I’ve got the counts: US1=7, US2=7, US3=5, total 32. Setup, Foundational, and Polish tasks add up to 13. All tasks have checkboxes, IDs, story labels, and file paths where needed.

I’ll mention parallel opportunities and independent test criteria in the report, though they’re already in the tasks file. Format validation passed too.

Now, I just need to wrap up the report. No extensions or hooks needed. The user’s empty input is fine. Time to return the completion report.**Finalizing report details**

Okay, I’ve got the counts: US1=7, US2=7, US3=5, total 32. Setup, Foundational, and Polish tasks add up to 13. All tasks have checkboxes, IDs, story labels, and file paths where needed.

I’ll mention parallel opportunities and independent test criteria in the report, though they’re already in the tasks file. Format validation passed too.

Now, I just need to wrap up the report. No extensions or hooks needed. The user’s empty input is fine. Time to return the completion report.

**Tasks generated**

- Tasks file: `specs/005-rss-news-style-adaptation/tasks.md`
- Feature dir: `specs/005-rss-news-style-adaptation/` (used: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/`, `quickstart.md`; constitution considered)

**Summary**
- Total tasks: **32**
- By story/phase: Setup+Foundational **9** (T001–T009), US1 **7** (T010–T016), US2 **7** (T017–T023), US3 **5** (T024–T028), Polish **4** (T029–T032)
- Parallel opportunities: T002; T004/T006/T007; US1 tests T010–T012; US2 tests T017–T019; US3 tests T024–T025; US1 and US2 can run in parallel after Foundational (coordinate shared files: `prompt_builder.py`, `chat_service.py`, `dependencies.py`, `main.py`)

**Independent test criteria**
- **US1 (MVP)**: configure/refresh RSS source, `GET /api/news` returns real items with `original_url`; prompt gets real-news block (separate from stories); RSS refresh failure keeps chat working and cached news available.
- **US2**: feedback/explicit request updates style only within corridors, records auditable what/why history, keeps `B_i` unchanged (bounded `s_i/h_i` only), and injects active style block into prompt.
- **US3**: history is reviewable (newest-first) and persists across restart; one-action reset restores defaults, clears `s_i/h_i` overrides, records reset event, affects next reply.

**Suggested MVP scope:** Phase 1–3 (through **US1**) — real RSS news + fail-safe refresh + prompt integration.

**Format validation:** All tasks follow the required checklist format (`- [ ] T### [P?] [US?] ... with file path`); story labels used only in US phases. No `.specify/extensions.yml` hooks found (before/after tasks skipped).
