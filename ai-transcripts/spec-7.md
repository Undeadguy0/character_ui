# Веб-интерфейс фичи 006

**Session ID:** ses_d9b8a78f3ffehhRPM5cxMAZrn6
**Created:** 12/11/2026, 12:35:53 PM
**Updated:** 12/11/2026, 12:52:01 PM

---

## User

## User Input

```text
Фича 006: веб-интерфейс (раздел 10 ТЗ.md, макеты в design/ по ТЗ «Ui Design Cycle»).
Чат с тремя типами сообщений: пользователь, персонаж, карточки новостей со ссылкой на источник. Вымышленные истории визуально отделены от новостей. Под ответами персонажа есть 👍/👎.
Панель персонажа с текущим настроением и журналом изменений. Скрываемое окошко эмоционального фона с прогресс-барами.
Вкладка «Память» с просмотром и удалением фактов. Вкладка «Новости». Вкладка «Стиль общения», где видно, что изменилось и почему, и есть кнопка сброса.
Настройки: провайдер LLM, RSS-источники, провайдер оценщика. Ключи не попадают в клиентский код.
Состояние «печатает…» и ошибки с кнопкой «Повторить».
Адаптивная вёрстка для широкого и узкого экрана.
Всё сценарное из раздела 11 ТЗ проходится через UI.
Использует API фич 001–005. Ограничения и пути: AGENTS.md, STRUCTURE.md. 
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

The text the user typed after `/speckit.specify` in the triggering message **is** the feature description. Assume you always have it available in this conversation even if `Фича 006: веб-интерфейс (раздел 10 ТЗ.md, макеты в design/ по ТЗ «Ui Design Cycle»).
Чат с тремя типами сообщений: пользователь, персонаж, карточки новостей со ссылкой на источник. Вымышленные истории визуально отделены от новостей. Под ответами персонажа есть 👍/👎.
Панель персонажа с текущим настроением и журналом изменений. Скрываемое окошко эмоционального фона с прогресс-барами.
Вкладка «Память» с просмотром и удалением фактов. Вкладка «Новости». Вкладка «Стиль общения», где видно, что изменилось и почему, и есть кнопка сброса.
Настройки: провайдер LLM, RSS-источники, провайдер оценщика. Ключи не попадают в клиентский код.
Состояние «печатает…» и ошибки с кнопкой «Повторить».
Адаптивная вёрстка для широкого и узкого экрана.
Всё сценарное из раздела 11 ТЗ проходится через UI.
Использует API фич 001–005. Ограничения и пути: AGENTS.md, STRUCTURE.md. ` appears literally below. Do not ask the user to repeat it unless they provided an empty command.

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

**Exploring repo structure**

Alright, to solve this, I need to follow the instructions carefully. First, I’ll check the `.specify/extensions.yml` file and make sure everything is in order. Then, I’ll outline the steps I need to take. To get started, I’ll explore the repo structure and look at the relevant files. I’ll read through them in parallel to get a good sense of what’s going on.**Exploring repo structure**

Alright, to solve this, I need to follow the instructions carefully. First, I’ll check the `.specify/extensions.yml` file and make sure everything is in order. Then, I’ll outline the steps I need to take. To get started, I’ll explore the repo structure and look at the relevant files. I’ll read through them in parallel to get a good sense of what’s going on.

**Tool: shell**

**Input:**
```json
{
  "command": "ls -la .specify/ 2>/dev/null || echo \"no .specify\""
}
```

итого 12
drwxr-xr-x 1 undeadguy wheel 172 дек 11 12:34 .
drwxr-xr-x 1 undeadguy wheel 382 дек 11 12:34 ..
-rw-r--r-- 1 undeadguy wheel 586 дек 11 12:34 .gitignore
-rw-r--r-- 1 undeadguy wheel 180 дек 11 12:34 init-options.json
-rw-r--r-- 1 undeadguy wheel 544 дек 11 12:34 integration.json
drwxr-xr-x 1 undeadguy wheel 200 дек 11 12:34 integrations
drwxr-xr-x 1 undeadguy wheel  84 дек 11 12:34 memory
drwxr-xr-x 1 undeadguy wheel   8 дек 11 12:34 scripts
drwxr-xr-x 1 undeadguy wheel 188 дек 11 12:34 templates
drwxr-xr-x 1 undeadguy wheel  58 дек 11 12:34 workflows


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
  "command": "sed -n '1,220p' STRUCTURE.md"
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

### 2026-12-10 — T018 failure-safety integration test deferred until after T019 (Feature 004)

- **Решено**: по запросу пользователя (вариант 3) задачу `T018` (integration test `test_story_failure_safe.py`, включающий кейс consistency-check failure/invalid JSON) выполнить после `T019`, так как реальный contradiction-check flow появляется в `T019` (Wave 4). Тест написан после реализации T019 и проверяет generation failure, consistency-check failure/invalid JSON и evaluator failure.
- **Почему**: избежать ложного/заглушечного теста на ещё не реализованный consistency-check; сохранить честно зелёный тест.
- **Затрагивает**: `specs/004-character-stories/tasks.md` (порядок выполнения T018 отмечен примечанием), `backend/tests/integration/test_story_failure_safe.py`.

### 2026-12-10 — Chat prompt uses StoryService prompt timeline context (Feature 004, US4 wiring)

- **Решено**: `ChatService._run_story_gap_generation_safe()` использует `StoryService.get_prompt_timeline_context(...)` (вместо сырого `list_timeline()`) и передаёт dict с `items` + `instruction` в `build_reply_messages(stories=...)`. Это wiring-правка для фактического применения trust/interest disclosure/instruction (T021/T022) без изменения публичного API `/api/stories`.
- **Почему**: без wiring trust/interest правила не попадали бы в prompt; изменение ограничено chat_service и сохраняет fail-safe поведение.
- **Затрагивает**: `backend/app/services/chat_service.py`, `backend/app/services/story_service.py`, `backend/app/services/prompt_builder.py`.


**Tool: shell**

**Input:**
```json
{
  "command": "ls design/ && echo \"===\" && sed -n '1,160p' design/README.md"
}
```

_assets
BRIEF.md
_build
components.html
components.png
concepts.html
concepts.png
contrast.md
figcraft
foundations.md
index.html
mockups
README.md
source
states.html
states.png
STYLEGUIDE.md
tailwind
tokens.css
tokens.json
===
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


---

## Assistant

_Thinking:_

**Checking spec workflow**

I need to follow the process and check the `.specify/extensions.yml` file. I didn’t see it earlier, but I’ll double-check. I also need to look at the spec-template and scripts to understand the workflow better. I'll read through the speckit specify instructions and check the templates and scripts for any clues. Plus, I should review existing specs to get a sense of the numbering and style. Oh, and I’ll make sure to run the `resolve-template.sh` script from the repository root.**Gathering info**

I need to follow the full flow and be mindful of the "before_specify hook." However, I noticed there’s no `extensions.yml` file. Hmm, I’ll need to gather the necessary information to move forward. I’ll check the relevant files and make sure I’m not missing anything important. It’s all about making sure I understand the process and the hooks involved, so I can proceed smoothly. Let’s see what I can find!**Checking spec workflow**

I need to follow the process and check the `.specify/extensions.yml` file. I didn’t see it earlier, but I’ll double-check. I also need to look at the spec-template and scripts to understand the workflow better. I'll read through the speckit specify instructions and check the templates and scripts for any clues. Plus, I should review existing specs to get a sense of the numbering and style. Oh, and I’ll make sure to run the `resolve-template.sh` script from the repository root.**Gathering info**

I need to follow the full flow and be mindful of the "before_specify hook." However, I noticed there’s no `extensions.yml` file. Hmm, I’ll need to gather the necessary information to move forward. I’ll check the relevant files and make sure I’m not missing anything important. It’s all about making sure I understand the process and the hooks involved, so I can proceed smoothly. Let’s see what I can find!

**Tool: shell**

**Input:**
```json
{
  "command": "ls -la .specify/templates/ && echo \"===\" && ls -la .specify/scripts/ && echo \"===\" && ls -la .specify/scripts/bash/ 2>/dev/null || true"
}
```

итого 32
drwxr-xr-x 1 undeadguy wheel  188 дек 11 12:34 .
drwxr-xr-x 1 undeadguy wheel  172 дек 11 12:34 ..
-rw-r--r-- 1 undeadguy wheel 2033 дек 11 12:34 checklist-template.md
-rw-r--r-- 1 undeadguy wheel 2346 дек 11 12:34 constitution-template.md
-rw-r--r-- 1 undeadguy wheel 3682 дек 11 12:34 plan-template.md
-rw-r--r-- 1 undeadguy wheel 4556 дек 11 12:34 spec-template.md
-rw-r--r-- 1 undeadguy wheel 9171 дек 11 12:34 tasks-template.md
===
итого 0
drwxr-xr-x 1 undeadguy wheel   8 дек 11 12:34 .
drwxr-xr-x 1 undeadguy wheel 172 дек 11 12:34 ..
drwxr-xr-x 1 undeadguy wheel 196 дек 11 12:34 bash
===
итого 84
drwxr-xr-x 1 undeadguy wheel   196 дек 11 12:34 .
drwxr-xr-x 1 undeadguy wheel     8 дек 11 12:34 ..
-rwxr-xr-x 1 undeadguy wheel  8401 дек 11 12:34 check-prerequisites.sh
-rwxr-xr-x 1 undeadguy wheel 39506 дек 11 12:34 common.sh
-rwxr-xr-x 1 undeadguy wheel 19532 дек 11 12:34 create-new-feature.sh
-rwxr-xr-x 1 undeadguy wheel  1547 дек 11 12:34 resolve-template.sh
-rwxr-xr-x 1 undeadguy wheel  2838 дек 11 12:34 setup-plan.sh
-rwxr-xr-x 1 undeadguy wheel  3549 дек 11 12:34 setup-tasks.sh


**Tool: shell**

**Input:**
```json
{
  "command": "cat .specify/init-options.json"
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
  "command": "ls specs/ 2>/dev/null || echo \"no specs dir\""
}
```

001-basic-chat-reliability
002-emotion-model
003-character-memory-prompt
004-character-stories
005-rss-news-style-adaptation


**Tool: shell**

**Input:**
```json
{
  "command": "sed -n '1,220p' .specify/templates/spec-template.md"
}
```

# Feature Specification: [FEATURE NAME]

**Feature Branch**: `[###-feature-name]`

**Created**: [DATE]

**Status**: Draft

**Input**: User description: "$ARGUMENTS"

## User Scenarios & Testing *(mandatory)*

<!--
  IMPORTANT: User stories should be PRIORITIZED as user journeys ordered by importance.
  Each user story/journey must be INDEPENDENTLY TESTABLE - meaning if you implement just ONE of them,
  you should still have a viable MVP (Minimum Viable Product) that delivers value.

  Assign priorities (P1, P2, P3, etc.) to each story, where P1 is the most critical.
  Think of each story as a standalone slice of functionality that can be:
  - Developed independently
  - Tested independently
  - Deployed independently
  - Demonstrated to users independently
-->

### User Story 1 - [Brief Title] (Priority: P1)

[Describe this user journey in plain language]

**Why this priority**: [Explain the value and why it has this priority level]

**Independent Test**: [Describe how this can be tested independently - e.g., "Can be fully tested by [specific action] and delivers [specific value]"]

**Acceptance Scenarios**:

1. **Given** [initial state], **When** [action], **Then** [expected outcome]
2. **Given** [initial state], **When** [action], **Then** [expected outcome]

---

### User Story 2 - [Brief Title] (Priority: P2)

[Describe this user journey in plain language]

**Why this priority**: [Explain the value and why it has this priority level]

**Independent Test**: [Describe how this can be tested independently]

**Acceptance Scenarios**:

1. **Given** [initial state], **When** [action], **Then** [expected outcome]

---

### User Story 3 - [Brief Title] (Priority: P3)

[Describe this user journey in plain language]

**Why this priority**: [Explain the value and why it has this priority level]

**Independent Test**: [Describe how this can be tested independently]

**Acceptance Scenarios**:

1. **Given** [initial state], **When** [action], **Then** [expected outcome]

---

[Add more user stories as needed, each with an assigned priority]

### Edge Cases

<!--
  ACTION REQUIRED: The content in this section represents placeholders.
  Fill them out with the right edge cases.
-->

- What happens when [boundary condition]?
- How does system handle [error scenario]?

## Requirements *(mandatory)*

<!--
  ACTION REQUIRED: The content in this section represents placeholders.
  Fill them out with the right functional requirements.
-->

### Functional Requirements

- **FR-001**: System MUST [specific capability, e.g., "allow users to create accounts"]
- **FR-002**: System MUST [specific capability, e.g., "validate email addresses"]
- **FR-003**: Users MUST be able to [key interaction, e.g., "reset their password"]
- **FR-004**: System MUST [data requirement, e.g., "persist user preferences"]
- **FR-005**: System MUST [behavior, e.g., "log all security events"]

*Example of marking unclear requirements:*

- **FR-006**: System MUST authenticate users via [NEEDS CLARIFICATION: auth method not specified - email/password, SSO, OAuth?]
- **FR-007**: System MUST retain user data for [NEEDS CLARIFICATION: retention period not specified]

### Key Entities *(include if feature involves data)*

- **[Entity 1]**: [What it represents, key attributes without implementation]
- **[Entity 2]**: [What it represents, relationships to other entities]

## Success Criteria *(mandatory)*

<!--
  ACTION REQUIRED: Define measurable success criteria.
  These must be technology-agnostic and measurable.
-->

### Measurable Outcomes

- **SC-001**: [Measurable metric, e.g., "Users can complete account creation in under 2 minutes"]
- **SC-002**: [Measurable metric, e.g., "System handles 1000 concurrent users without degradation"]
- **SC-003**: [User satisfaction metric, e.g., "90% of users successfully complete primary task on first attempt"]
- **SC-004**: [Business metric, e.g., "Reduce support tickets related to [X] by 50%"]

## Assumptions

<!--
  ACTION REQUIRED: The content in this section represents placeholders.
  Fill them out with the right assumptions based on reasonable defaults
  chosen when the feature description did not specify certain details.
-->

- [Assumption about target users, e.g., "Users have stable internet connectivity"]
- [Assumption about scope boundaries, e.g., "Mobile support is out of scope for v1"]
- [Assumption about data/environment, e.g., "Existing authentication system will be reused"]
- [Dependency on existing system/service, e.g., "Requires access to the existing user profile API"]


---

## Assistant

_Thinking:_

**Deciding on a short name**

I need to confirm that there’s no `.specify/extensions.yml` or hooks before proceeding. 

For the short name, the feature is pretty detailed: it includes chat, mood panel, memory/news/style tabs, settings, typing/errors, and responsive UI. I’m thinking something like `web-ui` or `web-interface` would work. Maybe `web-chat-ui` could be good, but I want to keep it concise—2 to 4 words. I think "web-interface" is fine, but I also like "chat-web-ui" for clarity.**Setting up the spec directory**

I’m thinking `006-web-interface` works for the short name, especially since the existing ones are things like `basic-chat-reliability` and `emotion-model`. I’ll go with `web-interface` for consistency.

I need to create the `specs/006-web-interface/` directory next, and I’ll make sure to follow the instructions about not copying the template file from disk. I’ll run the resolve-template script from the repo root, and I’ll avoid using the git branch name for the directory. Time to run the script!**Deciding on a short name**

I need to confirm that there’s no `.specify/extensions.yml` or hooks before proceeding. 

For the short name, the feature is pretty detailed: it includes chat, mood panel, memory/news/style tabs, settings, typing/errors, and responsive UI. I’m thinking something like `web-ui` or `web-interface` would work. Maybe `web-chat-ui` could be good, but I want to keep it concise—2 to 4 words. I think "web-interface" is fine, but I also like "chat-web-ui" for clarity.**Setting up the spec directory**

I’m thinking `006-web-interface` works for the short name, especially since the existing ones are things like `basic-chat-reliability` and `emotion-model`. I’ll go with `web-interface` for consistency.

I need to create the `specs/006-web-interface/` directory next, and I’ll make sure to follow the instructions about not copying the template file from disk. I’ll run the resolve-template script from the repo root, and I’ll avoid using the git branch name for the directory. Time to run the script!

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7 && .specify/scripts/bash/resolve-template.sh spec-template --json | head -c 2000"
}
```

{"TEMPLATE_NAME":"spec-template","TEMPLATE_CONTENT":"# Feature Specification: [FEATURE NAME]\n\n**Feature Branch**: `[###-feature-name]`\n\n**Created**: [DATE]\n\n**Status**: Draft\n\n**Input**: User description: \"$ARGUMENTS\"\n\n## User Scenarios & Testing *(mandatory)*\n\n<!--\n  IMPORTANT: User stories should be PRIORITIZED as user journeys ordered by importance.\n  Each user story/journey must be INDEPENDENTLY TESTABLE - meaning if you implement just ONE of them,\n  you should still have a viable MVP (Minimum Viable Product) that delivers value.\n\n  Assign priorities (P1, P2, P3, etc.) to each story, where P1 is the most critical.\n  Think of each story as a standalone slice of functionality that can be:\n  - Developed independently\n  - Tested independently\n  - Deployed independently\n  - Demonstrated to users independently\n-->\n\n### User Story 1 - [Brief Title] (Priority: P1)\n\n[Describe this user journey in plain language]\n\n**Why this priority**: [Explain the value and why it has this priority level]\n\n**Independent Test**: [Describe how this can be tested independently - e.g., \"Can be fully tested by [specific action] and delivers [specific value]\"]\n\n**Acceptance Scenarios**:\n\n1. **Given** [initial state], **When** [action], **Then** [expected outcome]\n2. **Given** [initial state], **When** [action], **Then** [expected outcome]\n\n---\n\n### User Story 2 - [Brief Title] (Priority: P2)\n\n[Describe this user journey in plain language]\n\n**Why this priority**: [Explain the value and why it has this priority level]\n\n**Independent Test**: [Describe how this can be tested independently]\n\n**Acceptance Scenarios**:\n\n1. **Given** [initial state], **When** [action], **Then** [expected outcome]\n\n---\n\n### User Story 3 - [Brief Title] (Priority: P3)\n\n[Describe this user journey in plain language]\n\n**Why this priority**: [Explain the value and why it has this priority level]\n\n**Independent Test**: [Describe how this can be tested independ

---

## Assistant

_Thinking:_

**Considering template content**

Okay, the script works and returns the template content, which is the same as the file. The instruction says to write `TEMPLATE_CONTENT` to a location, not to copy the template file from disk. Since the content is identical, it seems fine to use it, but just to be safe, I should use the resolved content. Maybe it’s easier to capture it in a variable via Python, or I could just use the file I read as the base.**Planning the spec creation**

The instruction is clear, so I’ll need to get the full JSON and parse it, but it might be easier to just use shell to write it. I could also do it in one command, but I need to create the directory and spec file first. 

I'll compute the next number: 001-005, so it’s 006. The short name will be "web-interface," and the directory will be `specs/006-web-interface`.

I also need to check the path for `feature.json` and look at existing specs for style reference. Maybe I’ll glance at spec 001’s header for guidance.**Considering template content**

Okay, the script works and returns the template content, which is the same as the file. The instruction says to write `TEMPLATE_CONTENT` to a location, not to copy the template file from disk. Since the content is identical, it seems fine to use it, but just to be safe, I should use the resolved content. Maybe it’s easier to capture it in a variable via Python, or I could just use the file I read as the base.**Planning the spec creation**

The instruction is clear, so I’ll need to get the full JSON and parse it, but it might be easier to just use shell to write it. I could also do it in one command, but I need to create the directory and spec file first. 

I'll compute the next number: 001-005, so it’s 006. The short name will be "web-interface," and the directory will be `specs/006-web-interface`.

I also need to check the path for `feature.json` and look at existing specs for style reference. Maybe I’ll glance at spec 001’s header for guidance.

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7 && sed -n '1,90p' specs/001-basic-chat-reliability/spec.md"
}
```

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


---

## Assistant

_Thinking:_

**Creating the spec**

Okay, I’ve got enough context now. I need to focus on writing the spec, making sure I follow all the rules. No implementation details, just the WHAT and WHY. I’ll keep it testable and avoid using [NEEDS CLARIFICATION] unless absolutely necessary (max 3). I’ll make informed guesses and document any assumptions.

I also need to keep AGENTS.md constraints and DECISIONS in mind. The feature uses certain APIs, but I’ll keep the spec technology-agnostic, referring to things like "existing conversation, character, memory, news, and style capabilities."**Structuring the spec**

I need to capture the API dependencies as assumptions in business terms, not as implementation details. The user mentioned that all scenarios from Section 11 must go through the UI, which is a key requirement. Section 11 has 5 scenarios, so I need to make sure I cover them.

I’ll avoid mentioning specific technologies like Vue, SSE, or FastAPI in the spec. Instead, I’ll reference design mockups as a source.

For the user stories, I’ll focus on the core features, like chat, mood visibility, memory management, and settings, while keeping them testable and organized. I’ll also consider folding adaptive layout into the requirements.**Planning the spec**

I’m thinking of structuring the user stories as P1 for chat, P2 for the mood panel, P3 for the memory/news/style tabs, and P4 for settings. Each should be independent.

I also need to include acceptance scenarios that map to Section 11 of the TЗ, like confirming memory, showing mood changes, and discussing news. These will be end-to-end validation scenarios, and I can include them in the user stories.

I’ll start by creating the directory and feature.json, then move on to writing the spec. I’ll follow the steps and build it directly.**Creating the spec**

Okay, I’ve got enough context now. I need to focus on writing the spec, making sure I follow all the rules. No implementation details, just the WHAT and WHY. I’ll keep it testable and avoid using [NEEDS CLARIFICATION] unless absolutely necessary (max 3). I’ll make informed guesses and document any assumptions.

I also need to keep AGENTS.md constraints and DECISIONS in mind. The feature uses certain APIs, but I’ll keep the spec technology-agnostic, referring to things like "existing conversation, character, memory, news, and style capabilities."**Structuring the spec**

I need to capture the API dependencies as assumptions in business terms, not as implementation details. The user mentioned that all scenarios from Section 11 must go through the UI, which is a key requirement. Section 11 has 5 scenarios, so I need to make sure I cover them.

I’ll avoid mentioning specific technologies like Vue, SSE, or FastAPI in the spec. Instead, I’ll reference design mockups as a source.

For the user stories, I’ll focus on the core features, like chat, mood visibility, memory management, and settings, while keeping them testable and organized. I’ll also consider folding adaptive layout into the requirements.**Planning the spec**

I’m thinking of structuring the user stories as P1 for chat, P2 for the mood panel, P3 for the memory/news/style tabs, and P4 for settings. Each should be independent.

I also need to include acceptance scenarios that map to Section 11 of the TЗ, like confirming memory, showing mood changes, and discussing news. These will be end-to-end validation scenarios, and I can include them in the user stories.

I’ll start by creating the directory and feature.json, then move on to writing the spec. I’ll follow the steps and build it directly.

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7 && mkdir -p specs/006-web-interface/checklists && cat > .specify/feature.json << 'JSON'\n{\n  \"feature_directory\": \"specs/006-web-interface\"\n}\nJSON\nls -la specs/006-web-interface && echo \"===\" && cat .specify/feature.json"
}
```

итого 0
drwxr-xr-x 1 undeadguy wheel  20 дек 11 12:36 .
drwxr-xr-x 1 undeadguy wheel 274 дек 11 12:36 ..
drwxr-xr-x 1 undeadguy wheel   0 дек 11 12:36 checklists
===
{
  "feature_directory": "specs/006-web-interface"
}


---

## Assistant

_Thinking:_

**Writing the spec**

Okay, I need to write the spec carefully. The user wants a chat with three message types: user, character, and news cards with source links. Fictional stories should be visually separated from news. There should be like/dislike options under character replies, and a character panel showing their current mood and change journal. I’ll also include a hideable emotional background window with progress bars. A memory tab for viewing and deleting facts, a news tab, and a communication style tab with a reset button. Got it!**Writing the settings spec**

Alright, I need to include settings for the LLM provider, RSS sources, and evaluator provider. I’ll make sure keys don’t get into client code, as that’s a security requirement. I’ll also mention the "Typing..." state and errors with a Retry button. The layout needs to be responsive for both wide and narrow screens. All section 11 scenarios should pass through the UI. I’ll avoid technical terms like "SSE" or "Vue" and use simpler terms like "real-time display" or "web interface." For RSS sources, I’ll stick with "news feed sources" or "RSS news sources" as a product term.**Writing the spec**

Okay, I need to write the spec carefully. The user wants a chat with three message types: user, character, and news cards with source links. Fictional stories should be visually separated from news. There should be like/dislike options under character replies, and a character panel showing their current mood and change journal. I’ll also include a hideable emotional background window with progress bars. A memory tab for viewing and deleting facts, a news tab, and a communication style tab with a reset button. Got it!**Writing the settings spec**

Alright, I need to include settings for the LLM provider, RSS sources, and evaluator provider. I’ll make sure keys don’t get into client code, as that’s a security requirement. I’ll also mention the "Typing..." state and errors with a Retry button. The layout needs to be responsive for both wide and narrow screens. All section 11 scenarios should pass through the UI. I’ll avoid technical terms like "SSE" or "Vue" and use simpler terms like "real-time display" or "web interface." For RSS sources, I’ll stick with "news feed sources" or "RSS news sources" as a product term.

**Tool: shell**

