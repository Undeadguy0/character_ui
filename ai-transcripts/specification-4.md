# Собственные истории персонажа 004

**Session ID:** ses_d9ee496e2ffeSbPHHTPkV0BymA
**Created:** 12/10/2026, 8:58:36 PM
**Updated:** 12/10/2026, 9:45:24 PM

---

## User

## User Input

```text
Фича 004: собственные истории персонажа (раздел 6 ТЗ.md).
Между разговорами у персонажа происходят события с учётом прошедшего времени. Они генерируются при следующем обращении по времени с прошлого раза, без фоновых тиков, и пишутся в таймлайн.
Новая история опирается на таймлайн, устойчивые черты и друзей персонажа и проверяется на противоречия с таймлайном. Если противоречие нужно по сюжету, оно объясняется в самой истории.
События жизни меняют настроение через оценщик из фичи 002 и пишутся в журнал с причиной «событие».
Насколько личную историю рассказывает персонаж, зависит от доверия, а как часто он сам поднимает темы, зависит от интереса (раздел 3).
Истории помечены как вымысел и хранятся отдельно от новостей.
Таймлайн подставляется в свой слот промпта из фичи 003.
Если генерация или проверка истории не удалась, чат продолжает работать.
Таймлайн доступен фронту через API. Отображение относится к фиче UI.
Опирается на фичи 001–003. Ограничения и пути: AGENTS.md, STRUCTURE.md. 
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

The text the user typed after `/speckit.specify` in the triggering message **is** the feature description. Assume you always have it available in this conversation even if `Фича 004: собственные истории персонажа (раздел 6 ТЗ.md).
Между разговорами у персонажа происходят события с учётом прошедшего времени. Они генерируются при следующем обращении по времени с прошлого раза, без фоновых тиков, и пишутся в таймлайн.
Новая история опирается на таймлайн, устойчивые черты и друзей персонажа и проверяется на противоречия с таймлайном. Если противоречие нужно по сюжету, оно объясняется в самой истории.
События жизни меняют настроение через оценщик из фичи 002 и пишутся в журнал с причиной «событие».
Насколько личную историю рассказывает персонаж, зависит от доверия, а как часто он сам поднимает темы, зависит от интереса (раздел 3).
Истории помечены как вымысел и хранятся отдельно от новостей.
Таймлайн подставляется в свой слот промпта из фичи 003.
Если генерация или проверка истории не удалась, чат продолжает работать.
Таймлайн доступен фронту через API. Отображение относится к фиче UI.
Опирается на фичи 001–003. Ограничения и пути: AGENTS.md, STRUCTURE.md. ` appears literally below. Do not ask the user to repeat it unless they provided an empty command.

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

**Starting the task**

Alright, first things first: I need to follow the instructions. I’ll begin by checking for extension hooks in `.specify/extensions.yml`. Then, I’ll generate a short name, create the spec directory, and read through the necessary files like ТЗ.md (section 6), DECISIONS.md, and STRUCTURE.md. If there’s a constitution, I’ll check that too. I want to be efficient, so I’ll explore these files in parallel and also check for extension hooks and init options. Let’s get started!**Starting the task**

Alright, first things first: I need to follow the instructions. I’ll begin by checking for extension hooks in `.specify/extensions.yml`. Then, I’ll generate a short name, create the spec directory, and read through the necessary files like ТЗ.md (section 6), DECISIONS.md, and STRUCTURE.md. If there’s a constitution, I’ll check that too. I want to be efficient, so I’ll explore these files in parallel and also check for extension hooks and init options. Let’s get started!

**Tool: shell**

**Input:**
```json
{
  "command": "ls -la .specify/ 2>&1 | head -30"
}
```

итого 12
drwxr-xr-x 1 undeadguy wheel 172 дек 10 20:57 .
drwxr-xr-x 1 undeadguy wheel 382 дек 10 20:57 ..
-rw-r--r-- 1 undeadguy wheel 586 дек 10 20:57 .gitignore
-rw-r--r-- 1 undeadguy wheel 180 дек 10 20:57 init-options.json
-rw-r--r-- 1 undeadguy wheel 544 дек 10 20:57 integration.json
drwxr-xr-x 1 undeadguy wheel 200 дек 10 20:57 integrations
drwxr-xr-x 1 undeadguy wheel  84 дек 10 20:57 memory
drwxr-xr-x 1 undeadguy wheel   8 дек 10 20:57 scripts
drwxr-xr-x 1 undeadguy wheel 188 дек 10 20:57 templates
drwxr-xr-x 1 undeadguy wheel  58 дек 10 20:57 workflows


**Tool: shell**

**Input:**
```json
{
  "command": "sed -n '1,220p' ТЗ.md"
}
```

# ТЗ: «Живой собеседник» — AI-персонаж для общения

## 1. Цель

Веб-приложение с AI-персонажем, с которым интересно общаться как с человеком. У персонажа есть характер, эмоции, друзья, повседневные дела и собственные истории. Он живёт в конкретном городе и стране, сам поднимает темы и рассказывает о жизни, а не только отвечает на вопросы.

## 2. Модель данных персонажа (три независимых слоя)

- Устойчивые черты: биография, привычки, интересы, друзья и отношения с ними, манера речи, базовые уровни эмоций B_i, чувствительность s_i и период полураспада h_i по каждой эмоции. Меняются только вручную.

- Текущее настроение: вектор эмоций в [0,1] — радость, гнев, грусть, страх, интерес, доверие, плюс время последнего обновления.

- Память: история переписки, факты о пользователе, о персонаже и о друзьях, таймлайн собственных историй персонажа.

При сборке промпта каждый слой идёт отдельным блоком, а в README описано, как каждый из них влияет на ответ.

## 3. Эмоциональная модель

- Оценщик (по умолчанию Jev) на каждую реплику и событие жизни возвращает дельты по осям d_i и уверенность c.

- Вес уверенности: w = max(0, (c - c0) / (1 - c0))^γ, где c0 ≈ 0.5 и γ ≥ 1. Эффективная дельта: d_eff = s_i · w · d_i.

- Применение с насыщением: при d_eff > 0 E' = E + d_eff · (1 - E), при d_eff < 0 E' = E + d_eff · E.

- Затухание к базе (экспоненциальная релаксация): E(t) = B + (E0 - B) · e^(-k·Δt), где k = ln2 / h. Пересчёт идёт при каждом обращении по Δt от последнего обновления, без фоновых тиков.

- Опционально: противоположные эмоции гасят друг друга с коэффициентом α ≈ 0.3.

- Интерес управляет инициативой (насколько часто персонаж сам поднимает темы). Доверие растёт медленно и определяет, насколько личные истории персонаж рассказывает.

- Каждое изменение пишется в журнал: время, ось, дельта, причина (реплика или событие), уверенность оценщика.

- При сбое оценщика настроение не меняется (или считается простым запасным правилом), а диалог продолжается.

## 4. Поведение персонажа

- Может не соглашаться и честно говорит, когда чего-то не знает.

- Учитывает эмоциональный контекст, но не утверждает, что точно знает чувства пользователя.

- Проявляет эмпатию и сохраняет характер.

- Сам поднимает темы: события своей жизни, новости, вопросы о сказанном пользователем раньше.

## 5. Память

- После каждого обмена репликами LLM извлекает важные факты (о пользователе, персонаже, друзьях) в отдельное хранилище.

- В промпт попадают релевантные факты и краткое содержание прошлых разговоров.

- Факты можно посмотреть и удалить в UI.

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

**Tool: shell**

**Input:**
```json
{
  "command": "sed -n '1,220p' DECISIONS.md"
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


**Tool: shell**

**Input:**
```json
{
  "command": "sed -n '1,160p' STRUCTURE.md"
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


---

## Assistant

_Thinking:_

**Reviewing specs and structure**

I need to read through the rest of STRUCTURE.md and the spec template via the script, then check the init-options. I also want to understand the feature better, especially section 6 in TЗ, though it's short. I'll look at existing specs to match the style and level of detail. The command asks me to run `.specify/scripts/bash/resolve-template.sh spec-template --json` from the repo root, so I’ll do that too. Oh, and I should check if there's a constitution. I'll tackle these in parallel.**Reviewing specs and structure**

I need to read through the rest of STRUCTURE.md and the spec template via the script, then check the init-options. I also want to understand the feature better, especially section 6 in TЗ, though it's short. I'll look at existing specs to match the style and level of detail. The command asks me to run `.specify/scripts/bash/resolve-template.sh spec-template --json` from the repo root, so I’ll do that too. Oh, and I should check if there's a constitution. I'll tackle these in parallel.

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-4 && .specify/scripts/bash/resolve-template.sh spec-template --json | head -c 4000"
}
```

{"TEMPLATE_NAME":"spec-template","TEMPLATE_CONTENT":"# Feature Specification: [FEATURE NAME]\n\n**Feature Branch**: `[###-feature-name]`\n\n**Created**: [DATE]\n\n**Status**: Draft\n\n**Input**: User description: \"$ARGUMENTS\"\n\n## User Scenarios & Testing *(mandatory)*\n\n<!--\n  IMPORTANT: User stories should be PRIORITIZED as user journeys ordered by importance.\n  Each user story/journey must be INDEPENDENTLY TESTABLE - meaning if you implement just ONE of them,\n  you should still have a viable MVP (Minimum Viable Product) that delivers value.\n\n  Assign priorities (P1, P2, P3, etc.) to each story, where P1 is the most critical.\n  Think of each story as a standalone slice of functionality that can be:\n  - Developed independently\n  - Tested independently\n  - Deployed independently\n  - Demonstrated to users independently\n-->\n\n### User Story 1 - [Brief Title] (Priority: P1)\n\n[Describe this user journey in plain language]\n\n**Why this priority**: [Explain the value and why it has this priority level]\n\n**Independent Test**: [Describe how this can be tested independently - e.g., \"Can be fully tested by [specific action] and delivers [specific value]\"]\n\n**Acceptance Scenarios**:\n\n1. **Given** [initial state], **When** [action], **Then** [expected outcome]\n2. **Given** [initial state], **When** [action], **Then** [expected outcome]\n\n---\n\n### User Story 2 - [Brief Title] (Priority: P2)\n\n[Describe this user journey in plain language]\n\n**Why this priority**: [Explain the value and why it has this priority level]\n\n**Independent Test**: [Describe how this can be tested independently]\n\n**Acceptance Scenarios**:\n\n1. **Given** [initial state], **When** [action], **Then** [expected outcome]\n\n---\n\n### User Story 3 - [Brief Title] (Priority: P3)\n\n[Describe this user journey in plain language]\n\n**Why this priority**: [Explain the value and why it has this priority level]\n\n**Independent Test**: [Describe how this can be tested independently]\n\n**Acceptance Scenarios**:\n\n1. **Given** [initial state], **When** [action], **Then** [expected outcome]\n\n---\n\n[Add more user stories as needed, each with an assigned priority]\n\n### Edge Cases\n\n<!--\n  ACTION REQUIRED: The content in this section represents placeholders.\n  Fill them out with the right edge cases.\n-->\n\n- What happens when [boundary condition]?\n- How does system handle [error scenario]?\n\n## Requirements *(mandatory)*\n\n<!--\n  ACTION REQUIRED: The content in this section represents placeholders.\n  Fill them out with the right functional requirements.\n-->\n\n### Functional Requirements\n\n- **FR-001**: System MUST [specific capability, e.g., \"allow users to create accounts\"]\n- **FR-002**: System MUST [specific capability, e.g., \"validate email addresses\"]\n- **FR-003**: Users MUST be able to [key interaction, e.g., \"reset their password\"]\n- **FR-004**: System MUST [data requirement, e.g., \"persist user preferences\"]\n- **FR-005**: System MUST [behavior, e.g., \"log all security events\"]\n\n*Example of marking unclear requirements:*\n\n- **FR-006**: System MUST authenticate users via [NEEDS CLARIFICATION: auth method not specified - email/password, SSO, OAuth?]\n- **FR-007**: System MUST retain user data for [NEEDS CLARIFICATION: retention period not specified]\n\n### Key Entities *(include if feature involves data)*\n\n- **[Entity 1]**: [What it represents, key attributes without implementation]\n- **[Entity 2]**: [What it represents, relationships to other entities]\n\n## Success Criteria *(mandatory)*\n\n<!--\n  ACTION REQUIRED: Define measurable success criteria.\n  These must be technology-agnostic and measurable.\n-->\n\n### Measurable Outcomes\n\n- **SC-001**: [Measurable metric, e.g., \"Users can complete account creation in under 2 minutes\"]\n- **SC-002**: [Measurable metric, e.g., \"System handles 1000 concurrent users without degradation\"]\n- **SC-003**: [User satisfaction metric, e.g., \"90% of users

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-4 && ls specs/ && echo \"===\" && cat .specify/init-options.json && echo \"===\" && ls .specify/memory/ 2>&1"
}
```

001-basic-chat-reliability
002-emotion-model
003-character-memory-prompt
===
{
  "ai": "opencode",
  "allow_symlinks": false,
  "feature_numbering": "sequential",
  "here": true,
  "integration": "opencode",
  "script": "sh",
  "speckit_version": "1.4.0"
}
===
constitution.md


**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-4 && sed -n '160,260p' STRUCTURE.md"
}
```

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
      "confidence_scale": 1.0
    },
    "fallback": { "mode": "neutral" }
  }
}
```

Правила интерпретации:
- `axis_map` сопоставляет оси провайдера с внутренними осями.
- `*_path` — простой JSON-path (`confidence`, `result.score`, `data.deltas.joy`).
- `delta_scale`/`confidence_scale` нормализуют диапазоны.
- После маппинга значения валидируются и клампятся: дельты в `[-1, 1]`, confidence в `[0, 1]`.
- Ошибка/таймаут/невалидный ответ оценщика не ломает чат: настроение не меняется (или применяется fallback), событие фиксируется в журнале.

Поддерживаемые режимы:
- `jev` — встроенный пресет по умолчанию.
- `http_json` — любой JSON HTTP API с настраиваемым маппингом.
- `openai_compatible` — LLM через OpenAI-совместимый API, возвращающая JSON.
- `rule_based` / `neutral` — локальный fallback.

В UI (вкладка настроек) нужен выбор провайдера, настройка маппинга и кнопка «Проверить оценщик» (показ сырого и нормализованного результата).

## Дополнительные зависимости (рекомендуемые)

Сверх базового стека из ТЗ:

- `pydantic-settings` — загрузка `.env` и typed settings.
- `python-dateutil` — удобный разбор дат из RSS.
- `pinia` (frontend) — управление состоянием чата/настроения/вкладок.

Опционально:

- `alembic` — миграции SQLite-схемы.
- `sse-starlette` — удобная обёртка для SSE (можно обойтись `StreamingResponse`).
- `tenacity` — контролируемые retry для RSS/оценщика.
- `ruff`, `pytest-cov` — качество и покрытие backend.
- `vitest`, `@vue/test-utils` — frontend-тесты.

## Практические заметки



---

## Assistant

_Thinking:_

**Preparing for spec creation**

Alright, I’ve got the context I need. I should check the constitution file, as the instructions mention it for project principles and governance constraints. I’ll also take a quick look at an existing spec to match the tone and level.

I’ve already checked the pre-execution stuff, like the `.specify/extensions.yml` file, and it’s not there, so that’s good.

Now, I need to create the spec directory, and since the existing feature numbers are 001-003, the next one will be 004.**Choosing the short name**

I’m thinking the short name should be something like "character-stories" or "character-life-stories." The user mentioned "Фича 004," but I’ll stick to the process, so the directory will be "004-...". I’ll go with "character-stories" to keep it concise.

I also need to remember that the branch creation hook didn’t run because there’s no extensions.yml. The command handles spec directory and file creation, not the hook.

I’ll quickly read the constitution and check spec 003’s header for style while I’m at it.**Preparing for spec creation**

Alright, I’ve got the context I need. I should check the constitution file, as the instructions mention it for project principles and governance constraints. I’ll also take a quick look at an existing spec to match the tone and level.

I’ve already checked the pre-execution stuff, like the `.specify/extensions.yml` file, and it’s not there, so that’s good.

Now, I need to create the spec directory, and since the existing feature numbers are 001-003, the next one will be 004.**Choosing the short name**

I’m thinking the short name should be something like "character-stories" or "character-life-stories." The user mentioned "Фича 004," but I’ll stick to the process, so the directory will be "004-...". I’ll go with "character-stories" to keep it concise.

I also need to remember that the branch creation hook didn’t run because there’s no extensions.yml. The command handles spec directory and file creation, not the hook.

I’ll quickly read the constitution and check spec 003’s header for style while I’m at it.

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-4 && sed -n '1,90p' .specify/memory/constitution.md"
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


**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-4 && sed -n '1,90p' specs/003-character-memory-prompt/spec.md"
}
```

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



---

## Assistant

_Thinking:_

**Writing feature spec**

Okay, I see the constitution and the 003 spec style. I should read the rest of the constitution to be sure, since it was cut off, but I’ve got the key principles. Also, the constitution mentions Python version per DECISIONS.md #1, which is 3.14. That’s not a blocker for this spec.

Now, the main task is to write the spec for feature 004 (character stories/own stories). I need to stay precise and grounded in the ТЗ.**Writing feature spec**

Okay, I need to focus on section 6 and the user description. I must respect scope boundaries, like "Отображение относится к фиче UI" and "Таймлайн доступен фронту через API." This depends on 001-003.

Key points from ТЗ §6: events happen between character conversations, they’re written to the timeline, and new stories are generated based on the timeline. Life events change mood and are written to the journal. Stories are marked as fiction and separated from news.

I also need to consider ТЗ §3 and §4, especially how interest and trust affect story generation. I’ll avoid leaking implementation details, but I’ll phrase the API capability as a requirement.**Writing the spec**

I need to keep the spec technology-agnostic and make reasonable defaults while documenting assumptions. There are a few ambiguities to address, like how life events impact mood and how many events to generate per gap. I’ll make assumptions and document them. For example, I’ll assume a configurable threshold for "enough time passed" and clarify that life events are recorded with a "life-event" reason.

I’ll also include the influence of trust/interest on storytelling, but keep it testable. The spec will be structured carefully, following the template, and I’ll include edge cases. Let’s get started!**Writing feature spec**

Okay, I see the constitution and the 003 spec style. I should read the rest of the constitution to be sure, since it was cut off, but I’ve got the key principles. Also, the constitution mentions Python version per DECISIONS.md #1, which is 3.14. That’s not a blocker for this spec.

Now, the main task is to write the spec for feature 004 (character stories/own stories). I need to stay precise and grounded in the ТЗ.**Writing feature spec**

Okay, I need to focus on section 6 and the user description. I must respect scope boundaries, like "Отображение относится к фиче UI" and "Таймлайн доступен фронту через API." This depends on 001-003.

Key points from ТЗ §6: events happen between character conversations, they’re written to the timeline, and new stories are generated based on the timeline. Life events change mood and are written to the journal. Stories are marked as fiction and separated from news.

I also need to consider ТЗ §3 and §4, especially how interest and trust affect story generation. I’ll avoid leaking implementation details, but I’ll phrase the API capability as a requirement.**Writing the spec**

I need to keep the spec technology-agnostic and make reasonable defaults while documenting assumptions. There are a few ambiguities to address, like how life events impact mood and how many events to generate per gap. I’ll make assumptions and document them. For example, I’ll assume a configurable threshold for "enough time passed" and clarify that life events are recorded with a "life-event" reason.

I’ll also include the influence of trust/interest on storytelling, but keep it testable. The spec will be structured carefully, following the template, and I’ll include edge cases. Let’s get started!

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-4 && mkdir -p specs/004-character-stories/checklists"
}
```

(no output)

---

## Assistant

_Thinking:_

**Writing the spec**

Okay, I need to write the spec now. I think I’ll use Python through the shell to keep it clean, or maybe just use heredoc — that works too.

I’ll make sure it’s solid and testable. The key functional requirements I need to cover are: detecting elapsed time since the last interaction, generating life events based on a timeline, checking for contradictions, writing to the timeline, and ensuring life events affect mood, which will be logged in the mood journal.**Defining functional requirements**

I need to define some functional requirements: trust affects how personal stories are shared, and interest influences how often the character brings up their own topics. Stories should be marked as fiction and stored separately from news. The timeline will be inserted into the prompt slot from feature 003. If generation or verification fails, the chat should continue. The timeline will be available to the frontend via API, but displaying it is out of scope. Also, no background ticks.

I should define entities like StoryEvent and Timeline Entry, but I need to avoid mentioning DB tables. Let’s get started.**Writing the spec**

Okay, I need to write the spec now. I think I’ll use Python through the shell to keep it clean, or maybe just use heredoc — that works too.

I’ll make sure it’s solid and testable. The key functional requirements I need to cover are: detecting elapsed time since the last interaction, generating life events based on a timeline, checking for contradictions, writing to the timeline, and ensuring life events affect mood, which will be logged in the mood journal.**Defining functional requirements**

I need to define some functional requirements: trust affects how personal stories are shared, and interest influences how often the character brings up their own topics. Stories should be marked as fiction and stored separately from news. The timeline will be inserted into the prompt slot from feature 003. If generation or verification fails, the chat should continue. The timeline will be available to the frontend via API, but displaying it is out of scope. Also, no background ticks.

I should define entities like StoryEvent and Timeline Entry, but I need to avoid mentioning DB tables. Let’s get started.

**Tool: shell**

**Input:**
```json
{
  "command": "cat > /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-4/specs/004-character-stories/spec.md << 'SPEC'\n# Feature Specification: Character Life Stories\n\n**Feature Branch**: `004-character-stories`  \n**Created**: 2026-12-10  \n**Status**: Draft  \n**Input**: User description: \"Фича 004: собственные истории персонажа (раздел 6 ТЗ.md). Между разговорами у персонажа происходят события с учётом прошедшего времени. Они генерируются при следующем обращении по времени с прошлого раза, без фоновых тиков, и пишутся в таймлайн. Новая история опирается на таймлайн, устойчивые черты и друзей персонажа и проверяется на противоречия с таймлайном. Если противоречие нужно по сюжету, оно объясняется в самой истории. События жизни меняют настроение через оценщик из фичи 002 и пишутся в журнал с причиной «событие». Насколько личную историю рассказывает персонаж, зависит от доверия, а как часто он сам поднимает темы, зависит от интереса (раздел 3). Истории помечены как вымысел и хранятся отдельно от новостей. Таймлайн подставляется в свой слот промпта из фичи 003. Если генерация или проверка истории не удалась, чат продолжает работать. Таймлайн доступен фронту через API. Отображение относится к фиче UI. Опирается на фичи 001–003. Ограничения и пути: AGENTS.md, STRUCTURE.md.\"\n\n## User Scenarios & Testing *(mandatory)*\n\n### User Story 1 - Character Lives Between Conversations (Priority: P1)\n\nA user returns to the chat after some time has passed. Before the character replies, the system notices the elapsed time since the previous interaction and generates one or more life events that plausibly happened to the character during that gap. The events are recorded in the character's timeline so the character has a continuous life story across sessions.\n\n**Why this priority**: This is the core value of the feature. Without off-screen life events generated on return, the character feels frozen between conversations and cannot share believable personal updates.\n\n**Independent Test**: Can be fully tested by completing a conversation, simulating a later return after a meaningful time gap, triggering the next user interaction, and confirming that new timeline entries appear for the gap period and are available for the character's next reply.\n\n**Acceptance Scenarios**:\n\n1. **Given** a previous interaction timestamp exists and a meaningful amount of time has passed, **When** the user sends the next message, **Then** the system generates life events for the elapsed period and stores them in the timeline before using them in reply context.\n2. **Given** a meaningful time gap has passed, **When** life events are generated, **Then** each stored event records when it happened within the gap, what happened, and that it is a fictional character story.\n3. **Given** the user returns after multiple separate gaps across different days, **When** they interact again after each gap, **Then** the timeline accumulates events in chronological order and reflects the character's ongoing life.\n4. **Given** no meaningful time has passed since the last interaction, **When** the user sends another message, **Then** the system does not create duplicate or filler life events for that same moment.\n\n---\n\n### User Story 2 - Life Events Shape Mood and Remain Safe on Failure (Priority: P1)\n\nWhen a life event happens to the character, it affects the character's current mood through the same emotion evaluation mechanism used for conversation (feature 002). Each resulting mood change is recorded in the mood journal with a reason that identifies it as a life event. If story generation or story consistency checking fails, the chat still continues and the user still receives a reply.\n\n**Why this priority**: Life events must influence how the character feels to make the character believable, and mood-journal traceability is required by the product. At the same time, story generation is an enhancement and must never break the core chat.\n\n**Independent Test**: Can be fully tested by generating a clearly positive or negative life event on return and confirming the mood state and mood journal record a life-event-caused change; separately, by forcing story generation or checking to fail and confirming the user message still gets a normal reply.\n\n**Acceptance Scenarios**:\n\n1. **Given** a life event is generated, **When** the event is processed, **Then** the system evaluates its emotional impact using the emotion evaluation mechanism from feature 002 and applies the result to the current mood.\n2. **Given** a life event changes mood, **When** the change is applied, **Then** the mood journal contains an entry that identifies the cause as a life event and links the change to that event.\n3. **Given** story generation fails, times out, or returns unusable output, **When** the user sends a message, **Then** no broken timeline entry is stored, mood is not changed by that failed event, and the chat reply continues normally.\n4. **Given** story consistency checking fails, **When** the user sends a message, **Then** the system does not store an unverified contradictory event and the chat reply continues normally.\n5. **Given** life-event mood evaluation fails, **When** the event is being processed, **Then** the system follows the established emotion-evaluation failure behavior (no invented mood change) and the chat reply continues normally.\n\n---\n\n### User Story 3 - Stories Are Consistent with Character and Timeline (Priority: P2)\n\nA returning user hears about events that make sense for this specific character. New stories are grounded in the character's stable traits, existing timeline, and friends/relationships. The system checks new stories against the timeline to avoid contradictions. If a contradiction is intentionally needed for a plot turn, the story itself explains the contradiction.\n\n**Why this priority**: Consistency is what makes the character feel real over time. Contradictory stories break trust and make the timeline unusable as context.\n\n**Independent Test**: Can be fully tested by seeding a character with known friends and timeline events, generating a new story after a time gap, and confirming the story references compatible facts and does not silently conflict with existing timeline entries.\n\n**Acceptance Scenarios**:\n\n1. **Given** a character has stable traits, friends, and existing timeline entries, **When** a new life event is generated, **Then** the event is compatible with those traits, relationships, and prior timeline facts.\n2. **Given** a newly generated story would contradict an existing timeline fact, **When** consistency checking runs, **Then** the system does not store the contradictory story as-is.\n3. **Given** a plot-relevant contradiction is intentionally introduced, **When** the story is stored, **Then** the story text includes an in-story explanation that makes the contradiction understandable in context.\n4. **Given** a generated story mentions a friend or relationship, **When** the story is stored, **Then** that friend or relationship matches the character's known relationships or is introduced in a way that does not conflict with existing character facts.\n\n---\n\n### User Story 4 - Character Shares Stories Based on Trust and Interest (Priority: P2)\n\nThe character uses life stories naturally in conversation. How personal or sensitive the shared story is depends on the current trust level: low trust yields casual, non-intimate updates, while higher trust allows more personal stories. How often the character proactively brings up their own life topics depends on the current interest level.\n\n**Why this priority**: This connects life stories to the existing emotional model and makes disclosure feel socially believable rather than random.\n\n**Independent Test**: Can be fully tested by placing the character in low-trust and high-trust states with available timeline events and confirming the level of personal disclosure differs; separately, by comparing low-interest and high-interest states and confirming proactive life-topic initiation differs.\n\n**Acceptance Scenarios**:\n\n1. **Given** timeline events exist and trust is low, **When** the character shares a life story, **Then** the shared content stays general and avoids intimate personal details.\n2. **Given** timeline events exist and trust is high, **When** the character shares a life story, **Then** the character may share a more personal story while remaining consistent with the timeline.\n3. **Given** interest is low, **When** the character responds, **Then** the character rarely initiates their own life topics unprompted.\n4. **Given** interest is high and relevant timeline events exist, **When** the character responds, **Then** the character is more likely to proactively bring up an appropriate life event or life topic.\n5. **Given** no suitable timeline event exists for proactive sharing, **When** the character responds, **Then** the character does not invent an off-timeline story on the spot and continues the conversation naturally.\n\n---\n\n### User Story 5 - Timeline Is Available as Context and Through the Client Interface (Priority: P3)\n\nThe character's timeline is usable by the system and visible to client applications. Timeline entries are included in the dedicated prompt slot reserved by feature 003 so replies can reflect recent life events. The timeline can be retrieved through the client interface; visual presentation of the timeline is handled by a later UI feature.\n\n**Why this priority**: Timeline access enables both coherent replies and future UI work. The data must be available even before the dedicated timeline screen exists.\n\n**Independent Test**: Can be fully tested by generating timeline entries, requesting the timeline through the client interface, and confirming the entries are returned; separately by confirming a reply context includes timeline content in the reserved prompt slot.\n\n**Acceptance Scenarios**:\n\n1. **Given** timeline entries exist, **When** the client requests the timeline, **Then** the system returns the stored entries in chronological order with enough information to identify when the event happened, what happened, and that it is fictional.\n2. **Given** timeline entries exist, **When** the character reply context is assembled, **Then** the timeline is inserted into the reserved timeline prompt slot defined by feature 003.\n3. **Given** no timeline entries exist, **When** the client requests the timeline or the prompt is assembled, **Then** the system returns an empty timeline/result and keeps the prompt valid without timeline content.\n4. **Given** timeline entries and news items both exist, **When** the client retrieves timeline data, **Then** only life-story timeline entries are returned and news items are not mixed into the timeline.\n\n---\n\n### Edge Cases\n\n- What happens when the elapsed time is very small (for example, a few seconds or minutes)? The system treats it as no meaningful gap and does not generate filler life events.\n- What happens when the elapsed time is very large (days or weeks)? The system generates a plausible, bounded set of life events that summarizes the gap without creating an excessive backlog.\n- What happens when there is no previous interaction timestamp (first-ever interaction)? The system does not invent a backfilled life history for a past gap and proceeds with normal chat.\n- What happens when story generation produces an event that conflicts with stable traits or known friends? The event is rejected or revised before storage so the timeline remains consistent.\n- What happens when a contradiction is needed for narrative continuity? The stored story includes an explicit in-story explanation; unexplained contradictions are not stored.\n- What happens when mood evaluation for a life event is unavailable? The event is not allowed to create an invented mood change; chat continues and the failure is handled safely.\n- What happens when the timeline prompt slot would become too large? Only the most relevant/recent timeline entries needed for the current reply are included, while the full timeline remains stored and retrievable through the client interface.\n- What happens when story generation is triggered twice for the same gap (for example, repeated/retried request)? The system does not create duplicate timeline events for an already processed gap.\n- What happens when a user asks about a private topic but trust is low? The character may acknowledge the topic but limits disclosure to non-intimate life-story details.\n- What happens when news and life stories are available at the same time? The system keeps them as separate sources: life stories remain fictional timeline entries, and news remains verifiable sourced content.\n\n## Requirements *(mandatory)*\n\n### Functional Requirements\n\n- **FR-001**: System MUST determine the elapsed time since the previous user interaction at the moment of the next user interaction, without using background ticks or scheduled polling.\n- **FR-002**: System MUST generate character life events only when the elapsed time represents a meaningful gap and MUST record generated events in the character timeline.\n- **FR-003**: Each timeline entry MUST include, at minimum: the event time or time period, event content, creation context indicating it was generated as an off-screen life event, and a fiction marker.\n- **FR-004**: System MUST generate new life events using the character's existing timeline, stable traits, and known friends/relationships as grounding context.\n- **FR-005**: System MUST check newly generated life events for contradictions against the existing timeline before storing them.\n- **FR-006**: If a contradiction is intentionally required by a story, the stored story MUST contain an explicit in-story explanation of that contradiction; unexplained contradictory events MUST NOT be stored.\n- **FR-007**: System MUST evaluate each stored life event's emotional impact through the emotion evaluation mechanism established by feature 002 and apply the resulting mood change to the current mood.\n- **FR-008**: System MUST record every mood change caused by a life event in the mood journal with a reason that identifies the cause as a life event.\n- **FR-009**: System MUST control life-story disclosure by current trust level: lower trust limits disclosure to non-intimate stories, while higher trust allows more personal stories.\n- **FR-010**: System MUST control proactive life-topic initiation by current interest level: lower interest reduces unprompted life-topic sharing, while higher interest increases it when suitable timeline events exist.\n- **FR-011**: System MUST keep fictional life stories separate from verifiable news items in storage, prompt context, and client-facing timeline retrieval.\n- **FR-012**: System MUST include relevant timeline content in the dedicated timeline slot of the prompt assembly defined by feature 003.\n- **FR-013**: System MUST make the timeline retrievable through a client-facing interface that returns timeline entries separately from news.\n- **FR-014**: If life-event generation, consistency checking, or mood evaluation for a life event fails, the system MUST continue the chat flow, MUST deliver the character reply without blocking on story recovery, and MUST NOT persist a broken or contradictory timeline entry.\n- **FR-015**: System MUST prevent duplicate timeline entries when the same elapsed gap is processed more than once.\n\n### Assumptions\n\n- A \"meaningful gap\" is a product-configurable threshold; for initial behavior, gaps shorter than a few minutes do not create life events, while longer gaps may create one or a small number of plausible events.\n- For very long gaps, the system prefers a small number of plausible summary-like events over an excessive day-by-day backlog.\n- The first interaction has no prior timestamp gap to process; the character's baseline backstory comes from stable traits, not auto-generated past-gap events.\n- \"Fiction\" means the event is part of the character's invented life story and is not presented as a verifiable real-world news fact.\n- Story consistency checking is performed by the system before timeline storage; the exact checking method is an implementation decision.\n- The client-facing timeline interface exposes stored timeline data; timeline visualization and screen layout are out of scope for this feature (UI feature).\n- Trust and interest thresholds/curves reuse the existing emotion/state model from features 002 and 003; this feature defines how those values influence story disclosure and initiative, not new emotion axes.\n\n### Key Entities *(include if feature involves data)*\n\n- **Life Story Event (Timeline Entry)**: A fictional event in the character's off-screen life. Key attributes: event time/period, narrative content, fiction marker, source context (generated from elapsed gap), optional related friends/subjects, optional mood-impact summary, and optional contradiction explanation.\n- **Timeline**: The chronological collection of life story events for the character. It is separate from news and separate from conversation transcript.\n- **Story Generation Context**: The information used to create a new event: elapsed time gap, existing timeline, stable character traits, known friends/relationships, and current mood/trust/interest signals relevant to disclosure.\n- **Life-Event Mood Journal Entry**: A mood journal record caused by a life story event, including the reason categorized as a life event and the applied mood change trace.\n\n## Success Criteria *(mandatory)*\n\n### Measurable Outcomes\n\n- **SC-001**: In a test where a meaningful time gap is simulated before the next interaction, at least one new timeline entry is created for that gap in 95% of successful runs.\n- **SC-002**: In consistency review scenarios with a seeded timeline, 100% of stored life events are either consistent with existing timeline facts or contain an explicit in-story explanation for an intentional contradiction.\n- **SC-003**: In failure-injection scenarios (story generation failure, consistency-check failure, or life-event mood evaluation failure), 100% of user messages still receive a normal chat response and no broken timeline entry is stored.\n- **SC-004**: In scenarios where a generated life event has a clear emotional direction, the mood journal records a corresponding life-event-caused change in 95% of successful runs.\n- **SC-005**: In controlled trust-level scenarios, reviewers can distinguish low-trust and high-trust story disclosure correctly in at least 90% of evaluated cases.\n- **SC-006**: In controlled interest-level scenarios, the character proactively raises an own life topic at least twice as often in high-interest conditions as in low-interest conditions when suitable timeline events exist.\n- **SC-007**: 100% of client timeline retrieval results contain only fictional timeline entries and no verifiable news items.\nSPEC\n"
}
```

(no output)

---

## Assistant

_Thinking:_

**Validating spec and checklist**

Okay, I’ve written the spec, but now I need to create a checklist to validate it. I’ll quickly search for any [NEEDS CLARIFICATION] markers to make sure everything’s clear. Once that’s done, I’ll create the checklist file.

I also need to write the feature.json with the resolved path, as the instructions said to persist it to `.specify/feature.json`.

Alright, let’s get started on these tasks!**Validating spec and checklist**

Okay, I’ve written the spec, but now I need to create a checklist to validate it. I’ll quickly search for any [NEEDS CLARIFICATION] markers to make sure everything’s clear. Once that’s done, I’ll create the checklist file.

I also need to write the feature.json with the resolved path, as the instructions said to persist it to `.specify/feature.json`.

Alright, let’s get started on these tasks!

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-4 && grep -n \"NEEDS CLARIFICATION\" specs/004-character-stories/spec.md || echo \"NO_CLARIFICATIONS\""
}
```

NO_CLARIFICATIONS


**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-4 && cat > .specify/feature.json << 'JSON'\n{\n  \"feature_directory\": \"specs/004-character-stories\"\n}\nJSON\n"
}
```

(no output)

---

## Assistant

_Thinking:_

**Reviewing spec against checklist**

I need to validate the spec against the checklist. Let me go through it step by step.

For content quality, I made sure not to mention specific implementation details like FastAPI, SQLAlchemy, or SQLite. Instead, I used terms like "client-facing interface" and "client-facing timeline retrieval," which are more about capability than tech specifics. The user mentioned "API," but I kept it tech-agnostic. The constraint about "without using background ticks or scheduled polling" is more about behavior, not implementation, so that’s fine.**Validating requirements**

I’m reviewing the checklist now. The user value and business needs are covered, and the document is mostly written for non-technical stakeholders. All mandatory sections are done.

For requirement completeness, there are no "NEEDS CLARIFICATION" markers left. Some terms like "meaningful gap" and "relevant timeline content" are a bit soft, but they’re still testable. Success criteria are measurable and tech-agnostic. All acceptance scenarios and edge cases are defined, and the scope is clear.

I’ll make sure to update FR-008 to say "mood journal" as a product concept, not implementation. Time to write the checklist!**Reviewing spec against checklist**

I need to validate the spec against the checklist. Let me go through it step by step.

For content quality, I made sure not to mention specific implementation details like FastAPI, SQLAlchemy, or SQLite. Instead, I used terms like "client-facing interface" and "client-facing timeline retrieval," which are more about capability than tech specifics. The user mentioned "API," but I kept it tech-agnostic. The constraint about "without using background ticks or scheduled polling" is more about behavior, not implementation, so that’s fine.**Validating requirements**

I’m reviewing the checklist now. The user value and business needs are covered, and the document is mostly written for non-technical stakeholders. All mandatory sections are done.

For requirement completeness, there are no "NEEDS CLARIFICATION" markers left. Some terms like "meaningful gap" and "relevant timeline content" are a bit soft, but they’re still testable. Success criteria are measurable and tech-agnostic. All acceptance scenarios and edge cases are defined, and the scope is clear.

I’ll make sure to update FR-008 to say "mood journal" as a product concept, not implementation. Time to write the checklist!

**Tool: shell**

**Input:**
```json
{
  "command": "cat > /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-4/specs/004-character-stories/checklists/requirements.md << 'MD'\n# Specification Quality Checklist: Character Life Stories\n\n**Purpose**: Validate specification completeness and quality before proceeding to planning\n**Created**: 2026-12-10\n**Feature**: [spec.md](../spec.md)\n\n## Content Quality\n\n- [x] No implementation details (languages, frameworks, APIs)\n- [x] Focused on user value and business needs\n- [x] Written for non-technical stakeholders\n- [x] All mandatory sections completed\n\n## Requirement Completeness\n\n- [x] No [NEEDS CLARIFICATION] markers remain\n- [x] Requirements are testable and unambiguous\n- [x] Success criteria are measurable\n- [x] Success criteria are technology-agnostic (no implementation details)\n- [x] All acceptance scenarios are defined\n- [x] Edge cases are identified\n- [x] Scope is clearly bounded\n- [x] Dependencies and assumptions identified\n\n## Feature Readiness\n\n- [x] All functional requirements have clear acceptance criteria\n- [x] User scenarios cover primary flows\n- [x] Feature meets measurable outcomes defined in Success Criteria\n- [x] No implementation details leak into specification\n\n## Notes\n\n- Validation pass 1: all items passed.\n- No [NEEDS CLARIFICATION] markers were needed; reasonable defaults were recorded in Assumptions (meaningful-gap threshold, long-gap summarization, first-interaction behavior, fiction definition, trust/interest reuse).\n- Scope boundary preserved: timeline visualization/screen layout explicitly out of scope (UI feature); feature depends on 001-003 as stated.\n- The spec uses \"client-facing interface\" (capability) rather than naming transport/stack technologies.\nMD\n"
}
```

(no output)

---

## Assistant

_Thinking:_

**Double-checking execution steps**

I need to make sure I followed the "Mandatory Post-Execution Hooks" section. I already checked, and `.specify/extensions.yml` doesn't exist, so I can skip that part.

The instructions mentioned invoking the hook, but there aren't any hooks here.

I also need to confirm that the spec directory was created as `specs/004-character-stories`, which matches the numbering after 003. Yep, that's good.

Lastly, I removed the placeholder guidance comments from the template and replaced them with the correct content.**Preparing the report**

I set the "Feature Branch" to `004-character-stories`, which seems reasonable.

The branch creation hook didn’t run since there’s no extensions.yml, so no branch was created, but the spec directory was created with the command.

Now, I need to report completion. I’ll keep it clear and concise, including the requested info and mentioning readiness for the next phase.

I’ll also briefly mention the small assumptions I made, just so the user is aware, but I’ll keep it compact.

I’ll confirm that the feature.json was written (it was). Time to structure the response.**Double-checking execution steps**

I need to make sure I followed the "Mandatory Post-Execution Hooks" section. I already checked, and `.specify/extensions.yml` doesn't exist, so I can skip that part.

The instructions mentioned invoking the hook, but there aren't any hooks here.

I also need to confirm that the spec directory was created as `specs/004-character-stories`, which matches the numbering after 003. Yep, that's good.

Lastly, I removed the placeholder guidance comments from the template and replaced them with the correct content.**Preparing the report**

I set the "Feature Branch" to `004-character-stories`, which seems reasonable.

The branch creation hook didn’t run since there’s no extensions.yml, so no branch was created, but the spec directory was created with the command.

Now, I need to report completion. I’ll keep it clear and concise, including the requested info and mentioning readiness for the next phase.

I’ll also briefly mention the small assumptions I made, just so the user is aware, but I’ll keep it compact.

I’ll confirm that the feature.json was written (it was). Time to structure the response.

**Feature directory (SPECIFY_FEATURE_DIRECTORY):** `specs/004-character-stories`  
**Spec file (SPEC_FILE):** `specs/004-character-stories/spec.md`  
**Checklist:** `specs/004-character-stories/checklists/requirements.md` (`.specify/feature.json` updated to point to the feature directory)

**Hook checks:**
- `.specify/extensions.yml` not found — no `before_specify` / `after_specify` hooks to run (skipped).
- No git branch created by this command (branching is hook-owned); spec directory/file were created by this command as required.

**Checklist results (validation pass 1):** all items passed
- Content quality: 4/4 passed (no implementation details; user/business-focused; non-technical; mandatory sections complete)
- Requirement completeness: 8/8 passed (no `[NEEDS CLARIFICATION]` markers; testable requirements; measurable/tech-agnostic success criteria; scenarios + edge cases covered; scope/dependencies/assumptions documented)
- Feature readiness: 4/4 passed

**Spec highlights (from your input / ТЗ §6, §3):**
- Life events generated on next interaction from elapsed time (no background ticks), written to timeline.
- New stories grounded in timeline + stable traits + friends; contradiction check before storage; intentional contradictions must be explained in-story.
- Life-event mood impact applied via feature-002 emotion evaluation path and recorded in mood journal as a life-event cause; failures do not break chat or persist broken entries.
- Trust controls how personal disclosure is; interest controls proactive life-topic initiation.
- Stories marked as fiction and kept separate from news; timeline inserted into feature-003 prompt slot; timeline exposed via client-facing interface (UI display out of scope).
- Dependencies: features 001–003.

**Readiness:** Ready for `/speckit.plan` (or `/speckit.clarify` if you want to tighten any assumptions, e.g. the “meaningful gap” threshold/long-gap summarization policy).

---

## User

## User Input

```text
учитывай cтруктуру  в @STRUCTURE.md и дизайн в @design/ 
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