**Input:**
```json
{
  "command": "cat > /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7/specs/006-web-interface/spec.md << 'SPEC'\n# Feature Specification: Web Interface\n\n**Feature Branch**: `[006-web-interface]`  \n**Created**: 2026-12-11  \n**Status**: Draft  \n**Input**: User description: \"Фича 006: веб-интерфейс (раздел 10 ТЗ.md, макеты в design/ по ТЗ «Ui Design Cycle»). Чат с тремя типами сообщений: пользователь, персонаж, карточки новостей со ссылкой на источник. Вымышленные истории визуально отделены от новостей. Под ответами персонажа есть 👍/👎. Панель персонажа с текущим настроением и журналом изменений. Скрываемое окошко эмоционального фона с прогресс-барами. Вкладка «Память» с просмотром и удалением фактов. Вкладка «Новости». Вкладка «Стиль общения», где видно, что изменилось и почему, и есть кнопка сброса. Настройки: провайдер LLM, RSS-источники, провайдер оценщика. Ключи не попадают в клиентский код. Состояние «печатает…» и ошибки с кнопкой «Повторить». Адаптивная вёрстка для широкого и узкого экрана. Всё сценарное из раздела 11 ТЗ проходится через UI. Использует API фич 001–005. Ограничения и пути: AGENTS.md, STRUCTURE.md.\"\n\n## User Scenarios & Testing *(mandatory)*\n\n### User Story 1 - Hold a Conversation in the Chat (Priority: P1)\n\nA user opens the web interface and has a conversation with the character. They see their own messages, the character's replies, and news cards as distinct message types in one conversation timeline. While the character is composing a reply, the user sees a clear \"typing\" indicator. If a reply fails, the user sees an error message and a visible \"Retry\" action that lets them request the answer again without losing their original message.\n\n**Why this priority**: The chat is the core product surface. Without a usable conversation view, no other interface capability delivers value.\n\n**Independent Test**: Can be fully tested by opening the interface, sending a message, observing the typing indicator and the character reply, and confirming that a simulated reply failure shows an error with a working Retry action while the original user message remains visible.\n\n**Acceptance Scenarios**:\n\n1. **Given** the interface is open, **When** the user sends a non-empty message, **Then** the message appears in the conversation as a user message and the character enters a visible \"typing\" state.\n2. **Given** the character is replying, **When** the reply becomes available, **Then** the reply appears as a character message distinct from user messages and the \"typing\" state is cleared when the reply is complete.\n3. **Given** a character reply is shown, **When** the user views that reply, **Then** they see feedback controls to mark the reply as helpful (👍) or not helpful (👎).\n4. **Given** the user submitted feedback on a reply, **When** the feedback is accepted, **Then** the interface confirms the selected feedback state for that reply.\n5. **Given** reply generation fails after the user message was sent, **When** the failure is shown, **Then** the user sees a clear error state and a \"Retry\" action, and the original user message remains visible.\n6. **Given** an error state with \"Retry\" is shown, **When** the user chooses \"Retry\", **Then** the system re-requests the reply for the same message without creating a duplicate user message.\n7. **Given** the conversation contains real news and character life stories, **When** the user reads the timeline, **Then** fictional stories are visually labeled and styled separately from real news cards so the two cannot be mistaken for each other.\n\n---\n\n### User Story 2 - See the Character's Mood and Emotional Context (Priority: P2)\n\nA user wants to understand how the character feels and why. The interface shows a character panel with the current mood and a journal of mood changes. The user can also open a hideable emotional-background window that shows current emotion levels as progress bars.\n\n**Why this priority**: Visible mood and its reasons are a defining product promise from the requirements and a direct acceptance scenario for the release.\n\n**Independent Test**: Can be fully tested by causing a mood change through a conversation interaction, then confirming the current mood, the journal entry with reason, and the hideable emotional-background progress bars are all visible and understandable in the interface.\n\n**Acceptance Scenarios**:\n\n1. **Given** the interface is open, **When** the user views the character panel, **Then** they see the character's current mood summary.\n2. **Given** a mood change has occurred, **When** the user opens the mood change journal, **Then** they see a record that includes when it happened, what changed, and the reason for the change.\n3. **Given** the emotional-background window is available, **When** the user opens it, **Then** they see the current emotion levels represented as progress bars.\n4. **Given** the emotional-background window is open, **When** the user hides it, **Then** the window is hidden without losing access to the rest of the conversation and can be shown again.\n5. **Given** the user returns after a previous session, **When** they open the interface, **Then** the latest mood state and journal entries remain available.\n\n---\n\n### User Story 3 - Review Memory, News, and Communication Style (Priority: P3)\n\nA user wants to inspect and manage what the character knows and how the character communicates. The interface provides separate tabs for Memory, News, and Communication Style. In Memory, the user can review and delete stored facts. In News, the user can see news items and open the original source. In Communication Style, the user can see what changed, why it changed, and reset adaptation.\n\n**Why this priority**: These tabs make the character's memory, news context, and adaptation transparent and controllable, which are explicit product requirements and acceptance scenarios.\n\n**Independent Test**: Can be fully tested by opening each tab: confirming a stored fact can be viewed and deleted in Memory, a news item can be opened from News, and a style change with reason is visible in Communication Style with a working Reset action.\n\n**Acceptance Scenarios**:\n\n1. **Given** the Memory tab is open and stored facts exist, **When** the user reviews the list, **Then** each fact is shown in a readable form that identifies what is remembered.\n2. **Given** a fact is shown in Memory, **When** the user deletes it, **Then** the fact is removed from the list and is no longer shown after the view is refreshed or reopened.\n3. **Given** the News tab is open, **When** the user views available news, **Then** news items are shown separately from fictional stories and each real news item provides a way to open its original source.\n4. **Given** a news card appears in chat, **When** the user activates its source link, **Then** the original source opens.\n5. **Given** the Communication Style tab is open, **When** the user reviews adaptation, **Then** they can see the current style settings, what changed, and the reason for each recorded change.\n6. **Given** communication style has been adapted, **When** the user chooses Reset, **Then** adaptation returns to its default state and the interface shows the reset result.\n\n---\n\n### User Story 4 - Configure Providers and Sources Safely (Priority: P4)\n\nA user with access to settings configures how the product connects to its services. In Settings, they can choose the language-model provider, manage news feed sources, and choose the emotion-evaluator provider. Sensitive credentials are never shown back to the user in readable form and never delivered into client-side code.\n\n**Why this priority**: The product must be configurable for its required integrations while protecting secrets. This is required for operation but can be completed after the core conversation surface.\n\n**Independent Test**: Can be fully tested by opening Settings, changing the language-model provider, news feed sources, and evaluator provider, saving, and confirming the values are applied while no secret value is exposed in the interface source or page content.\n\n**Acceptance Scenarios**:\n\n1. **Given** the Settings tab is open, **When** the user views it, **Then** they can see controls for the language-model provider, news feed sources, and emotion-evaluator provider.\n2. **Given** the user edits provider or news-source settings, **When** they save the changes, **Then** the saved settings are used by the product and remain visible after reopening Settings.\n3. **Given** a secret credential is configured, **When** the user views Settings or inspects the delivered interface, **Then** the secret value is not displayed in plain text and is not present in client-side code or page content.\n4. **Given** a required setting is missing or invalid, **When** the user saves or uses a feature that depends on it, **Then** the interface shows a clear, actionable error without exposing secret values.\n\n---\n\n### Edge Cases\n\n- What happens when the user tries to send an empty message? The send action is unavailable or the message is rejected with a clear explanation, and no empty message appears in history.\n- What happens when conversation history is long? The user can still read recent messages, distinguish message types, and reach older content without losing context.\n- What happens when there are no stored facts, no news items, no style changes, or no mood journal entries yet? Each tab shows an empty state that explains what will appear there.\n- What happens when a news source is unavailable or a refresh fails? Previously available news remains visible when possible, and the user sees a clear error with a way to try again.\n- What happens when the user deletes a memory fact that was just displayed? The item disappears and does not reappear as an active fact after refresh.\n- What happens when the user triggers Retry multiple times? The same original user message is reused and no duplicate user messages are created.\n- What happens when the character reply includes a fictional life story? The story is clearly marked as fiction and is not shown as a real news card or real-world source-backed news.\n- What happens when the interface is used on a narrow screen? Chat, panel, tabs, and settings remain usable without hidden critical actions or overlapping content.\n- What happens when the user switches theme or reopens the page? The interface remains readable and the previously saved conversation and settings remain available.\n- What happens when a dependent capability is temporarily unavailable? The affected area shows an understandable error and allows the user to continue using unaffected areas.\n\n## Requirements *(mandatory)*\n\n### Functional Requirements\n\n- **FR-001**: The system MUST provide a web interface that lets a user hold a conversation with the character.\n- **FR-002**: The conversation view MUST distinguish three message types: user messages, character messages, and news cards.\n- **FR-003**: Each news card MUST show the news content and provide a link to its original source.\n- **FR-004**: The system MUST visually distinguish fictional character stories from real news so users cannot confuse them.\n- **FR-005**: Every character reply MUST provide feedback controls for positive (👍) and negative (👎) feedback.\n- **FR-006**: The system MUST record and display the selected feedback state for a character reply after feedback is submitted.\n- **FR-007**: The interface MUST show a visible \"typing\" state while a character reply is being generated.\n- **FR-008**: The interface MUST show a clear error state and a \"Retry\" action when a reply cannot be completed.\n- **FR-009**: Choosing \"Retry\" MUST re-request the failed reply without duplicating the original user message.\n- **FR-010**: The interface MUST display a character panel that includes the character's current mood summary.\n- **FR-011**: The interface MUST provide a mood change journal that shows, for each recorded change, the time, what changed, and the reason.\n- **FR-012**: The interface MUST provide an emotional-background window that shows current emotion levels as progress bars.\n- **FR-013**: The user MUST be able to show and hide the emotional-background window without losing conversation context.\n- **FR-014**: The interface MUST provide a Memory tab that lists stored facts about the user/character context.\n- **FR-015**: Users MUST be able to delete a stored fact from the Memory tab.\n- **FR-016**: The interface MUST provide a News tab that lists available real news items separately from fictional stories.\n- **FR-017**: The interface MUST provide a Communication Style tab that shows current style settings, what changed, and why each change happened.\n- **FR-018**: The Communication Style tab MUST provide a Reset action that returns adaptation to its default state.\n- **FR-019**: The interface MUST provide Settings for selecting the language-model provider, managing RSS news sources, and selecting the emotion-evaluator provider.\n- **FR-020**: The system MUST prevent secret credentials from appearing in client-side code, page content, or user-visible settings fields.\n- **FR-021**: The interface MUST preserve already visible conversation content when a dependent capability fails and MUST allow the user to retry the failed action.\n- **FR-022**: The interface MUST be usable on wide and narrow screens, keeping primary actions (send, retry, feedback, tab navigation, settings save, delete fact, reset style) reachable.\n- **FR-023**: The interface MUST allow a user to complete the product acceptance scenarios defined in the specification's \"Product Acceptance Scenarios (from TZ Section 11)\" section without using developer tools or direct data-store access.\n- **FR-024**: The interface MUST use the existing conversation, character mood, memory, story, news, and style capabilities delivered by prior features rather than introducing a parallel source of truth for those domains.\n\n### Key Entities *(include if feature involves data)*\n\n- **Conversation Message**: A timeline item visible in chat; includes a type (user, character, or news card), content, time, and status (normal, typing, error).\n- **News Card**: A conversation/timeline item representing a real news item; includes title/summary content and an original source link.\n- **Fictional Story Item**: A character-life narrative shown to the user; marked as fiction and visually distinct from real news.\n- **Mood Snapshot**: The current visible mood summary and the current emotion levels shown in the character panel and emotional-background window.\n- **Mood Journal Entry**: A record of a mood change; includes time, affected emotion/aspect, change, and human-readable reason.\n- **Memory Fact**: A stored fact the user can review and delete; includes the fact content and enough context to understand it.\n- **Style Change Record**: A record of communication-style adaptation; includes what changed, why it changed, and when it changed.\n- **Provider/Source Settings**: User-configurable connection settings for the language-model provider, news feed sources, and evaluator provider; sensitive credentials are stored separately from visible settings.\n\n## Product Acceptance Scenarios (from TZ Section 11) *(mandatory)*\n\n### Scenario A - Memory persists across sessions\n\n**Acceptance Scenarios**:\n\n1. **Given** the user tells the character a fact about themselves in chat, **When** the user starts a new session and asks about that fact, **Then** the character response reflects the remembered fact and the fact is visible in the Memory tab.\n\n### Scenario B - Mood change is visible and explained\n\n**Acceptance Scenarios**:\n\n1. **Given** an interaction causes the character's mood to change, **When** the user views the character panel and journal, **Then** the updated mood is visible and the journal contains a new entry with the reason for the change.\n\n### Scenario C - Character story is consistent and marked as fiction\n\n**Acceptance Scenarios**:\n\n1. **Given** the character has life-story events available, **When** the user asks for a story about a character's friend, **Then** the story shown is consistent with known character timeline information and is clearly marked as fiction.\n\n### Scenario D - Real news can be discussed and source opened\n\n**Acceptance Scenarios**:\n\n1. **Given** a real news item is available, **When** the user discusses it in chat or opens it from the News tab, **Then** the news item is shown as real news (not fiction) and the user can open its original source.\n\n### Scenario E - Style adaptation is visible and resettable\n\n**Acceptance Scenarios**:\n\n1. **Given** the user gives a style preference or feedback that changes communication style, **When** the user opens the Communication Style tab, **Then** they can see what changed and why; **When** they choose Reset, **Then** adaptation returns to default.\n\n## Success Criteria *(mandatory)*\n\n### Measurable Outcomes\n\n- **SC-001**: In usability verification, at least 95% of test participants can send a message and identify which items are user messages, character messages, and real news cards without assistance.\n- **SC-002**: In a test run of 20 forced reply-failure cases, 100% of cases keep the original user message visible and allow recovery through the \"Retry\" action without creating duplicate user messages.\n- **SC-003**: In end-to-end acceptance testing, 100% of the five product acceptance scenarios (A-E) are completed through the web interface without direct data-store access or developer tools.\n- **SC-004**: In usability verification, at least 90% of test participants can locate the mood reason, delete a memory fact, open a news source, and reset style adaptation on their first attempt.\n- **SC-005**: All primary screens (chat, character panel, Memory, News, Communication Style, Settings) pass a manual review on a narrow mobile-size viewport and a wide desktop-size viewport with no blocked primary action.\n- **SC-006**: Security review finds zero cases where a configured secret credential is exposed in page content, client-delivered assets, or visible settings fields.\n\n## Assumptions\n\n- Features 001-005 already provide the underlying conversation, mood, memory, stories, news, and communication-style capabilities and their acceptance behavior; this feature provides the user-facing web interface for them.\n- The existing \"Diary\" design direction and mockups in `design/` are the visual reference for layout, wording style, and component states; where a mockup detail conflicts with `ТЗ.md`, `ТЗ.md` takes precedence.\n- \"RSS news sources\" is a user-facing settings term from the product requirements; users configure source locations, while secret credentials remain protected.\n- A single active character and a single primary conversation context are sufficient for this feature, consistent with the current product scope.\n- Authentication/authorization and multi-user account separation are out of scope unless introduced by prior features; settings access follows the existing product access model.\n- Partial replies that fail before completion are not shown as final character messages; the user sees an error state and can use Retry (consistent with the established reliability decision).\n\n## Dependencies\n\n- Feature 001: message sending, reply generation, conversation history, retry behavior, and failure handling.\n- Feature 002: current mood state and mood change journal data.\n- Feature 003: character profile/persona context and memory facts view/delete behavior.\n- Feature 004: fictional character stories and timeline-consistent story presentation.\n- Feature 005: real news feed items, source links, and communication-style adaptation/reset behavior.\n- Design handoff in `design/` (`README.md`, `STYLEGUIDE.md`, `tokens.css`, `mockups/`) for visual and layout guidance.\nSPEC\n"
}
```

(no output)

---

## Assistant

_Thinking:_

**Validating spec against checklist**

I wrote the spec, now I need to validate it against the quality checklist. I’ll create the checklist at `specs/006-web-interface/checklists/requirements.md` and run the validation.

I need to be careful about the "No implementation details" rule. I mentioned "web interface," which is fine, but I did mention "client-side code" in FR-020/SC-006. That’s a bit borderline, but it’s a security requirement from the user. Maybe I should rephrase it as "client-delivered interface" or "browser-delivered code" to avoid sounding too implementation-focused.**Finalizing checklist and spec tweaks**

The user explicitly stated the requirement, so I’ll keep the intent but phrase it carefully.

"RSS news sources" is domain terminology from the requirements, so that’s fine.

I need to ensure "web interface" is seen as the product surface, not an implementation detail.

Now, I’ll create the checklist. I’ll also do a quick mental review: no [NEEDS CLARIFICATION] markers, all mandatory sections are there, and stories are testable. Success criteria are mostly tech-agnostic, though SC-006/FR-020 could be softened. I’ll tweak the phrasing to make it clearer without losing meaning. Let’s get started on the checklist.**Validating spec against checklist**

I wrote the spec, now I need to validate it against the quality checklist. I’ll create the checklist at `specs/006-web-interface/checklists/requirements.md` and run the validation.

I need to be careful about the "No implementation details" rule. I mentioned "web interface," which is fine, but I did mention "client-side code" in FR-020/SC-006. That’s a bit borderline, but it’s a security requirement from the user. Maybe I should rephrase it as "client-delivered interface" or "browser-delivered code" to avoid sounding too implementation-focused.**Finalizing checklist and spec tweaks**

The user explicitly stated the requirement, so I’ll keep the intent but phrase it carefully.

"RSS news sources" is domain terminology from the requirements, so that’s fine.

I need to ensure "web interface" is seen as the product surface, not an implementation detail.

Now, I’ll create the checklist. I’ll also do a quick mental review: no [NEEDS CLARIFICATION] markers, all mandatory sections are there, and stories are testable. Success criteria are mostly tech-agnostic, though SC-006/FR-020 could be softened. I’ll tweak the phrasing to make it clearer without losing meaning. Let’s get started on the checklist.

**Tool: shell**

**Input:**
```json
{
  "command": "cat > /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7/specs/006-web-interface/checklists/requirements.md << 'MD'\n# Specification Quality Checklist: Web Interface\n\n**Purpose**: Validate specification completeness and quality before proceeding to planning\n**Created**: 2026-12-11\n**Feature**: [spec.md](../spec.md)\n\n## Content Quality\n\n- [x] No implementation details (languages, frameworks, APIs)\n- [x] Focused on user value and business needs\n- [x] Written for non-technical stakeholders\n- [x] All mandatory sections completed\n\n## Requirement Completeness\n\n- [x] No [NEEDS CLARIFICATION] markers remain\n- [x] Requirements are testable and unambiguous\n- [x] Success criteria are measurable\n- [x] Success criteria are technology-agnostic (no implementation details)\n- [x] All acceptance scenarios are defined\n- [x] Edge cases are identified\n- [x] Scope is clearly bounded\n- [x] Dependencies and assumptions identified\n\n## Feature Readiness\n\n- [x] All functional requirements have clear acceptance criteria\n- [x] User scenarios cover primary flows\n- [x] Feature meets measurable outcomes defined in Success Criteria\n- [x] No implementation details leak into specification\n\n## Notes\n\n- Validation pass 1: all items pass.\n- Assumptions document dependency on features 001-005 capabilities, single-character/single-conversation scope, and the design handoff precedence rule (TZ over mockups).\n- No [NEEDS CLARIFICATION] markers were needed; reasonable defaults were recorded in Assumptions.\nMD\n"
}
```

(no output)

---

## Assistant

_Thinking:_

**Validating spec details**

I need to quickly check the spec for the "no implementation details" item. The terms "client-side code, page content" in FR-020 and "client-delivered assets" in SC-006 are a bit too close to implementation details. But the TZ clearly says "Ключи не попадают в клиентский код," which is a hard requirement. I think I should rephrase these to focus more on the outcome while still keeping them testable. I'll make a small edit to clarify things.**Refining spec language**

Okay, I just realized that "web interface" is actually the feature itself, not an implementation detail. That means I need to adjust FR-020 and SC-006 to reflect that more clearly. I’ll tweak the wording to make sure it’s focused on the feature and not the technical specifics of how it’s implemented. This should help keep things aligned with the spec’s intent while avoiding any confusion. Time for a quick edit!**Validating spec details**

I need to quickly check the spec for the "no implementation details" item. The terms "client-side code, page content" in FR-020 and "client-delivered assets" in SC-006 are a bit too close to implementation details. But the TZ clearly says "Ключи не попадают в клиентский код," which is a hard requirement. I think I should rephrase these to focus more on the outcome while still keeping them testable. I'll make a small edit to clarify things.**Refining spec language**

Okay, I just realized that "web interface" is actually the feature itself, not an implementation detail. That means I need to adjust FR-020 and SC-006 to reflect that more clearly. I’ll tweak the wording to make sure it’s focused on the feature and not the technical specifics of how it’s implemented. This should help keep things aligned with the spec’s intent while avoiding any confusion. Time for a quick edit!

**Tool: edit**

**Input:**
```json
{
  "path": "/home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7/specs/006-web-interface/spec.md",
  "oldString": "- **FR-020**: The system MUST prevent secret credentials from appearing in client-side code, page content, or user-visible settings fields.",
  "newString": "- **FR-020**: The system MUST prevent secret credentials from appearing in user-visible settings fields, on-screen content, or any content delivered to the user's device."
}
```

Edited specs/006-web-interface/spec.md (1 replacement)

**Tool: edit**

**Input:**
```json
{
  "path": "/home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7/specs/006-web-interface/spec.md",
  "oldString": "- **SC-006**: Security review finds zero cases where a configured secret credential is exposed in page content, client-delivered assets, or visible settings fields.",
  "newString": "- **SC-006**: Security review finds zero cases where a configured secret credential is exposed in visible settings, on-screen content, or content delivered to the user's device."
}
```

Edited specs/006-web-interface/spec.md (1 replacement)

---

## Assistant

_Thinking:_

**Checking spec details**

I need to think about the mention of "RSS-источники" — it's in FR-019 and refers to a domain term from the product, so leaving it as is seems fine.

Also, "progress bars" are just a UI concept, not an implementation detail, so that's good.

The spec talks about "web interface" a lot, which is about the product surface, not the tech stack. That’s acceptable.

I’ll double-check to make sure the spec doesn’t mention "API." Let me search for that.**Checking spec details**

I need to think about the mention of "RSS-источники" — it's in FR-019 and refers to a domain term from the product, so leaving it as is seems fine.

Also, "progress bars" are just a UI concept, not an implementation detail, so that's good.

The spec talks about "web interface" a lot, which is about the product surface, not the tech stack. That’s acceptable.

I’ll double-check to make sure the spec doesn’t mention "API." Let me search for that.

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7 && grep -n \"API\\|SSE\\|Vue\\|FastAPI\\|endpoint\\|React\\|CSS\" specs/006-web-interface/spec.md"
}
```

6:**Input**: User description: "Фича 006: веб-интерфейс (раздел 10 ТЗ.md, макеты в design/ по ТЗ «Ui Design Cycle»). Чат с тремя типами сообщений: пользователь, персонаж, карточки новостей со ссылкой на источник. Вымышленные истории визуально отделены от новостей. Под ответами персонажа есть 👍/👎. Панель персонажа с текущим настроением и журналом изменений. Скрываемое окошко эмоционального фона с прогресс-барами. Вкладка «Память» с просмотром и удалением фактов. Вкладка «Новости». Вкладка «Стиль общения», где видно, что изменилось и почему, и есть кнопка сброса. Настройки: провайдер LLM, RSS-источники, провайдер оценщика. Ключи не попадают в клиентский код. Состояние «печатает…» и ошибки с кнопкой «Повторить». Адаптивная вёрстка для широкого и узкого экрана. Всё сценарное из раздела 11 ТЗ проходится через UI. Использует API фич 001–005. Ограничения и пути: AGENTS.md, STRUCTURE.md."


---

## Assistant

_Thinking:_

**Checking for extensions**

Okay, so the only match I found is the Input line, which is just a direct quote from the user description. That's fine since it's the source input, not a requirement. The rest of the spec looks clean.

I also noticed "RSS" appears, but that's just a domain term, so it's acceptable.

Now, I need to double-check if there are any extensions.yml hooks. I already looked at the .specify contents, and there was no extensions.yml. I'll also check for any post-execution hooks in extensions.**Finalizing the report**

Okay, I need to check the Mandatory Post-Execution Hooks section, but since `.specify/extensions.yml` doesn't exist, I can skip that.

Next, I’ll make sure the spec quality checklist reflects the small edits and still passes. Also, I should confirm that the spec clearly states this is feature 006, which matches the branch name `[006-web-interface]`.

I’ll mention that the feature.json was written, and ensure the checklist has the correct relative link.

Finally, I’ll make sure the "Status" is marked as Draft and include all necessary details in the report.**Checking for extensions**

Okay, so the only match I found is the Input line, which is just a direct quote from the user description. That's fine since it's the source input, not a requirement. The rest of the spec looks clean.

I also noticed "RSS" appears, but that's just a domain term, so it's acceptable.

Now, I need to double-check if there are any extensions.yml hooks. I already looked at the .specify contents, and there was no extensions.yml. I'll also check for any post-execution hooks in extensions.**Finalizing the report**

Okay, I need to check the Mandatory Post-Execution Hooks section, but since `.specify/extensions.yml` doesn't exist, I can skip that.

Next, I’ll make sure the spec quality checklist reflects the small edits and still passes. Also, I should confirm that the spec clearly states this is feature 006, which matches the branch name `[006-web-interface]`.

I’ll mention that the feature.json was written, and ensure the checklist has the correct relative link.

Finally, I’ll make sure the "Status" is marked as Draft and include all necessary details in the report.

**Spec created (no clarifications needed)**

- **SPECIFY_FEATURE_DIRECTORY**: `specs/006-web-interface/`
- **SPEC_FILE**: `specs/006-web-interface/spec.md`
- **Checklist**: `specs/006-web-interface/checklists/requirements.md` — all items pass (1 validation pass)

**What was captured**
- 4 prioritized user stories covering: chat (3 message types, typing state, 👍/👎 feedback, error + Retry, fiction visually separated from news), character mood panel + journal + hideable emotional-background progress bars, Memory/News/Communication Style tabs (view/delete facts, open news source, see what/why changed + Reset), and Settings (LLM provider, RSS news sources, evaluator provider) with secret-credential protection.
- 24 functional requirements + edge cases + entities, aligned to TЗ §10 and design handoff (`design/README.md`, mockups) as visual reference (TЗ takes precedence on conflict).
- Mandatory “Product Acceptance Scenarios (from TZ Section 11)” section (A–E) included so all §11 scenarios are passable through the UI.
- Success criteria are measurable/technology-agnostic (incl. 100% §11 scenarios via UI, 100% retry-no-dup on forced failures, 0 secret-exposure findings, responsive narrow/wide review).

**Assumptions / scope notes (recorded in spec)**
- Depends on delivered capabilities of features 001–005 (conversation/retry, mood/journal, memory, stories, news, style adaptation); this feature defines the UI surface, not a parallel source of truth.
- Single active character/conversation context; settings access follows existing product access model. No [NEEDS CLARIFICATION] markers.

**Hooks**: `.specify/extensions.yml` not present — no before/after hooks to run.

**Readiness**: Ready for `/speckit.plan` (or `/speckit.clarify` if you want to refine any assumption). `/.specify/feature.json` updated to point to `specs/006-web-interface`.

---

## User

## User Input

```text

```

You **MUST** consider the user input before proceeding (if not empty).

## Pre-Execution Checks

**Check for extension hooks (before clarification)**:
- Check if `.specify/extensions.yml` exists in the project root.
- If it exists, read it and look for entries under the `hooks.before_clarify` key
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

Goal: Detect and reduce ambiguity or missing decision points in the active feature specification and record the clarifications directly in the spec file.

Note: This clarification workflow is expected to run (and be completed) BEFORE invoking `/speckit.plan`. If the user explicitly states they are skipping clarification (e.g., exploratory spike), you may proceed, but must warn that downstream rework risk increases.

Execution steps:

1. Run `.specify/scripts/bash/check-prerequisites.sh --json --paths-only` from repo root **once** (combined `--json --paths-only` mode / `-Json -PathsOnly`). Parse minimal JSON payload fields:
   - `FEATURE_DIR`
   - `FEATURE_SPEC`
   - (Optionally capture `IMPL_PLAN`, `TASKS` for future chained flows.)
   - If JSON parsing fails, abort and instruct user to re-run `/speckit.specify` or verify feature branch environment.
   - For single quotes in args like "I'm Groot", use escape syntax: e.g 'I'\''m Groot' (or double-quote if possible: "I'm Groot").

2. **IF EXISTS**: Load `.specify/memory/constitution.md` for project principles and governance constraints.

3. Load the current spec file. Perform a structured ambiguity & coverage scan using this taxonomy. For each category, mark status: Clear / Partial / Missing. Produce an internal coverage map used for prioritization (do not output raw map unless no questions will be asked).

   Functional Scope & Behavior:
   - Core user goals & success criteria
   - Explicit out-of-scope declarations
   - User roles / personas differentiation

   Domain & Data Model:
   - Entities, attributes, relationships
   - Identity & uniqueness rules
   - Lifecycle/state transitions
   - Data volume / scale assumptions

   Interaction & UX Flow:
   - Critical user journeys / sequences
   - Error/empty/loading states
   - Accessibility or localization notes

   Non-Functional Quality Attributes:
   - Performance (latency, throughput targets)
   - Scalability (horizontal/vertical, limits)
   - Reliability & availability (uptime, recovery expectations)
   - Observability (logging, metrics, tracing signals)
   - Security & privacy (authN/Z, data protection, threat assumptions)
   - Compliance / regulatory constraints (if any)

   Integration & External Dependencies:
   - External services/APIs and failure modes
   - Data import/export formats
   - Protocol/versioning assumptions

   Edge Cases & Failure Handling:
   - Negative scenarios
   - Rate limiting / throttling
   - Conflict resolution (e.g., concurrent edits)

   Constraints & Tradeoffs:
   - Technical constraints (language, storage, hosting)
   - Explicit tradeoffs or rejected alternatives

   Terminology & Consistency:
   - Canonical glossary terms
   - Avoided synonyms / deprecated terms

   Completion Signals:
   - Acceptance criteria testability
   - Measurable Definition of Done style indicators

   Misc / Placeholders:
   - TODO markers / unresolved decisions
   - Ambiguous adjectives ("robust", "intuitive") lacking quantification

   For each category with Partial or Missing status, add a candidate question opportunity unless:
   - Clarification would not materially change implementation or validation strategy
   - The item is specifically about implementation method, tech-stack comparison, or task breakdown (note internally)

4. Generate (internally) a prioritized queue of candidate clarification questions (maximum 5). Do NOT output them all at once. Apply these constraints:
    - Maximum of 5 total questions across the whole session.
    - Each question must be answerable with EITHER:
       - A short multiple‑choice selection (2–5 distinct, mutually exclusive options), OR
       - A one-word / short‑phrase answer (explicitly constrain: "Answer in <=5 words").
    - Only include questions whose answers materially impact architecture, data modeling, task decomposition, test design, UX behavior, operational readiness, or compliance validation.
    - Ensure category coverage balance: attempt to cover the highest impact unresolved categories first; avoid asking two low-impact questions when a single high-impact area (e.g., security posture) is unresolved.
    - Exclude questions already answered, trivial stylistic preferences, or plan-level execution details (unless blocking correctness).
    - Favor clarifications that reduce downstream rework risk or prevent misaligned acceptance tests.
    - If more than 5 categories remain unresolved, select the top 5 by (Impact * Uncertainty) heuristic.

5. Sequential questioning loop (interactive):
    - Present EXACTLY ONE question at a time.
    - **Question writing quality (applies to every question, MC or short-answer):**
       - Lead with `**Question:**` followed by a full interrogative that ends with `?`. The question text before the `?` must make sense on its own.
       - NEVER use a topic label, section heading, or requirement id as the question itself. For example, `Acceptance device/runtime matrix (FR-023)` is INVALID — it is a label, not a question.
       - After the `?`, the only permitted suffix is an optional parenthesized requirement/question id. Exact format: `**Question:** <interrogative>?` or `**Question:** <interrogative>? (FR-023)`. Never put the id before the `?`, and never use the id (alone or with a topic label) as the whole prompt.
       - Immediately after the question line, add one plain-language "Why it matters" sentence (the stake for acceptance or shipping) before the recommendation/options.
       - Use everyday wording; introduce jargon only if defined in the same sentence. Self-check: a reader who does not know Spec Kit must be able to answer from the Question line alone. Terse is fine; cryptic labels are not.
    - For multiple‑choice questions:
       - **Analyze all options** and determine the **most suitable option** based on:
          - Best practices for the project type
          - Common patterns in similar implementations
          - Risk reduction (security, performance, maintainability)
          - Alignment with any explicit project goals or constraints visible in the spec
       - Present your **recommended option prominently** at the top with clear reasoning (1-2 sentences explaining why this is the best choice).
       - Format as: `**Recommended:** Option [X] - <reasoning>`
       - Then render all options as a Markdown table:

       | Option | Description |
       |--------|-------------|
       | A | <Option A description> |
       | B | <Option B description> |
       | C | <Option C description> (add D/E as needed up to 5) |
       | Short | Provide a different short answer (<=5 words) (Include only if free-form alternative is appropriate) |

       - After the table, add: `You can reply with the option letter (e.g., "A"), accept the recommendation by saying "yes" or "recommended", or provide your own short answer.`
    - For short‑answer style (no meaningful discrete options):
       - Provide your **suggested answer** based on best practices and context.
       - Format as: `**Suggested:** <your proposed answer> - <brief reasoning>`
       - Then output: `Format: Short answer (<=5 words). You can accept the suggestion by saying "yes" or "suggested", or provide your own answer.`
    - After the user answers:
       - If the user replies with "yes", "recommended", or "suggested", use your previously stated recommendation/suggestion as the answer.
       - Otherwise, validate the answer maps to one option or fits the <=5 word constraint.
       - If ambiguous, ask for a quick disambiguation (count still belongs to same question; do not advance).
       - Once satisfactory, record it in working memory (do not yet write to disk) and move to the next queued question.
    - Stop asking further questions when:
       - All critical ambiguities resolved early (remaining queued items become unnecessary), OR
       - User signals completion ("done", "good", "no more"), OR
       - You reach 5 asked questions.
    - Never reveal future queued questions in advance.
    - If no valid questions exist at start, immediately report no critical ambiguities.

6. Integration after EACH accepted answer (incremental update approach):
    - Maintain in-memory representation of the spec (loaded once at start) plus the raw file contents.
    - For the first integrated answer in this session:
       - Ensure a `## Clarifications` section exists (create it just after the highest-level contextual/overview section per the spec template if missing).
       - Under it, create (if not present) a `### Session YYYY-MM-DD` subheading for today.
    - Append a bullet line immediately after acceptance: `- Q: <question> → A: <final answer>`.
    - Then immediately apply the clarification to the most appropriate section(s):
       - Functional ambiguity → Update or add a bullet in Functional Requirements.
       - User interaction / actor distinction → Update User Stories or Actors subsection (if present) with clarified role, constraint, or scenario.
       - Data shape / entities → Update Data Model (add fields, types, relationships) preserving ordering; note added constraints succinctly.
       - Non-functional constraint → Add/modify measurable criteria in Success Criteria > Measurable Outcomes (convert vague adjective to metric or explicit target).
       - Edge case / negative flow → Add a new bullet under Edge Cases / Error Handling (or create such subsection if template provides placeholder for it).
       - Terminology conflict → Normalize term across spec; retain original only if necessary by adding `(formerly referred to as "X")` once.
    - If the clarification invalidates an earlier ambiguous statement, replace that statement instead of duplicating; leave no obsolete contradictory text.
    - Save the spec file AFTER each integration to minimize risk of context loss (atomic overwrite).
    - Preserve formatting: do not reorder unrelated sections; keep heading hierarchy intact.
    - Keep each inserted clarification minimal and testable (avoid narrative drift).