---

## Assistant

_Thinking:_

**Planning feature 004**

Okay, the user wants the plan for feature 004, and they specifically mentioned `STRUCTURE.md` and `design/`. I need to follow the plan workflow.

First, I’ll run the setup script from the repo root. I also need to check for any pre-execution hooks, though I already know there’s no `extensions.yml`.

I’ll read the design README and the relevant design files, but I’ll be selective since the AGENTS say to only read the README.**Considering design constraints**

The plan is mostly backend/data/prompt-related, but the user mentioned design, so I need to consider design constraints. For example, the timeline display is a UI feature, but the API should support what the UI needs. Also, stories are marked as fiction and visually separated from news, which is a design constraint.

I’ll read the design README and STYLEGUIDE/tokens.css at least. Meanwhile, I’ll run the setup and read the necessary files in parallel.**Planning feature 004**

Okay, the user wants the plan for feature 004, and they specifically mentioned `STRUCTURE.md` and `design/`. I need to follow the plan workflow.

First, I’ll run the setup script from the repo root. I also need to check for any pre-execution hooks, though I already know there’s no `extensions.yml`.

I’ll read the design README and the relevant design files, but I’ll be selective since the AGENTS say to only read the README.**Considering design constraints**

The plan is mostly backend/data/prompt-related, but the user mentioned design, so I need to consider design constraints. For example, the timeline display is a UI feature, but the API should support what the UI needs. Also, stories are marked as fiction and visually separated from news, which is a design constraint.

I’ll read the design README and STYLEGUIDE/tokens.css at least. Meanwhile, I’ll run the setup and read the necessary files in parallel.

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-4 && .specify/scripts/bash/setup-plan.sh --json"
}
```

Copied plan template to /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-4/specs/004-character-stories/plan.md
{"FEATURE_SPEC":"/home/undeadguy/orca/workspaces/cach_factories_testcase/spec-4/specs/004-character-stories/spec.md","IMPL_PLAN":"/home/undeadguy/orca/workspaces/cach_factories_testcase/spec-4/specs/004-character-stories/plan.md","FEATURE_DIR":"/home/undeadguy/orca/workspaces/cach_factories_testcase/spec-4/specs/004-character-stories","BRANCH":"004-character-stories"}


**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-4 && sed -n '1,220p' design/README.md"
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
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-4 && sed -n '1,220p' design/STYLEGUIDE.md"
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


---

## Assistant

_Thinking:_

**Executing the plan workflow**

Okay, I have the design context and the user’s request to consider the structure in @STRUCTURE.md and the design in @design/. Now, I need to follow through with the plan workflow.

I’ve already run `setup-plan.sh` and got the paths. Next, I’ll read through the plan template (it was copied). I’ve read part of the constitution, but I should go through the rest to be thorough. I’ll also check the spec I just wrote.**Reading in parallel**

Okay, I think it makes sense to read the plan template, the rest of the constitution, and the spec I just wrote all at once. That way, I can get a full picture of everything without jumping back and forth too much. I’ll keep track of what I’ve read and make sure I don’t miss anything important. Hopefully, this will help me stay efficient and organized!**Executing the plan workflow**

Okay, I have the design context and the user’s request to consider the structure in @STRUCTURE.md and the design in @design/. Now, I need to follow through with the plan workflow.

I’ve already run `setup-plan.sh` and got the paths. Next, I’ll read through the plan template (it was copied). I’ve read part of the constitution, but I should go through the rest to be thorough. I’ll also check the spec I just wrote.**Reading in parallel**

Okay, I think it makes sense to read the plan template, the rest of the constitution, and the spec I just wrote all at once. That way, I can get a full picture of everything without jumping back and forth too much. I’ll keep track of what I’ve read and make sure I don’t miss anything important. Hopefully, this will help me stay efficient and organized!

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-4 && sed -n '1,260p' specs/004-character-stories/plan.md"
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
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-4 && sed -n '90,170p' .specify/memory/constitution.md"
}
```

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
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-4 && sed -n '1,260p' specs/003-character-memory-prompt/plan.md"
}
```

# Implementation Plan: Character Memory and Prompt Assembly

**Branch**: `003-character-memory-prompt` | **Date**: 2026-12-10 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/003-character-memory-prompt/spec.md`

## Summary

Add a dedicated memory layer (facts about user/character/friends) and
conversation summaries, then assemble the reply prompt from separate TЗ data
layers: stable character traits, current mood (feature 002), and memory. After
each completed exchange, extract important facts and refresh the conversation
summary outside the user-visible reply path. Expose memory facts to the client
interface (list/delete) for the future Memory tab (feature 007). Remove persona
duplication so the character persona has one canonical runtime source.

Technical approach: new `MemoryFact` (+ `ConversationSummary`) SQLAlchemy models
and schemas; `memory_service.py` for extraction, dedup/update, relevance
selection, and summarization; extend `services/prompt_builder.py` with a memory
block and reserved empty slots for stories (004) and news (005); hook
post-reply background memory processing in `chat_service.py` using a fresh DB
session so failures never block or delay the reply; add `GET/DELETE /api/memory`
endpoints; keep LLM access behind the existing OpenAI-compatible client and make
extraction/summarization prompts isolated in `llm/prompts.py`.

## Technical Context

**Language/Version**: Python 3.14 (per `AGENTS.md`, confirmed in `DECISIONS.md` 2026-12-08) + TypeScript 5.x (Vue 3 existing frontend; no Memory tab UI in this feature)  
**Primary Dependencies**: FastAPI, Uvicorn, Pydantic, SQLAlchemy 2 (async), aiosqlite, openai SDK (existing LLM path / OpenAI-compatible), httpx/respx for tests; Vue 3/Vite existing  
**Storage**: SQLite single-file DB (existing) + new tables `memory_facts` and `conversation_summaries`  
**Testing**: pytest, pytest-asyncio, respx (mock LLM HTTP), ruff, mypy  
**Target Platform**: Linux server backend + browser frontend, Docker Compose  
**Project Type**: web application (`backend/` + `frontend/`)  
**Performance Goals**: Memory extraction/summarization adds 0 ms to user-visible reply start/completion; fact list/delete responds in normal API time for MVP data sizes  
**Constraints**: Facts extracted after each completed exchange; no duplicates; superseded facts updated; only relevant facts + past-conversation summary in prompt (no full raw history by default); prompt blocks separated by layer with empty slots for stories/news; persona single canonical source (no `CharacterProfile.system_prompt` vs `character_system.txt` runtime duplication); extraction/summarization failure => chat continues, no corrupted memory, no reply delay; secrets only in `.env`  
**Scale/Scope**: Single default character, single default conversation (MVP); memory list/delete API; no Memory tab UI (feature 007)

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle / Gate | Status | Notes |
|---|---|---|
| I. Source Priority and Naivety | PASS | Spec/plan follow `ТЗ.md` §2/§5, `STRUCTURE.md`, `design/`, `AGENTS.md` priority. No product contradiction found. Implementation-detail choices (relevance selection heuristic, summary cadence, async hook) are documented in `research.md`; no unresolved `[NEEDS CLARIFICATION]`. |
| II. Declared Stack and Replaceable Integrations | PASS | Uses declared stack only. LLM calls reuse existing OpenAI-compatible client/config; fact extraction/summarization prompts are isolated and mockable (`respx`). No provider-specific logic in core flow. |
| III. Quality Gates | PASS | Plan includes pytest/pytest-asyncio unit+integration tests (including LLM failure paths), ruff, mypy, and preservation of `ТЗ.md` §11 scenario. |
| IV. Secrets and Privacy Hygiene | PASS | No new secrets; LLM keys remain env-only; memory API responses contain only user-relevant fact data, no provider secrets. |
| V. Code Clarity and Traceable Changes | PASS | English identifiers/docstrings/types; Russian user-facing text only where applicable; small modules; no gratuitous files. |
| Data model compatibility | PASS | Preserves 3-layer model (`CharacterProfile` stable traits, `MoodState` current mood, memory facts/summaries/messages). Story/news remain separate future layers. |
| Design fidelity (scope) | PASS | Memory tab UI is feature 007; this feature exposes data/API and prompt behavior only. |

**Gate result (pre-Phase 0): PASS.**

## Project Structure

### Documentation (this feature)

```text
specs/003-character-memory-prompt/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output
│   └── memory-api.yaml
└── tasks.md             # Phase 2 output (/speckit.tasks - NOT created here)
```

### Source Code (repository root)

```text
backend/
└── app/
    ├── main.py                        # EXTEND: register api/memory router
    ├── dependencies.py                # EXTEND: DI for MemoryService (optional thin wiring)
    ├── models/
    │   ├── __init__.py                # EXTEND: import MemoryFact, ConversationSummary
    │   └── memory.py                  # NEW: MemoryFact + ConversationSummary ORM models
    ├── schemas/
    │   ├── __init__.py                # EXTEND as needed
    │   └── memory.py                  # NEW: memory list/delete response schemas
    ├── api/
    │   └── memory.py                  # NEW: GET /api/memory, DELETE /api/memory/{fact_id}
    ├── services/
    │   ├── chat_service.py            # EXTEND: schedule post-reply memory processing; pass memory block inputs to prompt builder
    │   ├── memory_service.py          # NEW: extract facts, dedupe/update, summarize, select relevant context
    │   └── prompt_builder.py          # EXTEND: add memory block + reserved empty stories/news slots
    ├── llm/
    │   └── prompts.py                 # EXTEND: extraction/summarization prompt templates; keep stub prompt compatibility
    └── prompts/
        └── character_system.txt       # KEEP as default persona seed text (single text source); runtime uses profile.system_prompt

backend/tests/
├── conftest.py                        # EXTEND: memory fixtures/helpers as needed
├── unit/
│   ├── test_memory_service.py         # NEW: dedupe/update, relevance selection, failure-safe behavior
│   └── test_prompt_builder.py         # EXTEND/NEW: layer blocks, memory block, empty story/news slots, no full raw history by default
└── integration/
    ├── test_memory_flow.py            # NEW: extract fact, list, delete, next reply uses remaining memory
    ├── test_chat_persist_before_llm.py # existing (must remain green)
    ├── test_chat_sse.py               # existing (must remain green)
    └── test_evaluator_failure.py      # existing (must remain green)

frontend/
└── src/                               # no required UI changes for feature 003 (Memory tab is 007)
```

**Structure Decision**: Web application (`backend/` + `frontend/`), aligned with
`STRUCTURE.md`. Feature 003 adds only the memory/prompt paths listed above;
story/news/style/settings endpoints remain out of scope.

## Alignment Notes (STRUCTURE.md)

- `STRUCTURE.md` lists `models/memory.py`, `schemas/memory.py`, `api/memory.py`,
  `services/memory_service.py`, and `tests/integration/test_memory_flow.py` — all
  planned here.
- `STRUCTURE.md` lists `llm/prompts.py` templates for fact extraction and
  generation/checking flows; this feature adds fact-extraction and conversation
  summary templates there.
- `STRUCTURE.md` shows `ChatService` flow including memory extraction after
  answer. Plan keeps this but makes it non-blocking and failure-safe (ТЗ §5/§9,
  feature spec FR-008/FR-011).
- `STRUCTURE.md` says "В UI доступны просмотр и удаление" for memory; feature
  003 delivers client-facing API; Memory tab UI remains feature 007 (spec).
- Persona source decision: runtime prompt assembly already uses
  `CharacterProfile.system_prompt`; bootstrap seeds it from
  `app/prompts/character_system.txt`. Plan removes runtime duplication by making
  `character_system.txt` the seed/default text only and ensuring no second
  runtime prompt source is consulted for normal replies. (See `research.md`.)

## Complexity Tracking

No constitution violations requiring justification.

## Phase 0: Research Output

See [research.md](./research.md). Key decisions:
- Post-reply async memory processing with fresh DB session (no reply delay).
- LLM JSON extraction + deterministic subject/fact_key dedupe-update.
- Deterministic relevance selection (no embeddings) and bounded recent message window.
- Dedicated `ConversationSummary` model for past-conversation summary.
- `CharacterProfile.system_prompt` as canonical runtime persona; `character_system.txt` as seed default only.
- Memory API: `GET /api/memory`, `DELETE /api/memory/{fact_id}`.

## Phase 1: Design Output

- [data-model.md](./data-model.md): MemoryFact, ConversationSummary, ReplyContext composition, validation/state transitions.
- [contracts/memory-api.yaml](./contracts/memory-api.yaml): memory list/delete contract.
- [quickstart.md](./quickstart.md): validation scenarios and quality commands.

## Post-Design Constitution Check

| Principle / Gate | Status | Notes |
|---|---|---|
| I. Source Priority and Naivety | PASS | No unresolved contradictions. Design choices documented in `research.md`; persona duplication resolved per feature request. |
| II. Declared Stack and Replaceable Integrations | PASS | Reuses existing OpenAI-compatible client; no provider lock-in; mockable via respx. |
| III. Quality Gates | PASS | Tests cover extraction failure, dedupe/update, prompt composition, API list/delete, and 001/002 regressions. |
| IV. Secrets and Privacy Hygiene | PASS | No secrets in contracts/models/logging plan; env-only keys unchanged. |
| V. Code Clarity and Traceable Changes | PASS | Small typed modules; English code/docstrings; Russian user-safe messages where needed. |

**Gate result (post-Phase 1): PASS.**


---

## Assistant

_Thinking:_

**Planning feature 004**

Okay, I’ve got the setup info and templates, so now I need to focus on creating the plan for feature 004. The user mentioned checking the structure in @STRUCTURE.md and the design in @design/. I’ll follow the plan workflow step by step: filling out the Technical Context, Constitution Check, Phase 0 research.md, Phase 1 data-model.md, contracts/, quickstart.md, and then re-checking the constitution. I want to be efficient but thorough, making sure I write all the necessary artifacts. I also need to consider the design constraints for this feature.**Exploring feature 004 design and structure**

Okay, the design specifies that fiction uses certain color markers and a stamp for "вымысел." Since this feature is backend/API-focused, I need to ensure the API and data carry the fiction marker separately from news, so the UI can render it correctly later. The design also mentions a `FictionBlock` component in the STYLEGUIDE. The timeline API should return enough fields for the UI to display time, content, and the fiction stamp. I also need to respect the structure in STRUCTURE.md, which includes various files and services. I'll check the existing code and interfaces to make the plan more concrete.**Planning feature 004**

Okay, I’ve got the setup info and templates, so now I need to focus on creating the plan for feature 004. The user mentioned checking the structure in @STRUCTURE.md and the design in @design/. I’ll follow the plan workflow step by step: filling out the Technical Context, Constitution Check, Phase 0 research.md, Phase 1 data-model.md, contracts/, quickstart.md, and then re-checking the constitution. I want to be efficient but thorough, making sure I write all the necessary artifacts. I also need to consider the design constraints for this feature.**Exploring feature 004 design and structure**

Okay, the design specifies that fiction uses certain color markers and a stamp for "вымысел." Since this feature is backend/API-focused, I need to ensure the API and data carry the fiction marker separately from news, so the UI can render it correctly later. The design also mentions a `FictionBlock` component in the STYLEGUIDE. The timeline API should return enough fields for the UI to display time, content, and the fiction stamp. I also need to respect the structure in STRUCTURE.md, which includes various files and services. I'll check the existing code and interfaces to make the plan more concrete.

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-4 && ls backend/app/services/ backend/app/models/ backend/app/api/ backend/app/schemas/ backend/app/llm/ backend/app/emotions/ 2>&1 | tail -60"
}
```

backend/app/api/:
chat.py
__init__.py
memory.py
mood.py

backend/app/emotions/:
engine.py
formulas.py
__init__.py
types.py

backend/app/llm/:
client.py
__init__.py
prompts.py

backend/app/models/:
character.py
emotion_log.py
__init__.py
memory.py
message.py
mood.py

backend/app/schemas/:
chat.py
evaluator.py
__init__.py
memory.py
mood.py

backend/app/services/:
character_bootstrap.py
chat_service.py
__init__.py
memory_service.py
mood_service.py
prompt_builder.py


**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-4 && sed -n '1,220p' backend/app/services/prompt_builder.py"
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

from collections.abc import Mapping, Sequence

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


def format_stories_block(stories: Sequence[object] | str | None = None) -> str:
    """Format the reserved stories slot (feature 004).

    Returns an explicit empty placeholder when no stories are provided.
    """
    if stories is None:
        return _EMPTY_STORIES_BLOCK
    if isinstance(stories, str):
        text = stories.strip()
        return (
            f"Сюжетные истории (слот, feature 004):\n{text}"
            if text
            else _EMPTY_STORIES_BLOCK
        )
    items = [str(item).strip() for item in stories if str(item).strip()]
    if not items:
        return _EMPTY_STORIES_BLOCK
    lines = ["Сюжетные истории (слот, feature 004):"]
    lines.extend(f"- {item}" for item in items)
    return "\n".join(lines)


def format_news_block(news: Sequence[object] | str | None = None) -> str:
    """Format the reserved news slot (feature 005).

    Returns an explicit empty placeholder when no news items are provided.
    """
    if news is None:
        return _EMPTY_NEWS_BLOCK
    if isinstance(news, str):
        text = news.strip()
        return f"Новости (слот, feature 005):\n{text}" if text else _EMPTY_NEWS_BLOCK
    items = [str(item).strip() for item in news if str(item).strip()]
    if not items:
        return _EMPTY_NEWS_BLOCK
    lines = ["Новости (слот, feature 005):"]
    lines.extend(f"- {item}" for item in items)
    return "\n".join(lines)


def _select_recent_history(
    history: Sequence[Mapping[str, str]],
    *,
    max_history_messages: int,
) -> list[Mapping[str, str]]:
    """Return the bounded recent message window.

    Full raw history is not injected by default. When the history is longer
    than the bound, only the most recent messages are kept.
    """
    if max_history_messages < 0:
        raise ValueError("max_history_messages must be >= 0")
    if max_history_messages == 0:
        return []
    if len(history) <= max_history_messages:
        return list(history)
    return list(history[-max_history_messages:])


def build_reply_messages(
    *,
    history: Sequence[Mapping[str, str]],
    user_message: str,
    persona: str,
    mood: EmotionVector | None = None,
    memory_facts: Sequence[object] | None = None,
    memory_summary: str | None = None,
    stories: Sequence[object] | str | None = None,
    news: Sequence[object] | str | None = None,
    max_history_messages: int = DEFAULT_MAX_HISTORY_MESSAGES,
) -> list[dict[str, str]]:
    """Build an OpenAI-style message list with separated context blocks.

    Block order:
    1. Stable persona (system)
    2. Current mood with Russian axis labels (system)
    3. Memory block: relevant facts + past-conversation summary (system)
    4. Reserved stories slot (feature 004, system placeholder)
    5. Reserved news slot (feature 005, system placeholder)
    6. Bounded recent completed-message window
    7. Current user message

    Domain role ``character`` is mapped to OpenAI ``assistant``. Unsupported
    history roles raise ``ValueError``.

    Full raw history is not injected by default: only the most recent
    ``max_history_messages`` history items are included.
    """
    mood_vector: EmotionVector = mood if mood is not None else _NEUTRAL_MOOD

    messages: list[dict[str, str]] = [
        {"role": "system", "content": persona},
        {"role": "system", "content": format_mood_block(mood_vector)},
        {
            "role": "system",
            "content": format_memory_block(
                memory_facts=memory_facts,
                memory_summary=memory_summary,
            ),
        },
        {"role": "system", "content": format_stories_block(stories)},


**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-4 && sed -n '1,220p' backend/app/services/chat_service.py"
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
    ) -> None:
        self._session = session
        self._llm_client = llm_client
        self._mood_service = mood_service
        self._safe_evaluator = safe_evaluator
        self._memory_service = memory_service or MemoryService(
            llm_client=llm_client,  # type: ignore[arg-type]
        )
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

            yield sse.reply_started(
                message_id=user_message.id,
                reply_message_id=reply.id,
            )



---

## Assistant

_Thinking:_

**Exploring services and models**

I need to dive deeper into chat_service and prompt_builder, along with memory_service, mood_service, and the character model. I also want to get a better grasp of the story schema and model expectations. Plus, I’m curious about how mood is applied and how the evaluator fits into everything. I think I’ll read through them all at once to get a clearer picture of how they all work together.**Exploring services and models**

I need to dive deeper into chat_service and prompt_builder, along with memory_service, mood_service, and the character model. I also want to get a better grasp of the story schema and model expectations. Plus, I’m curious about how mood is applied and how the evaluator fits into everything. I think I’ll read through them all at once to get a clearer picture of how they all work together.

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-4 && sed -n '220,340p' backend/app/services/prompt_builder.py"
}
```

        {"role": "system", "content": format_stories_block(stories)},
        {"role": "system", "content": format_news_block(news)},
    ]

    recent_history = _select_recent_history(
        history,
        max_history_messages=max_history_messages,
    )
    for item in recent_history:
        role = item["role"]
        mapped = _DOMAIN_ROLE_TO_OPENAI.get(role)
        if mapped is None:
            raise ValueError(f"Unsupported message role: {role!r}")
        messages.append({"role": mapped, "content": item["content"]})

    messages.append({"role": "user", "content": user_message})
    return messages