7. Validation (performed after EACH write plus final pass):
   - Clarifications session contains exactly one bullet per accepted answer (no duplicates).
   - Total asked (accepted) questions ≤ 5.
   - Updated sections contain no lingering vague placeholders the new answer was meant to resolve.
   - No contradictory earlier statement remains (scan for now-invalid alternative choices removed).
   - Markdown structure valid; only allowed new headings: `## Clarifications`, `### Session YYYY-MM-DD`.
   - Terminology consistency: same canonical term used across all updated sections.

8. Write the updated spec back to `FEATURE_SPEC`.

9. **Re-validate Spec Quality Checklist** (if it exists):
   - Check if `FEATURE_DIR/checklists/requirements.md` exists.
   - If it does NOT exist, skip this step silently.
   - If it exists:
     1. Read the checklist file.
     2. Identify all GitHub task-list checkbox lines — lines matching `- [ ]`, `- [x]`, or `- [X]` (case-insensitive, tolerant of leading whitespace for nested items) outside of code fences. Ignore all other content (headings, notes, non-checkbox bullets, metadata).
     3. For each checkbox line, record its current marker state (checked or unchecked) and item text into a before-snapshot list.
     4. Re-evaluate each checkbox item against the **updated** spec (the version just saved in step 7).
     5. For each checkbox item, update only if the checked/unchecked state actually changes:
        - If the item now passes and was unchecked: change `[ ]` to `[x]`.
        - If the item now fails and was checked: change `[x]`/`[X]` to `[ ]`.
        - If the state is unchanged: leave the marker as-is (preserve existing case to avoid cosmetic diffs).
     6. Save the updated checklist file. **Only toggle the `[ ]`/`[x]` marker portion of checkbox lines whose state changed.** All other file content — headings, metadata, notes, line ordering, whitespace — must remain unchanged to avoid noisy diffs.
     7. Compare the before-snapshot with the current state to compute three lists for the Completion Report:
        - **Newly passing**: items that changed from unchecked to checked.
        - **Regressions**: items that changed from checked to unchecked.
        - **Still unchecked**: items that remain unchecked.
     8. Record the before/after pass counts as checked/total checkbox items (e.g., "12/16 → 15/16 items passing").

Behavior rules:

- If no meaningful ambiguities found (or all potential questions would be low-impact), respond: "No critical ambiguities detected worth formal clarification." and suggest proceeding.
- If spec file missing, instruct user to run `/speckit.specify` first (do not create a new spec here).
- Never exceed 5 total asked questions (clarification retries for a single question do not count as new questions).
- Avoid speculative tech stack questions unless the absence blocks functional clarity.
- Respect user early termination signals ("stop", "done", "proceed").
- If no questions asked due to full coverage, output a compact coverage summary (all categories Clear) then suggest advancing.
- If quota reached with unresolved high-impact categories remaining, explicitly flag them under Deferred with rationale.

Context for prioritization: 

## Mandatory Post-Execution Hooks

**You MUST complete this section before reporting completion to the user.**

Check if `.specify/extensions.yml` exists in the project root.
- If it does not exist, or no hooks are registered under `hooks.after_clarify`, skip to the Completion Report.
- If it exists, read it and look for entries under the `hooks.after_clarify` key.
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

Report completion (after questioning loop ends or early termination):
- Number of questions asked & answered.
- Path to updated spec.
- Sections touched (list names).
- Spec quality checklist status (if `FEATURE_DIR/checklists/requirements.md` was re-validated): show before/after pass counts (e.g., "Spec Quality Checklist: 12/16 → 15/16 items passing") and list any items that changed state — both newly checked (unchecked → checked) and any regressions (checked → unchecked). If any items remain unchecked, list them as areas needing attention.
- Coverage summary table listing each taxonomy category with Status: Resolved (was Partial/Missing and addressed), Deferred (exceeds question quota, or remaining item is specifically implementation method, tech-stack comparison, or task breakdown), Clear (already sufficient), Outstanding (still Partial/Missing but low impact).
- If any Outstanding or Deferred remain, recommend whether to proceed to `/speckit.plan` or run `/speckit.clarify` again later post-plan.
- Suggested next command.

## Done When

- [ ] Spec ambiguities identified and clarifications integrated into spec file
- [ ] Spec quality checklist re-validated against updated spec (if `FEATURE_DIR/checklists/requirements.md` exists)
- [ ] Extension hooks dispatched or skipped according to the rules in Mandatory Post-Execution Hooks above
- [ ] Completion reported to user with questions answered, sections touched, checklist status, and coverage summary

---

## Assistant

_Thinking:_

**Following clarify workflow**

Okay, the user invoked clarify but didn’t provide input. I’ll follow the clarify workflow anyway.

First, I’ll check for the `.specify/extensions.yml` file, but it doesn’t exist. I saw `.specify` earlier, so I’ll just skip this step quietly.

Next, I’ll run the check-prerequisites script, then load the constitution if it’s there.

Finally, I’ll load the spec and do an ambiguity scan. Let’s get started!**Following clarify workflow**

Okay, the user invoked clarify but didn’t provide input. I’ll follow the clarify workflow anyway.

First, I’ll check for the `.specify/extensions.yml` file, but it doesn’t exist. I saw `.specify` earlier, so I’ll just skip this step quietly.

Next, I’ll run the check-prerequisites script, then load the constitution if it’s there.

Finally, I’ll load the spec and do an ambiguity scan. Let’s get started!

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7 && .specify/scripts/bash/check-prerequisites.sh --json --paths-only"
}
```

{"REPO_ROOT":"/home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7","BRANCH":"006-web-interface","FEATURE_DIR":"/home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7/specs/006-web-interface","FEATURE_SPEC":"/home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7/specs/006-web-interface/spec.md","IMPL_PLAN":"/home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7/specs/006-web-interface/plan.md","TASKS":"/home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7/specs/006-web-interface/tasks.md"}


**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7 && ls .specify/memory/ && echo \"===\" && sed -n '1,120p' .specify/memory/constitution.md 2>/dev/null || echo \"no constitution\""
}
```

constitution.md
===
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


---

## Assistant

_Thinking:_

**Scanning for ambiguities**

I’ve got the spec and constitution, so now I need to mentally scan for any ambiguities. This UI feature spec builds on 001-005, and some implementation details are intentionally left open, which is fine. My focus is on finding high-impact ambiguities that could affect validation, UX, or architecture.

One potential issue I see is with how secrets are entered and stored when they’re "never shown back." FR-020 says they should never appear in visible settings fields, but I need to dig deeper into this.**Identifying potential ambiguities**

I’m thinking through the spec and spotting some potential issues. For example, how does a user set or update a secret like an API key if it’s never shown? Do we use a masked placeholder or a "configured/not configured" status? This could affect UX, testing, and security.

Also, the relationship between the News tab and chat news cards needs clarification. Are they the same items? Does the News tab show real news or just discussed ones?

There are also some questions about scenarios, like whether any interaction can cause a mood change or if "new session" means a new conversation or just a reload.**Clarifying key ambiguities**

I’m focusing on the most impactful ambiguities. The biggest one is how to handle secret credentials in settings. The spec says they should never be shown, but users need to configure providers. Should it be a write-only masked input with a "set/not set" status? This is security-critical and affects UX.

Another question is about the News tab—does it show the full feed or just news already discussed? The spec suggests it’s the full feed, which seems clear.

I’ll also check the design mockups for settings to help clarify things.**Scanning for ambiguities**

I’ve got the spec and constitution, so now I need to mentally scan for any ambiguities. This UI feature spec builds on 001-005, and some implementation details are intentionally left open, which is fine. My focus is on finding high-impact ambiguities that could affect validation, UX, or architecture.

One potential issue I see is with how secrets are entered and stored when they’re "never shown back." FR-020 says they should never appear in visible settings fields, but I need to dig deeper into this.**Identifying potential ambiguities**

I’m thinking through the spec and spotting some potential issues. For example, how does a user set or update a secret like an API key if it’s never shown? Do we use a masked placeholder or a "configured/not configured" status? This could affect UX, testing, and security.

Also, the relationship between the News tab and chat news cards needs clarification. Are they the same items? Does the News tab show real news or just discussed ones?

There are also some questions about scenarios, like whether any interaction can cause a mood change or if "new session" means a new conversation or just a reload.**Clarifying key ambiguities**

I’m focusing on the most impactful ambiguities. The biggest one is how to handle secret credentials in settings. The spec says they should never be shown, but users need to configure providers. Should it be a write-only masked input with a "set/not set" status? This is security-critical and affects UX.

Another question is about the News tab—does it show the full feed or just news already discussed? The spec suggests it’s the full feed, which seems clear.

I’ll also check the design mockups for settings to help clarify things.

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7 && ls design/mockups && echo \"===\" && grep -n \"настро\\|Settings\\|ключ\\|секрет\\|provider\" design/STYLEGUIDE.md | head -20"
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
13:1. **Разговор важнее интерфейса.** Чат занимает центр и максимум ширины; панели персонажа, памяти и настроек — вспомогательные. На телефоне чат занимает весь экран, остальное приходит листом или вкладкой. Правило: `space.chatGutter` и `space.messageGap` — самые щедрые отступы в продукте.
16:4. **Один акцент.** Терракота (`color.primary`) — только для главного действия, ссылки, активной вкладки и значения настроения. Олива (`color.tertiary`) — для доверия, «онлайн» и положительной динамики. Коралл (`color.error`) — только для ошибок и удаления. Правило: если элемент не действие и не статус, он не получает акцентный цвет.
18:6. **Состояние всегда объяснено.** Изменение настроения имеет время, эмоцию, дельту и причину; ошибка — что случилось и что делать; адаптация — какой параметр сдвинулся и почему. Правило: ни одного «молчаливого» изменения в интерфейсе.
117:| `providerOk` | `#3E5A43` | `#A8C49A` | `olive.40` | `olive.80` |
118:| `providerOkContainer` | `#DCE8D6` | `#22331F` | `olive.90` | `olive.20` |
119:| `providerMissing` | `#A33024` | `#FF9A8A` | `coral.40` | `coral.80` |
120:| `providerMissingContainer` | `#FCEEEB` | `#3D120D` | `coral.95` | `coral.20` |
239:- **Где какой цвет.** `primary` — главная кнопка, ссылка, активная вкладка, значение настроения. `secondary` — вторичный текст и нейтральные иконки. `tertiary` — доверие, «онлайн», положительная дельта. `error` — ошибка модели, удаление, недоступный провайдер. `warning` / `fiction` — вымысел и предупреждения. `info` / `news` — новости и состояние «печатает». `success` — подтверждение сохранения и рост. `outline` — границы полей; `outlineVariant` — декоративные линейки; `divider` — разделители списков.
240:- **Где цвет запрещён.** `error` нельзя использовать для вымысла или «плохого настроения»; `primary` нельзя заливать под большие фоны (кроме главной кнопки); `tertiary` не используется для ошибок; `warning` не используется для главного действия.
243:- **Типографика.** Lora — только голос Миры, заголовки панелей и название приложения; Golos Text — интерфейс; IBM Plex Mono — время, дельты, числовые значения, URL и ключи. Не смешивать Lora и Golos в одной строке без причины.
249:- Эмодзи используются только для настроения в этом направлении (🌤 и т. п.) и всегда сопровождаются текстовой подписью «спокойная радость» и значением 62 %. Эмодзи не может быть единственным носителем смысла.
278:- **Accessibility:** role `button`; цель 44 px на телефоне; `aria-label` обязателен; `aria-pressed` для переключателей (👍/👎, «Скрыть/Показать»).
282:- **Anatomy:** подпись `overline`, контейнер 40/44 px, текст `bodyMedium`, placeholder `color.onSurfaceVariant`, helper/error `bodySmall`, необязательная ведущая иконка и хвостовая кнопка (глаз для ключа).
286:- **Behaviour:** ошибка показывается после blur или submit, не на каждом символе; helper остаётся на месте, чтобы не прыгала высота; ключ маскируется, глаз переключает видимость; URL обрезается по центру, полный — в tooltip; вставка из буфера не блокируется.
288:- **Do / Don't:** Do — «URL провайдера», «API-ключ», «Модель». Don't — placeholder вместо подписи; маскировать ключ без возможности показать.
291:- **Anatomy:** переключатель 40×24 с бегунком 18 или чекбокс 20×20 с галочкой; подпись `bodyMedium` справа; необязательный helper `bodySmall`.
292:- **Variants:** switch on/off; checkbox unchecked/checked/indeterminate. Используются в настройках («Показывать эмоциональный фон») и в списках фильтров.
294:- **States:** default; hover — border `color.onSurfaceVariant`; focus — кольцо 2 px `color.primary`; pressed — thumb scale 0.94; disabled — opacity 38 %; loading — n/a: переключатель не грузится; error — n/a: ошибка показывается текстом рядом; selected/checked — `aria-checked="true"`.
295:- **Behaviour:** клик по всей строке переключает; анимация thumb `duration.short3` `easing.standard`; при 200 % текста подпись переносится, контрол остаётся 44 px; состояние сохраняется сразу или по «Сохранить» в зависимости от секции.
297:- **Do / Don't:** Do — использовать switch для мгновенного включения и checkbox для выбора в форме. Don't — делать кликабельной только маленькую иконку.


---

## Assistant

_Thinking:_

**Resolving ambiguity in design**

Okay, I’m noticing a conflict between the style guide and the spec. The style guide says the key should be masked, and the eye toggle would show it, but the spec says it should never appear in user-visible settings fields. That’s a bit of a contradiction, since a masked input is still technically a settings field, and the toggle would reveal it. I need to figure out how to resolve this ambiguity and make sure everything aligns properly.**Clarifying styleguide and spec**

I need to check the exact styleguide lines on this. TZ mentions that keys shouldn’t appear in logs or client code, but it doesn’t specifically say they can’t be shown in the settings UI. The spec seems to have over-tightened this by saying they must never appear in user-visible settings. This is an important distinction, so I’ll read the relevant styleguide section to get a clearer understanding and make sure everything aligns properly.**Resolving ambiguity in design**

Okay, I’m noticing a conflict between the style guide and the spec. The style guide says the key should be masked, and the eye toggle would show it, but the spec says it should never appear in user-visible settings fields. That’s a bit of a contradiction, since a masked input is still technically a settings field, and the toggle would reveal it. I need to figure out how to resolve this ambiguity and make sure everything aligns properly.**Clarifying styleguide and spec**

I need to check the exact styleguide lines on this. TZ mentions that keys shouldn’t appear in logs or client code, but it doesn’t specifically say they can’t be shown in the settings UI. The spec seems to have over-tightened this by saying they must never appear in user-visible settings. This is an important distinction, so I’ll read the relevant styleguide section to get a clearer understanding and make sure everything aligns properly.

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7 && sed -n '270,305p' design/STYLEGUIDE.md"
}
```

- **Do / Don't:** Do — «Обсудить», «Повторить», «Сохранить»; глагол в начале. Don't — «ОК», «Да», «Отправить» без объекта, если рядом есть неоднозначность.

### IconButton
- **Anatomy:** квадратная/круглая цель 36 или 44 px, иконка 18–20, без видимой подписи. Обязательный `aria-label`.
- **Variants:** ghost (прозрачный фон, `color.onSurfaceVariant`), filled (`color.surface2`), active (`color.primaryContainer` + `color.primary`).
- **Sizes & tokens:** 36×36 (десктоп), 44×44 (телефон); radius `radius.full`; иконка 18/20; focus ring 2 px `color.primary`.
- **States:** default; hover — фон `color.surface2`; focus — кольцо; pressed — фон `color.surfaceContainerHigh`; disabled — opacity 38 %; loading — n/a: использовать Button; error — n/a; selected — `color.primaryContainer`.
- **Behaviour:** tooltip с названием действия на десктопе через 400 мс; на телефоне подпись не показывается, смысл — в `aria-label`; не использовать для главного действия.
- **Accessibility:** role `button`; цель 44 px на телефоне; `aria-label` обязателен; `aria-pressed` для переключателей (👍/👎, «Скрыть/Показать»).
- **Do / Don't:** Do — «Закрыть», «Ещё», «Скрыть эмоциональный фон». Don't — иконка без подписи для неоднозначного действия вроде «Поделиться».

### TextField
- **Anatomy:** подпись `overline`, контейнер 40/44 px, текст `bodyMedium`, placeholder `color.onSurfaceVariant`, helper/error `bodySmall`, необязательная ведущая иконка и хвостовая кнопка (глаз для ключа).
- **Variants:** text, password/masked, select, textarea (для длинных заметок), read-only. Состояния focus/error/disabled.
- **Sizes & tokens:** height 40 (M) / 44 (L); radius `radius.md`; border `1px color.outline`; focus border 2 px `color.primary`; error border `color.error`; background `color.surface`; padding `space.md`; label `overline`.
- **States:** default; hover — border `color.onSurfaceVariant`; focus — 2 px `color.primary` + кольцо; pressed — n/a; disabled — фон `color.surfaceVariant`, текст `color.onSurfaceVariant`, opacity 60 %; loading — n/a; error — border `color.error`, helper `color.error`, `aria-invalid="true"`; selected — n/a.
- **Behaviour:** ошибка показывается после blur или submit, не на каждом символе; helper остаётся на месте, чтобы не прыгала высота; ключ маскируется, глаз переключает видимость; URL обрезается по центру, полный — в tooltip; вставка из буфера не блокируется.
- **Accessibility:** label связан с input через `for/id`; ошибка через `aria-describedby`; контраст `onSurface/surface` 15.97:1, `onSurfaceVariant/surface` 6.40:1; цель 44 px; при 200 % текста поле растёт по высоте.
- **Do / Don't:** Do — «URL провайдера», «API-ключ», «Модель». Don't — placeholder вместо подписи; маскировать ключ без возможности показать.

### Toggle and Checkbox
- **Anatomy:** переключатель 40×24 с бегунком 18 или чекбокс 20×20 с галочкой; подпись `bodyMedium` справа; необязательный helper `bodySmall`.
- **Variants:** switch on/off; checkbox unchecked/checked/indeterminate. Используются в настройках («Показывать эмоциональный фон») и в списках фильтров.
- **Sizes & tokens:** switch 40×24, thumb 18, track `color.surfaceVariant`, on `color.primary`, thumb `color.surface`; checkbox 20, radius `radius.xs`, border `color.outline`, checked `color.primary`, check `color.onPrimary`; label `bodyMedium`; gap `space.sm`; target 44×44.
- **States:** default; hover — border `color.onSurfaceVariant`; focus — кольцо 2 px `color.primary`; pressed — thumb scale 0.94; disabled — opacity 38 %; loading — n/a: переключатель не грузится; error — n/a: ошибка показывается текстом рядом; selected/checked — `aria-checked="true"`.
- **Behaviour:** клик по всей строке переключает; анимация thumb `duration.short3` `easing.standard`; при 200 % текста подпись переносится, контрол остаётся 44 px; состояние сохраняется сразу или по «Сохранить» в зависимости от секции.
- **Accessibility:** role `switch` / `checkbox`; `aria-checked`; подпись связана через `for/id`; цель 44 px; контраст `onPrimary/primary` 5.66:1, `onSurfaceVariant/surface` 6.40:1; цвет не единственный носитель — есть положение бегунка и галочка.
- **Do / Don't:** Do — использовать switch для мгновенного включения и checkbox для выбора в форме. Don't — делать кликабельной только маленькую иконку.

### Tabs (панель вкладок)
- **Anatomy:** горизонтальный ряд текстовых вкладок, активная с подчёркиванием 2 px, необязательный счётчик `count`.
- **Variants:** 4 вкладки: «Память», «Новости», «Стиль», «Настройки»; на телефоне заменяются BottomTabBar.
- **Sizes & tokens:** height 40; padding `space.sm`/`space.md`; label `labelMedium`; active `color.primary`; inactive `color.onSurfaceVariant`; underline `color.primary`; count `labelSmall` в `color.surfaceVariant`.
- **States:** default; hover — текст `color.onSurface`; focus — кольцо 2 px; pressed — n/a; disabled — opacity 38 %; loading — n/a; error — n/a; selected — `color.primary` + underline + `aria-selected="true"`.
- **Behaviour:** клик переключает панель без перезагрузки; клавиши ←/→ перемещают фокус, Home/End — к первой/последней; активная вкладка не скроллится в невидимую область.
- **Accessibility:** role `tablist`/`tab`; `aria-controls`; выбранная вкладка объявляется; контраст `primary/surface` 5.77:1; цель 44 px.


---

## Assistant

_Thinking:_

**Clarifying key visibility conflict**

Okay, so there's a conflict here. Design says the key should be masked with an eye toggle to show it, but TZ says keys shouldn't appear in logs or client code. My spec was stricter, saying keys should never appear in user-visible settings fields, which conflicts with both design and TZ.

This is a pretty important ambiguity, especially since it impacts security, UX, and some specific requirements. I need to clarify this before moving forward.**Clarifying secret handling in settings**

I need to double-check TZ sections 9 and 10. Section 9 says keys shouldn't appear in logs or client code, and section 10 says they shouldn't be in client code. So, TZ doesn't directly forbid showing them in the settings UI, but displaying them would mean they're in client-delivered content, which is subtle.

I need to ask a clear question: when a secret is saved, how should Settings behave? I’m thinking of three options, but Option A seems best since it aligns with TZ and security practices. I just need to make sure the question is clear and grounded.**Clarifying secret handling in settings**

I need to clarify the main ambiguity first. The question is: after a secret (like a provider key) is saved, how should the Settings screen handle it to allow updates without exposing it? This is important because it affects whether the secret can be sent back to the browser, which would violate the "never exposed in delivered content" rule.

I’ll present the question clearly, with options, and recommend Option A, which aligns with security requirements and usability. I’ll also make sure to mention the design’s "eye toggle" applies to the newly entered value in Option A.**Clarifying key visibility conflict**

Okay, so there's a conflict here. Design says the key should be masked with an eye toggle to show it, but TZ says keys shouldn't appear in logs or client code. My spec was stricter, saying keys should never appear in user-visible settings fields, which conflicts with both design and TZ.

This is a pretty important ambiguity, especially since it impacts security, UX, and some specific requirements. I need to clarify this before moving forward.**Clarifying secret handling in settings**

I need to double-check TZ sections 9 and 10. Section 9 says keys shouldn't appear in logs or client code, and section 10 says they shouldn't be in client code. So, TZ doesn't directly forbid showing them in the settings UI, but displaying them would mean they're in client-delivered content, which is subtle.

I need to ask a clear question: when a secret is saved, how should Settings behave? I’m thinking of three options, but Option A seems best since it aligns with TZ and security practices. I just need to make sure the question is clear and grounded.**Clarifying secret handling in settings**

I need to clarify the main ambiguity first. The question is: after a secret (like a provider key) is saved, how should the Settings screen handle it to allow updates without exposing it? This is important because it affects whether the secret can be sent back to the browser, which would violate the "never exposed in delivered content" rule.

I’ll present the question clearly, with options, and recommend Option A, which aligns with security requirements and usability. I’ll also make sure to mention the design’s "eye toggle" applies to the newly entered value in Option A.

No critical ambiguities found across most categories (scope, user flows, edge cases, acceptance scenarios, dependencies, responsive/layout, traceability). One security/UX conflict needs a decision because it affects acceptance and conflicts with the design note.

**Question:** After a secret credential (such as a provider key) has been saved, how should the Settings screen let a user replace it without exposing the saved secret? (FR-020, SC-006)
Why it matters: the answer decides whether a saved secret is ever sent back to the screen; that directly affects the security acceptance check and the “no exposure in delivered content” requirement.

**Recommended:** Option A - It keeps saved secrets out of the browser/page content (fits TZ §9/§10 and SC-006) while still letting users replace a key safely; any show/hide control applies only to the value being typed now, not to the stored secret.

| Option | Description |
|--------|-------------|
| A | **Write-only replacement (recommended).** Settings shows only a “configured / not configured” status for a saved secret, never the stored value. To change it, the user types a new value in a write-only field; the value being typed may be temporarily masked/unmasked before save, but the previously saved secret is never shown or sent back to the screen. |
| B | **Masked read-back.** The saved secret is returned to Settings as a masked value and can be revealed with a show/hide control. (Conflicts with the no-exposure requirement.) |
| C | **Always hidden.** The user can replace a secret but cannot reveal even the value they are currently typing. |
| Short | Provide a different short answer (<=5 words). |

You can reply with the option letter (e.g., "A"), accept the recommendation by saying "yes" or "recommended", or provide your own short answer.

---

## User

B

---

## Assistant

_Thinking:_

**Validating user choice**

The user chose B, which I need to validate as a valid option. Even though I recommended A and B conflicts with the current spec wording, I have to respect the user's choice. I’ll need to update the spec to reflect this, ensuring internal consistency. If B is chosen, I’ll update the relevant assumptions and edge cases to allow masked read-back, while still making sure secrets are protected properly.**Addressing TZ conflict**

I need to respect TZ priority, which says that keys shouldn't be in client code or logs. But with masked read-back, the secret value is still delivered to the client, which contradicts TZ. The constitution clearly states TZ > STRUCTURE > design > AGENTS, and TZ §9 and §10 both say keys shouldn't be in client code. Since the user chose B, I need to flag this conflict and ask them to confirm or choose A. I’ll keep it clear and concise, presenting it as a disambiguation.**Validating user choice**

The user chose B, which I need to validate as a valid option. Even though I recommended A and B conflicts with the current spec wording, I have to respect the user's choice. I’ll need to update the spec to reflect this, ensuring internal consistency. If B is chosen, I’ll update the relevant assumptions and edge cases to allow masked read-back, while still making sure secrets are protected properly.**Addressing TZ conflict**

I need to respect TZ priority, which says that keys shouldn't be in client code or logs. But with masked read-back, the secret value is still delivered to the client, which contradicts TZ. The constitution clearly states TZ > STRUCTURE > design > AGENTS, and TZ §9 and §10 both say keys shouldn't be in client code. Since the user chose B, I need to flag this conflict and ask them to confirm or choose A. I’ll keep it clear and concise, presenting it as a disambiguation.

Option B conflicts with the higher-priority requirement in `ТЗ.md` (§9: “Ключи не попадают в логи и клиентский код”, §10: “Ключи не попадают в клиентский код”): if a saved secret is returned to Settings so it can be revealed, that secret is present in content delivered to the user’s device (and therefore in client-side content), which violates TZ.

Per project rules (TZ has priority; contradictions must not be guessed), I can’t silently apply B. Please confirm one of these:
- **A** (recommended) — write-only replacement: saved secret is never shown/sent back; only “configured/not configured” status; eye toggle may reveal only the newly typed value before save. (Complies with TZ.)
- **B (override TZ)** — if you intentionally want masked read-back anyway, reply with `B override` and I’ll record this as an explicit decision in the spec/clarifications (and note the TZ conflict to capture in `DECISIONS.md` during planning/implementation).
- Or a short custom answer (<=5 words).

---

## User

A

---

## Assistant

_Thinking:_

**Integrating clarification**

Okay, the user chose A, so I need to integrate this clarification properly. First, I’ll load the spec into memory (I’ve got that). Now, I need to add a `## Clarifications` section. Where exactly? The template says after the highest-level contextual/overview section, but looking at spec 001, they put it after Input and before User Scenarios. Hmm, I think I’ll go with that approach. So, I’ll create `## Clarifications` and `### Session 2026-12-11`.**Planning updates**

Okay, I need to append a bullet with the question and answer about replacing a secret credential without exposing it. The bullet should include the question exactly as asked. Then, I’ll apply the clarification to the relevant sections.

I’ll update FR-020, SC-006, and scenario 3 in the settings user story. Also, I need to make FR-019/US4 clearer. 

I’ll plan the edits: add the Clarifications section, update US4 scenario 3, and refine FR-020 and SC-006. I’ll also clarify edge cases and assumptions. Let’s get started!**Integrating clarification**

Okay, the user chose A, so I need to integrate this clarification properly. First, I’ll load the spec into memory (I’ve got that). Now, I need to add a `## Clarifications` section. Where exactly? The template says after the highest-level contextual/overview section, but looking at spec 001, they put it after Input and before User Scenarios. Hmm, I think I’ll go with that approach. So, I’ll create `## Clarifications` and `### Session 2026-12-11`.**Planning updates**

Okay, I need to append a bullet with the question and answer about replacing a secret credential without exposing it. The bullet should include the question exactly as asked. Then, I’ll apply the clarification to the relevant sections.

I’ll update FR-020, SC-006, and scenario 3 in the settings user story. Also, I need to make FR-019/US4 clearer. 

I’ll plan the edits: add the Clarifications section, update US4 scenario 3, and refine FR-020 and SC-006. I’ll also clarify edge cases and assumptions. Let’s get started!

**Tool: edit**

**Input:**
```json
{
  "path": "/home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7/specs/006-web-interface/spec.md",
  "oldString": "## User Scenarios & Testing *(mandatory)*",
  "newString": "## Clarifications\n\n### Session 2026-12-11\n\n- Q: After a secret credential (such as a provider key) has been saved, how should the Settings screen let a user replace it without exposing the saved secret? (FR-020, SC-006) → A: Write-only replacement: show only a configured/not configured status; never show or send back the saved secret. The user can enter a new value in a write-only field; the show/hide control may reveal only the newly typed value before save.\n\n## User Scenarios & Testing *(mandatory)*"
}
```

Edited specs/006-web-interface/spec.md (1 replacement)

---

## Assistant

**Tool: edit**

**Input:**
```json
{
  "path": "/home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7/specs/006-web-interface/spec.md",
  "oldString": "3. **Given** a secret credential is configured, **When** the user views Settings or inspects the delivered interface, **Then** the secret value is not displayed in plain text and is not present in client-side code or page content.",
  "newString": "3. **Given** a secret credential is already configured, **When** the user views Settings, **Then** the interface shows only that the secret is configured (not the stored value) and provides a write-only way to replace it; the previously saved secret is never shown or sent back to the screen.\n4. **Given** a user is entering a new secret credential, **When** they use the show/hide control before saving, **Then** only the newly typed value is revealed or hidden, and the saved secret (if any) remains undisclosed."
}
```

Edited specs/006-web-interface/spec.md (1 replacement)

**Tool: edit**

**Input:**
```json
{
  "path": "/home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7/specs/006-web-interface/spec.md",
  "oldString": "4. **Given** a required setting is missing or invalid, **When** the user saves or uses a feature that depends on it, **Then** the interface shows a clear, actionable error without exposing secret values.",
  "newString": "5. **Given** a required setting is missing or invalid, **When** the user saves or uses a feature that depends on it, **Then** the interface shows a clear, actionable error without exposing secret values."
}
```

Edited specs/006-web-interface/spec.md (1 replacement)

---

## Assistant

**Tool: edit**

**Input:**
```json
{
  "path": "/home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7/specs/006-web-interface/spec.md",
  "oldString": "- **FR-020**: The system MUST prevent secret credentials from appearing in user-visible settings fields, on-screen content, or any content delivered to the user's device.",
  "newString": "- **FR-020**: The system MUST prevent secret credentials from appearing in user-visible settings fields, on-screen content, or any content delivered to the user's device. For an already saved secret, Settings MUST show only a configured/not configured status and MUST provide a write-only replacement input; the stored secret value MUST never be displayed or sent back to the screen. A show/hide control MAY reveal only the newly typed value before save."
}
```

Edited specs/006-web-interface/spec.md (1 replacement)

**Tool: edit**

**Input:**
```json
{
  "path": "/home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7/specs/006-web-interface/spec.md",
  "oldString": "- **FR-019**: The interface MUST provide Settings for selecting the language-model provider, managing RSS news sources, and selecting the emotion-evaluator provider.",
  "newString": "- **FR-019**: The interface MUST provide Settings for selecting the language-model provider, managing RSS news sources, and selecting the emotion-evaluator provider, including a safe way to configure or replace required secret credentials without revealing stored secrets."
}
```

Edited specs/006-web-interface/spec.md (1 replacement)

---

## Assistant

_Thinking:_

**Updating SC-006**

I need to update SC-006 to align with A. It's already compatible, but I can make it a bit more explicit. 

The "Provider/Source Settings" mention that sensitive credentials are stored separately from visible settings, which is good. I could add that they should "never be read back."

Also, I’m thinking about adding an edge case to cover. 

Alright, time to make those updates!**Updating SC-006**

I need to update SC-006 to align with A. It's already compatible, but I can make it a bit more explicit. 

The "Provider/Source Settings" mention that sensitive credentials are stored separately from visible settings, which is good. I could add that they should "never be read back."

Also, I’m thinking about adding an edge case to cover. 

Alright, time to make those updates!

**Tool: edit**

**Input:**
```json
{
  "path": "/home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7/specs/006-web-interface/spec.md",
  "oldString": "- **SC-006**: Security review finds zero cases where a configured secret credential is exposed in visible settings, on-screen content, or content delivered to the user's device.",
  "newString": "- **SC-006**: Security review finds zero cases where a configured secret credential is exposed in visible settings, on-screen content, or content delivered to the user's device, including after save/reopen; Settings shows only configured/not configured status for stored secrets."
}
```

Edited specs/006-web-interface/spec.md (1 replacement)

**Tool: edit**

**Input:**
```json
{
  "path": "/home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7/specs/006-web-interface/spec.md",
  "oldString": "- **Provider/Source Settings**: User-configurable connection settings for the language-model provider, news feed sources, and evaluator provider; sensitive credentials are stored separately from visible settings.",
  "newString": "- **Provider/Source Settings**: User-configurable connection settings for the language-model provider, news feed sources, and evaluator provider; sensitive credentials are stored separately from visible settings and are never read back to the screen after save (only configured/not configured status is shown)."
}
```

Edited specs/006-web-interface/spec.md (1 replacement)

---

## Assistant

**Tool: edit**

**Input:**
```json
{
  "path": "/home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7/specs/006-web-interface/spec.md",
  "oldString": "- What happens when a required setting is missing or invalid? The user sees a clear, actionable error without exposing secret values.",
  "newString": "- What happens when a required setting is missing or invalid? The user sees a clear, actionable error without exposing secret values.\n- What happens when a secret credential is already configured and the user needs to change it? The Settings screen shows that a secret is configured but does not display the stored value; the user can replace it by entering a new value."
}
```

Could not find oldString in /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7/specs/006-web-interface/spec.md. It must match exactly, including whitespace and indentation.

---

## Assistant

_Thinking:_

**Finding edge case text**

Okay, I need to track down the exact text in those edge cases. I think the best way to do this is by searching through the code. I’ll use a search command to look for the specific text or pattern that might be causing issues. Once I find it, I can dig deeper into how it behaves in those edge cases and figure out what needs to be adjusted. Let’s see what comes up!**Finding edge case text**

Okay, I need to track down the exact text in those edge cases. I think the best way to do this is by searching through the code. I’ll use a search command to look for the specific text or pattern that might be causing issues. Once I find it, I can dig deeper into how it behaves in those edge cases and figure out what needs to be adjusted. Let’s see what comes up!

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7 && grep -n \"required setting is missing\" specs/006-web-interface/spec.md | head"
}
```

87:5. **Given** a required setting is missing or invalid, **When** the user saves or uses a feature that depends on it, **Then** the interface shows a clear, actionable error without exposing secret values.


---

## Assistant

_Thinking:_

**Considering edge cases**

Okay, that line is in the acceptance scenarios, not the edge cases. I need to make sure I add the edge case in the right section. Let me take a closer look at the edge cases to see what needs to be included. I want to make sure I’m covering all the possible situations that could arise, so I’ll double-check everything before finalizing it.**Considering edge cases**

Okay, that line is in the acceptance scenarios, not the edge cases. I need to make sure I add the edge case in the right section. Let me take a closer look at the edge cases to see what needs to be included. I want to make sure I’m covering all the possible situations that could arise, so I’ll double-check everything before finalizing it.

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7 && sed -n '95,120p' specs/006-web-interface/spec.md"
}
```

- What happens when there are no stored facts, no news items, no style changes, or no mood journal entries yet? Each tab shows an empty state that explains what will appear there.
- What happens when a news source is unavailable or a refresh fails? Previously available news remains visible when possible, and the user sees a clear error with a way to try again.
- What happens when the user deletes a memory fact that was just displayed? The item disappears and does not reappear as an active fact after refresh.
- What happens when the user triggers Retry multiple times? The same original user message is reused and no duplicate user messages are created.
- What happens when the character reply includes a fictional life story? The story is clearly marked as fiction and is not shown as a real news card or real-world source-backed news.
- What happens when the interface is used on a narrow screen? Chat, panel, tabs, and settings remain usable without hidden critical actions or overlapping content.
- What happens when the user switches theme or reopens the page? The interface remains readable and the previously saved conversation and settings remain available.
- What happens when a dependent capability is temporarily unavailable? The affected area shows an understandable error and allows the user to continue using unaffected areas.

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


---

## Assistant

**Tool: edit**

**Input:**
```json
{
  "path": "/home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7/specs/006-web-interface/spec.md",
  "oldString": "- What happens when a dependent capability is temporarily unavailable? The affected area shows an understandable error and allows the user to continue using unaffected areas.",
  "newString": "- What happens when a dependent capability is temporarily unavailable? The affected area shows an understandable error and allows the user to continue using unaffected areas.\n- What happens when a secret credential is already configured and the user needs to change it? The Settings screen shows a configured status but does not display the stored value; the user replaces it by entering a new value."
}
```

Edited specs/006-web-interface/spec.md (1 replacement)

---

## Assistant

_Thinking:_

**Reviewing checklist and ambiguities**

I need to update the checklist, but it looks like it's still valid since everything passed. The clarification actually strengthened the spec.

I also want to check if there are any other high-impact ambiguities. The scan showed that the secrets one was the main issue. Other things like managing RSS sources or the "new session" in Scenario A seem less critical. The progressive token streaming visibility is another point, but it seems like 006 UI should show it, and FR-007 mentions the typing state while generating.**Finalizing validation and report**

I think there's a small gap, but since 001 already required progressive display and 006 depends on it, it's acceptable. Feedback can be changed, but it's low impact.

I should ask one more question if it's truly high impact, but the RSS management one seems clear enough. Given the user's desire to move fast, I’ll stop after this critical clarification. The spec is solid.

I’ve saved everything and completed the validation pass. All items still pass, and the checklist is good. Now, I’ll produce the completion report and note the missing post-execution hooks section.**Reviewing checklist and ambiguities**

I need to update the checklist, but it looks like it's still valid since everything passed. The clarification actually strengthened the spec.

I also want to check if there are any other high-impact ambiguities. The scan showed that the secrets one was the main issue. Other things like managing RSS sources or the "new session" in Scenario A seem less critical. The progressive token streaming visibility is another point, but it seems like 006 UI should show it, and FR-007 mentions the typing state while generating.**Finalizing validation and report**

I think there's a small gap, but since 001 already required progressive display and 006 depends on it, it's acceptable. Feedback can be changed, but it's low impact.

I should ask one more question if it's truly high impact, but the RSS management one seems clear enough. Given the user's desire to move fast, I’ll stop after this critical clarification. The spec is solid.

I’ve saved everything and completed the validation pass. All items still pass, and the checklist is good. Now, I’ll produce the completion report and note the missing post-execution hooks section.

**Clarification complete (1 question asked, 1 answered)**

- **Updated spec**: `specs/006-web-interface/spec.md`
- **Sections touched**: `Clarifications` (new), `User Story 4 - Configure Providers and Sources Safely` (scenarios 3–5), `Edge Cases`, `Functional Requirements` (FR-019, FR-020), `Key Entities` (Provider/Source Settings), `Success Criteria` (SC-006)
- **Spec Quality Checklist**: `specs/006-web-interface/checklists/requirements.md` re-validated — **16/16 items passing** (no state changes; previously 16/16)

| Category | Status | Notes |
|---|---|---|
| Functional Scope & Behavior | Clear | Chat/mood/memory/news/style/settings flows and TZ §11 scenarios are explicit and testable. |
| Domain & Data Model | Clear | Key entities and visible fields defined at product level; no data-model ambiguity blocking planning. |
| Interaction & UX Flow | Resolved | Secret-replacement flow clarified (write-only, configured/not configured status, reveal only newly typed value). |
| Non-Functional Quality Attributes | Resolved | Secret-exposure rule aligned with TZ §9/§10 and made testable (no read-back/delivery of stored secret). |
| Integration & External Dependencies | Clear | Dependency on features 001–005 capabilities stated; provider/news/evaluator configuration scope bounded. |
| Edge Cases & Failure Handling | Resolved | Added secret-already-configured replacement case; retry/failure/empty states already covered. |
| Constraints & Tradeoffs | Clear | TZ/design precedence, single character/conversation scope, and out-of-scope auth noted. |
| Terminology & Consistency | Clear | “Fictional stories” vs “real news”, “configured/not configured” secret status used consistently. |
| Completion Signals | Clear | Measurable SC-001–SC-006 and TZ §11 A–E acceptance scenarios defined. |
| Misc / Placeholders | Clear | No TODO/NEEDS CLARIFICATION markers remain. |

**Hooks**: `.specify/extensions.yml` not present — no before/after clarify hooks to run.

**Suggested next step**: `/speckit.plan` (no outstanding/deferred high-impact ambiguities).

---

## User

## User Input

```text
учитывай дизайн в @design/ и структуру проекта в @STRUCTURE.md 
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

**Starting the plan workflow**

Okay, I need to run the plan workflow. The first step is to run the setup-plan.sh script. I also need to make sure there are no extensions.yml files for the pre-execution hooks. Alright, let's get started with that and see how it goes. I’ll keep an eye on the process to make sure everything runs smoothly.**Starting the plan workflow**

Okay, I need to run the plan workflow. The first step is to run the setup-plan.sh script. I also need to make sure there are no extensions.yml files for the pre-execution hooks. Alright, let's get started with that and see how it goes. I’ll keep an eye on the process to make sure everything runs smoothly.

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7 && .specify/scripts/bash/setup-plan.sh --json"
}
```

Copied plan template to /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7/specs/006-web-interface/plan.md
{"FEATURE_SPEC":"/home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7/specs/006-web-interface/spec.md","IMPL_PLAN":"/home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7/specs/006-web-interface/plan.md","FEATURE_DIR":"/home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7/specs/006-web-interface","BRANCH":"006-web-interface"}


---

## Assistant

_Thinking:_

**Planning and inspecting**

I need to load the plan template and get a sense of the current state of the codebase. This feature involves both UI and backend APIs, some of which may already exist. To make a realistic plan, I’ll need to inspect the codebase carefully.

I’ll be efficient about it, reading the plan template, constitution, and inspecting the backend/frontend structure at the same time. I’ll also check key parts of the design README/STYLEGUIDE and mockups index.**Reviewing the spec and code**

I should read through the spec again, even though I wrote it, just to make sure it's fresh in my mind. I’ll also take a look at the existing code structure to get a better sense of how everything fits together.

I think it’s best to do both of these in parallel, so I can get a clearer picture of what’s already in place and where I need to focus.**Planning and inspecting**

I need to load the plan template and get a sense of the current state of the codebase. This feature involves both UI and backend APIs, some of which may already exist. To make a realistic plan, I’ll need to inspect the codebase carefully.

I’ll be efficient about it, reading the plan template, constitution, and inspecting the backend/frontend structure at the same time. I’ll also check key parts of the design README/STYLEGUIDE and mockups index.**Reviewing the spec and code**

I should read through the spec again, even though I wrote it, just to make sure it's fresh in my mind. I’ll also take a look at the existing code structure to get a better sense of how everything fits together.

I think it’s best to do both of these in parallel, so I can get a clearer picture of what’s already in place and where I need to focus.

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7 && sed -n '1,260p' specs/006-web-interface/plan.md"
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
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7 && find backend/app -maxdepth 3 -type f | sort | head -60"
}
```

backend/app/api/chat.py
backend/app/api/__init__.py
backend/app/api/memory.py
backend/app/api/mood.py
backend/app/api/news.py
backend/app/api/stories.py
backend/app/api/style.py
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
backend/app/models/news.py
backend/app/models/story.py
backend/app/models/style.py
backend/app/prompts/character_system.txt
backend/app/schemas/chat.py
backend/app/schemas/evaluator.py
backend/app/schemas/__init__.py
backend/app/schemas/memory.py
backend/app/schemas/mood.py
backend/app/schemas/news.py
backend/app/schemas/story.py
backend/app/schemas/style.py
backend/app/services/character_bootstrap.py
backend/app/services/chat_service.py
backend/app/services/__init__.py
backend/app/services/memory_service.py
backend/app/services/mood_service.py
backend/app/services/news_service.py
backend/app/services/prompt_builder.py
backend/app/services/story_service.py
backend/app/services/style_service.py
backend/app/utils/__init__.py
backend/app/utils/sse.py


**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7 && find frontend/src -maxdepth 3 -type f 2>/dev/null | sort | head -60; echo \"===\"; ls frontend/ 2>/dev/null | head -20"
}
```

frontend/src/api/chat.ts
frontend/src/api/client.ts
frontend/src/App.vue
frontend/src/components/chat/ChatInput.vue
frontend/src/components/chat/ChatView.vue
frontend/src/components/chat/MessageBubble.vue
frontend/src/components/chat/MessageList.vue
frontend/src/components/chat/TypingIndicator.vue
frontend/src/components/common/ErrorBanner.vue
frontend/src/components/common/InfoBanner.vue
frontend/src/composables/useChatStream.test.ts
frontend/src/composables/useChatStream.ts
frontend/src/main.ts
frontend/src/styles/base.css
frontend/src/styles/tokens.css
frontend/src/types/chat.ts
frontend/src/vite-env.d.ts
===
Dockerfile
index.html
package.json
package-lock.json
src
tsconfig.json
vite.config.ts


---

## Assistant

_Thinking:_

**Understanding existing features**

Okay, so there’s already a backend and frontend skeleton with some features like chat, mood, memory, news, stories, and style, but no settings API or character API yet. I don’t see a settings.py in the models/schemas/api folder, and there’s no api/character.py either, even though there’s a character_bootstrap service and character model. The frontend only has chat components and basic styles/tokens placeholders. I need to figure out what’s already there so I can plan the UI feature realistically, especially since it mentions using APIs from features 001-005.**Planning the next steps**

Okay, the Settings API is mentioned in the structure but isn’t in the code yet. The frontend also needs most of the UI. I don’t want to over-explore, though, so I’ll focus on reading the key existing API schemas and routers to understand the contracts. I also need to check the frontend App.vue and styles to see the current state. Plus, I should look at the design mockups index to get a sense of what’s already planned. I’ll read through these in parallel.**Understanding existing features**

Okay, so there’s already a backend and frontend skeleton with some features like chat, mood, memory, news, stories, and style, but no settings API or character API yet. I don’t see a settings.py in the models/schemas/api folder, and there’s no api/character.py either, even though there’s a character_bootstrap service and character model. The frontend only has chat components and basic styles/tokens placeholders. I need to figure out what’s already there so I can plan the UI feature realistically, especially since it mentions using APIs from features 001-005.**Planning the next steps**

Okay, the Settings API is mentioned in the structure but isn’t in the code yet. The frontend also needs most of the UI. I don’t want to over-explore, though, so I’ll focus on reading the key existing API schemas and routers to understand the contracts. I also need to check the frontend App.vue and styles to see the current state. Plus, I should look at the design mockups index to get a sense of what’s already planned. I’ll read through these in parallel.

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7 && sed -n '1,220p' backend/app/api/settings.py 2>/dev/null || echo \"NO SETTINGS API\""
}
```

NO SETTINGS API


**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7 && sed -n '1,220p' backend/app/schemas/settings.py 2>/dev/null || echo \"NO SETTINGS SCHEMA\""
}
```

NO SETTINGS SCHEMA


**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7 && sed -n '1,220p' backend/app/models/settings.py 2>/dev/null || echo \"NO SETTINGS MODEL\""
}
```

NO SETTINGS MODEL


**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7 && sed -n '1,260p' frontend/src/App.vue"
}
```

<script setup lang="ts">
import ChatView from '@/components/chat/ChatView.vue'
</script>

<template>
  <div class="app-shell">
    <header class="app-shell__top">
      <div class="app-shell__brand">
        <span class="app-shell__logo" aria-hidden="true">
          <svg
            viewBox="0 0 24 24"
            width="22"
            height="22"
            fill="none"
            stroke="currentColor"
            stroke-width="1.5"
            stroke-linecap="round"
            stroke-linejoin="round"
          >
            <path d="M9 3h6" />
            <path d="M10 3v2h4V3" />
            <path d="M7 7h10v9a5 5 0 0 1-5 5 5 5 0 0 1-5-5z" />
            <path d="M9.5 11.5c1.5-1.6 3.5-1.6 5 0" />
            <path d="M12 15v2" />
          </svg>
        </span>
        <div>
          <div class="app-shell__wordmark">Фонарь</div>
          <div class="app-shell__tagline">разговор, в котором есть город</div>
        </div>
      </div>
    </header>

    <main class="app-shell__main">
      <ChatView />
    </main>
  </div>
</template>

<style scoped>
.app-shell {
  display: flex;
  flex-direction: column;
  min-height: 100vh;
  height: 100vh;
  background: var(--color-background);
  color: var(--color-on-background);
}

.app-shell__top {
  flex: none;
  display: flex;
  align-items: center;
  min-height: 62px;
  padding: 0 var(--space-xxl);
  border-bottom: 1px solid var(--color-divider);
  background: var(--color-surface);
}

.app-shell__brand {
  display: flex;
  align-items: center;
  gap: var(--space-md);
}

.app-shell__logo {
  display: grid;
  place-items: center;
  width: 36px;
  height: 36px;
  border-radius: var(--radius-md);
  background: var(--color-primary-container);
  color: var(--color-on-primary-container);
}

.app-shell__wordmark {
  font: 600 18px/24px var(--font-heading);
  color: var(--color-on-surface);
}

.app-shell__tagline {
  font: 400 12px/16px var(--font-sans);
  color: var(--color-on-surface-variant);
}

.app-shell__main {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  max-width: 720px;
  width: 100%;
  margin: 0 auto;
  border-inline: 1px solid var(--color-divider);
  background: var(--color-surface);
}
</style>


---

## Assistant

_Thinking:_

**Aligning with design direction**

Okay, so the frontend currently has the "Фонарь" branding, but the design/README says "Дневник" is the chosen direction, and the mockups reflect that too. There's a bit of tension here because the existing code uses "Фонарь." But, this is just an implementation detail for now. I need to make sure the plan aligns with the chosen design direction, but I also need to be careful not to get too caught up in these details.**Planning and understanding the API**

The plan needs to be concrete, so I should make sure I understand the existing API contracts—like the endpoints and schemas—so the UI plan aligns properly. I'll quickly read through the main routers and schemas to get a sense of things. Also, I need to check the design mockups index to understand the screens. I’ll focus on a few targeted reads to make sure I’m covering the right areas.**Aligning with design direction**

Okay, so the frontend currently has the "Фонарь" branding, but the design/README says "Дневник" is the chosen direction, and the mockups reflect that too. There's a bit of tension here because the existing code uses "Фонарь." But, this is just an implementation detail for now. I need to make sure the plan aligns with the chosen design direction, but I also need to be careful not to get too caught up in these details.**Planning and understanding the API**

The plan needs to be concrete, so I should make sure I understand the existing API contracts—like the endpoints and schemas—so the UI plan aligns properly. I'll quickly read through the main routers and schemas to get a sense of things. Also, I need to check the design mockups index to understand the screens. I’ll focus on a few targeted reads to make sure I’m covering the right areas.

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7 && sed -n '1,260p' backend/app/api/chat.py"
}
```

"""Chat HTTP routes: persist messages, history, and SSE reply streaming."""

from __future__ import annotations

from fastapi import APIRouter, status
from fastapi.responses import JSONResponse, StreamingResponse

from app.dependencies import ChatServiceDep
from app.schemas.chat import (
    CreateMessageRequest,
    ErrorObject,
    ErrorResponse,
    MessageListResponse,
    MessageResponse,
    RetryAcceptedResponse,
)
from app.services.chat_service import (
    ChatServiceError,
    MessageNotFoundError,
    ReplyConflictError,
)

router = APIRouter(prefix="/api/chat", tags=["chat"])


def _error_response(status_code: int, *, code: str, message: str) -> JSONResponse:
    """Build a contract-shaped ErrorResponse JSON body."""
    payload = ErrorResponse(error=ErrorObject(code=code, message=message))
    return JSONResponse(status_code=status_code, content=payload.model_dump())


@router.post(
    "/messages",
    status_code=status.HTTP_201_CREATED,
    response_model=None,
)
async def create_message(
    body: CreateMessageRequest,
    chat_service: ChatServiceDep,
) -> MessageResponse | JSONResponse:
    """Persist a user message before reply generation starts."""
    try:
        message = await chat_service.create_user_message(body.content)
    except ValueError:
        return _error_response(
            status.HTTP_400_BAD_REQUEST,
            code="invalid_message",
            message="Сообщение не может быть пустым.",
        )
    return MessageResponse(message=message)


@router.get("/messages", response_model=MessageListResponse)
async def list_messages(chat_service: ChatServiceDep) -> MessageListResponse:
    """Return conversation history in chronological order."""
    messages = await chat_service.list_messages()
    return MessageListResponse(messages=messages)


@router.get("/messages/{message_id}/reply/stream", response_model=None)
async def stream_reply(
    message_id: str,
    chat_service: ChatServiceDep,
) -> StreamingResponse | JSONResponse:
    """Stream character reply SSE events for a persisted user message."""
    try:
        events = await chat_service.start_reply_stream(message_id)
    except MessageNotFoundError as exc:
        return _error_response(
            status.HTTP_404_NOT_FOUND,
            code=exc.code,
            message=exc.message,
        )
    except ReplyConflictError as exc:
        return _error_response(
            status.HTTP_409_CONFLICT,
            code=exc.code,
            message=exc.message,
        )
    return StreamingResponse(
        events,
        media_type="text/event-stream",
    )


@router.post(
    "/messages/{message_id}/retry",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=None,
)
async def retry_reply(
    message_id: str,
    chat_service: ChatServiceDep,
) -> RetryAcceptedResponse | JSONResponse:
    """Accept a retry for a failed reply on the same user message."""
    try:
        await chat_service.retry_reply(message_id)
    except MessageNotFoundError as exc:
        return _error_response(
            status.HTTP_404_NOT_FOUND,
            code=exc.code,
            message=exc.message,
        )
    except ReplyConflictError as exc:
        return _error_response(
            status.HTTP_409_CONFLICT,
            code=exc.code,
            message=exc.message,
        )
    except ChatServiceError as exc:
        return _error_response(
            status.HTTP_400_BAD_REQUEST,
            code=exc.code,
            message=exc.message,
        )

    return RetryAcceptedResponse(
        message_id=message_id,
        status="pending",
        stream_url=f"/api/chat/messages/{message_id}/reply/stream",
    )


**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7 && sed -n '1,260p' backend/app/api/mood.py"
}
```

"""Mood HTTP routes: current decayed mood state and change journal (read-only)."""

from __future__ import annotations

from fastapi import APIRouter, Query, status
from fastapi.responses import JSONResponse

from app.dependencies import MoodServiceDep
from app.models.character import DEFAULT_CHARACTER_ID
from app.schemas.chat import ErrorObject, ErrorResponse
from app.schemas.mood import (
    EmotionLogEntry,
    MoodJournalResponse,
    MoodStateResponse,
    MoodValues,
)
from app.schemas.mood import MoodState as MoodStateSchema

router = APIRouter(prefix="/api", tags=["mood"])

_JOURNAL_LIMIT_MIN = 1
_JOURNAL_LIMIT_MAX = 200
_JOURNAL_LIMIT_DEFAULT = 50