**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-4 && sed -n '340,520p' backend/app/services/chat_service.py"
}
```

                    now=now,
                )
                mood_vector = apply_result.mood

        memory_context = await self._load_memory_context_safe(user_message)

        return build_reply_messages(
            history=history,
            user_message=user_message.content,
            persona=profile.system_prompt,
            mood=mood_vector,
            memory_facts=memory_context.facts,
            memory_summary=memory_context.summary_text,
        )

    async def _load_persona_and_memory(
        self,
        *,
        user_message: MessageModel,
    ) -> tuple[str | None, MemoryContext]:
        """Load canonical persona (if available) and memory for fallback paths."""
        persona: str | None = None
        try:
            profile = await self._session.get(CharacterProfile, DEFAULT_CHARACTER_ID)
            if profile is not None and profile.system_prompt.strip():
                persona = profile.system_prompt
        except Exception:
            logger.exception("Failed to load character profile for prompt fallback")
        memory_context = await self._load_memory_context_safe(user_message)
        return persona, memory_context

    async def _load_memory_context_safe(
        self,
        user_message: MessageModel,
    ) -> MemoryContext:
        """Load relevant memory context; never raise into the chat path."""
        try:
            return await self._memory_service.load_memory_context(
                self._session,
                character_id=DEFAULT_CHARACTER_ID,
                conversation_id=user_message.conversation_id,
                current_message=user_message.content,
            )
        except Exception:
            logger.exception("Memory context load failed; continuing without memory")
            return MemoryContext(facts=[], summary_text=None)

    def _schedule_memory_processing(
        self,
        *,
        character_id: str,
        conversation_id: str,
        user_message_id: str,
        user_message: str,
        character_reply: str,
    ) -> None:
        """Schedule post-reply memory extraction/summary without blocking reply."""
        try:
            task = asyncio.create_task(
                self._run_memory_processing_task(
                    character_id=character_id,
                    conversation_id=conversation_id,
                    user_message_id=user_message_id,
                    user_message=user_message,
                    character_reply=character_reply,
                )
            )
            task.add_done_callback(self._consume_memory_task_result)
        except Exception:
            logger.exception("Failed to schedule memory processing task")

    @staticmethod
    def _consume_memory_task_result(task: asyncio.Task[None]) -> None:
        """Consume background task exceptions to avoid unhandled task warnings."""
        try:
            task.result()
        except asyncio.CancelledError:
            return
        except Exception:
            logger.exception("Memory processing background task failed")

    async def _run_memory_processing_task(
        self,
        *,
        character_id: str,
        conversation_id: str,
        user_message_id: str,
        user_message: str,
        character_reply: str,
    ) -> None:
        """Run memory extraction/summary in a fresh session (background)."""
        try:
            bind = self._session.bind
            if bind is None:
                logger.error("Memory processing skipped: request session has no bind")
                return

            session_factory = async_sessionmaker(
                bind=bind,
                class_=AsyncSession,
                expire_on_commit=False,
            )
            async with session_factory() as session:
                try:
                    await self._memory_service.process_completed_exchange(
                        session,
                        character_id=character_id,
                        conversation_id=conversation_id,
                        user_message_id=user_message_id,
                        user_message=user_message,
                        character_reply=character_reply,
                    )
                except Exception:
                    logger.exception(
                        "Memory processing failed inside background task session"
                    )
                    try:
                        await session.rollback()
                    except Exception:
                        logger.exception(
                            "Memory processing rollback failed in background task"
                        )
        except Exception:
            logger.exception("Memory processing background task could not run")

    async def _mark_reply_failed(self, reply: MessageModel) -> None:
        """Persist failed status; discard any partial buffered content."""
        reply.content = ""
        reply.status = MessageStatus.FAILED
        reply.error_code = REPLY_GENERATION_FAILED_CODE
        reply.error_message = REPLY_GENERATION_FAILED_MESSAGE
        await self._session.commit()
        await self._session.refresh(reply)

    @staticmethod
    def _reset_reply_attempt(reply: MessageModel) -> None:
        """Clear content/errors and mark the reply row as a fresh pending attempt."""
        reply.content = ""
        reply.status = MessageStatus.PENDING
        reply.error_code = None
        reply.error_message = None

    async def _get_user_message(self, user_message_id: str) -> MessageModel:
        message = await self._session.get(MessageModel, user_message_id)
        if message is None or message.role != MessageRole.USER:
            raise MessageNotFoundError(user_message_id)
        return message

    async def _latest_reply_for(self, user_message_id: str) -> MessageModel | None:
        stmt = (
            select(MessageModel)
            .where(
                MessageModel.role == MessageRole.CHARACTER,
                MessageModel.reply_to_message_id == user_message_id,
            )
            .order_by(MessageModel.created_at.desc(), MessageModel.id.desc())
            .limit(1)
        )
        return await self._session.scalar(stmt)

    async def _load_messages(self) -> list[MessageModel]:
        stmt = (
            select(MessageModel)
            .where(MessageModel.conversation_id == DEFAULT_CONVERSATION_ID)
            .order_by(MessageModel.created_at.asc(), MessageModel.id.asc())
        )
        result = await self._session.scalars(stmt)
        return list(result.all())

    async def _history_for_prompt(
        self,
        *,
        user_message_id: str,
    ) -> list[dict[str, str]]:
        """Return completed messages before the target user message."""
        rows = await self._load_messages()
        history: list[dict[str, str]] = []
        for row in rows:
            if row.id == user_message_id:
                break
            if row.status != MessageStatus.COMPLETED:


**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-4 && sed -n '1,260p' backend/app/services/mood_service.py"
}
```

"""Mood orchestration: load/recover state, decay-on-read, evaluate, journal."""

from __future__ import annotations

import logging
import math
from datetime import UTC, datetime

from sqlalchemy import exists, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.emotions.engine import MoodApplyResult, ProfileTraits, apply_evaluation
from app.emotions.formulas import clamp, decay
from app.emotions.types import EmotionAxis
from app.evaluator.base import EvaluationResult
from app.models.character import DEFAULT_CHARACTER_ID, CharacterProfile
from app.models.emotion_log import EmotionAxis as LogAxis
from app.models.emotion_log import EmotionLog, EmotionSourceType
from app.models.mood import MoodState

logger = logging.getLogger(__name__)

SUPPRESSION_REASON = "suppression"


def traits_from_profile(profile: CharacterProfile) -> ProfileTraits:
    """Map ORM profile columns to engine ``ProfileTraits`` (B_i, s_i, h_i)."""
    return ProfileTraits(
        baseline={
            axis: float(getattr(profile, f"baseline_{axis.value}"))
            for axis in EmotionAxis
        },
        sensitivity={
            axis: float(getattr(profile, f"sensitivity_{axis.value}"))
            for axis in EmotionAxis
        },
        half_life_hours={
            axis: float(getattr(profile, f"decay_half_life_{axis.value}_hours"))
            for axis in EmotionAxis
        },
    )


def mood_vector_from_state(state: MoodState) -> dict[EmotionAxis, float]:
    """Read the six axis values from a ``MoodState`` row."""
    return {axis: float(getattr(state, axis.value)) for axis in EmotionAxis}


def _ensure_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def _is_valid_mood_value(value: float) -> bool:
    return math.isfinite(value) and 0.0 <= value <= 1.0


def _state_is_valid(state: MoodState) -> bool:
    return all(
        _is_valid_mood_value(float(getattr(state, axis.value))) for axis in EmotionAxis
    )


def _apply_baselines(
    state: MoodState,
    profile: CharacterProfile,
    *,
    now: datetime,
) -> None:
    for axis in EmotionAxis:
        setattr(
            state,
            axis.value,
            clamp(float(getattr(profile, f"baseline_{axis.value}"))),
        )
    state.updated_at = now


def _write_mood_vector(state: MoodState, mood: dict[EmotionAxis, float]) -> None:
    for axis in EmotionAxis:
        setattr(state, axis.value, clamp(float(mood[axis])))


class MoodService:
    """Persist mood state, time decay, evaluation apply, and emotion journal."""

    def __init__(self, *, session: AsyncSession) -> None:
        self._session = session

    async def get_or_create_state(
        self,
        character_id: str = DEFAULT_CHARACTER_ID,
        *,
        now: datetime | None = None,
    ) -> MoodState:
        """Load mood for ``character_id``, creating or repairing from baseline.

        Missing or invalid axis values recover to profile baselines (FR-012).
        """
        profile = await self._require_profile(character_id)
        moment = _ensure_utc(now or datetime.now(UTC))
        state = await self._session.get(MoodState, character_id)

        if state is None:
            state = MoodState(character_id=character_id)
            _apply_baselines(state, profile, now=moment)
            self._session.add(state)
            await self._session.commit()
            await self._session.refresh(state)
            logger.info(
                "Created mood state for character_id=%s from baseline",
                character_id,
            )
            return state

        if not _state_is_valid(state):
            _apply_baselines(state, profile, now=moment)
            await self._session.commit()
            await self._session.refresh(state)
            logger.warning(
                "Recovered invalid mood state for character_id=%s to baseline",
                character_id,
            )
            return state

        return state

    async def apply_decay(
        self,
        state: MoodState,
        profile: CharacterProfile,
        now: datetime,
    ) -> MoodState:
        """Relax each axis toward baseline and persist ``updated_at``.

        Never writes ``EmotionLog`` rows. When elapsed hours are <= 0
        (``now`` before or equal to ``updated_at``), leave values and
        ``updated_at`` unchanged and skip persistence.
        """
        moment = _ensure_utc(now)
        updated_at = _ensure_utc(state.updated_at)
        elapsed_hours = (moment - updated_at).total_seconds() / 3600.0
        if elapsed_hours <= 0.0:
            return state

        traits = traits_from_profile(profile)
        for axis in EmotionAxis:
            current = float(getattr(state, axis.value))
            setattr(
                state,
                axis.value,
                decay(
                    current,
                    float(traits.baseline[axis]),
                    float(traits.half_life_hours[axis]),
                    elapsed_hours,
                ),
            )

        state.updated_at = moment
        await self._session.commit()
        await self._session.refresh(state)
        return state

    async def has_applied_evaluation(self, message_id: str) -> bool:
        """Return True if a user-message evaluation was already journaled."""
        stmt = select(
            exists().where(
                EmotionLog.message_id == message_id,
                EmotionLog.source_type == EmotionSourceType.USER_MESSAGE,
            )
        )
        return bool(await self._session.scalar(stmt))

    async def record_evaluation(
        self,
        *,
        state: MoodState,
        profile: CharacterProfile,
        evaluation: EvaluationResult,
        message_id: str | None,
        reason: str,
        source_type: EmotionSourceType = EmotionSourceType.USER_MESSAGE,
        now: datetime | None = None,
    ) -> MoodApplyResult:
        """Apply evaluation deltas and persist mood plus one log row per change.

        Evaluation-kind changes use ``reason`` from the caller; suppression-kind
        changes use ``suppression``. Empty change lists write no journal rows.
        """
        traits = traits_from_profile(profile)
        result = apply_evaluation(traits, mood_vector_from_state(state), evaluation)

        moment = _ensure_utc(now or datetime.now(UTC))
        _write_mood_vector(state, result.mood)
        state.updated_at = moment

        for change in result.changes:
            entry_reason = (
                SUPPRESSION_REASON if change.kind == "suppression" else reason
            )
            self._session.add(
                EmotionLog(
                    character_id=state.character_id,
                    message_id=message_id,
                    source_type=source_type,
                    axis=LogAxis(change.axis.value),
                    delta_applied=float(change.delta_applied),
                    confidence=float(evaluation.confidence),
                    reason=entry_reason,
                    evaluator_provider=evaluation.provider,
                    created_at=moment,
                )
            )

        await self._session.commit()
        await self._session.refresh(state)
        return result

    async def read_state(
        self,
        character_id: str = DEFAULT_CHARACTER_ID,
        *,
        now: datetime | None = None,
    ) -> MoodState:
        """Return mood after missing/invalid recovery and time decay."""
        profile = await self._require_profile(character_id)
        state = await self.get_or_create_state(character_id, now=now)
        return await self.apply_decay(
            state,
            profile,
            now or datetime.now(UTC),
        )

    async def list_journal(
        self,
        character_id: str = DEFAULT_CHARACTER_ID,
        *,
        limit: int = 50,
    ) -> list[EmotionLog]:
        """Return journal rows newest-first (``created_at`` desc, ``id`` tie-break).

        ``limit`` is applied in the SQL query. Callers (API) enforce allowed
        bounds; this helper does not re-validate.
        """
        stmt = (
            select(EmotionLog)
            .where(EmotionLog.character_id == character_id)
            .order_by(EmotionLog.created_at.desc(), EmotionLog.id.desc())
            .limit(limit)
        )
        result = await self._session.scalars(stmt)
        return list(result.all())

    async def _require_profile(self, character_id: str) -> CharacterProfile:
        profile = await self._session.get(CharacterProfile, character_id)
        if profile is None:
            msg = f"Character profile {character_id!r} not found"
            raise LookupError(msg)


---

## Assistant

_Thinking:_

**Reviewing chat service and story generation**

I need to check how the evaluator is used in the chat_service, especially around _prepare_reply_prompt. I also want to understand how story generation fits into this. I'll need to look at EmotionSourceType and EvaluationInput source values too. Plus, I should review the schemas and models for memory and story patterns. This will help me form a concrete plan. I’ll focus on reading the key parts to get a clearer picture.**Reviewing chat service and story generation**

I need to check how the evaluator is used in the chat_service, especially around _prepare_reply_prompt. I also want to understand how story generation fits into this. I'll need to look at EmotionSourceType and EvaluationInput source values too. Plus, I should review the schemas and models for memory and story patterns. This will help me form a concrete plan. I’ll focus on reading the key parts to get a clearer picture.

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-4 && sed -n '260,360p' backend/app/services/chat_service.py"
}
```

                user_message_id=user_message.id,
                user_message=user_message.content,
                character_reply=content,
            )

            yield sse.reply_completed(
                message_id=user_message.id,
                reply_message_id=reply.id,
                content=content,
            )
        finally:
            ChatService._in_flight_message_ids.discard(user_message.id)

    async def _prepare_reply_prompt(
        self,
        user_message: MessageModel,
    ) -> list[dict[str, str]]:
        """Apply mood updates (when wired) and build the LLM prompt messages."""
        history = await self._history_for_prompt(user_message_id=user_message.id)

        mood_service = self._mood_service
        safe_evaluator = self._safe_evaluator
        if mood_service is None or safe_evaluator is None:
            persona, memory_context = await self._load_persona_and_memory(
                user_message=user_message,
            )
            return (
                build_stub_reply_messages(
                    history,
                    user_message.content,
                    persona=persona,
                )
                if persona is None
                else build_reply_messages(
                    history=history,
                    user_message=user_message.content,
                    persona=persona,
                    mood=None,
                    memory_facts=memory_context.facts,
                    memory_summary=memory_context.summary_text,
                )
            )

        now = datetime.now(UTC)
        await ensure_default_character(self._session, now=now)
        profile = await self._session.get(CharacterProfile, DEFAULT_CHARACTER_ID)
        if profile is None:
            persona, memory_context = await self._load_persona_and_memory(
                user_message=user_message,
            )
            return build_stub_reply_messages(
                history,
                user_message.content,
                persona=persona,
            )

        state = await mood_service.get_or_create_state(DEFAULT_CHARACTER_ID, now=now)
        state = await mood_service.apply_decay(state, profile, now)
        mood_vector = mood_vector_from_state(state)

        already_applied = await mood_service.has_applied_evaluation(user_message.id)
        if not already_applied:
            outcome = await safe_evaluator.evaluate(
                EvaluationInput(
                    text=user_message.content,
                    source="user_message",
                    context=[item["content"] for item in history],
                    mood_snapshot=mood_vector,
                )
            )
            if outcome.failed:
                self.assessment_unavailable = True
                self.assessment_unavailable_reason = outcome.reason_code
            else:
                apply_result = await mood_service.record_evaluation(
                    state=state,
                    profile=profile,
                    evaluation=outcome.result,
                    message_id=user_message.id,
                    reason=user_message.content,
                    now=now,
                )
                mood_vector = apply_result.mood

        memory_context = await self._load_memory_context_safe(user_message)

        return build_reply_messages(
            history=history,
            user_message=user_message.content,
            persona=profile.system_prompt,
            mood=mood_vector,
            memory_facts=memory_context.facts,
            memory_summary=memory_context.summary_text,
        )

    async def _load_persona_and_memory(
        self,
        *,
        user_message: MessageModel,
    ) -> tuple[str | None, MemoryContext]:
        """Load canonical persona (if available) and memory for fallback paths."""


**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-4 && sed -n '1,140p' backend/app/evaluator/base.py"
}
```