def _error_response(status_code: int, *, code: str, message: str) -> JSONResponse:
    """Build a contract-shaped ErrorResponse JSON body."""
    payload = ErrorResponse(error=ErrorObject(code=code, message=message))
    return JSONResponse(status_code=status_code, content=payload.model_dump())


@router.get("/mood", response_model=MoodStateResponse)
async def get_mood(mood_service: MoodServiceDep) -> MoodStateResponse:
    """Return the default character mood after time-based settling toward baseline."""
    state = await mood_service.read_state(DEFAULT_CHARACTER_ID)
    return MoodStateResponse(
        mood=MoodStateSchema(
            character_id=state.character_id,
            values=MoodValues(
                joy=state.joy,
                anger=state.anger,
                sadness=state.sadness,
                fear=state.fear,
                interest=state.interest,
                trust=state.trust,
            ),
            updated_at=state.updated_at,
        ),
    )


@router.get("/mood/journal", response_model=None)
async def get_mood_journal(
    mood_service: MoodServiceDep,
    limit: int = Query(default=_JOURNAL_LIMIT_DEFAULT),
) -> MoodJournalResponse | JSONResponse:
    """Return mood journal entries newest-first (created_at desc, id tie-break)."""
    if limit < _JOURNAL_LIMIT_MIN or limit > _JOURNAL_LIMIT_MAX:
        return _error_response(
            status.HTTP_400_BAD_REQUEST,
            code="invalid_limit",
            message=(
                f"Параметр limit должен быть от {_JOURNAL_LIMIT_MIN} "
                f"до {_JOURNAL_LIMIT_MAX}."
            ),
        )

    rows = await mood_service.list_journal(DEFAULT_CHARACTER_ID, limit=limit)
    items = [
        EmotionLogEntry(
            id=row.id,
            character_id=row.character_id,
            message_id=row.message_id,
            source_type=row.source_type.value,
            axis=row.axis.value,
            delta_applied=row.delta_applied,
            confidence=row.confidence,
            reason=row.reason,
            evaluator_provider=row.evaluator_provider,
            created_at=row.created_at,
        )
        for row in rows
    ]
    return MoodJournalResponse(items=items)


**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7 && sed -n '1,260p' backend/app/api/memory.py"
}
```

"""Memory HTTP routes: list and delete active memory facts."""

from __future__ import annotations

from fastapi import APIRouter, Query, Response, status
from fastapi.responses import JSONResponse

from app.dependencies import DbSession, MemoryServiceDep
from app.models.character import DEFAULT_CHARACTER_ID
from app.models.message import DEFAULT_CONVERSATION_ID
from app.schemas.chat import ErrorObject, ErrorResponse
from app.schemas.memory import MemoryFact as MemoryFactSchema
from app.schemas.memory import MemoryListResponse

router = APIRouter(prefix="/api/memory", tags=["memory"])

_LIMIT_MIN = 1
_LIMIT_MAX = 200
_LIMIT_DEFAULT = 100


def _error_response(status_code: int, *, code: str, message: str) -> JSONResponse:
    """Build a contract-shaped ErrorResponse JSON body."""
    payload = ErrorResponse(error=ErrorObject(code=code, message=message))
    return JSONResponse(status_code=status_code, content=payload.model_dump())


@router.get("", response_model=None)
async def list_memory_facts(
    db: DbSession,
    memory_service: MemoryServiceDep,
    limit: int = Query(default=_LIMIT_DEFAULT),
) -> MemoryListResponse | JSONResponse:
    """Return active memory facts for the default character/conversation."""
    if limit < _LIMIT_MIN or limit > _LIMIT_MAX:
        return _error_response(
            status.HTTP_400_BAD_REQUEST,
            code="invalid_limit",
            message=(f"Параметр limit должен быть от {_LIMIT_MIN} до {_LIMIT_MAX}."),
        )

    facts = await memory_service.list_active_facts(
        db,
        character_id=DEFAULT_CHARACTER_ID,
        conversation_id=DEFAULT_CONVERSATION_ID,
        limit=limit,
    )
    items = [
        MemoryFactSchema(
            id=fact.id,
            subject_type=fact.subject_type.value,
            subject_name=fact.subject_name,
            content=fact.content,
            importance=fact.importance,
            source_message_id=fact.source_message_id,
            created_at=fact.created_at,
            updated_at=fact.updated_at,
            last_seen_at=fact.last_seen_at,
        )
        for fact in facts
    ]
    return MemoryListResponse(items=items)


@router.delete(
    "/{fact_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
)
async def delete_memory_fact(
    fact_id: str,
    db: DbSession,
    memory_service: MemoryServiceDep,
) -> Response | JSONResponse:
    """Delete a memory fact from active memory."""
    deleted = await memory_service.delete_fact(
        db,
        fact_id=fact_id,
        character_id=DEFAULT_CHARACTER_ID,
        conversation_id=DEFAULT_CONVERSATION_ID,
    )
    if not deleted:
        return _error_response(
            status.HTTP_404_NOT_FOUND,
            code="memory_fact_not_found",
            message="Факт памяти не найден.",
        )

    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7 && sed -n '1,260p' backend/app/api/news.py"
}
```

"""HTTP routes for real RSS news sources and cached news items."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Body, Query, Response, status
from fastapi.responses import JSONResponse

from app.dependencies import DbSession, NewsServiceDep
from app.models.character import DEFAULT_CHARACTER_ID
from app.models.news import NewsItem as NewsItemModel
from app.models.news import NewsSource as NewsSourceModel
from app.schemas.chat import ErrorObject, ErrorResponse
from app.schemas.news import (
    NewsItem,
    NewsListResponse,
    NewsRefreshRequest,
    NewsRefreshResponse,
    NewsRefreshSourceStatus,
    NewsSource,
    NewsSourceCreateRequest,
    NewsSourceListResponse,
    NewsSourceUpdateRequest,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/news", tags=["news"])

_DEFAULT_LIMIT = 20
_LIMIT_MIN = 0
_LIMIT_MAX = 100
_OPTIONAL_REFRESH_BODY = Body(default=None)


def _error_response(status_code: int, *, code: str, message: str) -> JSONResponse:
    """Build a contract-shaped ErrorResponse JSON body."""
    payload = ErrorResponse(error=ErrorObject(code=code, message=message))
    return JSONResponse(status_code=status_code, content=payload.model_dump())


def _to_source_schema(source: NewsSourceModel) -> NewsSource:
    """Map an ORM news source to the API schema."""
    return NewsSource(
        id=source.id,
        character_id=source.character_id,
        name=source.name,
        feed_url=source.feed_url,
        scope=source.scope,  # type: ignore[arg-type]
        enabled=source.enabled,
        last_fetched_at=source.last_fetched_at,
        last_success_at=source.last_success_at,
        last_error=source.last_error,
    )


def _to_news_item_schema(
    item: NewsItemModel,
    source: NewsSourceModel | None,
) -> NewsItem:
    """Map an ORM news item (and its source) to the API schema."""
    source_name = source.name if source is not None else ""
    scope = source.scope if source is not None else "city"
    return NewsItem(
        id=item.id,
        source_id=item.source_id,
        source_name=source_name,
        title=item.title,
        summary=item.summary,
        original_url=item.original_url,
        published_at=item.published_at,
        fetched_at=item.fetched_at,
        scope=scope,  # type: ignore[arg-type]
    )


@router.get("/sources", response_model=None)
async def list_news_sources(
    news_service: NewsServiceDep,
) -> NewsSourceListResponse | JSONResponse:
    """Return configured RSS/Atom sources for the default character."""
    try:
        sources = await news_service.list_sources(character_id=DEFAULT_CHARACTER_ID)
    except Exception:
        logger.exception("Failed to list news sources")
        return _error_response(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            code="internal_error",
            message="Не удалось загрузить список источников новостей.",
        )

    return NewsSourceListResponse(items=[_to_source_schema(s) for s in sources])


@router.post("/sources", response_model=None, status_code=status.HTTP_201_CREATED)
async def create_news_source(
    request: NewsSourceCreateRequest,
    db: DbSession,
    news_service: NewsServiceDep,
) -> NewsSource | JSONResponse:
    """Create a new RSS/Atom news source."""
    try:
        source = await news_service.create_source(
            character_id=DEFAULT_CHARACTER_ID,
            name=request.name,
            feed_url=str(request.feed_url),
            scope=request.scope,
            enabled=request.enabled,
        )
        await db.commit()
        await db.refresh(source)
    except Exception:
        logger.exception("Failed to create news source")
        return _error_response(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            code="internal_error",
            message="Не удалось создать источник новостей.",
        )

    return _to_source_schema(source)


@router.patch("/sources/{source_id}", response_model=None)
async def update_news_source(
    source_id: str,
    request: NewsSourceUpdateRequest,
    db: DbSession,
    news_service: NewsServiceDep,
) -> NewsSource | JSONResponse:
    """Update an existing RSS/Atom news source."""
    try:
        source = await news_service.get_source(
            source_id,
            character_id=DEFAULT_CHARACTER_ID,
        )
        if source is None:
            return _error_response(
                status.HTTP_404_NOT_FOUND,
                code="news_source_not_found",
                message="Источник новостей не найден.",
            )

        updated = await news_service.update_source(
            source,
            name=request.name,
            feed_url=str(request.feed_url) if request.feed_url is not None else None,
            scope=request.scope,
            enabled=request.enabled,
        )
        await db.commit()
        await db.refresh(updated)
    except Exception:
        logger.exception("Failed to update news source")
        return _error_response(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            code="internal_error",
            message="Не удалось обновить источник новостей.",
        )

    return _to_source_schema(updated)


@router.delete(
    "/sources/{source_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
)
async def delete_news_source(
    source_id: str,
    db: DbSession,
    news_service: NewsServiceDep,
) -> Response | JSONResponse:
    """Delete a configured RSS/Atom news source and its cached items."""
    try:
        source = await news_service.get_source(
            source_id,
            character_id=DEFAULT_CHARACTER_ID,
        )
        if source is None:
            return _error_response(
                status.HTTP_404_NOT_FOUND,
                code="news_source_not_found",
                message="Источник новостей не найден.",
            )

        await news_service.delete_source(source)
        await db.commit()
    except Exception:
        logger.exception("Failed to delete news source")
        return _error_response(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            code="internal_error",
            message="Не удалось удалить источник новостей.",
        )

    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("", response_model=None)
async def list_news(
    news_service: NewsServiceDep,
    limit: int = Query(default=_DEFAULT_LIMIT),
    character_id: str = Query(default=DEFAULT_CHARACTER_ID),
) -> NewsListResponse | JSONResponse:
    """Return cached real news items (never fictional stories)."""
    if limit < _LIMIT_MIN or limit > _LIMIT_MAX:
        return _error_response(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="invalid_limit",
            message=(f"Параметр limit должен быть от {_LIMIT_MIN} до {_LIMIT_MAX}."),
        )

    try:
        rows = await news_service.list_news(character_id=character_id, limit=limit)
    except Exception:
        logger.exception("Failed to list cached news items")
        return _error_response(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            code="internal_error",
            message="Не удалось загрузить новости.",
        )

    items = [_to_news_item_schema(item, source) for item, source in rows]
    return NewsListResponse(items=items)


@router.post("/refresh", response_model=None)
async def refresh_news(
    news_service: NewsServiceDep,
    db: DbSession,
    request: NewsRefreshRequest | None = _OPTIONAL_REFRESH_BODY,
) -> NewsRefreshResponse | JSONResponse:
    """Refresh RSS sources and return per-source statuses.

    Per-source fetch/parse failures are reported in the response; the endpoint
    still returns 200 when the refresh attempt completed.
    """
    payload = request or NewsRefreshRequest()

    try:
        result = await news_service.refresh_sources(
            character_id=DEFAULT_CHARACTER_ID,
            source_id=payload.source_id,
        )
        await db.commit()
    except Exception:
        logger.exception("Failed to refresh news sources")
        return _error_response(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            code="internal_error",
            message="Не удалось обновить новости.",
        )

    sources = [
        NewsRefreshSourceStatus(
            id=s["id"],
            name=s["name"],
            status=s["status"],
            last_fetched_at=s.get("last_fetched_at"),


---

## Assistant

_Thinking:_

**Reviewing data and types**

I’ve got enough context for now, but I still need to check out the style and stories API, plus a few schemas to get a better sense of the data shapes. I also want to look at the frontend types. Hmm, but I’m running low on time and budget, so I’ll have to do a quick batch read to get the essentials. Hopefully, that’ll be enough to move forward!**Reviewing data and types**

I’ve got enough context for now, but I still need to check out the style and stories API, plus a few schemas to get a better sense of the data shapes. I also want to look at the frontend types. Hmm, but I’m running low on time and budget, so I’ll have to do a quick batch read to get the essentials. Hopefully, that’ll be enough to move forward!

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7 && sed -n '1,220p' backend/app/api/style.py"
}
```

"""HTTP routes for style profile, feedback, explicit requests, and reset."""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, Query, status
from fastapi.responses import JSONResponse

from app.dependencies import DbSession, StyleServiceDep
from app.models.character import DEFAULT_CHARACTER_ID
from app.models.style import StyleChangeEvent as StyleChangeEventModel
from app.models.style import StyleProfile as StyleProfileModel
from app.schemas.chat import ErrorObject, ErrorResponse
from app.schemas.style import (
    StyleAppliedChange,
    StyleChangeEvent,
    StyleFeedbackRequest,
    StyleFeedbackResponse,
    StyleHistoryResponse,
    StyleParameter,
    StyleProfileResponse,
    StyleRequestRequest,
    StyleRequestResponse,
    StyleResetEvent,
    StyleResetResponse,
)
from app.services.style_service import (
    STYLE_DEFAULTS,
    STYLE_PARAMETER_NAMES,
    StyleInvalidFeedbackValueError,
    StyleMessageNotCharacterError,
    StyleMessageNotFoundError,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/style", tags=["style"])

_DEFAULT_HISTORY_LIMIT = 50
_HISTORY_LIMIT_MIN = 0
_HISTORY_LIMIT_MAX = 200
_HISTORY_OFFSET_MIN = 0


def _error_response(status_code: int, *, code: str, message: str) -> JSONResponse:
    """Build a contract-shaped ErrorResponse JSON body."""
    payload = ErrorResponse(error=ErrorObject(code=code, message=message))
    return JSONResponse(status_code=status_code, content=payload.model_dump())


def _to_profile_response(profile: StyleProfileModel) -> StyleProfileResponse:
    """Map an ORM style profile to the API response shape."""
    parameters: dict[str, StyleParameter] = {}
    for name in STYLE_PARAMETER_NAMES:
        defaults = STYLE_DEFAULTS[name]
        parameters[name] = StyleParameter(
            value=float(getattr(profile, name)),
            min=float(getattr(profile, f"{name}_min")),
            max=float(getattr(profile, f"{name}_max")),
            default=float(defaults["value"]),
        )

    sensitivity_overrides: dict[str, float] = {
        str(k): float(v)
        for k, v in (profile.sensitivity_overrides or {}).items()
        if isinstance(v, (int, float)) and not isinstance(v, bool)
    }
    half_life_overrides: dict[str, float] = {
        str(k): float(v)
        for k, v in (profile.half_life_overrides or {}).items()
        if isinstance(v, (int, float)) and not isinstance(v, bool)
    }

    return StyleProfileResponse(
        character_id=profile.character_id,
        parameters=parameters,  # type: ignore[arg-type]
        sensitivity_overrides=sensitivity_overrides,
        half_life_overrides=half_life_overrides,
        updated_at=profile.updated_at,
    )


def _to_applied_change(change: Any) -> StyleAppliedChange:
    """Map a service-level applied change to the API schema."""
    return StyleAppliedChange(
        parameter=change.parameter,
        old_value=change.old_value,
        new_value=change.new_value,
        reason=change.reason,
    )


def _to_history_event(event: StyleChangeEventModel) -> StyleChangeEvent:
    """Map an ORM style change event to the API schema."""
    return StyleChangeEvent(
        id=event.id,
        created_at=event.created_at,
        trigger=event.trigger,  # type: ignore[arg-type]
        reason=event.reason,
        message_id=event.message_id,
        parameter=event.parameter,
        old_value=event.old_value,  # type: ignore[arg-type]
        new_value=event.new_value,  # type: ignore[arg-type]
        applied=event.applied,
    )


@router.get("", response_model=None)
async def get_style_profile(
    db: DbSession,
    style_service: StyleServiceDep,
) -> StyleProfileResponse | JSONResponse:
    """Return current style profile (effective values + corridors)."""
    try:
        profile = await style_service.get_or_create_profile(DEFAULT_CHARACTER_ID)
        await db.commit()
        await db.refresh(profile)
    except Exception:
        logger.exception("Failed to load style profile")
        return _error_response(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            code="internal_error",
            message="Не удалось загрузить стиль общения.",
        )

    return _to_profile_response(profile)


@router.get("/history", response_model=None)
async def get_style_history(
    style_service: StyleServiceDep,
    limit: int = Query(default=_DEFAULT_HISTORY_LIMIT),
    offset: int = Query(default=_HISTORY_OFFSET_MIN),
) -> StyleHistoryResponse | JSONResponse:
    """Return auditable style change history (newest first)."""
    if limit < _HISTORY_LIMIT_MIN or limit > _HISTORY_LIMIT_MAX:
        return _error_response(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="invalid_limit",
            message=(
                f"Параметр limit должен быть от {_HISTORY_LIMIT_MIN} "
                f"до {_HISTORY_LIMIT_MAX}."
            ),
        )
    if offset < _HISTORY_OFFSET_MIN:
        return _error_response(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="invalid_offset",
            message="Параметр offset должен быть не меньше 0.",
        )

    try:
        items, total = await style_service.list_history(
            character_id=DEFAULT_CHARACTER_ID,
            limit=limit,
            offset=offset,
        )
    except Exception:
        logger.exception("Failed to load style history")
        return _error_response(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            code="internal_error",
            message="Не удалось загрузить историю изменений стиля.",
        )

    return StyleHistoryResponse(
        items=[_to_history_event(item) for item in items],
        total=total,
    )


@router.post("/feedback", response_model=None)
async def post_style_feedback(
    request: StyleFeedbackRequest,
    db: DbSession,
    style_service: StyleServiceDep,
) -> StyleFeedbackResponse | JSONResponse:
    """Record thumbs up/down feedback and apply bounded style adaptation."""
    try:
        result = await style_service.apply_feedback(
            character_id=DEFAULT_CHARACTER_ID,
            message_id=request.message_id,
            value=request.value,
        )
        await db.commit()
        await db.refresh(result.profile)
    except StyleMessageNotFoundError, StyleMessageNotCharacterError:
        return _error_response(
            status.HTTP_404_NOT_FOUND,
            code="message_not_found",
            message="Сообщение персонажа для оценки не найдено.",
        )
    except StyleInvalidFeedbackValueError:
        return _error_response(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="invalid_feedback_value",
            message="Недопустимое значение оценки. Используйте 'up' или 'down'.",
        )
    except Exception:
        logger.exception("Failed to apply style feedback")
        return _error_response(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            code="internal_error",
            message="Не удалось сохранить оценку стиля.",
        )

    return StyleFeedbackResponse(
        accepted=True,
        message_id=request.message_id,
        value=request.value,
        applied_changes=[
            _to_applied_change(change) for change in result.applied_changes
        ],
        profile=_to_profile_response(result.profile),
    )


@router.post("/requests", response_model=None)


**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7 && sed -n '1,220p' backend/app/api/stories.py"
}
```

"""Timeline HTTP routes: list fictional life stories and trigger gap generation."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Body, Query, status
from fastapi.responses import JSONResponse

from app.dependencies import StoryServiceDep
from app.models.character import DEFAULT_CHARACTER_ID
from app.models.message import DEFAULT_CONVERSATION_ID
from app.models.story import StoryEvent
from app.schemas.chat import ErrorObject, ErrorResponse
from app.schemas.story import (
    StoryEvent as StoryEventSchema,
)
from app.schemas.story import (
    StoryGenerateRequest,
    StoryGenerateResponse,
    StoryTimelineResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/stories", tags=["stories"])

_LIMIT_MIN = 1
_LIMIT_MAX = 200
_LIMIT_DEFAULT = 50
_OPTIONAL_GENERATE_BODY = Body(default=None)


def _error_response(status_code: int, *, code: str, message: str) -> JSONResponse:
    """Build a contract-shaped ErrorResponse JSON body."""
    payload = ErrorResponse(error=ErrorObject(code=code, message=message))
    return JSONResponse(status_code=status_code, content=payload.model_dump())


def _to_story_schema(event: StoryEvent) -> StoryEventSchema:
    """Map an ORM story event to the API schema."""
    return StoryEventSchema(
        id=event.id,
        character_id=event.character_id,
        happened_at=event.happened_at,
        gap_start_at=event.gap_start_at,
        gap_end_at=event.gap_end_at,
        title=event.title,
        content=event.content,
        is_fiction=True,
        participants=list(event.participants or []),
        contradiction_note=event.contradiction_note,
        mood_effect_summary=event.mood_effect_summary,
        created_at=event.created_at,
    )


@router.get("", response_model=None)
async def list_stories(
    story_service: StoryServiceDep,
    limit: int = Query(default=_LIMIT_DEFAULT),
) -> StoryTimelineResponse | JSONResponse:
    """Return fictional timeline entries for the default character."""
    if limit < _LIMIT_MIN or limit > _LIMIT_MAX:
        return _error_response(
            status.HTTP_400_BAD_REQUEST,
            code="invalid_limit",
            message=(f"Параметр limit должен быть от {_LIMIT_MIN} до {_LIMIT_MAX}."),
        )

    try:
        events = await story_service.list_stories(
            character_id=DEFAULT_CHARACTER_ID,
            conversation_id=DEFAULT_CONVERSATION_ID,
            limit=limit,
        )
    except Exception:
        logger.exception("Failed to list story timeline")
        return _error_response(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            code="internal_error",
            message="Не удалось загрузить таймлайн историй.",
        )

    return StoryTimelineResponse(items=[_to_story_schema(event) for event in events])


@router.post("/generate", response_model=None)
async def generate_stories(
    story_service: StoryServiceDep,
    request: StoryGenerateRequest | None = _OPTIONAL_GENERATE_BODY,
) -> StoryGenerateResponse | JSONResponse:
    """Generate fictional life stories for the elapsed interaction gap."""
    payload = request or StoryGenerateRequest()

    try:
        result = await story_service.generate_for_gap(
            character_id=DEFAULT_CHARACTER_ID,
            conversation_id=DEFAULT_CONVERSATION_ID,
            now=payload.now,
        )
    except Exception:
        logger.exception("Failed to generate stories for interaction gap")
        return _error_response(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            code="internal_error",
            message="Не удалось сгенерировать истории персонажа.",
        )

    return StoryGenerateResponse(
        created=result.created,
        skipped_reason=result.skipped_reason,
        items=[_to_story_schema(event) for event in result.items],
    )


**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7 && sed -n '1,260p' backend/app/schemas/chat.py"
}
```

"""Pydantic schemas for the basic chat API and SSE reply events."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

MessageRole = Literal["user", "character"]
MessageStatus = Literal["completed", "pending", "failed"]
RetryStatus = Literal["pending"]


class CreateMessageRequest(BaseModel):
    """Request body for POST /api/chat/messages."""

    model_config = ConfigDict(extra="forbid")

    # Plain str so empty/whitespace reach the service and map to HTTP 400
    # (Pydantic NonEmptyStr would yield 422 before our ErrorResponse mapping).
    content: str = Field(
        description="User message text; whitespace-only values are rejected.",
    )


class ErrorObject(BaseModel):
    """Machine code plus user-safe Russian message."""

    model_config = ConfigDict(extra="forbid")

    code: str
    message: str


class Message(BaseModel):
    """Single conversation message as returned by the API."""

    model_config = ConfigDict(extra="forbid")

    id: str
    role: MessageRole
    content: str
    status: MessageStatus
    reply_to_message_id: str | None = None
    error: ErrorObject | None = None
    created_at: datetime


class MessageResponse(BaseModel):
    """Wrapper returned after persisting a user message."""

    model_config = ConfigDict(extra="forbid")

    message: Message


class MessageListResponse(BaseModel):
    """Chronological conversation history."""

    model_config = ConfigDict(extra="forbid")

    messages: list[Message]


class RetryAcceptedResponse(BaseModel):
    """Response for POST /api/chat/messages/{messageId}/retry."""

    model_config = ConfigDict(extra="forbid")

    message_id: str
    status: RetryStatus = "pending"
    stream_url: str = Field(
        description="Relative URL to the SSE reply stream endpoint.",
    )


class ErrorResponse(BaseModel):
    """Standard error envelope."""

    model_config = ConfigDict(extra="forbid")

    error: ErrorObject


class ReplyStartedEvent(BaseModel):
    """SSE ``reply_started`` payload."""

    model_config = ConfigDict(extra="forbid")

    message_id: str
    reply_message_id: str


class ReplyChunkEvent(BaseModel):
    """SSE ``reply_chunk`` payload."""

    model_config = ConfigDict(extra="forbid")

    message_id: str
    reply_message_id: str
    delta: str


class ReplyCompletedEvent(BaseModel):
    """SSE ``reply_completed`` payload."""

    model_config = ConfigDict(extra="forbid")

    message_id: str
    reply_message_id: str
    content: str


class ReplyFailedEvent(BaseModel):
    """SSE ``reply_failed`` payload."""

    model_config = ConfigDict(extra="forbid")

    message_id: str
    reply_message_id: str
    error: ErrorObject


class EvaluationUnavailableEvent(BaseModel):
    """SSE ``evaluation_unavailable`` informational payload (DECISIONS #5).

    Non-blocking notice when emotional assessment failed; chat reply continues.
    ``message`` is user-facing Russian text only (no secrets / provider errors).
    """

    model_config = ConfigDict(extra="forbid")

    message: str
    reason_code: str | None = Field(
        default=None,
        description="Optional machine token (e.g. timeout, http_error).",
    )


**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7 && sed -n '1,220p' backend/app/schemas/style.py"
}
```

"""Pydantic schemas for style profile, feedback, requests, and history APIs."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

FeedbackValue = Literal["up", "down"]
StyleTrigger = Literal[
    "feedback_positive",
    "feedback_negative",
    "explicit_request",
    "reset",
    "system_rule",
]
StyleParameterName = Literal[
    "initiative",
    "verbosity",
    "formality",
    "humor",
    "topic_focus",
]


class StyleParameter(BaseModel):
    """Current value and corridor metadata for one style parameter."""

    model_config = ConfigDict(extra="forbid")

    value: float = Field(description="Current effective parameter value.")
    min: float = Field(description="Minimum allowed value (corridor lower bound).")
    max: float = Field(description="Maximum allowed value (corridor upper bound).")
    default: float = Field(description="Default value restored by reset.")


class StyleProfile(BaseModel):
    """Current style profile with bounded parameters and adaptation overrides."""

    model_config = ConfigDict(extra="forbid")

    character_id: str = Field(description="Character the style profile belongs to.")
    parameters: dict[StyleParameterName, StyleParameter] = Field(
        description=(
            "Style parameters keyed by name. Each entry includes value, corridor "
            "bounds, and default."
        ),
    )
    sensitivity_overrides: dict[str, float] = Field(
        default_factory=dict,
        description=(
            "Per-axis sensitivity (s_i) overrides. Empty means profile defaults apply."
        ),
    )
    half_life_overrides: dict[str, float] = Field(
        default_factory=dict,
        description=(
            "Per-axis half-life (h_i) overrides in hours. Empty means profile "
            "defaults apply."
        ),
    )
    updated_at: datetime = Field(description="When the style profile was last updated.")


class StyleProfileResponse(BaseModel):
    """Wrapper returned by GET /api/style."""

    model_config = ConfigDict(extra="forbid")

    character_id: str = Field(description="Character the style profile belongs to.")
    parameters: dict[StyleParameterName, StyleParameter] = Field(
        description=(
            "Style parameters keyed by name. Each entry includes value, corridor "
            "bounds, and default."
        ),
    )
    sensitivity_overrides: dict[str, float] = Field(
        default_factory=dict,
        description=(
            "Per-axis sensitivity (s_i) overrides. Empty means profile defaults apply."
        ),
    )
    half_life_overrides: dict[str, float] = Field(
        default_factory=dict,
        description=(
            "Per-axis half-life (h_i) overrides in hours. Empty means profile "
            "defaults apply."
        ),
    )
    updated_at: datetime = Field(description="When the style profile was last updated.")


class StyleChangeEvent(BaseModel):
    """Auditable history entry for a style adaptation change."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(description="Style change event identifier (UUID).")
    created_at: datetime = Field(description="When the change event was recorded.")
    trigger: StyleTrigger = Field(description="What caused the style change.")
    reason: str = Field(description="Human-readable reason for the change.")
    message_id: str | None = Field(
        default=None,
        description="Target character message ID for feedback-triggered changes.",
    )
    parameter: str = Field(
        description=(
            "Affected parameter name (e.g. humor, verbosity) or a synthetic key "
            "such as s_i.* / h_i.* / * for reset."
        ),
    )
    old_value: float | int | str | None = Field(
        default=None,
        description="Previous value before the change, when available.",
    )
    new_value: float | int | str | None = Field(
        default=None,
        description="New value after the change, when available.",
    )
    applied: bool = Field(
        description=(
            "Whether the change was actually applied (false for no-op/blocked)."
        ),
    )


class StyleHistoryResponse(BaseModel):
    """Wrapper returned by GET /api/style/history (newest first)."""

    model_config = ConfigDict(extra="forbid")

    items: list[StyleChangeEvent] = Field(
        description="Style change events ordered newest first.",
    )
    total: int = Field(ge=0, description="Total number of matching history events.")


class StyleFeedbackRequest(BaseModel):
    """Request body for POST /api/style/feedback."""

    model_config = ConfigDict(extra="forbid")

    message_id: str = Field(description="Character message receiving feedback.")
    value: FeedbackValue = Field(description="Feedback value: 'up' or 'down'.")


class StyleAppliedChange(BaseModel):
    """One applied (or attempted) parameter change returned by style mutations."""

    model_config = ConfigDict(extra="forbid")

    parameter: str = Field(description="Name of the affected style parameter.")
    old_value: float | int | str | None = Field(
        default=None,
        description="Previous parameter value.",
    )
    new_value: float | int | str | None = Field(
        default=None,
        description="New parameter value after the change.",
    )
    reason: str = Field(description="Human-readable reason for this change.")


class StyleFeedbackResponse(BaseModel):
    """Response returned by POST /api/style/feedback."""

    model_config = ConfigDict(extra="forbid")

    accepted: bool = Field(description="Whether the feedback was accepted.")
    message_id: str = Field(description="Character message that received feedback.")
    value: FeedbackValue = Field(description="Feedback value that was recorded.")
    applied_changes: list[StyleAppliedChange] = Field(
        description="Parameter changes applied as a result of the feedback.",
    )
    profile: StyleProfileResponse = Field(
        description="Current style profile after applying feedback.",
    )


class StyleRequestRequest(BaseModel):
    """Request body for POST /api/style/requests."""

    model_config = ConfigDict(extra="forbid")

    text: str = Field(
        min_length=1,
        description="Explicit natural-language style request from the user.",
    )


class StyleRequestResponse(BaseModel):
    """Response returned by POST /api/style/requests."""

    model_config = ConfigDict(extra="forbid")

    accepted: bool = Field(description="Whether the request was accepted.")
    request_text: str = Field(description="Original explicit style request text.")
    applied_changes: list[StyleAppliedChange] = Field(
        description=(
            "Parameter changes applied for the request. Empty when no supported "
            "change was applicable."
        ),
    )
    profile: StyleProfileResponse = Field(
        description="Current style profile after processing the request.",
    )


class StyleResetEvent(BaseModel):
    """Summary of the reset event returned by POST /api/style/reset."""

    model_config = ConfigDict(extra="forbid")

    trigger: Literal["reset"] = Field(
        default="reset",
        description="Reset trigger marker.",
    )
    reason: str = Field(description="Human-readable reason for the reset.")
    applied: bool = Field(description="Whether the reset was applied.")


---

## Assistant

_Thinking:_

**Building the plan**

I have most of the pieces for the plan, but there are a few gaps. I still need to figure out the settings backend, including the model, schema, API, and service. The frontend UI is also missing. For the character panel, I need to check if the character profile endpoint exists, and I know the mood and journal endpoints are needed. Also, the current chat message schema only includes user and character roles, but it should support news cards too. I need to make sure the plan stays actionable and within scope.**Making the plan concrete**

I need to be pragmatic about this. First, I should finish reading the plan template, especially the constitution check section, since I only saw part of it. Then, I need to generate the necessary documents like research.md, data-model.md, contracts/, and quickstart.md. Given the time and budget, I'll focus on writing the plan and Phase 0/1 artifacts directly, using the design and structure info the user mentioned. The plan must reflect those details, so I'll make sure to follow the template and structure closely.**Building the plan**

I have most of the pieces for the plan, but there are a few gaps. I still need to figure out the settings backend, including the model, schema, API, and service. The frontend UI is also missing. For the character panel, I need to check if the character profile endpoint exists, and I know the mood and journal endpoints are needed. Also, the current chat message schema only includes user and character roles, but it should support news cards too. I need to make sure the plan stays actionable and within scope.**Making the plan concrete**

I need to be pragmatic about this. First, I should finish reading the plan template, especially the constitution check section, since I only saw part of it. Then, I need to generate the necessary documents like research.md, data-model.md, contracts/, and quickstart.md. Given the time and budget, I'll focus on writing the plan and Phase 0/1 artifacts directly, using the design and structure info the user mentioned. The plan must reflect those details, so I'll make sure to follow the template and structure closely.

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7 && sed -n '260,360p' specs/006-web-interface/plan.md"
}
```

(no output)

---

## Assistant

_Thinking:_

**Planning the research phase**

Alright, I need to make some decisions for the research phase (Phase 0). I’ll embed them into the plan. First, I’m thinking of using Vue 3, TypeScript, Vite, and plain CSS tokens — no new UI framework. Pinia is recommended in the structure, but it’s not being used right now. Adding it could make sense for this UI scope, but I’ll need to justify it minimally. Alternatively, I could go with the composables/stores pattern as suggested in the structure.**Aligning with design and backend**

Okay, STRUCTURE mentions Pinia and stores, so I’ll need to align with that. The design direction is "Дневник," and I must use the tokens.css/fonts/layout rules from the design folder. But the current frontend uses "Фонарь" tokens, so I’ll need to replace or align those with the design handoff tokens.

The backend is missing a settings API, which is planned in STRUCTURE. I’ll need to add minimal backend settings endpoints, but keep secrets out of the DB and client responses. I also need to figure out how to represent "configured/not configured" without storing secrets in the DB.

For managing RSS news sources, the backend already has a CRUD system, so the UI can use that. For the LLM provider settings, I’ll store non-secret config in the DB and keep API keys in the environment.

The news cards in chat need to be addressed. The current message model doesn’t support a `news_card` type, but the spec requires it. I’ll need to decide whether to extend the chat schema or use a UI composition approach.

Fictional stories should be visually separated from news. They exist as StoryEvent, and I need to decide how to display them in chat.

The backend already has style feedback and mood journal/panel, so the UI just needs to call those endpoints.**Starting with research**

Alright, I need to produce some real artifacts. I’ll start with research.md since it’s the most important for resolving any unknowns. After that, I’ll move on to data-model.md, contracts, quickstart, and then plan.md. 

I’ll focus on writing research.md first to get a solid foundation before tackling the other documents. This should help clarify things and guide the rest of the work. Let’s get started!**Planning the research phase**

Alright, I need to make some decisions for the research phase (Phase 0). I’ll embed them into the plan. First, I’m thinking of using Vue 3, TypeScript, Vite, and plain CSS tokens — no new UI framework. Pinia is recommended in the structure, but it’s not being used right now. Adding it could make sense for this UI scope, but I’ll need to justify it minimally. Alternatively, I could go with the composables/stores pattern as suggested in the structure.**Aligning with design and backend**

Okay, STRUCTURE mentions Pinia and stores, so I’ll need to align with that. The design direction is "Дневник," and I must use the tokens.css/fonts/layout rules from the design folder. But the current frontend uses "Фонарь" tokens, so I’ll need to replace or align those with the design handoff tokens.

The backend is missing a settings API, which is planned in STRUCTURE. I’ll need to add minimal backend settings endpoints, but keep secrets out of the DB and client responses. I also need to figure out how to represent "configured/not configured" without storing secrets in the DB.

For managing RSS news sources, the backend already has a CRUD system, so the UI can use that. For the LLM provider settings, I’ll store non-secret config in the DB and keep API keys in the environment.

The news cards in chat need to be addressed. The current message model doesn’t support a `news_card` type, but the spec requires it. I’ll need to decide whether to extend the chat schema or use a UI composition approach.

Fictional stories should be visually separated from news. They exist as StoryEvent, and I need to decide how to display them in chat.

The backend already has style feedback and mood journal/panel, so the UI just needs to call those endpoints.**Starting with research**

Alright, I need to produce some real artifacts. I’ll start with research.md since it’s the most important for resolving any unknowns. After that, I’ll move on to data-model.md, contracts, quickstart, and then plan.md. 

I’ll focus on writing research.md first to get a solid foundation before tackling the other documents. This should help clarify things and guide the rest of the work. Let’s get started!

**Tool: shell**

**Input:**
```json
{
  "command": "cat > /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7/specs/006-web-interface/research.md << 'MD'\n# Phase 0 Research: Web Interface\n\n## Decision 1: Align the frontend with the chosen \"Дневник\" design handoff\n\n- **Decision**: Use `design/tokens.css` as the source of visual tokens and follow `design/STYLEGUIDE.md` / `design/mockups/` for layout, component states, typography, and Russian UI copy. Replace the current placeholder \"Фонарь\" shell branding/tokens with the \"Дневник\" direction (Lora/Golos Text/IBM Plex Mono, paper/ink palette, diary layout) while keeping the Vue 3 + TypeScript + Vite stack.\n- **Rationale**: The user explicitly asked to consider `design/`; `design/README.md` states \"Дневник\" is the chosen direction and the handoff is the contract. Constitution source priority puts `design/` above `AGENTS.md` for visual guidance but below `ТЗ.md`/`STRUCTURE.md` on conflicts.\n- **Alternatives considered**:\n  - Keep current \"Фонарь\" UI: rejected because it conflicts with the selected design handoff.\n  - Introduce a UI component library: rejected as unnecessary; plain Vue components + CSS variables match the stack and the handoff.\n\n## Decision 2: Frontend state management with Pinia stores\n\n- **Decision**: Add `pinia` and use stores for `chat`, `mood`, `memory`, `news`, `style`, and `settings` as outlined by `STRUCTURE.md`.\n- **Rationale**: The UI spans multiple tabs/panels that share loaded data and refresh triggers (chat feedback affects style, retry affects chat, settings affect news/evaluator status). Pinia is already recommended in `STRUCTURE.md` and keeps state explicit/testable.\n- **Alternatives considered**:\n  - Ad-hoc component-local state only: rejected for cross-tab synchronization and duplication risk.\n  - Vuex/custom event bus: rejected; Pinia is the recommended modern Vue store.\n\n## Decision 3: Reuse existing backend APIs; add only the missing settings API\n\n- **Decision**: Reuse existing endpoints for chat (`/api/chat/*`), mood (`/api/mood*`), memory (`/api/memory*`), news (`/api/news*`), stories (`/api/stories*`), and style (`/api/style*`). Add a minimal settings backend (`model/schema/service/api`) for non-secret configuration and provider/source status, because settings UI is required by feature 006/TZ §10 but no settings API exists in code.\n- **Rationale**: Spec FR-024 requires using existing capabilities from features 001-005. Settings are the only missing capability needed by the UI. Adding a narrow settings API avoids leaking secrets while enabling the Settings tab.\n- **Alternatives considered**:\n  - Store settings only in browser localStorage: rejected because secrets/config would enter client-delivered content and would not align with backend-owned config.\n  - Add full provider-connection runtime switching in this feature: deferred where not already supported; UI will expose configured status and editable non-secret fields, with secret replacement via write-only input.\n\n## Decision 4: Secret handling uses write-only replacement and configured-status only (clarification A)\n\n- **Decision**: Stored secret values (LLM API key, evaluator API key/tokens) are never returned by API responses, never rendered in settings fields, and never logged. Backend settings responses expose `configured: boolean` / source metadata only. UI shows \"configured/not configured\" and accepts a new secret through a write-only input; a show/hide control affects only the newly typed value before submit.\n- **Rationale**: Resolves spec clarification (FR-020/SC-006) and complies with TZ §9/§10 and constitution Principle IV.\n- **Alternatives considered**:\n  - Masked read-back (rejected by clarification): would expose secret in delivered content.\n  - No show/hide while typing: secure but unnecessary usability loss.\n\n## Decision 5: Secret storage boundary for MVP\n\n- **Decision**: Non-secret settings (selected provider kind, display name, base URL/model identifiers where non-secret, RSS sources, evaluator provider kind/mapping config) are persisted in DB/settings records. Secret credential values are supplied via environment variables (`.env`) and are not stored in SQLite and not echoed back. The Settings UI can replace a secret by submitting a write-only value to a dedicated backend endpoint that writes only to server-side env/config storage appropriate for local deployment; if runtime replacement is not supported, the endpoint returns an explicit actionable error instructing restart/update of `.env` without exposing the value.\n- **Rationale**: Meets \"keys not in client code\" and avoids DB secret persistence. The local single-user deployment means env-file based secret management is acceptable.\n- **Alternatives considered**:\n  - Persist secrets in SQLite: rejected (risk of accidental exposure/logging/backup leak).\n  - Return masked secrets: rejected by clarification/TZ.\n\n## Decision 6: Chat renders three message types using existing chat messages plus news-card composition\n\n- **Decision**: The chat timeline renders user and character messages from `/api/chat/messages`. Real news cards are rendered as a distinct `news_card` message type in the timeline. For existing backend compatibility, the UI will support `news_card` items when provided by API; backend chat schema/model will be extended to allow `type=news_card` metadata (source title/url/summary) when a news discussion card is inserted. Fictional stories are shown as character/story blocks with explicit \"Вымысел\" label and never as news cards.\n- **Rationale**: TZ §10 requires three message types in chat (user, character, news cards). STRUCTURE already anticipates `news_card` in `Message.type`. This keeps a single conversation timeline.\n- **Alternatives considered**:\n  - Render news only in News tab: rejected (does not satisfy chat message type requirement).\n  - Separate unrelated \"news panel\" inside chat: rejected (ambiguous; card-in-timeline is clearer).\n\n## Decision 7: Fictional stories are visually distinct and source-linked news is distinct\n\n- **Decision**: Story content (from `/api/stories` and any story-presenting chat block) uses a fiction badge/label (`Вымысел`) and diary styling distinct from news cards. News cards always show source name and an external link to original URL. No story item renders an external \"real source\" link as news.\n- **Rationale**: Directly satisfies FR-004/FR-016/Scenario C/D and TZ §6/§7.\n- **Alternatives considered**:\n  - Same card style with small text difference: rejected (too easy to confuse).\n\n## Decision 8: Style feedback uses existing `/api/style/feedback`; journal uses `/api/style/history`\n\n- **Decision**: 👍/👎 on character replies calls `POST /api/style/feedback` with `message_id` and `value=up|down`. The UI reflects accepted feedback state per message. The Style tab reads `/api/style` and `/api/style/history` and provides reset via `POST /api/style/reset`.\n- **Rationale**: Backend capability already exists (feature 005). This satisfies FR-005/FR-006/FR-017/FR-018.\n- **Alternatives considered**:\n  - Local-only feedback state: rejected (would not affect adaptation/persistence).\n\n## Decision 9: Error/retry and typing behavior preserve feature-001 reliability semantics\n\n- **Decision**: The UI keeps the existing SSE streaming flow (`POST /messages` -> `GET /reply/stream`, retry via `/retry` then stream). It shows \"печатает…\" during pending/streaming, shows clear error + Retry on failure, and never duplicates the original user message on retry. Partial failed content is not shown as a completed reply.\n- **Rationale**: Preserves feature 001 invariants and satisfies FR-007/FR-008/FR-009/SC-002.\n- **Alternatives considered**:\n  - Replace SSE with polling: rejected (regresses streaming UX and existing contract).\n\n## Decision 10: Responsive layout uses design breakpoints and mobile tab/sheet patterns\n\n- **Decision**: Desktop/wide layout shows chat + character panel + tabbed side content as in `design/mockups/desktop-*.png`; narrow/mobile layout uses stacked chat-first layout with bottom tabs/sheets for character/memory/news/style/settings as in `design/mockups/phone-*.png`. Primary actions remain reachable at mobile width.\n- **Rationale**: Matches design handoff and FR-022/SC-005.\n- **Alternatives considered**:\n  - Single desktop-only layout: rejected by TZ §10.\n\n## Decision 11: Validation includes frontend tests and TZ §11 manual UI run\n\n- **Decision**: Add/extend frontend unit/component tests (Vitest + Vue Test Utils) for message rendering, retry/no-dup, feedback state, tab rendering, settings secret masking behavior, and responsive-critical rendering. Keep backend pytest for any new settings/chat schema changes. Manual quickstart validates TZ §11 scenarios A-E through UI.\n- **Rationale**: Constitution Principle III requires tests/quality gates; UI feature needs deterministic checks for critical states.\n- **Alternatives considered**:\n  - Manual testing only: rejected by quality gate.\nMD\n"
}
```

(no output)

---

## Assistant

_Thinking:_

**Writing data-model.md**

Okay, I need to focus on UI feature entities and any small backend additions, like settings. The instructions say to use absolute paths for filesystem operations but project-relative paths for documentation references. Hmm, I’ll make sure to follow that carefully. I’ll start by drafting the document with the right structure, keeping it clear and concise. I’ll also double-check the paths to make sure they’re consistent with the guidelines. Let’s get started!**Writing data-model.md**

Okay, I need to focus on UI feature entities and any small backend additions, like settings. The instructions say to use absolute paths for filesystem operations but project-relative paths for documentation references. Hmm, I’ll make sure to follow that carefully. I’ll start by drafting the document with the right structure, keeping it clear and concise. I’ll also double-check the paths to make sure they’re consistent with the guidelines. Let’s get started!

**Tool: shell**

**Input:**
```json
{
  "command": "cat > /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7/specs/006-web-interface/data-model.md << 'MD'\n# Data Model: Web Interface\n\nThis feature primarily exposes existing domain data through the web UI. It adds a small settings model for non-secret configuration and clarifies UI-facing view models.\n\n## Existing entities reused (source of truth)\n\n### Conversation Message (`backend/app/models/message.py`, `backend/app/schemas/chat.py`)\n- **Fields**: `id`, `role` (`user|character`), `content`, `status` (`completed|pending|failed`), `reply_to_message_id`, `error_code`, `error_message`, `created_at`.\n- **UI use**: chat timeline user/character bubbles, typing/error states, retry target.\n- **Validation**: user message content non-empty; retry only for failed user message flow; no duplicate user message on retry.\n- **Planned extension**: support a distinct chat timeline item type for real news cards (`news_card`) with structured metadata (source name, original URL, title/summary) so chat can satisfy TZ §10 three message types. Fiction remains labeled as fiction (not news_card).\n\n### Mood State (`backend/app/models/mood.py`, `/api/mood`)\n- **Fields**: character id, six emotion axes (`joy`, `anger`, `sadness`, `fear`, `interest`, `trust`) in [0,1], `updated_at`.\n- **UI use**: character panel mood summary and emotional-background progress bars.\n\n### Mood Journal Entry (`backend/app/models/emotion_log.py`, `/api/mood/journal`)\n- **Fields**: `id`, `character_id`, `message_id?`, `source_type`, `axis`, `delta_applied`, `confidence`, `reason`, `evaluator_provider?`, `created_at`.\n- **UI use**: journal list (newest first), reason/axis/delta/confidence display.\n\n### Memory Fact (`backend/app/models/memory.py`, `/api/memory`)\n- **Fields**: `id`, `subject_type`, `subject_name`, `content`, `importance`, `source_message_id?`, `created_at`, `updated_at`, `last_seen_at`.\n- **UI use**: Memory tab list and delete action.\n\n### Story Event (`backend/app/models/story.py`, `/api/stories`)\n- **Fields**: `id`, `character_id`, `happened_at`, `gap_start_at/end_at`, `title`, `content`, `is_fiction` (true), `participants[]`, `contradiction_note?`, `mood_effect_summary?`, `created_at`.\n- **UI use**: fiction-labeled story/timeline display; must never be rendered as real news.\n\n### News Source / News Item (`backend/app/models/news.py`, `/api/news`)\n- **NewsSource fields**: `id`, `character_id`, `name`, `feed_url`, `scope`, `enabled`, status timestamps/errors.\n- **NewsItem fields**: `id`, `source_id`, `title`, `summary?`, `original_url`, `published_at?`, `fetched_at`.\n- **UI use**: News tab list, refresh, source management; chat news cards link to `original_url`.\n\n### Style Profile / Style Change Event (`backend/app/models/style.py`, `/api/style`)\n- **StyleProfile fields**: parameter values + corridor min/max/default for `initiative`, `verbosity`, `formality`, `humor`, `topic_focus`; sensitivity/half-life overrides; `updated_at`.\n- **StyleChangeEvent fields**: `id`, `created_at`, `trigger`, `reason`, `message_id?`, `parameter`, `old_value`, `new_value`, `applied`.\n- **UI use**: Style tab current values, \"what changed and why\" history, reset action; chat feedback controls.\n\n## New/extended backend entity (settings)\n\n### App Settings (non-secret) (`backend/app/models/settings.py` - planned)\n- **Purpose**: Persist editable non-secret UI settings.\n- **Fields**:\n  - `id` (single default row)\n  - `llm_provider_kind` (string/enum, e.g. `openai_compatible`)\n  - `llm_base_url` (string, optional/non-secret)\n  - `llm_model` (string)\n  - `evaluator_provider_kind` (string/enum: `jev|http_json|openai_compatible|rule_based|neutral` or configured subset)\n  - `evaluator_display_name` (string)\n  - `evaluator_config` (JSON, non-secret: mapping/request template without secrets)\n  - `updated_at`\n- **Validation**:\n  - No secret fields stored (no API keys/tokens/passwords).\n  - Unknown provider kinds rejected with actionable validation error.\n  - URLs validated as HTTP(S) where applicable.\n- **State**: single-row config (upsert semantics).\n\n### Secret Credential Status (derived, not persisted as secret)\n- **Purpose**: Safe UI status for secrets managed outside client.\n- **Fields (API response only)**:\n  - `llm_api_key_configured: boolean`\n  - `evaluator_api_key_configured: boolean` (or per-provider slots as needed)\n  - `secrets_storage_mode` (e.g. `env_write_only`) for UI/help text\n- **Rule**: never include secret value, masked value, or hash reversible by client.\n\n## Frontend view models\n\n### ChatTimelineItem\n- **Fields**: `kind` (`user|character|news_card|story`), `id`, `created_at`, `status`, `content/title/summary`, `source_name?`, `source_url?`, `is_fiction`, `feedback?`, `error?`.\n- **State transitions**:\n  - user message: `draft(local)` -> `completed(saved)` \n  - character reply: `pending/typing` -> `streaming` -> `completed` | `failed`\n  - failed reply: `failed` -> `pending` on retry (same user message id)\n\n### FeedbackState\n- **Fields**: `message_id`, `value` (`up|down`), `pending`, `error?`.\n- **Rule**: one visible selected state per character message after successful submission.\n\n### SettingsFormState\n- **Fields**: non-secret editable settings + write-only secret inputs (`llmApiKeyInput`, `evaluatorApiKeyInput`) + configured statuses.\n- **Rule**: secret inputs start empty on load; after save success clear inputs and refresh configured status only.\n\n## Relationships\n\n- A Character has one current MoodState, many MoodJournal entries, many MemoryFacts, many StoryEvents, many NewsSources, many NewsItems (through sources), one StyleProfile, many StyleChangeEvents, and one App Settings record (global/default).\n- Conversation Messages belong to the default conversation and may reference a reply target (`reply_to_message_id`).\n- Style feedback references a character message (`message_id`).\n- News cards reference a NewsItem/source URL; stories reference StoryEvent and are fiction-labeled.\nMD\n"
}
```

(no output)

---

## Assistant

_Thinking:_

**Creating contracts**

I need to create contracts for the web app, focusing on the HTTP endpoints used by the UI and the planned settings extension. I'll put them in the `contracts/` directory.

I want to keep them practical, so I’m thinking of creating a single file, `contracts/ui-api.md`, but I could split them if needed. The directory structure requires `/contracts/`, so I’ll stick to that.

I’ll make sure the contract file is clear and well-organized.**Creating contracts**

I need to create contracts for the web app, focusing on the HTTP endpoints used by the UI and the planned settings extension. I'll put them in the `contracts/` directory.

I want to keep them practical, so I’m thinking of creating a single file, `contracts/ui-api.md`, but I could split them if needed. The directory structure requires `/contracts/`, so I’ll stick to that.

I’ll make sure the contract file is clear and well-organized.

**Tool: shell**

**Input:**
```json
{
  "command": "mkdir -p /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7/specs/006-web-interface/contracts && cat > /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7/specs/006-web-interface/contracts/ui-api.md << 'MD'\n# UI API Contracts (Feature 006)\n\nProject-relative references: `backend/app/api/*`, `backend/app/schemas/*`, `specs/006-web-interface/data-model.md`.\n\n## General\n\n- JSON responses use existing `ErrorResponse` envelope for errors: `{ \"error\": { \"code\": \"...\", \"message\": \"...\" } }`.\n- Secrets are never returned in any response. Settings secret fields are write-only inputs.\n- Timestamps are ISO-8601 UTC.\n\n## Chat (existing, reused)\n\n### POST `/api/chat/messages`\n- Request: `{ \"content\": \"string\" }`\n- 201: `MessageResponse` (`message.role=user`, `status=completed`)\n- 400: `invalid_message`\n\n### GET `/api/chat/messages`\n- 200: `{ \"messages\": Message[] }` chronological.\n\n### GET `/api/chat/messages/{message_id}/reply/stream` (SSE)\n- Events:\n  - `reply_started` `{ message_id, reply_message_id }`\n  - `reply_chunk` `{ message_id, reply_message_id, delta }`\n  - `reply_completed` `{ message_id, reply_message_id, content }`\n  - `reply_failed` `{ message_id, reply_message_id, error }`\n  - `evaluation_unavailable` `{ message, reason_code? }` (non-blocking)\n- Errors before stream: 404 `message_not_found`, 409 `reply_conflict`.\n\n### POST `/api/chat/messages/{message_id}/retry`\n- 202: `{ \"message_id\", \"status\": \"pending\", \"stream_url\": \"/api/chat/messages/{message_id}/reply/stream\" }`\n- 404/409/400 as existing.\n\n### Chat message extension (planned for news cards)\n- `Message.type`/timeline item may include `news_card` for real news cards in chat (TZ §10): includes `source_name`, `original_url`, `title/summary/content`, `is_fiction=false`.\n- Fictional story content is not represented as `news_card`; it is labeled fiction.\n\n## Mood (existing)\n\n### GET `/api/mood`\n- 200: `{ \"mood\": { \"character_id\", \"values\": {joy,anger,sadness,fear,interest,trust}, \"updated_at\" } }`\n\n### GET `/api/mood/journal?limit=50`\n- 200: `{ \"items\": EmotionLogEntry[] }` newest first.\n- 400: `invalid_limit`.\n\n## Memory (existing)\n\n### GET `/api/memory?limit=100`\n- 200: `{ \"items\": MemoryFact[] }`\n\n### DELETE `/api/memory/{fact_id}`\n- 204 no content.\n- 404 `memory_fact_not_found`.\n\n## News (existing)\n\n### GET `/api/news?limit=20`\n- 200: `{ \"items\": NewsItem[] }` (real news only, each has `original_url`).\n\n### POST `/api/news/refresh`\n- Body optional: `{ \"source_id\"?: string }`\n- 200: refresh status (per-source statuses/errors; no secrets).\n\n### GET/POST/PATCH/DELETE `/api/news/sources...`\n- Existing source management used by Settings/News UI.\n- DELETE returns 204.\n\n## Stories (existing)\n\n### GET `/api/stories?limit=50`\n- 200: `{ \"items\": StoryEvent[] }` where `is_fiction=true`.\n\n### POST `/api/stories/generate`\n- 200: generation result (created/skipped/items). UI may trigger on session resume when needed.\n\n## Style (existing)\n\n### GET `/api/style`\n- 200: style profile with parameter values/min/max/default and override maps.\n\n### GET `/api/style/history?limit=50&offset=0`\n- 200: `{ \"items\": StyleChangeEvent[], \"total\": number }`.\n\n### POST `/api/style/feedback`\n- Request: `{ \"message_id\": \"string\", \"value\": \"up\"|\"down\" }`\n- 200: `{ accepted, message_id, value, applied_changes[], profile }`\n- 404 `message_not_found`; 422 `invalid_feedback_value`.\n\n### POST `/api/style/requests`\n- Request: `{ \"text\": \"string\" }`\n- 200: applied/no-op result (used when explicit style request is entered).\n\n### POST `/api/style/reset`\n- 200: reset result and defaulted profile.\n\n## Settings (planned addition)\n\n### GET `/api/settings`\n- 200:\n```json\n{\n  \"llm\": {\n    \"provider_kind\": \"openai_compatible\",\n    \"base_url\": \"https://...\",\n    \"model\": \"...\",\n    \"api_key_configured\": true\n  },\n  \"evaluator\": {\n    \"provider_kind\": \"jev\",\n    \"display_name\": \"Jev\",\n    \"enabled\": true,\n    \"api_key_configured\": false\n  },\n  \"ui\": {\n    \"secrets_write_only\": true\n  },\n  \"updated_at\": \"2026-12-11T00:00:00Z\"\n}\n```\n- No secret values.\n\n### PUT `/api/settings`\n- Request (non-secret fields + optional write-only secret replacement):\n```json\n{\n  \"llm\": {\n    \"provider_kind\": \"openai_compatible\",\n    \"base_url\": \"https://...\",\n    \"model\": \"...\",\n    \"api_key\": \"write-only-optional\"\n  },\n  \"evaluator\": {\n    \"provider_kind\": \"http_json\",\n    \"display_name\": \"My evaluator\",\n    \"enabled\": true,\n    \"api_key\": \"write-only-optional\"\n  }\n}\n```\n- Rules:\n  - `api_key` fields are optional; when omitted/null/empty string, stored secret is unchanged.\n  - When provided, value is accepted for server-side secret configuration and never returned.\n  - Response is same shape as GET (configured booleans only).\n- 422 validation error for invalid non-secret fields.\n\n### POST `/api/settings/evaluator/test` (optional, if evaluator config UI supports it)\n- Runs a safe evaluator test using server-side config.\n- Response includes normalized result status/confidence/deltas and user-safe error; never includes raw secret or secret-bearing headers.\nMD\n"
}
```

(no output)

---

## Assistant

_Thinking:_

**Writing quickstart guide**

Okay, I need to write a quickstart guide, but it should focus on validation, not implementation. I’ll make sure to include the TZ §11 scenarios passing through the UI and mention the design and structure. It should be practical, so I’ll keep it straightforward. Also, I need to add setup commands for each stack. Alright, time to get started on this! I’ll make sure it’s clear and easy to follow.**Writing quickstart guide**

Okay, I need to write a quickstart guide, but it should focus on validation, not implementation. I’ll make sure to include the TZ §11 scenarios passing through the UI and mention the design and structure. It should be practical, so I’ll keep it straightforward. Also, I need to add setup commands for each stack. Alright, time to get started on this! I’ll make sure it’s clear and easy to follow.

**Tool: shell**

**Input:**
```json
{
  "command": "cat > /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7/specs/006-web-interface/quickstart.md << 'MD'\n# Quickstart Validation: Web Interface (Feature 006)\n\nThis guide validates the web UI end-to-end against `specs/006-web-interface/spec.md`, using the \"Дневник\" design handoff (`design/README.md`, `design/STYLEGUIDE.md`, `design/mockups/`) and the project structure (`STRUCTURE.md`).\n\n## Prerequisites\n\n- Python 3.14 + `uv` installed (see `DECISIONS.md` #1).\n- Node.js/npm installed.\n- `.env` created from `.env.example` with non-secret config and any required server-side secrets (API keys stay in env, never in UI code).\n- At least one working LLM configuration for chat reply generation; evaluator/RSS can be configured or mocked depending on scenario.\n\n## Run\n\nFrom repo root:\n\n```bash\ndocker compose up --build\n```\n\nOr locally:\n\n```bash\n# backend\ncd backend\nuv sync\nuv run uvicorn app.main:app --reload\n\n# frontend (new terminal)\ncd frontend\nnpm install\nnpm run dev\n```\n\nOpen the frontend URL shown by Vite (typically `http://localhost:5173`).\n\n## Automated checks\n\n```bash\ncd backend\nuv run pytest\nuv run ruff check .\nuv run ruff format . --check\nuv run mypy app\n\ncd ../frontend\nnpm run test\nnpm run build\n```\n\n## Manual UI validation (maps to TZ §11 / spec scenarios A-E)\n\n### A. Memory persists across sessions\n1. In chat, tell the character a fact about yourself (e.g. \"Меня зовут ...\").\n2. Wait for the character reply.\n3. Open **Память** tab and confirm the fact appears.\n4. Reload the page / start a new session.\n5. Ask about that fact in chat.\n6. **Expected**: character response reflects the fact; fact is still visible in Memory.\n\n### B. Mood change is visible and explained\n1. Send a message likely to affect mood (or use configured evaluator test flow).\n2. Open character panel / emotional background.\n3. Open mood journal.\n4. **Expected**: current mood/progress bars update; journal shows a new entry with time, axis/change, and reason.\n\n### C. Fictional story is consistent and marked as fiction\n1. Trigger/open a character life story (from timeline/story surface or chat context where shown).\n2. Ask about a friend/event from that story.\n3. **Expected**: story is clearly labeled **Вымысел** and visually distinct from news; details do not conflict with timeline.\n\n### D. Real news can be discussed and source opened\n1. Open **Новости** and refresh/load news.\n2. Open a news item's original source link.\n3. Discuss the same news in chat.\n4. **Expected**: item is shown as real news (not fiction), has source link, and source opens.\n\n### E. Style adaptation visible and resettable\n1. Click 👍 or 👎 on a character reply (or send explicit style request if supported).\n2. Open **Стиль общения**.\n3. Confirm changed parameter/history entry and reason.\n4. Click **Сбросить**.\n5. **Expected**: values return to defaults; UI shows reset result.\n\n## Feature 006 UI checks\n\n- Chat shows three message types: user, character, news card (with source link).\n- Fictional stories are visually separated/labeled and not shown as real news.\n- 👍/👎 visible under character replies; selected feedback state is shown after submit.\n- \"Печатает…\" indicator appears while reply is generating.\n- On reply failure: error is shown with **Повторить**; original user message remains; retry does not duplicate it.\n- Mood panel shows current mood summary and journal; emotional-background window has progress bars and can be shown/hidden.\n- Memory tab allows viewing and deleting facts.\n- News tab lists real news separately from fiction.\n- Style tab shows what changed and why and supports reset.\n- Settings allow editing LLM provider, RSS sources, evaluator provider.\n- Secret fields: show configured/not configured only; never display stored secret; newly typed secret can be masked/unmasked before save only.\n- Responsive: verify narrow mobile-width and wide desktop-width layouts; primary actions remain reachable.\n\n## Evidence to capture\n\n- Screenshots for desktop and mobile (light/dark if available) showing chat, mood/journal, memory, news, style, settings, error+retry.\n- Notes confirming TZ §11 scenarios A-E passed through UI.\nMD\n"
}
```

(no output)

---

## Assistant

_Thinking:_

**Writing plan.md**

I need to fill out the plan.md template completely, no placeholders. I’ll make sure to include constitution check gates. 

I’ll be careful with absolute paths in filesystem operations, since I’ve already used them, and remember to use relative paths in the documentation.

I’ll also include the real structure and mention design. 

Okay, I’ll write it all in one go, making sure everything is clear and well-organized.**Writing plan.md**

I need to fill out the plan.md template completely, no placeholders. I’ll make sure to include constitution check gates. 

I’ll be careful with absolute paths in filesystem operations, since I’ve already used them, and remember to use relative paths in the documentation.

I’ll also include the real structure and mention design. 

Okay, I’ll write it all in one go, making sure everything is clear and well-organized.

**Tool: shell**

**Input:**
```json
{
  "command": "cat > /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7/specs/006-web-interface/plan.md << 'MD'\n# Implementation Plan: Web Interface\n\n**Branch**: `006-web-interface` | **Date**: 2026-12-11 | **Spec**: `specs/006-web-interface/spec.md`\n**Input**: Feature specification from `specs/006-web-interface/spec.md`\n\n## Summary\n\nDeliver the full web UI for the \"Живой собеседник\" product on top of existing features 001-005: a diary-style chat with user/character/news-card message types, typing/error+retry states, 👍/👎 feedback, character mood panel + hideable emotional-background progress bars + mood journal, Memory/News/Style tabs, and Settings for LLM provider / RSS sources / evaluator provider. The plan aligns the frontend with the selected `design/` \"Дневник\" handoff (tokens, layout, components, states) and the project layout in `STRUCTURE.md`, reusing existing backend APIs and adding only a minimal non-secret settings API plus small chat/news-card contract extensions needed by TZ §10.\n\n## Technical Context\n\n**Language/Version**: Python 3.14 (backend, per `DECISIONS.md` #1) + TypeScript 5.x (frontend)  \n**Primary Dependencies**: FastAPI, Pydantic/Pydantic Settings, SQLAlchemy 2 (async) + aiosqlite, httpx/feedparser/openai SDK (existing); Vue 3, Vite, Pinia, Vue Router-less single-shell layout (tabs/panels), Vitest + Vue Test Utils  \n**Storage**: Single SQLite file (`backend` DB) for existing domain data and non-secret app settings; secrets remain in `.env`/env only (never DB, never client response)  \n**Testing**: `uv run pytest` (backend unit/integration), `uv run ruff check .`, `uv run ruff format . --check`, `uv run mypy app`; frontend `npm run test` (Vitest) and `npm run build`  \n**Target Platform**: Local web app (Linux/dev + Docker Compose), responsive browser UI for narrow mobile and wide desktop viewports  \n**Project Type**: Web application (`backend/` + `frontend/`)  \n**Performance Goals**: UI shows typing state immediately on send; chat history/tabs render within normal SPA expectations; no duplicate user messages on retry; news/mood/memory/style actions complete with visible success/error state  \n**Constraints**: TZ/STRUCTURE/design priority; no secrets in logs/client code/API responses; keys write-only in settings (configured/not configured status only); preserve feature 001 reliability semantics; use existing 001-005 capabilities as source of truth; Russian UI text; English code identifiers/docstrings  \n**Scale/Scope**: Single default character and single default conversation; local/demo scale; 6 primary UI surfaces (chat, character panel, memory, news, style, settings)\n\n## Constitution Check\n\n*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*\n\n- **I. Source Priority and Naivety (PASS)**: Plan follows `ТЗ.md` > `STRUCTURE.md` > `design/` > `AGENTS.md`. Clarification recorded in `specs/006-web-interface/spec.md` (Session 2026-12-11) for secret handling; no unresolved contradiction remains. Design placeholders (Mira/Kaliningrad etc.) are treated as mockup content only.\n- **II. Declared Stack and Replaceable Integrations (PASS)**: Keeps Python/FastAPI/Pydantic/SQLite+SQLAlchemy async/Vue3+TS+Vite/SSE/Docker stack. LLM and evaluator remain configurable behind existing abstractions; settings API exposes config/status only and does not couple dialog logic to a provider.\n- **III. Quality Gates (PASS, planned)**: Implementation must pass `uv run pytest`, `uv run ruff check .`, `uv run ruff format .` (no errors), `uv run mypy app`, and keep TZ §11 scenario passable through UI. New/changed external-integration touchpoints (settings write-only secret handling, any evaluator test endpoint, chat/news rendering paths) get tests/mocks for failure cases.\n- **IV. Secrets and Privacy Hygiene (PASS)**: API keys never returned by backend, never stored in SQLite, never rendered as stored values, never logged. Settings UI uses write-only replacement and configured/not configured status. `.env` remains secret source; `.env.example` stays secret-free.\n- **V. Code Clarity and Traceable Changes (PASS)**: English identifiers/docstrings, Russian UI text per design/TZ. Small focused changes; reuse existing modules per `STRUCTURE.md`; no gratuitous files.\n\n**Post-design re-check (Phase 1)**: PASS. Data model/contracts keep secrets out of persistence/responses, reuse existing domain APIs, and add only minimal settings extension. No constitution violation requiring Complexity Tracking.\n\n## Project Structure\n\n### Documentation (this feature)\n\n```text\nspecs/006-web-interface/\n├── plan.md\n├── research.md\n├── data-model.md\n├── quickstart.md\n├── contracts/\n│   └── ui-api.md\n└── tasks.md             # created later by /speckit.tasks\n```\n\n### Source Code (repository root)\n\n```text\nbackend/\n├── app/\n│   ├── api/\n│   │   ├── chat.py\n│   │   ├── mood.py\n│   │   ├── memory.py\n│   │   ├── news.py\n│   │   ├── stories.py\n│   │   ├── style.py\n│   │   └── settings.py          # planned: GET/PUT settings, optional evaluator test\n│   ├── models/\n│   │   ├── message.py           # extend for news_card timeline metadata if needed\n│   │   └── settings.py          # planned: non-secret app settings\n│   ├── schemas/\n│   │   ├── chat.py\n│   │   ├── mood.py\n│   │   ├── memory.py\n│   │   ├── news.py\n│   │   ├── story.py\n│   │   ├── style.py\n│   │   └── settings.py          # planned\n│   ├── services/\n│   │   ├── chat_service.py\n│   │   ├── mood_service.py\n│   │   ├── memory_service.py\n│   │   ├── news_service.py\n│   │   ├── story_service.py\n│   │   ├── style_service.py\n│   │   └── settings_service.py  # planned\n│   └── utils/\n│       └── logging.py           # secret redaction (planned/confirm)\n└── tests/\n    ├── unit/\n    │   └── test_settings_service.py      # planned\n    └── integration/\n        ├── test_settings_api.py          # planned\n        └── test_chat_news_card.py        # planned if chat contract extended\n\nfrontend/\n├── src/\n│   ├── api/\n│   │   ├── client.ts\n│   │   ├── chat.ts\n│   │   ├── mood.ts              # planned\n│   │   ├── memory.ts            # planned\n│   │   ├── news.ts              # planned\n│   │   ├── style.ts             # planned\n│   │   └── settings.ts          # planned\n│   ├── types/\n│   │   ├── chat.ts\n│   │   ├── mood.ts              # planned\n│   │   ├── memory.ts            # planned\n│   │   ├── news.ts              # planned\n│   │   ├── style.ts             # planned\n│   │   └── settings.ts          # planned\n│   ├── stores/                  # planned Pinia stores\n│   │   ├── chat.ts\n│   │   ├── mood.ts\n│   │   ├── memory.ts\n│   │   ├── news.ts\n│   │   ├── style.ts\n│   │   └── settings.ts\n│   ├── composables/\n│   │   ├── useChatStream.ts\n│   │   └── useTheme.ts          # planned\n│   ├── components/\n│   │   ├── chat/\n│   │   │   ├── ChatView.vue\n│   │   │   ├── MessageList.vue\n│   │   │   ├── MessageBubble.vue\n│   │   │   ├── NewsCard.vue\n│   │   │   ├── ChatInput.vue\n│   │   │   └── TypingIndicator.vue\n│   │   ├── character/\n│   │   │   ├── CharacterPanel.vue\n│   │   │   ├── MoodBars.vue\n│   │   │   └── EmotionJournal.vue\n│   │   ├── tabs/\n│   │   │   ├── MemoryTab.vue\n│   │   │   ├── NewsTab.vue\n│   │   │   ├── StyleTab.vue\n│   │   │   └── SettingsTab.vue\n│   │   └── common/\n│   │       ├── AppTabs.vue\n│   │       └── ErrorBanner.vue\n│   ├── styles/\n│   │   ├── tokens.css           # align with design/tokens.css\n│   │   └── base.css\n│   ├── App.vue\n│   └── main.ts\n└── tests/ or src/**/*.test.ts   # Vitest component/composable tests\n```\n\n**Structure Decision**: Web application with existing `backend/` and `frontend/` roots. The feature reuses current domain modules and adds a narrow settings backend slice plus the missing frontend UI components/stores/types needed by the spec and `design/` mockups.\n\n## Phase 0: Research (complete)\n\nSee `specs/006-web-interface/research.md` for resolved decisions:\n- align UI to `design/` \"Дневник\" handoff;\n- Pinia stores for cross-tab state;\n- reuse 001-005 APIs, add minimal settings API;\n- write-only secret replacement / configured-status only (clarification A);\n- chat news-card + fiction separation rules;\n- SSE/retry reliability preservation;\n- responsive desktop/mobile layout;\n- test/validation strategy.\n\nAll Technical Context unknowns are resolved; no remaining `NEEDS CLARIFICATION`.\n\n## Phase 1: Design & Contracts (complete)\n\n- Data model: `specs/006-web-interface/data-model.md` (reused entities, settings non-secret model, UI view models, state rules).\n- Contracts: `specs/006-web-interface/contracts/ui-api.md` (existing endpoints + planned settings endpoints + news-card chat extension rules).\n- Validation guide: `specs/006-web-interface/quickstart.md` (setup, automated checks, TZ §11 A-E UI walkthrough, feature-specific checks).\n\n## Implementation Notes (for /speckit.tasks)\n\n1. **Design alignment first**: bring `frontend/src/styles/tokens.css`/base typography/layout in line with `design/tokens.css` and `design/STYLEGUIDE.md`; use mockups as reference for desktop/mobile composition.\n2. **Backend settings slice**: add non-secret settings persistence + API; expose secret configured booleans from env/server-side state; never return secret values; add redaction/logging safety tests where applicable.\n3. **Chat contract/UI**: preserve SSE/retry semantics; support 3 message types in UI; add news-card representation without mixing fiction and real news.\n4. **Mood/memory/news/style panels**: wire existing endpoints; include loading/empty/error states and required actions (delete fact, open source, reset style, feedback).\n5. **Verification**: backend pytest/ruff/mypy; frontend vitest/build; manual TZ §11 A-E through UI.\n\n## Complexity Tracking\n\nNo constitution violations.\nMD\n"
}
```

(no output)

---

## Assistant

_Thinking:_

**Checking plan and structure**

I need to make sure the spec quality checklist still passes, and it does. The plan and artifacts are created. 

I should also confirm that the "Mandatory Post-Execution Hooks" are in place, with no extensions.yml. 

Let me quickly check the files created. The user asked about design and structure, and I’ve already considered that. 

I’ll list the generated files and ensure the contracts directory has the necessary file. 

Oh, and I’ll avoid running git commands unless absolutely necessary.**Checking plan and structure**

I need to make sure the spec quality checklist still passes, and it does. The plan and artifacts are created. 

I should also confirm that the "Mandatory Post-Execution Hooks" are in place, with no extensions.yml. 

Let me quickly check the files created. The user asked about design and structure, and I’ve already considered that. 

I’ll list the generated files and ensure the contracts directory has the necessary file. 

Oh, and I’ll avoid running git commands unless absolutely necessary.

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7 && find specs/006-web-interface -maxdepth 3 -type f | sort"
}
```