"""Replaceable emotion evaluator contract: input, result, and protocol."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Literal, Protocol

from app.emotions.types import EmotionAxis, EmotionVector

EvaluationSource = Literal[
    "user_message",
    "character_message",
    "life_event",
    "news_reaction",
    "system",
]


@dataclass(frozen=True, slots=True)
class EvaluationInput:
    """Normalized input for an emotion evaluator call."""

    text: str
    source: EvaluationSource
    context: Sequence[str]
    mood_snapshot: EmotionVector | None


@dataclass(frozen=True, slots=True)
class EvaluationResult:
    """Normalized evaluator output consumed by the emotion engine."""

    deltas: Mapping[EmotionAxis, float]
    confidence: float
    raw: object | None
    provider: str


class EmotionEvaluator(Protocol):
    """Replaceable async evaluator: text + context -> deltas + confidence."""

    async def evaluate(self, input: EvaluationInput) -> EvaluationResult:
        """Assess emotional impact and return per-axis deltas with confidence."""
        ...


**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-4 && sed -n '1,160p' backend/app/models/emotion_log.py"
}
```

"""ORM model for append-only emotion change journal entries."""

from __future__ import annotations

import enum
import uuid
from datetime import UTC, datetime

from sqlalchemy import DateTime, Enum, Float, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class EmotionSourceType(enum.StrEnum):
    """Origin of an applied emotion evaluation."""

    USER_MESSAGE = "user_message"
    CHARACTER_MESSAGE = "character_message"
    LIFE_EVENT = "life_event"
    NEWS_REACTION = "news_reaction"
    SYSTEM = "system"


class EmotionAxis(enum.StrEnum):
    """Emotion axis changed by an applied evaluation."""

    JOY = "joy"
    ANGER = "anger"
    SADNESS = "sadness"
    FEAR = "fear"
    INTEREST = "interest"
    TRUST = "trust"


def _uuid_str() -> str:
    return str(uuid.uuid4())


def _utcnow() -> datetime:
    return datetime.now(UTC)


class EmotionLog(Base):
    """Immutable journal row for one axis change from an applied evaluation."""

    __tablename__ = "emotion_log"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    character_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("character_profiles.id"),
        nullable=False,
    )
    message_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("messages.id"),
        nullable=True,
    )
    source_type: Mapped[EmotionSourceType] = mapped_column(
        Enum(EmotionSourceType, native_enum=False, validate_strings=True),
        nullable=False,
    )
    axis: Mapped[EmotionAxis] = mapped_column(
        Enum(EmotionAxis, native_enum=False, validate_strings=True),
        nullable=False,
    )
    delta_applied: Mapped[float] = mapped_column(Float(), nullable=False)
    confidence: Mapped[float] = mapped_column(Float(), nullable=False)
    reason: Mapped[str] = mapped_column(Text(), nullable=False)
    evaluator_provider: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utcnow,
    )


---

## Assistant

_Thinking:_

**Planning the artifacts**

Okay, I’ve got the context I need. Now, I need to focus on creating the plan artifacts.

Looking at the codebase, I see that `prompt_builder.py` already has `format_stories_block` and a reserved stories slot for feature 004. This is a key point. It currently accepts `stories: Sequence[object] | str | None`, so I need to figure out how to render real timeline entries into this slot while keeping backward compatibility.

Also, `chat_service.py` has `_prepare_reply_prompt`, which loads memory context but doesn’t load stories.**Planning story generation and API**

I need to extend the system to load timeline and story context, passing it to `build_reply_messages`. Story generation should happen before the character replies, but it mustn’t block the reply if it fails. The spec says to deliver the character’s reply without blocking on story recovery, so I’ll make sure the generation attempt is bounded by a timeout and doesn’t block indefinitely.

For mood evaluation, I’ll use `SafeEmotionEvaluator.evaluate` with the appropriate parameters. I also need to ensure idempotency for the same gap processing and create a `StoryEvent` model. 

The API will have `GET /api/stories` for the timeline and `POST /api/stories/generate` for manual generation. I'll define both automatic and manual triggers. 

I also need to decide whether to use the last user message time or any interaction time for "time since last interaction."**Crafting the plan**

I think I should use the timestamp of the last processed interaction. I also need to store the "last stories generated" and "last interaction considered" to avoid duplicates.

I’ll check the memory service and chat schemas for style consistency, but I’m a bit tight on time and tokens, so I’ll aim for a reasonable design.

Next, I’ll start producing the artifacts. First, I’ll work on plan.md, overwriting the template. Then, I’ll move on to research.md, data-model.md, contracts, and quickstart. I’ll be mindful of context size and write the files in chunks.**Planning the artifacts**

Okay, I’ve got the context I need. Now, I need to focus on creating the plan artifacts.

Looking at the codebase, I see that `prompt_builder.py` already has `format_stories_block` and a reserved stories slot for feature 004. This is a key point. It currently accepts `stories: Sequence[object] | str | None`, so I need to figure out how to render real timeline entries into this slot while keeping backward compatibility.

Also, `chat_service.py` has `_prepare_reply_prompt`, which loads memory context but doesn’t load stories.**Planning story generation and API**

I need to extend the system to load timeline and story context, passing it to `build_reply_messages`. Story generation should happen before the character replies, but it mustn’t block the reply if it fails. The spec says to deliver the character’s reply without blocking on story recovery, so I’ll make sure the generation attempt is bounded by a timeout and doesn’t block indefinitely.

For mood evaluation, I’ll use `SafeEmotionEvaluator.evaluate` with the appropriate parameters. I also need to ensure idempotency for the same gap processing and create a `StoryEvent` model. 

The API will have `GET /api/stories` for the timeline and `POST /api/stories/generate` for manual generation. I'll define both automatic and manual triggers. 

I also need to decide whether to use the last user message time or any interaction time for "time since last interaction."**Crafting the plan**

I think I should use the timestamp of the last processed interaction. I also need to store the "last stories generated" and "last interaction considered" to avoid duplicates.

I’ll check the memory service and chat schemas for style consistency, but I’m a bit tight on time and tokens, so I’ll aim for a reasonable design.

Next, I’ll start producing the artifacts. First, I’ll work on plan.md, overwriting the template. Then, I’ll move on to research.md, data-model.md, contracts, and quickstart. I’ll be mindful of context size and write the files in chunks.

**Tool: shell**

**Input:**
```json
{
  "command": "cat > /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-4/specs/004-character-stories/plan.md << 'PLAN'\n# Implementation Plan: Character Life Stories\n\n**Branch**: `004-character-stories` | **Date**: 2026-12-10 | **Spec**: [spec.md](./spec.md)\n**Input**: Feature specification from `/specs/004-character-stories/spec.md`\n\n## Summary\n\nAdd an off-screen character life-story timeline (ТЗ §6). On the next user\ninteraction, detect elapsed time since the previous interaction and generate\nplausible fictional life events for that gap (no background ticks). Ground new\nstories in the existing timeline, stable character traits, and known friends;\ncheck consistency before storage; if a contradiction is intentionally required,\nstore an explicit in-story explanation. For each stored life event, evaluate\nmood impact through the existing feature-002 evaluator path and write mood\njournal entries with a life-event reason. Expose timeline entries via a\nclient-facing API (separate from news) and inject relevant timeline context into\nthe reserved prompt slot added in feature 003. Story generation/checking/mood\nevaluation failures must never block chat or persist broken timeline entries.\n\nTechnical approach: new `StoryEvent` ORM model + Pydantic schemas + `stories`\nAPI router; `story_service.py` for gap detection, LLM-based generation,\nconsistency verification, idempotent persistence, and timeline retrieval;\nextend `chat_service.py` to run a fail-safe \"generate stories for gap\" step\nbefore prompt assembly and to pass selected timeline entries into\n`build_reply_messages(stories=...)`; extend `llm/prompts.py` with\ngeneration/consistency prompt templates; reuse `SafeEmotionEvaluator` and\n`MoodService.record_evaluation(..., source_type=LIFE_EVENT, message_id=None)`;\nadd unit/integration tests (including failure-injection and no-duplicate-gap\ncases).\n\n## Technical Context\n\n**Language/Version**: Python 3.14 (per `AGENTS.md`, confirmed in `DECISIONS.md` 2026-12-08) + TypeScript 5.x (Vue 3 existing frontend; timeline UI display is out of scope for this feature)  \n**Primary Dependencies**: FastAPI, Uvicorn, Pydantic, SQLAlchemy 2 (async), aiosqlite, existing OpenAI-compatible LLM client (`app.llm.client`), existing evaluator/mood services, httpx/respx for tests; Vue 3/Vite existing  \n**Storage**: SQLite single-file DB (existing) + new `story_events` table for fictional timeline entries; emotion journal/mood state reused  \n**Testing**: pytest, pytest-asyncio, respx (mock LLM/evaluator HTTP), ruff, mypy  \n**Target Platform**: Linux server backend + browser frontend, Docker Compose  \n**Project Type**: web application (`backend/` + `frontend/`)  \n**Performance Goals**: Story generation is attempted only on interactions with a meaningful gap; on failure/timeout it fails open and chat reply proceeds; timeline list API returns normal paginated MVP response  \n**Constraints**: No background ticks/schedulers; generation triggered on next interaction by elapsed time; new stories grounded in timeline + stable traits + friends; contradiction check before storage; intentional contradiction requires in-story explanation; life-event mood changes go through feature-002 evaluator and are journaled as `life_event`; trust controls disclosure depth, interest controls proactive life-topic initiation; stories are fiction and stored/retrieved separately from news; timeline injected into feature-003 prompt slot; generation/check/eval failure must not break chat or persist broken/contradictory entries; no duplicate events for same processed gap; secrets only in `.env`  \n**Scale/Scope**: Single default character, single default conversation (MVP); timeline API + prompt integration + backend generation logic; no timeline UI screen (later UI feature)\n\n## Constitution Check\n\n*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*\n\n| Principle / Gate | Status | Notes |\n|---|---|---|\n| I. Source Priority and Naivety | PASS | Spec/plan follow `ТЗ.md` §2/§3/§6/§9, `STRUCTURE.md`, `design/` constraints, `AGENTS.md`. No unresolved product contradiction found. Implementation choices (gap threshold, bounded event count, idempotency marker, consistency-check mechanism, prompt selection window) are documented in `research.md` with reasonable defaults; no `[NEEDS CLARIFICATION]`. |\n| II. Declared Stack and Replaceable Integrations | PASS | Uses declared stack only. LLM calls stay behind existing OpenAI-compatible client; emotion impact uses existing replaceable evaluator interface (`EvaluationInput.source=life_event`). External HTTP integrations remain mockable in tests. |\n| III. Quality Gates | PASS | Plan includes pytest/pytest-asyncio unit+integration tests, failure-injection coverage (generation/check/evaluator/LLM path), ruff, mypy, and preservation of `ТЗ.md` §11 scenario (incl. \"история о друге согласована с таймлайном\"). |\n| IV. Secrets and Privacy Hygiene | PASS | No new secrets; provider keys remain env-only. Timeline API returns story content/metadata only; no secrets/log leakage. |\n| V. Code Clarity and Traceable Changes | PASS | English identifiers/docstrings/types; Russian user-facing text only where applicable; small modules; no gratuitous files. |\n| Data model compatibility | PASS | Preserves 3-layer model: stable traits (`CharacterProfile`), current mood (`MoodState`), memory (`Message`/`MemoryFact`/`StoryEvent` timeline). `StoryEvent` is fictional and separate from `NewsCache`. |\n| Design fidelity (scope) | PASS | Feature 004 delivers data/API/prompt behavior; timeline UI rendering is out of scope. Data model/contract includes fiction marker and separation from news so future UI can apply `design/` \"вымысел/новость\" rules (`FictionBlock` vs news card, stamp \"вымысел\"). |\n\n**Gate result (pre-Phase 0): PASS.**\n\n## Project Structure\n\n### Documentation (this feature)\n\n```text\nspecs/004-character-stories/\n├── plan.md              # This file\n├── research.md          # Phase 0 output\n├── data-model.md        # Phase 1 output\n├── quickstart.md        # Phase 1 output\n├── contracts/           # Phase 1 output\n│   └── stories-api.yaml\n└── tasks.md             # Phase 2 output (/speckit.tasks - NOT created here)\n```\n\n### Source Code (repository root)\n\n```text\nbackend/\n└── app/\n    ├── main.py                        # EXTEND: register api/stories router\n    ├── dependencies.py                # EXTEND: DI for StoryService (thin wiring)\n    ├── models/\n    │   ├── __init__.py                # EXTEND: import StoryEvent\n    │   └── story.py                   # NEW: StoryEvent ORM model (timeline, fiction)\n    ├── schemas/\n    │   ├── __init__.py                # EXTEND as needed\n    │   └── story.py                   # NEW: timeline list/response/generation schemas\n    ├── api/\n    │   └── stories.py                 # NEW: GET /api/stories, POST /api/stories/generate\n    ├── services/\n    │   ├── chat_service.py            # EXTEND: fail-safe story generation on next interaction; pass timeline stories into prompt\n    │   ├── story_service.py           # NEW: gap detection, generation, consistency check, idempotent persist, timeline read\n    │   └── prompt_builder.py          # EXTEND: render real story entries in existing stories slot (keep empty placeholder)\n    ├── llm/\n    │   └── prompts.py                 # EXTEND: story generation + contradiction-check prompt templates\n    └── emotions/                      # NO CHANGE: reuse existing engine/types\n\nbackend/tests/\n├── conftest.py                        # EXTEND: story fixtures/helpers as needed\n├── unit/\n│   ├── test_story_service.py         # NEW: gap logic, dedupe/idempotency, contradiction handling, trust/interest disclosure rules\n│   └── test_prompt_builder.py         # EXTEND: stories slot renders timeline entries; empty slot preserved\n└── integration/\n    ├── test_story_generation_flow.py  # NEW: elapsed gap -> timeline stored -> prompt/API sees story\n    ├── test_story_failure_safe.py     # NEW: generation/check/evaluator failure -> chat continues, no broken entry\n    └── test_story_api.py              # NEW: GET /api/stories returns fiction timeline, separate from news\n\nfrontend/\n└── src/                               # NO required UI changes for feature 004 (timeline display is later UI feature)\n```\n\n**Structure Decision**: Web application (`backend/` + `frontend/`), aligned with\n`STRUCTURE.md`. Feature 004 adds only story/timeline paths listed above; news,\nstyle, and settings remain out of scope except for separation constraints.\n\n## Alignment Notes (STRUCTURE.md / design)\n\n- `STRUCTURE.md` prescribes `models/story.py`, `schemas/story.py`,\n  `api/stories.py`, `services/story_service.py`, and prompt templates for story\n  generation/checking — all planned here.\n- `STRUCTURE.md` notes \"Генерацию событий «между разговорами» запускать при\n  открытии/возобновлении сессии (по разнице времени), а не cron-воркером\" —\n  satisfied by chat-path trigger + optional manual generate endpoint.\n- Existing `prompt_builder.py` already reserves a stories slot (feature 004)\n  and keeps news slot separate (feature 005); this feature fills the stories\n  slot with real timeline entries while preserving the empty placeholder.\n- `design/STYLEGUIDE.md` requires fiction to be visually distinct (stamp\n  «вымысел», `color.fiction*`) and news to carry source/link. Feature 004\n  enforces this at data/API level (`is_fiction=true`, no news fields/mixture);\n  rendering is deferred to UI feature.\n\n## Complexity Tracking\n\nNo constitution violations requiring justification.\nPLAN\n"
}
```

(no output)

---

## Assistant

_Thinking:_

**Resolving key decisions**

I need to write the research.md and focus on resolving some key unknowns. First, I need to decide on the trigger point — it should be in chat_service before the prompt assembly on the next user interaction, with a fail-safe. For gap detection, I’m thinking of comparing the current time with the last "interaction anchor" (the latest user message created_at), but I might also store last_story_processed_at. I also need to ensure idempotency by using a unique constraint or checking for existing events covering the gap.**Clarifying decisions**

I’m thinking about how to persist the `StoryEvent` with `gap_start_at` and `gap_end_at`, and deduplicate by checking for existing events with the same character. I could also add a `story_generation_state` marker or just compare the last event’s `gap_end`. For the generation mechanism, I’ll use LLM JSON via `client.generate_chat`. I need to be careful with decision 6, especially regarding mood evaluation failures. If it fails, the story can still be stored, but the mood won’t change. I’ll make sure this is clear.**Clarifying timeline entries**

I need to make sure I don’t persist broken or contradictory timeline entries. A story with a failed mood evaluation isn’t broken; it’s still valid, just without the mood impact applied. That’s a small but important distinction, so I’ll document it. Also, the spec says to generate stories before using them in replies, but it also mentions not blocking on story recovery. I’ll define that as a bounded fail-safe attempt. Time to write the research.**Resolving key decisions**

I need to write the research.md and focus on resolving some key unknowns. First, I need to decide on the trigger point — it should be in chat_service before the prompt assembly on the next user interaction, with a fail-safe. For gap detection, I’m thinking of comparing the current time with the last "interaction anchor" (the latest user message created_at), but I might also store last_story_processed_at. I also need to ensure idempotency by using a unique constraint or checking for existing events covering the gap.**Clarifying decisions**

I’m thinking about how to persist the `StoryEvent` with `gap_start_at` and `gap_end_at`, and deduplicate by checking for existing events with the same character. I could also add a `story_generation_state` marker or just compare the last event’s `gap_end`. For the generation mechanism, I’ll use LLM JSON via `client.generate_chat`. I need to be careful with decision 6, especially regarding mood evaluation failures. If it fails, the story can still be stored, but the mood won’t change. I’ll make sure this is clear.**Clarifying timeline entries**

I need to make sure I don’t persist broken or contradictory timeline entries. A story with a failed mood evaluation isn’t broken; it’s still valid, just without the mood impact applied. That’s a small but important distinction, so I’ll document it. Also, the spec says to generate stories before using them in replies, but it also mentions not blocking on story recovery. I’ll define that as a bounded fail-safe attempt. Time to write the research.

**Tool: shell**

**Input:**
```json
{
  "command": "cat > /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-4/specs/004-character-stories/research.md << 'MD'\n# Research: Character Life Stories (Feature 004)\n\n## Decision 1: Trigger on next user interaction, no background ticks\n\n- **Decision**: Run story-gap detection/generation inside the chat request path\n  when a user sends the next message (`ChatService` before prompt assembly), not\n  via cron/background scheduler.\n- **Rationale**: Directly satisfies ТЗ §6 and FR-001/FR-002. Also matches\n  `STRUCTURE.md` note: \"Генерацию событий «между разговорами» запускать при\n  открытии/возобновлении сессии (по разнице времени), а не cron-воркером\".\n- **Alternatives considered**:\n  - Background worker/cron: rejected (explicitly forbidden by spec; adds infra).\n  - Generate only via manual API: rejected (does not satisfy \"on next\n    interaction\" product behavior; manual endpoint is kept as optional debug\n    trigger only).\n\n## Decision 2: Gap anchor and \"meaningful gap\" threshold\n\n- **Decision**: Compute elapsed gap as `now - last_interaction_at`, where\n  `last_interaction_at` is the latest persisted user message `created_at` in the\n  same default conversation before the current message. If there is no previous\n  user message, do not generate backfilled events. Default meaningful-gap\n  threshold: **30 minutes** (configurable constant in service). Gaps below\n  threshold produce no events.\n- **Rationale**: Uses existing persisted data (no new scheduler state required).\n  \"Previous interaction\" aligns with user-facing wording. 30 minutes avoids\n  filler for quick consecutive messages but still creates events for real\n  absences; value is documented as an assumption/default, not a ТЗ hardcode.\n- **Alternatives considered**:\n  - Use character/profile `updated_at`: ambiguous semantics.\n  - Use last story event time: fails when no stories exist and mixes concerns.\n  - Very small threshold (seconds): would create noisy filler (spec edge case).\n\n## Decision 3: Idempotent gap processing (no duplicates)\n\n- **Decision**: Persist `gap_start_at` and `gap_end_at` on each generated\n  `StoryEvent` and treat a gap as already processed when a stored event exists\n  for the same `character_id` with the same `gap_end_at` (and compatible\n  `gap_start_at`). The chat-path generator checks this before calling the LLM.\n  Manual `POST /api/stories/generate` uses the same service method and is\n  therefore idempotent.\n- **Rationale**: Satisfies FR-015 and edge case \"triggered twice for same gap\".\n  Using persisted gap markers is robust across retries/restarts and does not\n  rely on in-memory locks.\n- **Alternatives considered**:\n  - In-memory process lock only: lost on restart / not enough alone.\n  - Unique DB constraint on free-text content: wrong uniqueness key.\n  - Separate \"gap ledger\" table: possible, but heavier than needed for MVP.\n\n## Decision 4: LLM JSON generation grounded in traits/timeline/friends\n\n- **Decision**: Generate candidate life events via the existing\n  OpenAI-compatible `LLMClient.generate_chat()` (non-streaming) with a dedicated\n  prompt template in `llm/prompts.py`. Input context includes: elapsed gap\n  window, stable character profile (traits, habits, friends/relationships,\n  speech/personality cues), recent timeline entries, and current trust/interest\n  signals. Output is strict JSON (`events[]` with `happened_at`, `title/summary`,\n  `content`, `participants`, `is_intimate`, `suggested_mood_effect` optional).\n  Invalid/unparseable output is treated as generation failure (fail-safe).\n- **Rationale**: Reuses declared LLM stack and existing non-streaming pattern\n  (memory extraction/summary). Structured JSON makes validation/idempotency/mood\n  evaluation deterministic. Grounding fields satisfy FR-004.\n- **Alternatives considered**:\n  - Free-text generation: harder to validate/store/check.\n  - Streaming generation: unnecessary; no user-visible token stream needed.\n\n## Decision 5: Consistency check before storage\n\n- **Decision**: Run a second LLM-assisted consistency check (`generate_chat`)\n  over candidate event + existing timeline/traits/friends. Result is JSON:\n  `is_consistent`, `contradiction`, `needs_explanation`, `explanation`,\n  `safe_to_store`. Storage rules:\n  - consistent -> store;\n  - contradiction but intentionally explainable and explanation present ->\n    store with `contradiction_note`/explanation included in content context;\n  - contradiction without explanation, or checker failure/invalid output ->\n    do not store (fail-safe).\n- **Rationale**: Satisfies FR-005/FR-006 and ТЗ §6. Keeps rule explicit and\n  auditable. Fail-safe prevents silent timeline corruption.\n- **Alternatives considered**:\n  - No check: violates spec.\n  - Pure rule-based contradiction detection: too brittle for natural-language\n  - Only generation prompt instruction: insufficient guarantee.\n\n## Decision 6: Mood impact uses existing evaluator and mood journal\n\n- **Decision**: For each stored life event, call\n  `SafeEmotionEvaluator.evaluate(EvaluationInput(source=\"life_event\", ...))`.\n  On success, apply via `MoodService.record_evaluation(...,\n  source_type=EmotionSourceType.LIFE_EVENT, message_id=None, reason=\"Событие:\n  <short title>\")` so mood journal records life-event cause (FR-007/FR-008).\n  On evaluator failure, do not invent mood changes (existing safe behavior) but\n  keep the already-validated story entry; log warning. On generation/check\n  failure, no event is stored and no mood change is applied.\n- **Rationale**: Reuses feature-002 contracts exactly. Separates \"valid story\n  stored\" from \"mood evaluation unavailable\" (matches US2 scenario 5) while\n  still honoring FR-014 for broken/contradictory generation/check failures.\n- **Alternatives considered**:\n  - Directly mutate mood without evaluator: violates spec dependency on 002.\n  - Roll back stored story when evaluator fails: would discard a valid story and\n    conflicts with \"no invented mood change\" being the evaluator-failure path.\n\n## Decision 7: Trust/interest influence disclosure and initiative\n\n- **Decision**: Use current `MoodState.trust` and `MoodState.interest` (0..1,\n  feature 002) as control signals:\n  - Trust gates disclosure depth in generation/selection: low trust (<0.40)\n    allows only non-intimate events; mid trust allows mild personal details;\n    high trust (>=0.70) allows intimate/personal stories when available.\n  - Interest gates proactive topic-raising instructions in prompt assembly:\n    low interest (<0.40) => \"do not proactively bring up life stories unless\n    asked\"; high interest (>=0.70) => \"may proactively mention a relevant recent\n    life event\". \n  The timeline block passed to prompt builder includes a short instruction/header\n  with current trust/interest disclosure mode and selected suitable events.\n- **Rationale**: Satisfies FR-009/FR-010 using existing emotion axes (ТЗ §3),\n  no new model. Thresholds are simple, testable defaults.\n- **Alternatives considered**:\n  - New trust/interest subsystem: out of scope and conflicts with ТЗ model.\n  - Hardcoded random initiative: not tied to interest.\n\n## Decision 8: Timeline prompt selection is bounded\n\n- **Decision**: Inject only a bounded recent/relevant subset into prompt (default\n  last 5 events, chronological inside the block) plus disclosure instruction.\n  Full timeline remains stored and available via API.\n- **Rationale**: Prevents prompt bloat, keeps context relevant, and matches\n  feature-003 pattern (bounded context, no full raw history by default).\n- **Alternatives considered**:\n  - Inject whole timeline: grows unbounded and dilutes prompt.\n  - Inject only latest one: loses continuity.\n\n## Decision 9: API shape and news separation\n\n- **Decision**: Add `GET /api/stories` (chronological timeline, fiction only)\n  and `POST /api/stories/generate` (optional manual/idempotent trigger for \"since\n  last interaction\" gap; returns generation result). Response items always expose\n  `is_fiction=true` and do not include news-source fields.\n- **Rationale**: Satisfies FR-013/FR-011 and STRUCTURE.md (`api/stories.py`,\n  \"GET таймлайн, POST генерация событий \\\"между разговорами\\\"\"). Manual endpoint\n  supports quickstart/testing without background workers.\n- **Alternatives considered**:\n  - GET only: harder to validate generation in isolation.\n  - Mixing news and stories endpoint: violates separation rule.\n\n## Decision 10: Failure handling is fail-open and non-corrupting\n\n- **Decision**: Wrap generation/check/evaluation application in service-level\n  try/except boundaries. On any failure: log safely, skip storing broken\n  candidates, do not mutate mood from failed evaluation, and allow chat reply to\n  continue. Chat path uses a bounded timeout for the story step; timeout is\n  treated as generation failure.\n- **Rationale**: Directly satisfies FR-014/SC-003 and ТЗ §9.\n- **Alternatives considered**:\n  - Propagate errors to chat endpoint: breaks core chat.\n  - Store partial unverified candidates: risks timeline corruption.\nMD\n"
}
```

(no output)

---

## Assistant

_Thinking:_

**Writing data model**

Okay, I need to write the data model for `StoryEvent`, making sure it aligns with the structure in `STRUCTURE.md` and our spec. I want to be concrete but not overdo it. I also need to include idempotency fields. 

I should also note the relationship to `EmotionLog`: mood journal entries for life events should have `source_type` as `LIFE_EVENT` and `message_id` as `NULL`. The reason should identify the event. 

Alright, let's get started on this!**Writing data model**

Okay, I need to write the data model for `StoryEvent`, making sure it aligns with the structure in `STRUCTURE.md` and our spec. I want to be concrete but not overdo it. I also need to include idempotency fields. 

I should also note the relationship to `EmotionLog`: mood journal entries for life events should have `source_type` as `LIFE_EVENT` and `message_id` as `NULL`. The reason should identify the event. 

Alright, let's get started on this!

**Tool: shell**

**Input:**
```json
{
  "command": "cat > /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-4/specs/004-character-stories/data-model.md << 'MD'\n# Data Model: Character Life Stories (Feature 004)\n\n## Overview\n\nFeature 004 adds a fictional life-story timeline for the default character.\nStories are stored separately from news and conversation messages, can influence\nmood through the existing emotion pipeline, and are injected into the reserved\nprompt slot from feature 003.\n\nThe design preserves the ТЗ three-layer model:\n- **Stable traits**: `CharacterProfile` (existing, read-only here).\n- **Current mood**: `MoodState` + `EmotionLog` (existing; updated by life-event\n  evaluation).\n- **Memory**: `Message`, `MemoryFact`, `ConversationSummary` (existing) plus\n  `StoryEvent` timeline (new, this feature).\n\n## Entities\n\n### 1. StoryEvent (NEW, table `story_events`)\n\nA fictional off-screen life event in the character timeline.\n\n| Field | Type | Required | Constraints / Notes |\n|---|---|---:|---|\n| `id` | string (UUID) | yes | PK |\n| `character_id` | string | yes | FK to `character_profiles.id`, indexed |\n| `conversation_id` | string | yes | default `\"default\"`; scope for gap anchor |\n| `happened_at` | datetime (UTC) | yes | event time/period anchor; indexed |\n| `gap_start_at` | datetime (UTC) | yes | processed gap start (last interaction anchor) |\n| `gap_end_at` | datetime (UTC) | yes | processed gap end (current interaction time); used for idempotency |\n| `title` | string (short) | yes | short human-readable summary |\n| `content` | text | yes | story text; may include in-story contradiction explanation |\n| `is_fiction` | bool | yes | always `true` for this table |\n| `participants` | JSON/text list | no | friend names/subjects mentioned; grounded in profile relationships |\n| `mood_effect_summary` | JSON/text | no | optional summary of applied/considered mood effect |\n| `contradiction_note` | text | no | explicit explanation when an intentional contradiction is included |\n| `is_intimate` | bool | yes | default `false`; used by trust-based disclosure rules |\n| `source_kind` | string/enum | yes | fixed `\"generated_gap_event\"` (MVP) |\n| `created_at` | datetime (UTC) | yes | record creation time |\n\n**Indexes / uniqueness (logical):**\n- Index: (`character_id`, `happened_at`)\n- Index: (`character_id`, `created_at`)\n- Idempotency guard (service-level, optionally DB-level): no second event set for\n  same (`character_id`, `conversation_id`, `gap_end_at`) when already processed.\n  Implementation may use a dedupe key/hash; DB unique constraint is acceptable if\n  added carefully.\n\n**Validation rules:**\n- `is_fiction` MUST be `true`.\n- `content` MUST be non-empty.\n- `happened_at` MUST fall within or be plausibly associated with\n  `[gap_start_at, gap_end_at]`.\n- `gap_end_at` MUST be >= `gap_start_at`.\n- If `contradiction_note` is present, content MUST remain internally\n  understandable (explanation is explicit).\n- Events that fail contradiction check without explanation MUST NOT be inserted.\n\n### 2. CharacterProfile (EXISTING, reused)\n\nSource of stable traits and relationships used to ground story generation.\n\nRelevant fields used:\n- `system_prompt` / persona description (canonical runtime persona)\n- traits/habits/biography fields present in profile\n- friends/relationships data (as represented by profile model)\n- baseline mood/sensitivity/decay settings (not modified by feature 004)\n\n### 3. MoodState (EXISTING, reused)\n\nCurrent mood vector (`joy, anger, sadness, fear, interest, trust`).\n- `interest` informs proactive life-topic initiation.\n- `trust` informs how personal/intimate story disclosure can be.\n\nFeature 004 reads state and may update it only through the existing mood apply\npath when a life-event evaluation succeeds.\n\n### 4. EmotionLog (EXISTING, reused)\n\nAppend-only mood journal. Life-event mood changes are recorded as:\n\n| Field | Value for life-event mood change |\n|---|---|\n| `character_id` | current character |\n| `message_id` | `NULL` (no user message caused it) |\n| `source_type` | `life_event` |\n| `axis` | changed axis |\n| `delta_applied` | applied delta |\n| `confidence` | evaluator confidence |\n| `reason` | human-readable reason identifying the life event (e.g. \"Событие: ...\") |\n| `evaluator_provider` | evaluator provider |\n| `created_at` | application time |\n\nNo journal row is written when evaluator fails or when no mood change is\napplied.\n\n### 5. Message (EXISTING, reused)\n\nUsed as gap anchor and chat context. No schema change required.\n- Latest previous user message `created_at` in default conversation defines\n  `gap_start_at` candidate.\n- Current interaction time defines `gap_end_at`.\n\n## Relationships\n\n```text\nCharacterProfile (1) ──< (many) StoryEvent\nCharacterProfile (1) ──< (many) EmotionLog\nCharacterProfile (1) ──< (many) Message\nCharacterProfile (1) ──< (many) MemoryFact / ConversationSummary (existing)\n\nStoryEvent (1 life event) ──< (0..many) EmotionLog rows\n  (linked semantically by reason/time/source_type; no FK required in MVP)\n```\n\n## State / Lifecycle\n\n### Story generation lifecycle (per next interaction)\n\n```text\n[no previous interaction] -> skip generation\n\n[previous interaction exists]\n  -> compute gap (start=last user message, end=now)\n  -> gap < threshold? skip\n  -> gap already processed? skip (idempotent)\n  -> build generation context (traits + timeline + friends + trust/interest)\n  -> LLM generate candidates\n      -> failure/invalid/timeout: log, skip, continue chat\n  -> for each candidate: consistency check\n      -> contradiction w/o explanation OR checker failure: reject candidate\n      -> contradiction w/ explanation: mark explained\n      -> consistent: accept\n  -> persist accepted candidates as StoryEvent(is_fiction=true)\n  -> for each persisted event: evaluate mood (source=life_event)\n      -> evaluator failure: no mood change, keep event\n      -> success: record_evaluation(source_type=life_event) + journal rows\n  -> load recent timeline for prompt/API\n```\n\n### Failure safety invariants\n\n- Generation failure: no new `StoryEvent`, no mood change.\n- Consistency check failure/invalid: candidate not stored.\n- Evaluator failure for a valid stored event: event remains stored; no invented\n  mood change; no life-event journal rows for that failed evaluation.\n- Chat reply path continues in all failure cases (fail-open).\n\n## Prompt Context Composition (feature 003 slot)\n\n`build_reply_messages(..., stories=...)` receives selected timeline entries\n(rendered as short lines) for the existing stories block.\n\nSuggested rendered entry fields:\n- date/time label\n- short title/content\n- fiction marker label (e.g. `[вымысел]`)\n- optional note when story is intimate-shareable context (internal instruction,\n  not user UI)\n\nThe block remains separate from the news block and may be empty.\nMD\n"
}
```

(no output)

---

## Assistant

_Thinking:_

**Writing contracts**

Okay, I need to write contracts for the feature. The client-facing timeline retrieval is important, and the manual generation endpoint is also mentioned in the structure. I’ll create the OpenAPI YAML for this.

I want to keep it simple and aligned with the spec. The endpoints will be:
- GET /api/stories?limit=...
- POST /api/stories/generate (optional body, maybe empty, generates for current gap)

Also, I should remember that this is for fiction only. Alright, time to write!**Writing contracts**

Okay, I need to write contracts for the feature. The client-facing timeline retrieval is important, and the manual generation endpoint is also mentioned in the structure. I’ll create the OpenAPI YAML for this.

I want to keep it simple and aligned with the spec. The endpoints will be:
- GET /api/stories?limit=...
- POST /api/stories/generate (optional body, maybe empty, generates for current gap)

Also, I should remember that this is for fiction only. Alright, time to write!

**Tool: shell**

**Input:**
```json
{
  "command": "mkdir -p /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-4/specs/004-character-stories/contracts && cat > /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-4/specs/004-character-stories/contracts/stories-api.yaml << 'YAML'\nopenapi: 3.1.0\ninfo:\n  title: Character Stories Timeline API\n  version: 0.1.0\n  description: |\n    Client-facing timeline API for fictional character life stories (feature 004).\n    Stories are separate from verifiable news items and are always marked as fiction.\nservers:\n  - url: http://localhost:8000\npaths:\n  /api/stories:\n    get:\n      summary: List character timeline stories\n      description: |\n        Returns stored fictional life-story timeline entries for the default character.\n        Results are timeline entries only (no news items). Ordered chronologically by\n        happened_at ascending (tie-breaker: created_at ascending).\n      operationId: listStories\n      parameters:\n        - in: query\n          name: limit\n          schema:\n            type: integer\n            minimum: 1\n            maximum: 200\n            default: 50\n          description: Maximum number of timeline entries to return.\n      responses:\n        '200':\n          description: Timeline entries (may be empty).\n          content:\n            application/json:\n              schema:\n                $ref: '#/components/schemas/StoryTimelineResponse'\n        '500':\n          description: Unexpected server error.\n          content:\n            application/json:\n              schema:\n                $ref: '#/components/schemas/ErrorResponse'\n\n  /api/stories/generate:\n    post:\n      summary: Generate life stories for elapsed gap\n      description: |\n        Triggers idempotent life-story generation for the elapsed time since the\n        previous user interaction. Intended for session resume / manual testing.\n        No background ticks. If no meaningful gap exists or gap was already\n        processed, returns an empty created list without error.\n      operationId: generateStories\n      requestBody:\n        required: false\n        content:\n          application/json:\n            schema:\n              $ref: '#/components/schemas/StoryGenerateRequest'\n      responses:\n        '200':\n          description: Generation result.\n          content:\n            application/json:\n              schema:\n                $ref: '#/components/schemas/StoryGenerateResponse'\n        '422':\n          description: Invalid request.\n          content:\n            application/json:\n              schema:\n                $ref: '#/components/schemas/ErrorResponse'\n        '500':\n          description: Unexpected server error.\n          content:\n            application/json:\n              schema:\n                $ref: '#/components/schemas/ErrorResponse'\n\ncomponents:\n  schemas:\n    StoryTimelineResponse:\n      type: object\n      required: [items]\n      properties:\n        items:\n          type: array\n          items:\n            $ref: '#/components/schemas/StoryEvent'\n\n    StoryGenerateRequest:\n      type: object\n      additionalProperties: false\n      properties:\n        now:\n          type: string\n          format: date-time\n          description: |\n            Optional test/debug override for current time (UTC ISO-8601).\n            Production clients normally omit it.\n\n    StoryGenerateResponse:\n      type: object\n      required: [created, skipped_reason, items]\n      properties:\n        created:\n          type: integer\n          minimum: 0\n          description: Number of newly stored timeline entries.\n        skipped_reason:\n          type: string\n          nullable: true\n          description: |\n            Reason generation was skipped (e.g. no_previous_interaction,\n            gap_too_small, already_processed). Null when generation ran.\n        items:\n          type: array\n          items:\n            $ref: '#/components/schemas/StoryEvent'\n          description: Newly created timeline entries (empty when skipped/none).\n\n    StoryEvent:\n      type: object\n      required:\n        - id\n        - character_id\n        - happened_at\n        - title\n        - content\n        - is_fiction\n        - created_at\n      properties:\n        id:\n          type: string\n          format: uuid\n        character_id:\n          type: string\n        happened_at:\n          type: string\n          format: date-time\n          description: When the fictional event happened.\n        gap_start_at:\n          type: string\n          format: date-time\n          nullable: true\n        gap_end_at:\n          type: string\n          format: date-time\n          nullable: true\n        title:\n          type: string\n        content:\n          type: string\n          description: Fictional story text.\n        is_fiction:\n          type: boolean\n          const: true\n          description: Always true. Timeline stories are fictional, not news.\n        participants:\n          type: array\n          items:\n            type: string\n          default: []\n        contradiction_note:\n          type: string\n          nullable: true\n          description: Present when an intentional contradiction was explained in-story.\n        mood_effect_summary:\n          type: string\n          nullable: true\n        created_at:\n          type: string\n          format: date-time\n\n    ErrorResponse:\n      type: object\n      required: [error]\n      properties:\n        error:\n          type: object\n          required: [code, message]\n          properties:\n            code:\n              type: string\n            message:\n              type: string\nYAML\n"
}
```

(no output)

---

## Assistant

_Thinking:_

**Writing quickstart guide**

Okay, I need to write a quickstart guide, but it should focus on validation, not implementation. I’ll include things like prerequisites, run commands, and validation scenarios, like gap generation, consistency, mood journal life events, failure safety, API separation, and prompt slots. I also need to mention quality gates. 

I should be realistic about tests — they might not exist yet since it's still the planning phase, but I’ll describe what to run. And I’ll make sure to note that existing tests should still pass.**Writing quickstart guide**

Okay, I need to write a quickstart guide, but it should focus on validation, not implementation. I’ll include things like prerequisites, run commands, and validation scenarios, like gap generation, consistency, mood journal life events, failure safety, API separation, and prompt slots. I also need to mention quality gates. 

I should be realistic about tests — they might not exist yet since it's still the planning phase, but I’ll describe what to run. And I’ll make sure to note that existing tests should still pass.

**Tool: shell**

**Input:**
```json
{
  "command": "cat > /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-4/specs/004-character-stories/quickstart.md << 'MD'\n# Quickstart / Validation Guide: Character Life Stories (Feature 004)\n\n## Purpose\n\nValidate feature 004 end-to-end: elapsed-gap story generation (no background\nticks), timeline persistence, contradiction safety, life-event mood journal\nentries, prompt-slot integration, timeline API, and failure-safe chat behavior.\n\nThis is a validation guide (not implementation code). It references\n`spec.md`, `data-model.md`, `research.md`, and `contracts/stories-api.yaml`.\n\n## Prerequisites\n\n- Python 3.14 + `uv` available.\n- Backend dependencies installed: `cd backend && uv sync`.\n- `.env` configured from `.env.example` (no secrets committed). LLM/evaluator\n  keys may be dummy for mocked tests.\n- Existing feature 001-003 behavior available (chat, mood, memory/prompt\n  builder).\n\n## Run\n\n```bash\ncd backend\nuv run uvicorn app.main:app --reload\n```\n\nOptional manual timeline trigger (after at least one prior interaction exists):\n\n```bash\ncurl -sS -X POST http://localhost:8000/api/stories/generate\ncurl -sS http://localhost:8000/api/stories\n```\n\n## Validation Scenarios\n\n### 1. Gap-based generation on next interaction (US1, FR-001/FR-002/FR-015)\n\n1. Send a user message and complete a normal chat exchange.\n2. Simulate a meaningful time gap (test clock override or service-level time\n   input) and send the next user message.\n3. Confirm new `StoryEvent` rows are stored for the gap with `is_fiction=true`,\n   `gap_start_at/gap_end_at`, and plausible `happened_at`.\n4. Trigger the same gap again (retry/repeated request).\n5. Confirm no duplicate timeline entries are created for the already processed\n   gap.\n\nExpected: at least one new timeline entry for a meaningful gap; no duplicates.\n\n### 2. Life event affects mood and journal (US2, FR-007/FR-008)\n\n1. Force a clearly positive or negative generated life event (mock LLM output).\n2. Run generation/evaluation path.\n3. Inspect mood state and mood journal.\n\nExpected: mood updated via evaluator result; `EmotionLog` contains rows with\n`source_type=life_event`, reason identifying the event, and no `message_id`\nrequirement for a user chat message.\n\n### 3. Consistency / contradiction safety (US3, FR-004/FR-005/FR-006)\n\n1. Seed profile with known friends and existing timeline facts.\n2. Generate a candidate event that conflicts with timeline.\n3. Verify it is rejected when no explanation is provided.\n4. Generate a conflicting event that includes an explicit in-story explanation.\n5. Verify stored event keeps the explanation (`contradiction_note` / explained\n   content).\n\nExpected: no unexplained contradictory event stored; explained contradiction is\nstored transparently.\n\n### 4. Failure safety (US2/edge, FR-014, SC-003)\n\nInject failures one at a time:\n- story generation LLM timeout/invalid JSON;\n- consistency checker failure/invalid JSON;\n- life-event evaluator failure.\n\nFor each case send a chat message.\n\nExpected: user receives a normal chat reply; no broken/contradictory timeline\nentry persisted; evaluator failure does not invent mood changes.\n\n### 5. Trust/interest influence (US4, FR-009/FR-010)\n\n1. Prepare timeline events including an intimate/personal event.\n2. With low trust, assemble/generate reply context.\n3. With high trust, repeat.\n4. Compare proactive life-topic instruction/behavior with low vs high interest.\n\nExpected: low trust avoids intimate disclosure; high trust may allow personal\nstory; high interest increases proactive life-topic raising when suitable events\nexist.\n\n### 6. Prompt slot and separation (US5, FR-011/FR-012/FR-013)\n\n1. Create timeline entries and (when news exists in system) news cache items.\n2. Call `GET /api/stories`.\n3. Build reply prompt / inspect prompt builder output.\n\nExpected: API returns only fictional timeline entries (`is_fiction=true`), no\nnews items. Prompt contains timeline content in the stories slot and keeps news\nslot separate.\n\n### 7. Design alignment (handoff constraint)\n\nReview against `design/` (STYLEGUIDE/README): stories are \"вымысел\" and must\nremain visually/semantically distinguishable from news.\n\nExpected for this feature scope: data/API carry fiction marker and separation;\nactual FictionBlock/news-card rendering is deferred to UI feature.\n\n## Automated Checks\n\n```bash\ncd backend\nuv run pytest\nuv run ruff check .\nuv run ruff format .\nuv run mypy app\n```\n\nTargeted tests for this feature (to be added during implementation):\n\n```bash\ncd backend\nuv run pytest tests/unit/test_story_service.py tests/unit/test_prompt_builder.py -q\nuv run pytest tests/integration/test_story_generation_flow.py tests/integration/test_story_failure_safe.py tests/integration/test_story_api.py -q\n```\n\n## Regression / TЗ §11\n\nRe-run relevant existing suites (chat persistence/SSE/evaluator failure/memory\nflow) and manually verify the TЗ §11 scenario is not broken, especially:\n- story about a character's friend is consistent with timeline;\n- mood change is recorded in journal with reason;\n- chat remains usable on external-service failure.\nMD\n"
}
```

(no output)

---

## Assistant

_Thinking:_

**Finalizing plan details**

I need to double-check that the "Phase 0/1/Post-design check" sections are completed in plan.md, which I think I included. But wait, should I add a note about the constitution check after the design update? I already mentioned "Post-Design Constitution Check," but I didn't explicitly add the post-design section. I should do that since the template expects re-evaluation. Also, I need to make sure the plan references the generated artifacts.**Updating plan.md**

I need to append and fix plan.md. I'll make sure to add the post-design check section. It seems like using the shell to edit and append is the simplest way to go about this. That should make the process smoother and quicker. I’ll just make sure everything is in place before finalizing it.**Finalizing plan details**

I need to double-check that the "Phase 0/1/Post-design check" sections are completed in plan.md, which I think I included. But wait, should I add a note about the constitution check after the design update? I already mentioned "Post-Design Constitution Check," but I didn't explicitly add the post-design section. I should do that since the template expects re-evaluation. Also, I need to make sure the plan references the generated artifacts.**Updating plan.md**

I need to append and fix plan.md. I'll make sure to add the post-design check section. It seems like using the shell to edit and append is the simplest way to go about this. That should make the process smoother and quicker. I’ll just make sure everything is in place before finalizing it.

**Tool: shell**

**Input:**
```json
{
  "command": "cat >> /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-4/specs/004-character-stories/plan.md << 'PLAN'\n\n## Phase 0: Research Output\n\nSee [research.md](./research.md). Key decisions:\n- Trigger story generation on next user interaction (no background ticks), with\n  fail-open behavior.\n- Gap anchor = previous user message time; default meaningful-gap threshold 30\n  minutes; idempotent by processed gap markers.\n- LLM JSON generation grounded in traits/timeline/friends; LLM consistency check\n  before storage.\n- Life-event mood impact via existing `SafeEmotionEvaluator` +\n  `MoodService.record_evaluation(source_type=LIFE_EVENT)`.\n- Trust controls disclosure depth; interest controls proactive life-topic\n  initiation.\n- Bounded timeline prompt selection; full timeline via API.\n\n## Phase 1: Design Output\n\n- [data-model.md](./data-model.md): `StoryEvent` entity, validation/lifecycle,\n  reuse of `MoodState`/`EmotionLog`/`Message`, prompt composition.\n- [contracts/stories-api.yaml](./contracts/stories-api.yaml): timeline list and\n  manual/idempotent generation endpoint.\n- [quickstart.md](./quickstart.md): validation scenarios and quality gates.\n\n## Post-Design Constitution Check\n\n| Principle / Gate | Status | Notes |\n|---|---|---|\n| I. Source Priority and Naivety | PASS | Design follows ТЗ/STRUCTURE/design constraints; no unresolved contradictions. Defaults/choices recorded in `research.md`. |\n| II. Declared Stack and Replaceable Integrations | PASS | Reuses existing FastAPI/SQLAlchemy/OpenAI-compatible client/evaluator abstractions; no provider lock-in. |\n| III. Quality Gates | PASS | Quickstart defines pytest/ruff/mypy and failure-injection scenarios; existing 001-003 regressions included. |\n| IV. Secrets and Privacy Hygiene | PASS | No secrets in contracts/data model; env-only keys unchanged. |\n| V. Code Clarity and Traceable Changes | PASS | Planned modules are small and typed; English code/docstrings; Russian user-facing text where applicable. |\n| Data model compatibility | PASS | `StoryEvent` extends memory layer timeline without breaking 3-layer separation; news remains separate. |\n| Design fidelity (scope) | PASS | API/data carry fiction marker and news separation required by `design/`; UI rendering deferred. |\n\n**Gate result (post-Phase 1): PASS.**\nPLAN\n"
}
```

(no output)

---

## Assistant

_Thinking:_

**Considering agent context update**

I’m wondering if I should update the agent context. The plan workflow sometimes mentions it, but the instructions here don’t explicitly say to do it. They just mention following the structure in the IMPL_PLAN template, which includes Phase 0/1. The common script is `update-agent-context.sh`, but it’s not listed here. I think I’ll hold off on that for now. I also need to double-check that I didn’t leave any template placeholders in plan.md since I replaced the whole file.**Handling post-execution hooks**

I need to handle the "Mandatory Post-Execution Hooks" for after_plan. I already know that `.specify/extensions.yml` doesn’t exist, so I’ll skip that. I should also do a quick sanity check to make sure the required artifacts are in place. The user mentioned considering the structure in `@STRUCTURE.md` and the design in `@design/`, so I’ll need to mention how that was reflected in the report. First, I’ll verify that the files actually exist.**Considering agent context update**

I’m wondering if I should update the agent context. The plan workflow sometimes mentions it, but the instructions here don’t explicitly say to do it. They just mention following the structure in the IMPL_PLAN template, which includes Phase 0/1. The common script is `update-agent-context.sh`, but it’s not listed here. I think I’ll hold off on that for now. I also need to double-check that I didn’t leave any template placeholders in plan.md since I replaced the whole file.**Handling post-execution hooks**

I need to handle the "Mandatory Post-Execution Hooks" for after_plan. I already know that `.specify/extensions.yml` doesn’t exist, so I’ll skip that. I should also do a quick sanity check to make sure the required artifacts are in place. The user mentioned considering the structure in `@STRUCTURE.md` and the design in `@design/`, so I’ll need to mention how that was reflected in the report. First, I’ll verify that the files actually exist.

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-4 && ls -la specs/004-character-stories/ && echo \"===\" && ls -la specs/004-character-stories/contracts/"
}
```

итого 60
drwxr-xr-x 1 undeadguy wheel   140 дек 10 21:32 .
drwxr-xr-x 1 undeadguy wheel   182 дек 10 20:59 ..
drwxr-xr-x 1 undeadguy wheel    30 дек 10 21:00 checklists
drwxr-xr-x 1 undeadguy wheel    32 дек 10 21:32 contracts
-rw-r--r-- 1 undeadguy wheel  6700 дек 10 21:31 data-model.md
-rw-r--r-- 1 undeadguy wheel 12020 дек 10 21:32 plan.md
-rw-r--r-- 1 undeadguy wheel  4973 дек 10 21:32 quickstart.md
-rw-r--r-- 1 undeadguy wheel  9043 дек 10 21:31 research.md
-rw-r--r-- 1 undeadguy wheel 19563 дек 10 21:00 spec.md
===
итого 8
drwxr-xr-x 1 undeadguy wheel   32 дек 10 21:32 .
drwxr-xr-x 1 undeadguy wheel  140 дек 10 21:32 ..
-rw-r--r-- 1 undeadguy wheel 5336 дек 10 21:32 stories-api.yaml


---

## Assistant

_Thinking:_

**Reporting completion**

Okay, everything's in place. I need to report the branch, IMPL_PLAN path, and generated artifacts. Also, I should mention that hooks were skipped. 

I’ll briefly note that STRUCTURE.md and the design/ folder were considered, as the user asked. 

Since there’s no extensions.yml, I’ll mention that too, which explains the skipped hooks. 

Alright, I’ll put together the final report now.**Reporting completion**

Okay, everything's in place. I need to report the branch, IMPL_PLAN path, and generated artifacts. Also, I should mention that hooks were skipped. 

I’ll briefly note that STRUCTURE.md and the design/ folder were considered, as the user asked. 

Since there’s no extensions.yml, I’ll mention that too, which explains the skipped hooks. 

Alright, I’ll put together the final report now.

**Branch:** `004-character-stories` (from setup-plan; no git branch created by this command)  
**Plan:** `specs/004-character-stories/plan.md`

**Generated artifacts (Phase 0/1):**
- `specs/004-character-stories/research.md` — decisions for gap trigger/idempotency, LLM generation + consistency check, life-event mood evaluation, trust/interest disclosure, failure-safe behavior, API separation.
- `specs/004-character-stories/data-model.md` — `StoryEvent` timeline model, validation/lifecycle, reuse of `MoodState`/`EmotionLog`/`Message`.
- `specs/004-character-stories/contracts/stories-api.yaml` — `GET /api/stories` (fiction-only timeline) and `POST /api/stories/generate` (idempotent gap generation).
- `specs/004-character-stories/quickstart.md` — end-to-end validation scenarios and quality gates.

**How `STRUCTURE.md` and `design/` were accounted for:**
- `STRUCTURE.md`: plan aligns with prescribed paths (`backend/app/models/story.py`, `schemas/story.py`, `api/stories.py`, `services/story_service.py`, prompt templates in `llm/prompts.py`) and its note to generate “between conversations” on session resume by time delta (no cron). It also reuses the existing prompt-builder stories slot (feature 003/004) and keeps news separate.
- `design/` (README/STYLEGUIDE/tokens): timeline UI rendering is out of scope for feature 004, but the data contract/model require `is_fiction=true` and strict separation from news so the future UI can apply the “Дневник” rules (fiction stamp/block vs news card with source/link). No design tokens/assets were modified.

**Constitution/gates:** Pre-Phase 0 PASS; Post-Phase 1 PASS (no unresolved clarifications, no unjustified violations).  
**Hooks:** `.specify/extensions.yml` not found — `before_plan`/`after_plan` hooks skipped.

---

## User

## User Input

```text
старайся делить задачи на максимально независимые и делить их на "волны" для удобства параллельной работы субагентов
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

Context for task generation: старайся делить задачи на максимально независимые и делить их на "волны" для удобства параллельной работы субагентов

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

**Setting up tasks**

I need to generate the tasks.md for feature 004. The user wants me to split the tasks into independent ones and organize them into "waves" for parallel work. 

First, I’ll run setup-tasks.sh to get things started. I don’t need to worry about extensions.yml for now. 

Okay, time to run the setup and get everything in place before I start splitting the tasks.**Setting up tasks**

I need to generate the tasks.md for feature 004. The user wants me to split the tasks into independent ones and organize them into "waves" for parallel work. 

First, I’ll run setup-tasks.sh to get things started. I don’t need to worry about extensions.yml for now. 

Okay, time to run the setup and get everything in place before I start splitting the tasks.

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-4 && .specify/scripts/bash/setup-tasks.sh --json"
}
```

{"FEATURE_DIR":"/home/undeadguy/orca/workspaces/cach_factories_testcase/spec-4/specs/004-character-stories","AVAILABLE_DOCS":["research.md","data-model.md","contracts/","quickstart.md"],"TASKS_TEMPLATE":"/home/undeadguy/orca/workspaces/cach_factories_testcase/spec-4/.specify/templates/tasks-template.md","TASKS_TEMPLATE_CONTENT":"---\n\ndescription: \"Task list template for feature implementation\"\n---\n\n# Tasks: [FEATURE NAME]\n\n**Input**: Design documents from `/specs/[###-feature-name]/`\n\n**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/\n\n**Tests**: The examples below include test tasks. Tests are OPTIONAL - only include them if explicitly requested in the feature specification.\n\n**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.\n\n## Format: `[ID] [P?] [Story] Description`\n\n- **[P]**: Can run in parallel (different files, no dependencies)\n- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)\n- Include exact file paths in descriptions\n\n## Path Conventions\n\n- **Single project**: `src/`, `tests/` at repository root\n- **Web app**: `backend/src/`, `frontend/src/`\n- **Mobile**: `api/src/`, `ios/src/` or `android/src/`\n- Paths shown below assume single project - adjust based on plan.md structure\n\n<!--\n  ============================================================================\n  IMPORTANT: The tasks below are SAMPLE TASKS for illustration purposes only.\n\n  The /speckit.tasks command MUST replace these with actual tasks based on:\n  - User stories from spec.md (with their priorities P1, P2, P3...)\n  - Feature requirements from plan.md\n  - Entities from data-model.md\n  - Endpoints from contracts/\n\n  Tasks MUST be organized by user story so each story can be:\n  - Implemented independently\n  - Tested independently\n  - Delivered as an MVP increment\n\n  DO NOT keep these sample tasks in the generated tasks.md file.\n  ============================================================================\n-->\n\n## Phase 1: Setup (Shared Infrastructure)\n\n**Purpose**: Project initialization and basic structure\n\n- [ ] T001 Create project structure per implementation plan\n- [ ] T002 Initialize [language] project with [framework] dependencies\n- [ ] T003 [P] Configure linting and formatting tools\n\n---\n\n## Phase 2: Foundational (Blocking Prerequisites)\n\n**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented\n\n**⚠️ CRITICAL**: No user story work can begin until this phase is complete\n\nExamples of foundational tasks (adjust based on your project):\n\n- [ ] T004 Setup database schema and migrations framework\n- [ ] T005 [P] Implement authentication/authorization framework\n- [ ] T006 [P] Setup API routing and middleware structure\n- [ ] T007 Create base models/entities that all stories depend on\n- [ ] T008 Configure error handling and logging infrastructure\n- [ ] T009 Setup environment configuration management\n\n**Checkpoint**: Foundation ready - user story implementation can now begin in parallel\n\n---\n\n## Phase 3: User Story 1 - [Title] (Priority: P1) 🎯 MVP\n\n**Goal**: [Brief description of what this story delivers]\n\n**Independent Test**: [How to verify this story works on its own]\n\n### Tests for User Story 1 (OPTIONAL - only if tests requested) ⚠️\n\n> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**\n\n- [ ] T010 [P] [US1] Contract test for [endpoint] in tests/contract/test_[name].py\n- [ ] T011 [P] [US1] Integration test for [user journey] in tests/integration/test_[name].py\n\n### Implementation for User Story 1\n\n- [ ] T012 [P] [US1] Create [Entity1] model in src/models/[entity1].py\n- [ ] T013 [P] [US1] Create [Entity2] model in src/models/[entity2].py\n- [ ] T014 [US1] Implement [Service] in src/services/[service].py (depends on T012, T013)\n- [ ] T015 [US1] Implement [endpoint/feature] in src/[location]/[file].py\n- [ ] T016 [US1] Add validation and error handling\n- [ ] T017 [US1] Add logging for user story 1 operations\n\n**Checkpoint**: At this point, User Story 1 should be fully functional and testable independently\n\n---\n\n## Phase 4: User Story 2 - [Title] (Priority: P2)\n\n**Goal**: [Brief description of what this story delivers]\n\n**Independent Test**: [How to verify this story works on its own]\n\n### Tests for User Story 2 (OPTIONAL - only if tests requested) ⚠️\n\n- [ ] T018 [P] [US2] Contract test for [endpoint] in tests/contract/test_[name].py\n- [ ] T019 [P] [US2] Integration test for [user journey] in tests/integration/test_[name].py\n\n### Implementation for User Story 2\n\n- [ ] T020 [P] [US2] Create [Entity] model in src/models/[entity].py\n- [ ] T021 [US2] Implement [Service] in src/services/[service].py\n- [ ] T022 [US2] Implement [endpoint/feature] in src/[location]/[file].py\n- [ ] T023 [US2] Integrate with User Story 1 components (if needed)\n\n**Checkpoint**: At this point, User Stories 1 AND 2 should both work independently\n\n---\n\n## Phase 5: User Story 3 - [Title] (Priority: P3)\n\n**Goal**: [Brief description of what this story delivers]\n\n**Independent Test**: [How to verify this story works on its own]\n\n### Tests for User Story 3 (OPTIONAL - only if tests requested) ⚠️\n\n- [ ] T024 [P] [US3] Contract test for [endpoint] in tests/contract/test_[name].py\n- [ ] T025 [P] [US3] Integration test for [user journey] in tests/integration/test_[name].py\n\n### Implementation for User Story 3\n\n- [ ] T026 [P] [US3] Create [Entity] model in src/models/[entity].py\n- [ ] T027 [US3] Implement [Service] in src/services/[service].py\n- [ ] T028 [US3] Implement [endpoint/feature] in src/[location]/[file].py\n\n**Checkpoint**: All user stories should now be independently functional\n\n---\n\n[Add more user story phases as needed, following the same pattern]\n\n---\n\n## Phase N: Polish & Cross-Cutting Concerns\n\n**Purpose**: Improvements that affect multiple user stories\n\n- [ ] TXXX [P] Documentation updates in docs/\n- [ ] TXXX Code cleanup and refactoring\n- [ ] TXXX Performance optimization across all stories\n- [ ] TXXX [P] Additional unit tests (if requested) in tests/unit/\n- [ ] TXXX Security hardening\n- [ ] TXXX Run quickstart.md validation\n\n---\n\n## Dependencies & Execution Order\n\n### Phase Dependencies\n\n- **Setup (Phase 1)**: No dependencies - can start immediately\n- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories\n- **User Stories (Phase 3+)**: All depend on Foundational phase completion\n  - User stories can then proceed in parallel (if staffed)\n  - Or sequentially in priority order (P1 → P2 → P3)\n- **Polish (Final Phase)**: Depends on all desired user stories being complete\n\n### User Story Dependencies\n\n- **User Story 1 (P1)**: Can start after Foundational (Phase 2) - No dependencies on other stories\n- **User Story 2 (P2)**: Can start after Foundational (Phase 2) - May integrate with US1 but should be independently testable\n- **User Story 3 (P3)**: Can start after Foundational (Phase 2) - May integrate with US1/US2 but should be independently testable\n\n### Within Each User Story\n\n- Tests (if included) MUST be written and FAIL before implementation\n- Models before services\n- Services before endpoints\n- Core implementation before integration\n- Story complete before moving to next priority\n\n### Parallel Opportunities\n\n- All Setup tasks marked [P] can run in parallel\n- All Foundational tasks marked [P] can run in parallel (within Phase 2)\n- Once Foundational phase completes, all user stories can start in parallel (if team capacity allows)\n- All tests for a user story marked [P] can run in parallel\n- Models within a story marked [P] can run in parallel\n- Different user stories can be worked on in parallel by different team members\n\n---\n\n## Parallel Example: User Story 1\n\n```bash\n# Launch all tests for User Story 1 together (if tests requested):\nTask: \"Contract test for [endpoint] in tests/contract/test_[name].py\"\nTask: \"Integration test for [user journey] in tests/integration/test_[name].py\"\n\n# Launch all models for User Story 1 together:\nTask: \"Create [Entity1] model in src/models/[entity1].py\"\nTask: \"Create [Entity2] model in src/models/[entity2].py\"\n```\n\n---\n\n## Implementation Strategy\n\n### MVP First (User Story 1 Only)\n\n1. Complete Phase 1: Setup\n2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)\n3. Complete Phase 3: User Story 1\n4. **STOP and VALIDATE**: Test User Story 1 independently\n5. Deploy/demo if ready\n\n### Incremental Delivery\n\n1. Complete Setup + Foundational → Foundation ready\n2. Add User Story 1 → Test independently → Deploy/Demo (MVP!)\n3. Add User Story 2 → Test independently → Deploy/Demo\n4. Add User Story 3 → Test independently → Deploy/Demo\n5. Each story adds value without breaking previous stories\n\n### Parallel Team Strategy\n\nWith multiple developers:\n\n1. Team completes Setup + Foundational together\n2. Once Foundational is done:\n   - Developer A: User Story 1\n   - Developer B: User Story 2\n   - Developer C: User Story 3\n3. Stories complete and integrate independently\n\n---\n\n## Notes\n\n- [P] tasks = different files, no dependencies\n- [Story] label maps task to specific user story for traceability\n- Each user story should be independently completable and testable\n- Verify tests fail before implementing\n- Commit after each task or logical group\n- Stop at any checkpoint to validate story independently\n- Avoid: vague tasks, same file conflicts, cross-story dependencies that break independence\n"}


---

## Assistant

_Thinking:_

**Organizing tasks for parallel work**

I need to create `tasks.md`, making sure to divide tasks into independent ones and organize them into "waves" for parallel subagent work. The user asked for this explicitly, so I’ll follow that closely. I'll base the tasks on spec stories (US1-US5), plan, data-model, contracts, research, and quickstart. Tests aren’t explicitly requested as TDD-only, but the plan and quickstart include tests, and the constitution requires tests for failure scenarios, especially for changes involving external integrations.**Structuring tasks and waves**

I need to include test tasks since they're expected, and I’ll mark them clearly. I also need to be smart about dependencies to maximize parallelism. Key files include models, schemas, API, services, and tests. I’ll structure waves to keep tasks maximally independent, with separate files where possible. For example, Wave 1 could focus on foundational setup, Wave 2 on story_service core, and Wave 3 on chat integration. I’ll also ensure each user story phase is independently testable and respect the user’s request for waves. I'll map the stories accordingly.**Organizing tasks and waves**

There are cross-cutting dependencies, like the StoryEvent model, which is needed by almost everything. To maximize independence, I’ll break tasks into waves. For example, Wave 0 will focus on foundational setup, and Wave 1 will handle parallel tasks like model creation, schemas, and prompt templates. I’ll make sure to keep tasks aligned with user stories, like US1 for gap detection and US5 for API wiring. I’ll also include tests as required. I’ll structure the phases as waves and label tasks with [USx] to keep it clear. Time to start writing the file!**Organizing tasks for parallel work**

I need to create `tasks.md`, making sure to divide tasks into independent ones and organize them into "waves" for parallel subagent work. The user asked for this explicitly, so I’ll follow that closely. I'll base the tasks on spec stories (US1-US5), plan, data-model, contracts, research, and quickstart. Tests aren’t explicitly requested as TDD-only, but the plan and quickstart include tests, and the constitution requires tests for failure scenarios, especially for changes involving external integrations.**Structuring tasks and waves**

I need to include test tasks since they're expected, and I’ll mark them clearly. I also need to be smart about dependencies to maximize parallelism. Key files include models, schemas, API, services, and tests. I’ll structure waves to keep tasks maximally independent, with separate files where possible. For example, Wave 1 could focus on foundational setup, Wave 2 on story_service core, and Wave 3 on chat integration. I’ll also ensure each user story phase is independently testable and respect the user’s request for waves. I'll map the stories accordingly.**Organizing tasks and waves**

There are cross-cutting dependencies, like the StoryEvent model, which is needed by almost everything. To maximize independence, I’ll break tasks into waves. For example, Wave 0 will focus on foundational setup, and Wave 1 will handle parallel tasks like model creation, schemas, and prompt templates. I’ll make sure to keep tasks aligned with user stories, like US1 for gap detection and US5 for API wiring. I’ll also include tests as required. I’ll structure the phases as waves and label tasks with [USx] to keep it clear. Time to start writing the file!

**Tool: shell**

**Input:**
```json
{
  "command": "cat > /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-4/specs/004-character-stories/tasks.md << 'TASKS'\n# Tasks: Character Life Stories\n\n**Input**: Design documents from `/specs/004-character-stories/`\n**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/stories-api.yaml, quickstart.md\n\n**Tests**: Included (constitution Principle III requires failure-scenario tests for external integrations; quickstart defines target test files).\n\n**Organization**: Tasks are grouped by user story, but arranged in **waves** to maximize parallel work for subagents. Tasks marked `[P]` touch different files and have no dependency on incomplete tasks in the same wave.\n\n## Format: `[ID] [P?] [Story] Description`\n\n- **[P]**: Can run in parallel (different files, no dependencies)\n- **[Story]**: User story label (`[US1]`..`[US5]`) for story-phase tasks only\n- Every task includes an exact file path\n\n## Path Conventions\n\n- Web app: `backend/app/`, `backend/tests/`, `frontend/src/` (no frontend code changes required for feature 004)\n- Specs: `specs/004-character-stories/`\n\n## Waves Overview (Parallel Execution)\n\n| Wave | Goal | Can run in parallel | Depends on |\n|------|------|---------------------|------------|\n| Wave 0 | Foundational contracts/models/schemas | T001-T005 | — |\n| Wave 1 | Independent core building blocks (service, prompts, API, prompt rendering) | T006-T010 | Wave 0 |\n| Wave 2 | US1 MVP integration (chat trigger + generation flow) | T011-T014 | Wave 1 |\n| Wave 3 | US2 mood/journal + failure safety hardening | T015-T018 | Wave 2 |\n| Wave 4 | US3 consistency/contradiction + US4 trust/interest (parallel by method/section but same service file => split carefully) | T019-T022 | Wave 2 |\n| Wave 5 | US5 API/prompt-surface validation + integration tests (parallel by file) | T023-T028 | Waves 2-4 |\n| Wave 6 | Polish/regression/quality gates | T029-T032 | Wave 5 |\n\n> Note: `backend/app/services/story_service.py` is the main shared implementation file. To keep subagent work safe, Wave 1 creates it, Wave 2 extends generation/idempotency, Wave 3 extends mood/failure handling, Wave 4 extends consistency/disclosure logic in ordered tasks (not parallel within same file). Tasks touching different files remain parallel.\n\n---\n\n## Phase 1: Wave 0 — Foundational (Shared Prerequisites)\n\n**Purpose**: Create shared data contracts used by all stories. No user-story behavior yet.\n\n**⚠️ CRITICAL**: Complete before Wave 1.\n\n- [ ] T001 [P] Create `StoryEvent` ORM model in `backend/app/models/story.py` with fields/constraints from data-model: `id` UUID PK, `character_id` FK to `character_profiles.id` indexed, `conversation_id` string default `\"default\"`, `happened_at` UTC datetime required indexed, `gap_start_at` UTC datetime required, `gap_end_at` UTC datetime required (must be >= `gap_start_at`), `title` required non-empty string, `content` required non-empty text, `is_fiction` bool required always `true`, `participants` JSON/list nullable, `mood_effect_summary` nullable text, `contradiction_note` nullable text, `is_intimate` bool required default `false`, `source_kind` string required default `\"generated_gap_event\"`, `created_at` UTC datetime required; add indexes for (`character_id`,`happened_at`) and (`character_id`,`created_at`).\n- [ ] T002 [P] Create Pydantic schemas in `backend/app/schemas/story.py` for `StoryEvent`, `StoryTimelineResponse` (`items` required), `StoryGenerateRequest` (`now` optional UTC datetime), `StoryGenerateResponse` (`created>=0`, `skipped_reason` nullable, `items`) matching `specs/004-character-stories/contracts/stories-api.yaml` (including `is_fiction` const/always true in response).\n- [ ] T003 [P] Add story prompt templates in `backend/app/llm/prompts.py` for (1) gap life-event generation JSON output (`events[]` with `happened_at`, `title`, `content`, `participants`, `is_intimate`, optional mood hint) grounded in traits/timeline/friends/gap/trust-interest, and (2) contradiction-check JSON output (`is_consistent`, `contradiction`, `needs_explanation`, `explanation`, `safe_to_store`); keep existing prompt functions backward compatible.\n- [ ] T004 [P] Export `StoryEvent` in `backend/app/models/__init__.py` and export story schemas in `backend/app/schemas/__init__.py` (if package exports are used) to make model/schema importable by services/API/tests.\n- [ ] T005 [P] Add story service dependency/wiring scaffold in `backend/app/dependencies.py` (factory/getter for `StoryService` using async DB session and existing LLM/evaluator/mood dependencies) without changing existing dependency behavior.\n\n**Checkpoint**: Model/schema/prompt contracts exist; parallel Wave 1 can start.\n\n---\n\n## Phase 2: Wave 1 — Core Building Blocks (Parallel by File)\n\n**Purpose**: Build independent story components that stories will compose.\n\n**Checkpoint**: Story service, API skeleton, and prompt rendering are ready for integration.\n\n- [ ] T006 [US1] Implement core `StoryService` in `backend/app/services/story_service.py`: gap anchor lookup (latest previous user message `created_at` in default conversation, exclude current message), meaningful-gap threshold default 30 minutes, no-op when no previous interaction, gap window calculation, idempotency guard by (`character_id`,`conversation_id`,`gap_end_at`) / already processed gap, and timeline list query ordered chronologically by `happened_at` asc (`created_at` tie-breaker).\n- [ ] T007 [P] [US5] Implement timeline API router in `backend/app/api/stories.py` with `GET /api/stories?limit=1..200` (default 50) returning only fictional timeline entries and `POST /api/stories/generate` (optional `now`) calling `StoryService` idempotent generation; map errors to safe JSON error responses per contract.\n- [ ] T008 [P] [US5] Register stories router in `backend/app/main.py` (`/api/stories`) without breaking existing routes.\n- [ ] T009 [P] [US5] Extend `format_stories_block()` / story prompt rendering in `backend/app/services/prompt_builder.py` to render real timeline entries (bounded recent selection support via caller), include fiction marker `[вымысел]` and date/title/content, keep explicit empty placeholder when no stories, and keep news slot separate/unchanged.\n- [ ] T010 [P] [US1] Add/extend unit test fixtures/helpers for story timestamps and fake LLM responses in `backend/tests/conftest.py` (only if needed) to support deterministic gap/idempotency tests without touching unrelated fixtures.\n\n**Parallel example (Wave 1):**\n- Subagent A: T006 in `backend/app/services/story_service.py`\n- Subagent B: T007 in `backend/app/api/stories.py`\n- Subagent C: T009 in `backend/app/services/prompt_builder.py`\n- Subagent D: T008 in `backend/app/main.py` (after T007 exists)\n\n---\n\n## Phase 3: Wave 2 — User Story 1 (P1) 🎯 MVP: Lives Between Conversations\n\n**Goal**: Generate and persist fictional life events for a meaningful elapsed gap on next interaction, no background ticks, no duplicates.\n\n**Independent Test**: With one prior user message, advance time by >30 minutes, trigger next interaction/generation, verify timeline has new `is_fiction=true` events; repeat same gap and verify no duplicates.\n\n### Implementation\n\n- [ ] T011 [US1] Extend `StoryService` in `backend/app/services/story_service.py` to generate candidate events via `LLMClient.generate_chat()` using the generation prompt template; parse/validate strict JSON; create `StoryEvent` rows with required fields (`is_fiction=true`, `source_kind=\"generated_gap_event\"`, gap bounds, happened_at inside/plausibly within gap); persist only valid candidates.\n- [ ] T012 [US1] Add idempotent \"already processed gap\" behavior in `backend/app/services/story_service.py` (return `created=0`, `skipped_reason=\"already_processed\"` / `\"no_previous_interaction\"` / `\"gap_too_small\"`) and ensure retries do not duplicate events for same processed gap.\n- [ ] T013 [US1] Integrate fail-safe story generation trigger in `backend/app/services/chat_service.py`: on next user interaction before prompt assembly, attempt gap processing for default character/conversation using bounded failure handling; on any story-step failure/timeout log and continue chat without blocking reply.\n- [ ] T014 [US1] Pass selected recent timeline entries into `build_reply_messages(..., stories=...)` in `backend/app/services/chat_service.py` (bounded recent subset, chronological inside block) while keeping memory/mood/news block behavior unchanged.\n\n**Checkpoint**: US1 MVP works end-to-end (gap -> timeline stored -> prompt sees stories) and is idempotent.\n\n---\n\n## Phase 4: Wave 3 — User Story 2 (P1): Mood Impact and Failure Safety\n\n**Goal**: Life events affect mood via existing evaluator and are journaled as `life_event`; failures never break chat or persist broken entries.\n\n**Independent Test**: Positive/negative generated event produces `EmotionLog.source_type=life_event` rows; evaluator failure leaves story stored but no invented mood delta; generation/check failure leaves no broken story and chat still replies.\n\n### Implementation\n\n- [ ] T015 [US2] Extend `StoryService` in `backend/app/services/story_service.py` to evaluate each stored life event with `SafeEmotionEvaluator.evaluate(EvaluationInput(source=\"life_event\", text=..., context=..., mood_snapshot=...))` and apply via `MoodService.record_evaluation(..., source_type=EmotionSourceType.LIFE_EVENT, message_id=None, reason=\"Событие: <title>\")`; on evaluator failure follow no-mood-change behavior and keep valid event.\n- [ ] T016 [US2] Add fail-safe boundaries in `backend/app/services/story_service.py` for generation timeout/invalid JSON, checker failure, and evaluator failure: no broken/contradictory timeline entry persisted, no invented mood change, return structured skipped/failed-safe result for caller.\n- [ ] T017 [US2] Ensure chat path in `backend/app/services/chat_service.py` treats story-step errors as non-fatal (reply still generated) and does not duplicate user-visible assessment warnings except existing evaluator-warning semantics.\n- [ ] T018 [P] [US2] Add integration failure-safety test in `backend/tests/integration/test_story_failure_safe.py` covering generation failure, consistency-check failure/invalid JSON, and evaluator failure; assert chat reply continues and no broken timeline row/mood invention occurs per `specs/004-character-stories/spec.md` US2.\n\n**Checkpoint**: US2 safety guarantees hold under failure injection.\n\n---\n\n## Phase 5: Wave 4 — User Story 3 (P2) and User Story 4 (P2)\n\n**Goal**: Stories are consistent with timeline/traits/friends and disclosure/initiative follow trust/interest.\n\n**Independent Test (US3)**: Conflicting candidate without explanation is rejected; conflicting candidate with explicit explanation is stored with explanation.  \n**Independent Test (US4)**: Low trust excludes intimate stories from disclosure context; high trust may include them; low/high interest changes proactive life-topic instruction.\n\n### Implementation\n\n- [ ] T019 [US3] Implement consistency-check flow in `backend/app/services/story_service.py` using the contradiction-check prompt template before persistence: accept consistent events; reject unexplained contradictions/checker failures; for intentional explained contradiction store explanation (`contradiction_note` and/or explained content) and never store unexplained contradiction.\n- [ ] T020 [US3] Ground generation context in `backend/app/services/story_service.py` with stable profile traits/persona, known friends/relationships, and recent timeline entries; ensure participant names are constrained to known relationships or safely introduced non-conflicting phrasing.\n- [ ] T021 [P] [US4] Add trust/interest disclosure selection rules in `backend/app/services/story_service.py`: trust `<0.40` excludes `is_intimate=true` from shareable prompt context, `>=0.70` allows intimate/personal when available; interest `<0.40`/`>=0.70` controls proactive life-topic instruction metadata for prompt rendering.\n- [ ] T022 [P] [US4] Extend stories block rendering in `backend/app/services/prompt_builder.py` to include a short instruction line derived from trust/interest mode (non-intimate only vs personal allowed; low initiative vs may proactively raise recent life topic) while keeping block compact and separate from news.\n\n**Checkpoint**: US3 and US4 behavior is testable and does not regress US1/US2.\n\n---\n\n## Phase 6: Wave 5 — User Story 5 (P3) and Cross-Story Tests (Parallel by File)\n\n**Goal**: Timeline is available through API and prompt slot; automated coverage proves key scenarios.\n\n**Independent Test (US5)**: `GET /api/stories` returns chronological fictional entries only; prompt includes stories in reserved stories slot; empty timeline returns empty list/placeholder.\n\n### Tests / Validation Tasks\n\n- [ ] T023 [P] [US1] Add unit tests in `backend/tests/unit/test_story_service.py` for gap threshold (30 min default), no-previous-interaction no-op, idempotent same-gap processing, and bounded gap event creation.\n- [ ] T024 [P] [US3] Add unit tests in `backend/tests/unit/test_story_service.py` for contradiction rejection vs explained-contradiction acceptance and grounding inputs (timeline/friends/traits) passed to checker.\n- [ ] T025 [P] [US4] Add unit tests in `backend/tests/unit/test_story_service.py` for trust/interest disclosure selection (`is_intimate` filtering, initiative instruction mode).\n- [ ] T026 [P] [US5] Add/extend prompt builder tests in `backend/tests/unit/test_prompt_builder.py` to assert stories slot renders real timeline entries with `[вымысел]`, keeps empty placeholder, keeps news slot separate, and preserves block order (persona, mood, memory, stories, news, recent history, current user message).\n- [ ] T027 [P] [US5] Add integration API test in `backend/tests/integration/test_story_api.py` for `GET /api/stories` chronological order, `is_fiction=true`, no news mixing, and `POST /api/stories/generate` idempotent response (`created`/`skipped_reason`).\n- [ ] T028 [P] [US1] Add integration flow test in `backend/tests/integration/test_story_generation_flow.py` for meaningful gap -> story stored -> story available in prompt context/API; include retry/same-gap no-duplicate assertion.\n\n**Checkpoint**: Story-specific unit/integration tests cover US1-US5 and are runnable independently by file.\n\n---\n\n## Phase 7: Wave 6 — Polish & Cross-Cutting Concerns\n\n**Purpose**: Final regression, quality gates, and handoff validation.\n\n- [ ] T029 [P] Update feature notes in `specs/004-character-stories/quickstart.md` only if implementation reveals command/path drift (keep validation-focused; no implementation code).\n- [ ] T030 Run backend tests `cd backend && uv run pytest` and fix regressions in touched files (`backend/app/services/story_service.py`, `backend/app/services/chat_service.py`, `backend/app/api/stories.py`, `backend/app/services/prompt_builder.py`) while preserving feature 001-003 behavior.\n- [ ] T031 [P] Run lint/type checks `cd backend && uv run ruff check . && uv run ruff format . --check && uv run mypy app` and fix issues in files touched by feature 004.\n- [ ] T032 Validate `specs/004-character-stories/quickstart.md` scenarios manually (or via scripted local run) and confirm ТЗ §11 story scenario is not broken: friend story consistent with timeline, mood journal records life-event reason, chat continues on story/evaluator failure.\n\n---\n\n## Dependencies & Execution Order\n\n### Phase Dependencies\n\n- **Wave 0 (Phase 1)**: starts immediately.\n- **Wave 1 (Phase 2)**: depends on Wave 0.\n- **Wave 2 (US1, MVP)**: depends on Wave 1 (`story_service`, prompts, prompt builder, router).\n- **Wave 3 (US2)**: depends on Wave 2 generation path.\n- **Wave 4 (US3/US4)**: depends on Wave 2; T019/T020 sequential in `story_service.py`, T021/T022 parallel across service/prompt_builder files.\n- **Wave 5 (US5/tests)**: depends on corresponding implementations; test files are parallel.\n- **Wave 6 (Polish)**: depends on all desired stories.\n\n### User Story Dependency Graph\n\n```text\nWave 0 -> Wave 1 -> US1 (P1, MVP) -> US2 (P1, safety/mood)\n                                   -> US3 (P2, consistency)\n                                   -> US4 (P2, trust/interest)\nUS1 + Wave 1 ---------------------> US5 (P3, API/prompt surface; tests/validation)\nUS2 + US3 + US4 + US5 ------------> Polish\n```\n\n### Independence Notes\n\n- **US1**: Independently testable once Wave 1 exists (gap generation + idempotency).\n- **US2**: Builds on US1 event creation but is independently verifiable by failure injection and mood-journal assertions.\n- **US3**: Independently verifiable by contradiction fixtures; does not require US5.\n- **US4**: Independently verifiable by trust/interest fixtures; prompt instruction can be validated without UI.\n- **US5**: Read/API surface independently verifiable with seeded timeline; no frontend dependency.\n\n## Parallel Opportunities\n\n- Wave 0: T001-T005 (all different files).\n- Wave 1: T007, T008, T009, T010 in parallel after T006 interface is stable.\n- Wave 5: T023-T028 all parallel (separate test files).\n- Cross-story after US1: US3 (T019-T020) and US4 (T021-T022) can proceed in parallel with US2 planning, but same-file edits in `story_service.py` must be serialized; coordinate by section ownership.\n\n## Parallel Example: After US1\n\n```bash\n# Parallel test authoring (different files):\nTask: \"T023 [US1] backend/tests/unit/test_story_service.py gap/idempotency tests\"\nTask: \"T026 [US5] backend/tests/unit/test_prompt_builder.py stories-slot tests\"\nTask: \"T027 [US5] backend/tests/integration/test_story_api.py API tests\"\nTask: \"T028 [US1] backend/tests/integration/test_story_generation_flow.py flow test\"\n\n# Parallel implementation (different files):\nTask: \"T021 [US4] backend/app/services/story_service.py trust/interest selection (service section)\"\nTask: \"T022 [US4] backend/app/services/prompt_builder.py trust/interest prompt instruction (builder file)\"\n```\n\n## Implementation Strategy\n\n### MVP First (deliver US1)\n\n1. Complete Wave 0 + Wave 1.\n2. Complete Wave 2 (US1).\n3. Validate US1 independently (gap generation, idempotency, prompt timeline block).\n4. Demo/checkpoint.\n\n### Incremental Delivery\n\n1. US1: life events appear on return.\n2. US2: life events affect mood safely.\n3. US3: consistency/contradiction protection.\n4. US4: trust/interest-shaped disclosure.\n5. US5: API/prompt surface finalized and tested.\n\n### Subagent Wave Assignment (suggested)\n\n- **Agent A (data/contracts)**: T001, T002, T004\n- **Agent B (LLM/prompt builder)**: T003, T009, T022, T026\n- **Agent C (service core)**: T006, T011, T012, T015, T016, T019, T020, T021\n- **Agent D (API/integration)**: T005, T007, T008, T013, T014, T017, T027, T028\n- **Agent E (QA/regression)**: T010, T018, T023, T024, T025, T029-T032\n\n(Agents touching `story_service.py` must serialize edits; others can run in parallel.)\nTASKS\n"
}
```

(no output)

---

## Assistant

_Thinking:_

**Validating task format**

I need to quickly check the task format and count. I’ll make sure every task has a checkbox, ID, and file path, and that story labels are only used when necessary. I also want to ensure the "maximally independent / waves" request is clear.

But, I should be honest: some tasks are sequential because they use the same file. I’ve noted that.

I’ll run a small script to validate everything.**Validating task format**

I need to quickly check the task format and count. I’ll make sure every task has a checkbox, ID, and file path, and that story labels are only used when necessary. I also want to ensure the "maximally independent / waves" request is clear.

But, I should be honest: some tasks are sequential because they use the same file. I’ve noted that.

I’ll run a small script to validate everything.

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-4 && python3 - <<'PY'\nimport re, pathlib\ntext = pathlib.Path('specs/004-character-stories/tasks.md').read_text()\ntasks = [line for line in text.splitlines() if line.startswith('- [ ] T')]\nbad = []\nfor t in tasks:\n    if not re.match(r'^- \\[ \\] T\\d{3}( \\[P\\])?( \\[US\\d\\])? .+`[^`]+`', t):\n        # allow some without backticks? but we should have file paths\n        if not re.search(r'T\\d{3}', t):\n            bad.append(t)\nids = [re.search(r'T(\\d{3})', t).group(1) for t in tasks]\nprint('tasks', len(tasks))\nprint('unique_ids', len(set(ids)))\nprint('sequential', ids == sorted(ids))\nby_story = {}\nfor t in tasks:\n    m = re.search(r'\\[(US\\d)\\]', t)\n    k = m.group(1) if m else 'none'\n    by_story[k]=by_story.get(k,0)+1\nprint('by_story', by_story)\n# check no missing file path\nno_path = [t for t in tasks if '/' not in t and '.md' not in t and '.py' not in t]\nprint('no_path', len(no_path))\nPY\n"
}
```

tasks 32
unique_ids 32
sequential True
by_story {'none': 9, 'US1': 8, 'US5': 5, 'US2': 4, 'US3': 3, 'US4': 3}
no_path 0


---

## Assistant

_Thinking:_

**Reviewing task labels**

The task format looks good overall, with 32 tasks and sequential IDs. All tasks have paths, and story labels are present for story tasks, but missing for setup/polish tasks (T001-T005, T029-T032). T029 is polish but has a path, which is fine.

I need to double-check that T030, T031, and T032 don't need story labels since they're in the polish phase.

One small thing: T010 is labeled [US1], but it's in the Wave 1 section. It's acceptable, but I should keep story labels meaningful.**Preparing report details**

T006 is labeled [US1] in Wave 1, which is fine.

The "tests included" part is good to go.

I also need to mention that no extensions.yml exists, so hooks were skipped.

For the report, I need to include: the path to tasks.md, total task count, task count per user story, parallel opportunities, independent test criteria per story, suggested MVP scope, and format validation confirmation.

I’ll keep it concise.**Reviewing task labels**

The task format looks good overall, with 32 tasks and sequential IDs. All tasks have paths, and story labels are present for story tasks, but missing for setup/polish tasks (T001-T005, T029-T032). T029 is polish but has a path, which is fine.

I need to double-check that T030, T031, and T032 don't need story labels since they're in the polish phase.

One small thing: T010 is labeled [US1], but it's in the Wave 1 section. It's acceptable, but I should keep story labels meaningful.**Preparing report details**

T006 is labeled [US1] in Wave 1, which is fine.

The "tests included" part is good to go.

I also need to mention that no extensions.yml exists, so hooks were skipped.

For the report, I need to include: the path to tasks.md, total task count, task count per user story, parallel opportunities, independent test criteria per story, suggested MVP scope, and format validation confirmation.

I’ll keep it concise.

**Tasks file:** `specs/004-character-stories/tasks.md`

**Summary**
- **Total tasks:** 32 (T001–T032)
- **By story/phase:** Setup/Foundational/Polish (no story): 9; US1: 8; US2: 4; US3: 3; US4: 3; US5: 5
- **Parallel opportunities:** Wave 0 (T001–T005, different files), Wave 1 (T007–T010 parallel after T006 interface), Wave 5 tests (T023–T028 all parallel, separate test files), plus US4 prompt-builder work (T022) parallel to service-side work when `story_service.py` section ownership is coordinated. Same-file `story_service.py` tasks are intentionally serialized.
- **Suggested MVP scope:** through **Wave 2 / US1 (T001–T014)** — gap-based story generation on next interaction, idempotent timeline persistence, prompt-slot injection, fail-safe chat trigger.

**Independent test criteria (per story)**
- **US1:** With a prior user message, advance time past the meaningful-gap threshold, trigger next interaction/generation, confirm new `is_fiction=true` timeline entries are stored and visible in prompt/API context; repeating the same gap creates no duplicates.
- **US2:** A generated life event applies mood via feature-002 evaluator path and writes `EmotionLog` entries with `source_type=life_event`; evaluator/generation/check failures do not break chat, do not invent mood changes, and do not persist broken entries.
- **US3:** A candidate conflicting with timeline/friends/traits is rejected unless it includes an explicit in-story explanation; explained contradictions are stored with explanation.
- **US4:** Low trust excludes intimate stories from disclosure context while high trust may include them; low/high interest changes proactive life-topic instruction/behavior.
- **US5:** `GET /api/stories` returns chronological fiction-only timeline entries (`is_fiction=true`, no news mixing); stories render in the reserved prompt stories slot and empty state remains valid.

**Format validation:** All tasks follow the required checklist format (`- [ ] T### [P?] [US?] ...` with exact file paths).  
**Hooks:** `.specify/extensions.yml` not found — `before_tasks`/`after_tasks` hooks skipped.