specs/006-web-interface/checklists/requirements.md
specs/006-web-interface/contracts/ui-api.md
specs/006-web-interface/data-model.md
specs/006-web-interface/plan.md
specs/006-web-interface/quickstart.md
specs/006-web-interface/research.md
specs/006-web-interface/spec.md


---

## Assistant

_Thinking:_

**Reporting progress**

Okay, all the required artifacts are in place. The instructions asked for "Phase 0: Generate research.md..." and "Phase 1: Generate data-model.md, contracts/, quickstart.md," and the command ends after Phase 1 design. I need to report the branch, IMPL_PLAN path, and generated artifacts. Also, I should mention that the constitution check passed and there are no clarifications left. I’ll make sure to report everything clearly and concisely.**Reporting progress**

Okay, all the required artifacts are in place. The instructions asked for "Phase 0: Generate research.md..." and "Phase 1: Generate data-model.md, contracts/, quickstart.md," and the command ends after Phase 1 design. I need to report the branch, IMPL_PLAN path, and generated artifacts. Also, I should mention that the constitution check passed and there are no clarifications left. I’ll make sure to report everything clearly and concisely.

**Planning complete (Phase 0 + Phase 1, no unresolved clarifications)**

- **Branch**: `006-web-interface`
- **Spec**: `specs/006-web-interface/spec.md`
- **Plan**: `specs/006-web-interface/plan.md`

**Generated artifacts**
- `specs/006-web-interface/research.md` — Phase 0 decisions (design/STRUCTURE alignment, Pinia stores, reuse 001–005 APIs + minimal settings API, write-only secret handling per clarification A, chat news-card/fiction separation, SSE retry preservation, responsive/test strategy)
- `specs/006-web-interface/data-model.md` — reused domain entities + planned non-secret settings model + UI view-model/state rules
- `specs/006-web-interface/contracts/ui-api.md` — reused API contracts and planned settings endpoints (secret-safe) + chat news-card extension notes
- `specs/006-web-interface/quickstart.md` — automated checks + manual TZ §11 (A–E) UI validation guide

**How design/structure were applied**
- Design: plan targets the selected `design/` “Дневник” handoff (`design/README.md`, `design/STYLEGUIDE.md`, `design/tokens.css`, `design/mockups/`) for tokens/layout/components/states and responsive desktop/mobile composition.
- Structure: plan follows `STRUCTURE.md` (`backend/` + `frontend/` layout), reuses existing 001–005 modules/endpoints, and scopes additions to the missing settings slice plus minimal chat/news-card UI contract support.

**Constitution check**: PASS (pre-Phase 0 and post-Phase 1). No violations; no `NEEDS CLARIFICATION` remaining. `.specify/extensions.yml` not present — no plan hooks to run.

**Next**: `/speckit.tasks` to generate `specs/006-web-interface/tasks.md`.

---

## User

## User Input

```text
разбивай задачи на волны с максимаьной параллельностью для удобства запуска субагентов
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

Context for task generation: разбивай задачи на волны с максимаьной параллельностью для удобства запуска субагентов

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

Okay, I need to run the setup-tasks.sh script first, then generate tasks.md. The user wants me to split the tasks into waves, maximizing parallelism for the subagents. I’ll need to follow the template structure from the setup-tasks output to make sure everything aligns properly. Alright, let’s get this going and see how it all comes together!**Running setup tasks**

Okay, I need to run the setup-tasks.sh script first, then generate tasks.md. The user wants me to split the tasks into waves, maximizing parallelism for the subagents. I’ll need to follow the template structure from the setup-tasks output to make sure everything aligns properly. Alright, let’s get this going and see how it all comes together!

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7 && .specify/scripts/bash/setup-tasks.sh --json"
}
```

{"FEATURE_DIR":"/home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7/specs/006-web-interface","AVAILABLE_DOCS":["research.md","data-model.md","contracts/","quickstart.md"],"TASKS_TEMPLATE":"/home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7/.specify/templates/tasks-template.md","TASKS_TEMPLATE_CONTENT":"---\n\ndescription: \"Task list template for feature implementation\"\n---\n\n# Tasks: [FEATURE NAME]\n\n**Input**: Design documents from `/specs/[###-feature-name]/`\n\n**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/\n\n**Tests**: The examples below include test tasks. Tests are OPTIONAL - only include them if explicitly requested in the feature specification.\n\n**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.\n\n## Format: `[ID] [P?] [Story] Description`\n\n- **[P]**: Can run in parallel (different files, no dependencies)\n- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)\n- Include exact file paths in descriptions\n\n## Path Conventions\n\n- **Single project**: `src/`, `tests/` at repository root\n- **Web app**: `backend/src/`, `frontend/src/`\n- **Mobile**: `api/src/`, `ios/src/` or `android/src/`\n- Paths shown below assume single project - adjust based on plan.md structure\n\n<!--\n  ============================================================================\n  IMPORTANT: The tasks below are SAMPLE TASKS for illustration purposes only.\n\n  The /speckit.tasks command MUST replace these with actual tasks based on:\n  - User stories from spec.md (with their priorities P1, P2, P3...)\n  - Feature requirements from plan.md\n  - Entities from data-model.md\n  - Endpoints from contracts/\n\n  Tasks MUST be organized by user story so each story can be:\n  - Implemented independently\n  - Tested independently\n  - Delivered as an MVP increment\n\n  DO NOT keep these sample tasks in the generated tasks.md file.\n  ============================================================================\n-->\n\n## Phase 1: Setup (Shared Infrastructure)\n\n**Purpose**: Project initialization and basic structure\n\n- [ ] T001 Create project structure per implementation plan\n- [ ] T002 Initialize [language] project with [framework] dependencies\n- [ ] T003 [P] Configure linting and formatting tools\n\n---\n\n## Phase 2: Foundational (Blocking Prerequisites)\n\n**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented\n\n**⚠️ CRITICAL**: No user story work can begin until this phase is complete\n\nExamples of foundational tasks (adjust based on your project):\n\n- [ ] T004 Setup database schema and migrations framework\n- [ ] T005 [P] Implement authentication/authorization framework\n- [ ] T006 [P] Setup API routing and middleware structure\n- [ ] T007 Create base models/entities that all stories depend on\n- [ ] T008 Configure error handling and logging infrastructure\n- [ ] T009 Setup environment configuration management\n\n**Checkpoint**: Foundation ready - user story implementation can now begin in parallel\n\n---\n\n## Phase 3: User Story 1 - [Title] (Priority: P1) 🎯 MVP\n\n**Goal**: [Brief description of what this story delivers]\n\n**Independent Test**: [How to verify this story works on its own]\n\n### Tests for User Story 1 (OPTIONAL - only if tests requested) ⚠️\n\n> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**\n\n- [ ] T010 [P] [US1] Contract test for [endpoint] in tests/contract/test_[name].py\n- [ ] T011 [P] [US1] Integration test for [user journey] in tests/integration/test_[name].py\n\n### Implementation for User Story 1\n\n- [ ] T012 [P] [US1] Create [Entity1] model in src/models/[entity1].py\n- [ ] T013 [P] [US1] Create [Entity2] model in src/models/[entity2].py\n- [ ] T014 [US1] Implement [Service] in src/services/[service].py (depends on T012, T013)\n- [ ] T015 [US1] Implement [endpoint/feature] in src/[location]/[file].py\n- [ ] T016 [US1] Add validation and error handling\n- [ ] T017 [US1] Add logging for user story 1 operations\n\n**Checkpoint**: At this point, User Story 1 should be fully functional and testable independently\n\n---\n\n## Phase 4: User Story 2 - [Title] (Priority: P2)\n\n**Goal**: [Brief description of what this story delivers]\n\n**Independent Test**: [How to verify this story works on its own]\n\n### Tests for User Story 2 (OPTIONAL - only if tests requested) ⚠️\n\n- [ ] T018 [P] [US2] Contract test for [endpoint] in tests/contract/test_[name].py\n- [ ] T019 [P] [US2] Integration test for [user journey] in tests/integration/test_[name].py\n\n### Implementation for User Story 2\n\n- [ ] T020 [P] [US2] Create [Entity] model in src/models/[entity].py\n- [ ] T021 [US2] Implement [Service] in src/services/[service].py\n- [ ] T022 [US2] Implement [endpoint/feature] in src/[location]/[file].py\n- [ ] T023 [US2] Integrate with User Story 1 components (if needed)\n\n**Checkpoint**: At this point, User Stories 1 AND 2 should both work independently\n\n---\n\n## Phase 5: User Story 3 - [Title] (Priority: P3)\n\n**Goal**: [Brief description of what this story delivers]\n\n**Independent Test**: [How to verify this story works on its own]\n\n### Tests for User Story 3 (OPTIONAL - only if tests requested) ⚠️\n\n- [ ] T024 [P] [US3] Contract test for [endpoint] in tests/contract/test_[name].py\n- [ ] T025 [P] [US3] Integration test for [user journey] in tests/integration/test_[name].py\n\n### Implementation for User Story 3\n\n- [ ] T026 [P] [US3] Create [Entity] model in src/models/[entity].py\n- [ ] T027 [US3] Implement [Service] in src/services/[service].py\n- [ ] T028 [US3] Implement [endpoint/feature] in src/[location]/[file].py\n\n**Checkpoint**: All user stories should now be independently functional\n\n---\n\n[Add more user story phases as needed, following the same pattern]\n\n---\n\n## Phase N: Polish & Cross-Cutting Concerns\n\n**Purpose**: Improvements that affect multiple user stories\n\n- [ ] TXXX [P] Documentation updates in docs/\n- [ ] TXXX Code cleanup and refactoring\n- [ ] TXXX Performance optimization across all stories\n- [ ] TXXX [P] Additional unit tests (if requested) in tests/unit/\n- [ ] TXXX Security hardening\n- [ ] TXXX Run quickstart.md validation\n\n---\n\n## Dependencies & Execution Order\n\n### Phase Dependencies\n\n- **Setup (Phase 1)**: No dependencies - can start immediately\n- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories\n- **User Stories (Phase 3+)**: All depend on Foundational phase completion\n  - User stories can then proceed in parallel (if staffed)\n  - Or sequentially in priority order (P1 → P2 → P3)\n- **Polish (Final Phase)**: Depends on all desired user stories being complete\n\n### User Story Dependencies\n\n- **User Story 1 (P1)**: Can start after Foundational (Phase 2) - No dependencies on other stories\n- **User Story 2 (P2)**: Can start after Foundational (Phase 2) - May integrate with US1 but should be independently testable\n- **User Story 3 (P3)**: Can start after Foundational (Phase 2) - May integrate with US1/US2 but should be independently testable\n\n### Within Each User Story\n\n- Tests (if included) MUST be written and FAIL before implementation\n- Models before services\n- Services before endpoints\n- Core implementation before integration\n- Story complete before moving to next priority\n\n### Parallel Opportunities\n\n- All Setup tasks marked [P] can run in parallel\n- All Foundational tasks marked [P] can run in parallel (within Phase 2)\n- Once Foundational phase completes, all user stories can start in parallel (if team capacity allows)\n- All tests for a user story marked [P] can run in parallel\n- Models within a story marked [P] can run in parallel\n- Different user stories can be worked on in parallel by different team members\n\n---\n\n## Parallel Example: User Story 1\n\n```bash\n# Launch all tests for User Story 1 together (if tests requested):\nTask: \"Contract test for [endpoint] in tests/contract/test_[name].py\"\nTask: \"Integration test for [user journey] in tests/integration/test_[name].py\"\n\n# Launch all models for User Story 1 together:\nTask: \"Create [Entity1] model in src/models/[entity1].py\"\nTask: \"Create [Entity2] model in src/models/[entity2].py\"\n```\n\n---\n\n## Implementation Strategy\n\n### MVP First (User Story 1 Only)\n\n1. Complete Phase 1: Setup\n2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)\n3. Complete Phase 3: User Story 1\n4. **STOP and VALIDATE**: Test User Story 1 independently\n5. Deploy/demo if ready\n\n### Incremental Delivery\n\n1. Complete Setup + Foundational → Foundation ready\n2. Add User Story 1 → Test independently → Deploy/Demo (MVP!)\n3. Add User Story 2 → Test independently → Deploy/Demo\n4. Add User Story 3 → Test independently → Deploy/Demo\n5. Each story adds value without breaking previous stories\n\n### Parallel Team Strategy\n\nWith multiple developers:\n\n1. Team completes Setup + Foundational together\n2. Once Foundational is done:\n   - Developer A: User Story 1\n   - Developer B: User Story 2\n   - Developer C: User Story 3\n3. Stories complete and integrate independently\n\n---\n\n## Notes\n\n- [P] tasks = different files, no dependencies\n- [Story] label maps task to specific user story for traceability\n- Each user story should be independently completable and testable\n- Verify tests fail before implementing\n- Commit after each task or logical group\n- Stop at any checkpoint to validate story independently\n- Avoid: vague tasks, same file conflicts, cross-story dependencies that break independence\n"}


---

## Assistant

_Thinking:_

**Structuring tasks for parallelism**

Okay, the user wants tasks split into waves with maximum parallelism for subagents. I’ll need to organize tasks by waves within phases, but still keep the required format intact. 

I’ll need to be careful about parallelism—tasks that touch different files can run in parallel, but tasks that touch the same file should not. 

Hmm, should I include tests? The spec doesn’t explicitly ask for TDD, but it does say that changes involving external integrations must include tests for failure scenarios. I’ll think about that.**Planning tasks and waves**

Okay, the plan mentions quality gates with pytest, ruff, and mypy, and tests are required. I’ll include targeted test tasks, but not overdo it, since they’re justified by the plan.

I’ll organize tasks by user stories (P1-P4) and map out the "waves" request by adding "Wave X" subsections inside phases. That fits well.

For Phase 1, I’ll focus on setup tasks like design tokens and base structure. Phase 2 will be more foundational, with API client and backend settings. I’ll make sure to maximize parallelism for subagents.

I’ll keep tasks concrete with file paths and ensure each task is specific enough for an LLM to handle. I’ll also include the "news_card in chat" contract extension, as it touches both backend and frontend.

Time to write tasks.md! I’ll keep it comprehensive but concise. I’ll probably use cat heredoc for this.**Structuring tasks for parallelism**

Okay, the user wants tasks split into waves with maximum parallelism for subagents. I’ll need to organize tasks by waves within phases, but still keep the required format intact. 

I’ll need to be careful about parallelism—tasks that touch different files can run in parallel, but tasks that touch the same file should not. 

Hmm, should I include tests? The spec doesn’t explicitly ask for TDD, but it does say that changes involving external integrations must include tests for failure scenarios. I’ll think about that.**Planning tasks and waves**

Okay, the plan mentions quality gates with pytest, ruff, and mypy, and tests are required. I’ll include targeted test tasks, but not overdo it, since they’re justified by the plan.

I’ll organize tasks by user stories (P1-P4) and map out the "waves" request by adding "Wave X" subsections inside phases. That fits well.

For Phase 1, I’ll focus on setup tasks like design tokens and base structure. Phase 2 will be more foundational, with API client and backend settings. I’ll make sure to maximize parallelism for subagents.

I’ll keep tasks concrete with file paths and ensure each task is specific enough for an LLM to handle. I’ll also include the "news_card in chat" contract extension, as it touches both backend and frontend.

Time to write tasks.md! I’ll keep it comprehensive but concise. I’ll probably use cat heredoc for this.

**Tool: shell**

**Input:**
```json
{
  "command": "cat > /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7/specs/006-web-interface/tasks.md << 'MD'\n---\n\ndescription: \"Task list for Web Interface feature implementation\"\n---\n\n# Tasks: Web Interface\n\n**Input**: Design documents from `specs/006-web-interface/`\n**Prerequisites**: `specs/006-web-interface/plan.md` (required), `specs/006-web-interface/spec.md` (required), `specs/006-web-interface/research.md`, `specs/006-web-interface/data-model.md`, `specs/006-web-interface/contracts/ui-api.md`, `specs/006-web-interface/quickstart.md`\n\n**Tests**: Included where required by constitution/plan (failure-path coverage for changed external-integration touchpoints and UI regression checks for critical flows).\n\n**Organization**: Tasks are grouped by user story. Within each phase, work is split into **waves** with maximum parallelism for subagent runs: tasks in the same wave touch different files and can run in parallel; the next wave starts after the previous wave completes.\n\n## Format: `[ID] [P?] [Story] Description`\n\n- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)\n- **[Story]**: User story label (`[US1]`..`[US4]`) for story-phase tasks only\n- Every task includes exact file path(s)\n\n## Path Conventions\n\n- Backend: `backend/app/`, `backend/tests/`\n- Frontend: `frontend/src/`\n- Design reference (read-only): `design/STYLEGUIDE.md`, `design/tokens.css`, `design/mockups/`\n- Feature docs: `specs/006-web-interface/`\n\n---\n\n## Phase 1: Setup (Shared Infrastructure)\n\n**Purpose**: Align frontend tooling/styles with the \"Дневник\" design handoff and prepare test scaffolding.\n\n### Wave 1.1 (parallel)\n\n- [ ] T001 [P] Add Pinia dependency and Vue test tooling (vitest, @vue/test-utils, jsdom) in `frontend/package.json` and update `frontend/package-lock.json`\n- [ ] T002 [P] Replace placeholder theme tokens with \"Дневник\" design tokens from `design/tokens.css` in `frontend/src/styles/tokens.css` (preserve `data-theme` light/dark and `prefers-color-scheme` behavior)\n- [ ] T003 [P] Create Vitest config for Vue components in `frontend/vite.config.ts` and add test script/setup in `frontend/package.json` and `frontend/src/test/setup.ts`\n\n### Wave 1.2 (parallel, after 1.1)\n\n- [ ] T004 [P] Rework global base styles/typography for \"Дневник\" (Lora headings, Golos Text body, IBM Plex Mono meta, focus-visible, reduced-motion) in `frontend/src/styles/base.css` and `frontend/index.html`\n- [ ] T005 [P] Add frontend API error/type helpers shared by all tabs (ErrorResponse parsing, safe message fallback, no secret logging) in `frontend/src/api/client.ts` and `frontend/src/types/api.ts`\n- [ ] T006 [P] Initialize Pinia app bootstrap in `frontend/src/main.ts` and create store barrel/index in `frontend/src/stores/index.ts`\n\n**Checkpoint**: Frontend builds with Pinia/test setup and \"Дневник\" base styling.\n\n---\n\n## Phase 2: Foundational (Blocking Prerequisites)\n\n**Purpose**: Shared backend/frontend contracts and app shell that ALL user stories depend on.\n\n**⚠️ CRITICAL**: No user story work starts until this phase is complete.\n\n### Wave 2.1 — Backend settings + chat-contract foundation (parallel)\n\n- [ ] T007 [P] Create non-secret settings ORM model in `backend/app/models/settings.py` (single-row config: `id`, `llm_provider_kind`, `llm_base_url` nullable, `llm_model`, `evaluator_provider_kind`, `evaluator_display_name`, `evaluator_config` JSON non-secret, `updated_at`; no API key/token/password fields)\n- [ ] T008 [P] Create settings Pydantic schemas in `backend/app/schemas/settings.py` (GET/PUT shapes with `api_key_configured` booleans, write-only optional `api_key` inputs that are never returned, validation for provider kind and HTTP(S) URLs)\n- [ ] T009 [P] Extend chat schema/model for chat timeline card support in `backend/app/schemas/chat.py` and `backend/app/models/message.py` (support distinct news-card timeline item fields/metadata: `source_name`, `original_url`, `title/summary`, `is_fiction=false`; keep user/character SSE reply contract backward compatible)\n- [ ] T010 [P] Add frontend domain types for mood/memory/news/style/settings in `frontend/src/types/mood.ts`, `frontend/src/types/memory.ts`, `frontend/src/types/news.ts`, `frontend/src/types/style.ts`, and `frontend/src/types/settings.ts` (mirror `specs/006-web-interface/contracts/ui-api.md`; secret fields are write-only input names only)\n\n### Wave 2.2 — Backend services/API wiring (parallel after 2.1)\n\n- [ ] T011 [P] Implement settings service in `backend/app/services/settings_service.py` (read/update non-secret settings, report `api_key_configured` from env/server-side state, accept write-only secret replacement without persisting/echoing value, clear/ignore empty secret input)\n- [ ] T012 [P] Extend chat service for news-card timeline items in `backend/app/services/chat_service.py` (persist/list news-card message type safely; never represent fictional story as `news_card`; preserve retry/no-duplicate semantics)\n- [ ] T013 [P] Add settings API router in `backend/app/api/settings.py` (GET `/api/settings`, PUT `/api/settings` per `specs/006-web-interface/contracts/ui-api.md`; return configured booleans only; no secrets in response/logs)\n\n### Wave 2.3 — Backend integration + app registration (sequential where same files)\n\n- [ ] T014 Register settings model/router/dependency wiring in `backend/app/models/__init__.py`, `backend/app/dependencies.py`, and `backend/app/main.py`\n- [ ] T015 [P] Add backend integration tests for settings secret-safety contract in `backend/tests/integration/test_settings_api.py` (GET/PUT never return secret, write-only replacement keeps/updates configured status, invalid URL/provider returns validation error)\n- [ ] T016 [P] Add backend integration test for chat news-card contract extension in `backend/tests/integration/test_chat_news_card.py` (news card listed as distinct type with source URL; user/character retry flow unchanged)\n\n### Wave 2.4 — Frontend shared shell/stores (parallel)\n\n- [ ] T017 [P] Create API modules for existing backends in `frontend/src/api/mood.ts`, `frontend/src/api/memory.ts`, `frontend/src/api/news.ts`, `frontend/src/api/style.ts`, and `frontend/src/api/settings.ts` (use `frontend/src/api/client.ts`; no secret read-back)\n- [ ] T018 [P] Create Pinia stores skeletons with loading/empty/error state in `frontend/src/stores/chat.ts`, `frontend/src/stores/mood.ts`, `frontend/src/stores/memory.ts`, `frontend/src/stores/news.ts`, `frontend/src/stores/style.ts`, and `frontend/src/stores/settings.ts`\n- [ ] T019 [P] Build \"Дневник\" app shell layout (header, chat area, character panel slot, tabs area, responsive desktop/mobile containers) in `frontend/src/App.vue` and `frontend/src/components/common/AppTabs.vue`\n\n**Checkpoint**: Foundation ready — settings API exists, chat contract supports required message types, shared stores/API/shell are in place; US1–US4 can proceed.\n\n---\n\n## Phase 3: User Story 1 - Hold a Conversation in the Chat (Priority: P1) 🎯 MVP\n\n**Goal**: User can chat with the character, see user/character/news-card message types, see \"печатает…\", give 👍/👎 feedback, and recover failed replies with Retry without duplicate user messages.\n\n**Independent Test**: Open UI, send message, observe typing then character reply; render a news card with source link and a fiction-labeled story item distinctly; force reply failure and confirm error + Retry keeps original user message and no duplicate; submit 👍/👎 and see selected state.\n\n### Wave 3.1 — Tests and store logic (parallel)\n\n- [ ] T020 [P] [US1] Add Vitest tests for chat timeline/retry/feedback rendering in `frontend/src/components/chat/ChatView.test.ts` (user/character/news_card rendering, typing indicator, error+Retry visible, no duplicate user message after retry, feedback selected state)\n- [ ] T021 [P] [US1] Extend chat store for timeline, SSE status, retry, and feedback state in `frontend/src/stores/chat.ts` (map API messages to timeline items, preserve partial-failure behavior, prevent duplicate user message on retry, store per-message feedback state)\n\n### Wave 3.2 — UI components (parallel, different files)\n\n- [ ] T022 [P] [US1] Implement chat timeline message rendering for user/character/news_card in `frontend/src/components/chat/MessageList.vue` and `frontend/src/components/chat/MessageBubble.vue` (distinct visual styles; Russian labels; accessible timestamps/status)\n- [ ] T023 [P] [US1] Implement real-news card component with original-source link in `frontend/src/components/chat/NewsCard.vue` (shows source name/title/summary, opens original URL, marked as real news not fiction)\n- [ ] T024 [P] [US1] Implement chat input and typing indicator states in `frontend/src/components/chat/ChatInput.vue` and `frontend/src/components/chat/TypingIndicator.vue` (disable empty send, show \"печатает…\" during pending/streaming, keep input usable after error)\n\n### Wave 3.3 — Integration (sequential, same files)\n\n- [ ] T025 [US1] Integrate ChatView with store/SSE stream, retry action, and 👍/👎 feedback calls in `frontend/src/components/chat/ChatView.vue` and `frontend/src/api/chat.ts` (use existing `/api/chat/*` + `/api/style/feedback`; on retry reuse same message id; show clear Russian error with Retry)\n- [ ] T026 [US1] Add fiction-story timeline block rendering distinct from news cards in `frontend/src/components/chat/MessageList.vue` and `frontend/src/components/chat/NewsCard.vue` (visible \"Вымысел\" label/badge for story items; no real-source news styling for fiction)\n- [ ] T027 [US1] Wire responsive chat-first layout in `frontend/src/App.vue` and `frontend/src/styles/base.css` (desktop/mobile composition per `design/mockups/`, primary chat actions reachable on narrow screens)\n\n**Checkpoint**: US1 is independently functional and demoable (MVP).\n\n---\n\n## Phase 4: User Story 2 - See the Character's Mood and Emotional Context (Priority: P2)\n\n**Goal**: User sees current mood summary, mood journal with reason, and hideable emotional-background progress bars.\n\n**Independent Test**: Trigger a mood change via conversation, open character panel and journal to see updated mood and reasoned entry; open/hide emotional-background progress bars; reload and confirm latest mood/journal still visible.\n\n### Wave 4.1 (parallel)\n\n- [ ] T028 [P] [US2] Implement mood store loading/refresh logic in `frontend/src/stores/mood.ts` (fetch `/api/mood` and `/api/mood/journal`, handle loading/empty/error, newest-first journal)\n- [ ] T029 [P] [US2] Create character panel mood summary component in `frontend/src/components/character/CharacterPanel.vue` (current mood label/summary, refresh-safe rendering, Russian UI text)\n- [ ] T030 [P] [US2] Create emotional-background progress bars component in `frontend/src/components/character/MoodBars.vue` (6 axes joy/anger/sadness/fear/interest/trust, progress-bar visualization, show/hide control)\n\n### Wave 4.2 (parallel after 4.1)\n\n- [ ] T031 [P] [US2] Create mood journal component in `frontend/src/components/character/EmotionJournal.vue` (time, axis, delta, reason, confidence/source context; empty state)\n- [ ] T032 [US2] Integrate mood panel into app shell with hide/show emotional background state in `frontend/src/App.vue` and `frontend/src/components/character/CharacterPanel.vue` (hidden state does not block chat; mobile-accessible toggle)\n\n### Wave 4.3 (parallel after 4.2)\n\n- [ ] T033 [P] [US2] Add Vitest coverage for mood panel/journal visibility and hide-show behavior in `frontend/src/components/character/CharacterPanel.test.ts`\n- [ ] T034 [US2] Refresh mood state after chat completion/evaluation events in `frontend/src/stores/chat.ts` and `frontend/src/stores/mood.ts` (journal/mood stay consistent after new reply)\n\n**Checkpoint**: US2 works independently; mood is visible and explainable.\n\n---\n\n## Phase 5: User Story 3 - Review Memory, News, and Communication Style (Priority: P3)\n\n**Goal**: User can review/delete memory facts, view real news and open sources, and inspect/reset communication style with visible reasons.\n\n**Independent Test**: Open Memory tab to view and delete a fact; open News tab and open original source; open Style tab to see current values and history (\"what/why\"), then Reset and see defaults restored.\n\n### Wave 5.1 — Stores (parallel)\n\n- [ ] T035 [P] [US3] Implement memory store actions in `frontend/src/stores/memory.ts` (list facts, delete fact, optimistic removal with rollback on error, empty/error states)\n- [ ] T036 [P] [US3] Implement news store actions in `frontend/src/stores/news.ts` (list sources/items, refresh, source CRUD hooks for settings reuse, clear error handling)\n- [ ] T037 [P] [US3] Implement style store actions in `frontend/src/stores/style.ts` (load profile/history, apply feedback result refresh, reset style, empty/error states)\n\n### Wave 5.2 — Tab components (parallel, different files)\n\n- [ ] T038 [P] [US3] Implement Memory tab UI in `frontend/src/components/tabs/MemoryTab.vue` (fact list, readable metadata, delete action, empty state \"пока нет фактов\")\n- [ ] T039 [P] [US3] Implement News tab UI in `frontend/src/components/tabs/NewsTab.vue` (real news list, source name/date, original-source link, refresh action, explicit separation from fiction)\n- [ ] T040 [P] [US3] Implement Style tab UI in `frontend/src/components/tabs/StyleTab.vue` (current parameters, history showing what changed and why, reset button with confirmation/result state)\n\n### Wave 5.3 — Wiring and tests (parallel)\n\n- [ ] T041 [US3] Wire tabs into `frontend/src/components/common/AppTabs.vue` and `frontend/src/App.vue` (Memory/Новости/Стиль tabs, mobile/desktop navigation, preserve selected tab state)\n- [ ] T042 [P] [US3] Add Vitest coverage for Memory/Style tab critical actions in `frontend/src/components/tabs/MemoryTab.test.ts` and `frontend/src/components/tabs/StyleTab.test.ts` (delete fact, empty state, reset style, history reason visible)\n\n**Checkpoint**: US3 works independently; memory/news/style are transparent and controllable.\n\n---\n\n## Phase 6: User Story 4 - Configure Providers and Sources Safely (Priority: P4)\n\n**Goal**: User can configure LLM provider, RSS sources, and evaluator provider in Settings; secrets remain write-only and never exposed.\n\n**Independent Test**: Open Settings, change non-secret provider settings and RSS sources, save and reopen to confirm persistence; verify saved secret shows only configured/not configured and cannot be read back; entering a new secret allows show/hide only for newly typed value before save.\n\n### Wave 6.1 — Backend/settings contract hardening (parallel)\n\n- [ ] T043 [P] [US4] Implement safe settings persistence/update rules in `backend/app/services/settings_service.py` (non-secret fields persisted; secret inputs write-only; empty input means unchanged; no secret in returned payload/logs)\n- [ ] T044 [P] [US4] Add/adjust settings API validation and error mapping in `backend/app/api/settings.py` and `backend/app/schemas/settings.py` (actionable Russian errors, invalid provider/URL rejected, configured booleans only)\n\n### Wave 6.2 — Frontend settings UI (parallel)\n\n- [ ] T045 [P] [US4] Implement settings store in `frontend/src/stores/settings.ts` (load/save settings, track configured status, keep secret inputs local/write-only, clear secret inputs after successful save)\n- [ ] T046 [P] [US4] Implement Settings tab UI in `frontend/src/components/tabs/SettingsTab.vue` (LLM provider/model/base URL, RSS sources management, evaluator provider settings; configured/not configured indicators; write-only secret inputs with show/hide for newly typed value only)\n\n### Wave 6.3 — Integration and security checks (parallel)\n\n- [ ] T047 [US4] Wire Settings tab and RSS source management flows in `frontend/src/components/common/AppTabs.vue`, `frontend/src/components/tabs/SettingsTab.vue`, and `frontend/src/stores/news.ts` (reuse `/api/news/sources` CRUD; show save/error states)\n- [ ] T048 [P] [US4] Add Vitest tests for secret-safe settings behavior in `frontend/src/components/tabs/SettingsTab.test.ts` (no stored secret rendered after load/save, configured status shown, show/hide toggles only typed value)\n- [ ] T049 [P] [US4] Extend backend settings integration tests for secret non-exposure in `backend/tests/integration/test_settings_api.py` (response body contains no submitted secret value; logs/errors remain secret-free for failure path)\n\n**Checkpoint**: US4 works independently; settings are usable and secret-safe.\n\n---\n\n## Phase 7: Polish & Cross-Cutting Concerns\n\n**Purpose**: End-to-end consistency, accessibility/responsive polish, and release validation.\n\n### Wave 7.1 (parallel)\n\n- [ ] T050 [P] Align final visual details with design handoff in `frontend/src/styles/base.css`, `frontend/src/App.vue`, and `frontend/src/components/common/AppTabs.vue` (check `design/STYLEGUIDE.md` states: focus, empty, error, loading, responsive narrow/wide)\n- [ ] T051 [P] Add/refresh frontend tests for cross-cutting regressions in `frontend/src/composables/useChatStream.test.ts` and `frontend/src/components/chat/ChatView.test.ts` (retry no-dup, typing/error states, news-card vs fiction rendering)\n- [ ] T052 [P] Run backend quality gates and fix feature-006 regressions in `backend/app/` and `backend/tests/` (`uv run pytest`, `uv run ruff check .`, `uv run ruff format . --check`, `uv run mypy app`)\n\n### Wave 7.2 (after 7.1)\n\n- [ ] T053 Run quickstart/TZ §11 UI validation and capture evidence notes in `specs/006-web-interface/quickstart.md` (A-E scenarios, screenshots list, responsive + secret-safety checks)\n\n---\n\n## Dependencies & Execution Order\n\n### Phase Dependencies\n\n- **Phase 1 (Setup)**: no dependencies.\n- **Phase 2 (Foundational)**: depends on Phase 1; **blocks US1–US4**.\n- **Phase 3 (US1)**: depends on Phase 2; MVP.\n- **Phase 4 (US2)**: depends on Phase 2; integrates with chat refresh but independently testable.\n- **Phase 5 (US3)**: depends on Phase 2; reuses style feedback from US1 but independently testable.\n- **Phase 6 (US4)**: depends on Phase 2; reuses news source APIs and settings contracts.\n- **Phase 7 (Polish)**: depends on desired US phases complete.\n\n### User Story Dependency Graph\n\n```text\nPhase 1 -> Phase 2 -> US1 (P1, MVP)\n                  -> US2 (P2)\n                  -> US3 (P3)\n                  -> US4 (P4)\n\nRecommended delivery: US1 -> US2 -> US3 -> US4\nMax parallel after Phase 2: US2, US3, US4 can run in parallel once US1 chat shell/store contracts are stable (US3 uses feedback endpoint already present; US4 uses news/settings).\n```\n\n### Parallel Opportunities (subagent-friendly)\n\n- **Wave 1.1**: T001, T002, T003 (different files)\n- **Wave 2.1**: T007, T008, T009, T010\n- **Wave 2.2**: T011, T012, T013\n- **Wave 2.3**: T015, T016 parallel after T014\n- **Wave 2.4**: T017, T018, T019\n- **US1**: T020/T021 parallel; T022/T023/T024 parallel; T025-T027 sequential integration\n- **US2**: T028/T029/T030 parallel; T031/T032 then T033/T034\n- **US3**: T035/T036/T037 parallel; T038/T039/T040 parallel; T042 parallel with T041\n- **US4**: T043/T044 parallel; T045/T046 parallel; T048/T049 parallel\n- **Polish**: T050/T051/T052 parallel\n\n## Parallel Example: User Story 1\n\n```bash\n# Wave 3.1 (parallel):\nTask T020: frontend/src/components/chat/ChatView.test.ts\nTask T021: frontend/src/stores/chat.ts\n\n# Wave 3.2 (parallel):\nTask T022: frontend/src/components/chat/MessageList.vue + MessageBubble.vue\nTask T023: frontend/src/components/chat/NewsCard.vue\nTask T024: frontend/src/components/chat/ChatInput.vue + TypingIndicator.vue\n\n# Wave 3.3 (sequential integration):\nTask T025 -> T026 -> T027\n```\n\n## Parallel Example: User Story 3\n\n```bash\n# Wave 5.1 (parallel stores):\nTask T035: frontend/src/stores/memory.ts\nTask T036: frontend/src/stores/news.ts\nTask T037: frontend/src/stores/style.ts\n\n# Wave 5.2 (parallel UI tabs):\nTask T038: frontend/src/components/tabs/MemoryTab.vue\nTask T039: frontend/src/components/tabs/NewsTab.vue\nTask T040: frontend/src/components/tabs/StyleTab.vue\n```\n\n## Implementation Strategy\n\n### MVP First (User Story 1 Only)\n\n1. Complete Phase 1 + Phase 2.\n2. Complete Phase 3 (US1).\n3. Validate US1 independently (chat, typing, error+Retry no-dup, news card, fiction label, 👍/👎).\n4. Demo/deploy MVP.\n\n### Incremental Delivery\n\n1. Setup + Foundational → stable shell/contracts.\n2. US1 → chat MVP.\n3. US2 → mood/journal/background visibility.\n4. US3 → memory/news/style management.\n5. US4 → safe settings.\n6. Polish → TZ §11 A-E evidence and quality gates.\n\n### Parallel Subagent Strategy\n\n1. One agent completes Phase 1/2 integration points (T014, T019, T025, T041, T047 are coordination tasks).\n2. After Phase 2, run wave-based subagents on disjoint files:\n   - Agent A: US1 chat UI (`ChatView/MessageList/MessageBubble`)\n   - Agent B: US1 support components (`NewsCard/ChatInput/TypingIndicator`)\n   - Agent C: backend settings/tests (`backend/app/api/settings.py`, `backend/tests/integration/test_settings_api.py`)\n3. For US3/US4, split by store vs tab component vs test file to avoid same-file conflicts.\n\n## Notes\n\n- `[P]` means different files and no dependency on incomplete work.\n- `[US#]` label appears only in user-story phases.\n- Settings secrets are write-only: never persist in DB, never return in API, never render stored value in UI.\n- Fictional stories must remain visually distinct from real news (TZ §6/§7, FR-004/FR-016).\n- Keep TZ §11 scenarios A-E passable through UI.\nMD\n"
}
```

(no output)

---

## Assistant

_Thinking:_

**Validating task format**

I need to check the post-execution hook for tasks. It looks like the `.specify/extensions.yml` file is missing, so I’ll need to address that. I should also quickly validate the task format — making sure all tasks start with `- [ ] T...`, story labels are only in story phases, and file paths are present. I’ll do a quick check to make sure everything is in order before moving forward.**Validating task format**

I need to check the post-execution hook for tasks. It looks like the `.specify/extensions.yml` file is missing, so I’ll need to address that. I should also quickly validate the task format — making sure all tasks start with `- [ ] T...`, story labels are only in story phases, and file paths are present. I’ll do a quick check to make sure everything is in order before moving forward.

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/spec-7 && python - <<'PY'\nimport re\nlines=open('specs/006-web-interface/tasks.md').read().splitlines()\ntasks=[l for l in lines if l.startswith('- [ ] ')]\nbad=[]\nfor l in tasks:\n    if not re.match(r'- \\[ \\] T\\d{3}( \\[P\\])?( \\[US\\d\\])? .+', l):\n        bad.append(l)\nprint('tasks',len(tasks))\nprint('bad',len(bad))\nfor b in bad[:10]: print(b)\n# count per story\nfrom collections import Counter\nc=Counter()\nfor l in tasks:\n    m=re.search(r'\\[US(\\d)\\]',l)\n    c[m.group(1) if m else 'none']+=1\nprint('by story',dict(c))\nPY\n"
}
```

tasks 53
bad 0
by story {'none': 23, '1': 8, '2': 7, '3': 8, '4': 7}


---

## Assistant

_Thinking:_

**Finalizing task report**

Okay, all 53 tasks are in the correct format, and the counts look good. I should also mention any parallel opportunities and the MVP scope. The user asked for waves with max parallelism, so I made sure to include explicit waves. Now, I need to wrap up the completion report. Oh, and I should note that there are no hooks. I’ll keep it concise, though—don’t want to overwhelm with unnecessary details.**Finalizing task report**

Okay, all 53 tasks are in the correct format, and the counts look good. I should also mention any parallel opportunities and the MVP scope. The user asked for waves with max parallelism, so I made sure to include explicit waves. Now, I need to wrap up the completion report. Oh, and I should note that there are no hooks. I’ll keep it concise, though—don’t want to overwhelm with unnecessary details.

**Tasks generated**

- **Tasks file**: `specs/006-web-interface/tasks.md`
- **Total tasks**: 53
- **By user story/phase**:
  - Setup/Foundational/Polish (no story label): 23
  - US1 (P1, MVP): 8
  - US2 (P2): 7
  - US3 (P3): 8
  - US4 (P4): 7

**Parallelism (waves, subagent-friendly)**
- Explicit waves added in every phase (`Wave 1.1`, `2.1`–`2.4`, `3.1`–`3.3`, etc.) to maximize parallel runs on disjoint files.
- Key parallel waves: T001–T003, T007–T010, T011–T013, T017–T019, US1 (T020/T021 then T022/T023/T024), US3 (T035–T037 then T038–T040), US4 (T043/T044, T045/T046, T048/T049), Polish (T050–T052).
- Same-file integration tasks are intentionally sequential (e.g. T014, T025–T027, T041, T047).

**Independent test criteria**
- **US1**: send message → typing → reply; news card shows source link; fiction labeled separately; forced failure shows error+Retry with no duplicate user message; 👍/👎 state persists.
- **US2**: mood summary/progress bars visible; journal shows time/axis/delta/reason; hide/show emotional background; state persists after reload.
- **US3**: Memory fact visible/deletable; News item opens original source; Style shows what/why changed and Reset restores defaults.
- **US4**: LLM/RSS/evaluator settings save/reopen; saved secret never shown/read back (configured/not configured only); show/hide affects only newly typed secret.

**Suggested MVP scope**: Phase 1–2 + **US1 (Phase 3)** only.

**Format validation**: PASS — all 53 tasks follow `- [ ] T### [P?] [US?] ...` with exact file paths; `[US#]` labels appear only in story phases.

**Hooks**: `.specify/extensions.yml` not present — no before/after tasks hooks to run.
