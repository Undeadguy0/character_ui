# Память персонажа и сборка промпта

**Session ID:** ses_da098a283ffe0VtLjglFmEUVT2
**Created:** 12/10/2026, 1:02:19 PM
**Updated:** 12/10/2026, 1:35:34 PM

---

## User

## User Input

```text
 Фича 003: память персонажа и сборка промпта (разделы 2 и 5 ТЗ.md).
После каждого обмена репликами модель извлекает важные факты о пользователе, о персонаже и о его друзьях и сохраняет их в отдельное хранилище. Повторы не плодятся, а устаревший факт обновляется.
Прошлые разговоры сворачиваются в краткое содержание.
При ответе в промпт попадают только релевантные текущему разговору факты и краткое содержание прошлых разговоров, а не вся история целиком.
Промпт собирается из отдельных блоков по слоям ТЗ: устойчивые черты, текущее настроение (из фичи 002) и память. Для таймлайна историй (фича 004) и новостей (фича 005) оставлены пустые слоты.
Персона описана в одном источнике: убрать дублирование между CharacterProfile.system_prompt и character_system.txt.
Если извлечение фактов или суммаризация не удались, чат продолжает работать, а ответ не задерживается из-за памяти.
Факты доступны фронту через API: список и удаление. Сама вкладка «Память» относится к фиче 007.
В README описано, как каждый блок промпта влияет на ответ.
Опирается на фичи 001 и 002. Ограничения и пути: AGENTS.md, STRUCTURE.md. 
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

The text the user typed after `/speckit.specify` in the triggering message **is** the feature description. Assume you always have it available in this conversation even if ` Фича 003: память персонажа и сборка промпта (разделы 2 и 5 ТЗ.md).
После каждого обмена репликами модель извлекает важные факты о пользователе, о персонаже и о его друзьях и сохраняет их в отдельное хранилище. Повторы не плодятся, а устаревший факт обновляется.
Прошлые разговоры сворачиваются в краткое содержание.
При ответе в промпт попадают только релевантные текущему разговору факты и краткое содержание прошлых разговоров, а не вся история целиком.
Промпт собирается из отдельных блоков по слоям ТЗ: устойчивые черты, текущее настроение (из фичи 002) и память. Для таймлайна историй (фича 004) и новостей (фича 005) оставлены пустые слоты.
Персона описана в одном источнике: убрать дублирование между CharacterProfile.system_prompt и character_system.txt.
Если извлечение фактов или суммаризация не удались, чат продолжает работать, а ответ не задерживается из-за памяти.
Факты доступны фронту через API: список и удаление. Сама вкладка «Память» относится к фиче 007.
В README описано, как каждый блок промпта влияет на ответ.
Опирается на фичи 001 и 002. Ограничения и пути: AGENTS.md, STRUCTURE.md. ` appears literally below. Do not ask the user to repeat it unless they provided an empty command.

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

**Checking hooks and reading context**

Alright, first things first, I need to check if the `.specify/extensions.yml` file exists. While doing that, I’ll also dive into the project structure and read through the relevant files like ТЗ.md, STRUCTURE.md, DECISIONS.md, and AGENTS.md. These will help me write a solid spec. I want to be efficient, so I’ll handle the hook check and reading the context files at the same time. Let’s get started!**Checking hooks and reading context**

Alright, first things first, I need to check if the `.specify/extensions.yml` file exists. While doing that, I’ll also dive into the project structure and read through the relevant files like ТЗ.md, STRUCTURE.md, DECISIONS.md, and AGENTS.md. These will help me write a solid spec. I want to be efficient, so I’ll handle the hook check and reading the context files at the same time. Let’s get started!

**Tool: shell**

**Input:**
```json
{
  "command": "ls -la .specify/extensions.yml 2>&1; echo \"===\"; ls .specify/ 2>&1"
}
```

ls: невозможно получить доступ к '.specify/extensions.yml': Нет такого файла или каталога
===
init-options.json
integration.json
integrations
memory
scripts
templates
workflows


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


---

## Assistant

_Thinking:_

**Reviewing specs and dependencies**

I need to take a closer look at sections 2 and 5 of the ТЗ, which are short, so that should be manageable. I also want to understand what features 001 and 002 delivered, since I have the specs for those. This will help me reference dependencies correctly. I should also check the existing specs to figure out the next feature number and naming pattern. Oh, and I need to read the spec template via the resolve-template script as instructed. I’ll tackle these tasks in parallel.**Reviewing specs and dependencies**

I need to take a closer look at sections 2 and 5 of the ТЗ, which are short, so that should be manageable. I also want to understand what features 001 and 002 delivered, since I have the specs for those. This will help me reference dependencies correctly. I should also check the existing specs to figure out the next feature number and naming pattern. Oh, and I need to read the spec template via the resolve-template script as instructed. I’ll tackle these tasks in parallel.

**Tool: shell**

**Input:**
```json
{
  "command": "ls specs/ && echo \"===\" && echo \"---\" && cat .specify/feature.json 2>&1 || echo \"no feature.json\""
}
```

001-basic-chat-reliability
002-emotion-model
===
---
cat: .specify/feature.json: Нет такого файла или каталога
no feature.json


**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/planning-3 && .specify/scripts/bash/resolve-template.sh spec-template --json 2>&1 | tail -60"
}
```

{"TEMPLATE_NAME":"spec-template","TEMPLATE_CONTENT":"# Feature Specification: [FEATURE NAME]\n\n**Feature Branch**: `[###-feature-name]`\n\n**Created**: [DATE]\n\n**Status**: Draft\n\n**Input**: User description: \"$ARGUMENTS\"\n\n## User Scenarios & Testing *(mandatory)*\n\n<!--\n  IMPORTANT: User stories should be PRIORITIZED as user journeys ordered by importance.\n  Each user story/journey must be INDEPENDENTLY TESTABLE - meaning if you implement just ONE of them,\n  you should still have a viable MVP (Minimum Viable Product) that delivers value.\n\n  Assign priorities (P1, P2, P3, etc.) to each story, where P1 is the most critical.\n  Think of each story as a standalone slice of functionality that can be:\n  - Developed independently\n  - Tested independently\n  - Deployed independently\n  - Demonstrated to users independently\n-->\n\n### User Story 1 - [Brief Title] (Priority: P1)\n\n[Describe this user journey in plain language]\n\n**Why this priority**: [Explain the value and why it has this priority level]\n\n**Independent Test**: [Describe how this can be tested independently - e.g., \"Can be fully tested by [specific action] and delivers [specific value]\"]\n\n**Acceptance Scenarios**:\n\n1. **Given** [initial state], **When** [action], **Then** [expected outcome]\n2. **Given** [initial state], **When** [action], **Then** [expected outcome]\n\n---\n\n### User Story 2 - [Brief Title] (Priority: P2)\n\n[Describe this user journey in plain language]\n\n**Why this priority**: [Explain the value and why it has this priority level]\n\n**Independent Test**: [Describe how this can be tested independently]\n\n**Acceptance Scenarios**:\n\n1. **Given** [initial state], **When** [action], **Then** [expected outcome]\n\n---\n\n### User Story 3 - [Brief Title] (Priority: P3)\n\n[Describe this user journey in plain language]\n\n**Why this priority**: [Explain the value and why it has this priority level]\n\n**Independent Test**: [Describe how this can be tested independently]\n\n**Acceptance Scenarios**:\n\n1. **Given** [initial state], **When** [action], **Then** [expected outcome]\n\n---\n\n[Add more user stories as needed, each with an assigned priority]\n\n### Edge Cases\n\n<!--\n  ACTION REQUIRED: The content in this section represents placeholders.\n  Fill them out with the right edge cases.\n-->\n\n- What happens when [boundary condition]?\n- How does system handle [error scenario]?\n\n## Requirements *(mandatory)*\n\n<!--\n  ACTION REQUIRED: The content in this section represents placeholders.\n  Fill them out with the right functional requirements.\n-->\n\n### Functional Requirements\n\n- **FR-001**: System MUST [specific capability, e.g., \"allow users to create accounts\"]\n- **FR-002**: System MUST [specific capability, e.g., \"validate email addresses\"]\n- **FR-003**: Users MUST be able to [key interaction, e.g., \"reset their password\"]\n- **FR-004**: System MUST [data requirement, e.g., \"persist user preferences\"]\n- **FR-005**: System MUST [behavior, e.g., \"log all security events\"]\n\n*Example of marking unclear requirements:*\n\n- **FR-006**: System MUST authenticate users via [NEEDS CLARIFICATION: auth method not specified - email/password, SSO, OAuth?]\n- **FR-007**: System MUST retain user data for [NEEDS CLARIFICATION: retention period not specified]\n\n### Key Entities *(include if feature involves data)*\n\n- **[Entity 1]**: [What it represents, key attributes without implementation]\n- **[Entity 2]**: [What it represents, relationships to other entities]\n\n## Success Criteria *(mandatory)*\n\n<!--\n  ACTION REQUIRED: Define measurable success criteria.\n  These must be technology-agnostic and measurable.\n-->\n\n### Measurable Outcomes\n\n- **SC-001**: [Measurable metric, e.g., \"Users can complete account creation in under 2 minutes\"]\n- **SC-002**: [Measurable metric, e.g., \"System handles 1000 concurrent users without degradation\"]\n- **SC-003**: [User satisfaction metric, e.g., \"90% of users successfully complete primary task on first attempt\"]\n- **SC-004**: [Business metric, e.g., \"Reduce support tickets related to [X] by 50%\"]\n\n## Assumptions\n\n<!--\n  ACTION REQUIRED: The content in this section represents placeholders.\n  Fill them out with the right assumptions based on reasonable defaults\n  chosen when the feature description did not specify certain details.\n-->\n\n- [Assumption about target users, e.g., \"Users have stable internet connectivity\"]\n- [Assumption about scope boundaries, e.g., \"Mobile support is out of scope for v1\"]\n- [Assumption about data/environment, e.g., \"Existing authentication system will be reused\"]\n- [Dependency on existing system/service, e.g., \"Requires access to the existing user profile API\"]\n"}


**Tool: shell**

**Input:**
```json
{
  "command": "sed -n '1,120p' specs/001-basic-chat-reliability/spec.md"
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



**Tool: shell**

**Input:**
```json
{
  "command": "sed -n '1,120p' specs/002-emotion-model/spec.md"
}
```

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


---

## Assistant

_Thinking:_

**Clarifying the spec**

Okay, I’ve got the context now. I need to focus on Feature 003, which is about memory and prompt assembly. The key points are: after each exchange, the LLM should extract important facts about the user, character, and friends, saving them separately. No duplicates, and outdated facts should be updated. Past conversations should be collapsed into a summary, and only relevant facts and summaries should be included in the prompt, not the entire history. Got it!**Writing the spec**

Okay, I need to follow the flow here. The prompt is assembled from different blocks, like stable traits, current mood, and memory. There are also empty slots for timeline stories and news. I need to ensure the persona is described in one place, avoiding duplication. If fact extraction or summarization fails, the chat should continue without delay. Facts should be accessible via the frontend API, and the "Memory" tab is part of feature 007. I’ll write the spec carefully, avoiding implementation details and focusing on the WHAT and WHY.**Confirming details**

Alright, I need to check if the constitution exists first. Then, I’ll create the directory and the spec. I also need to read through init-options.json to confirm the numbering mode. I’ll do these steps quickly to make sure everything is in order before moving forward.**Clarifying the spec**

Okay, I’ve got the context now. I need to focus on Feature 003, which is about memory and prompt assembly. The key points are: after each exchange, the LLM should extract important facts about the user, character, and friends, saving them separately. No duplicates, and outdated facts should be updated. Past conversations should be collapsed into a summary, and only relevant facts and summaries should be included in the prompt, not the entire history. Got it!**Writing the spec**

Okay, I need to follow the flow here. The prompt is assembled from different blocks, like stable traits, current mood, and memory. There are also empty slots for timeline stories and news. I need to ensure the persona is described in one place, avoiding duplication. If fact extraction or summarization fails, the chat should continue without delay. Facts should be accessible via the frontend API, and the "Memory" tab is part of feature 007. I’ll write the spec carefully, avoiding implementation details and focusing on the WHAT and WHY.**Confirming details**

Alright, I need to check if the constitution exists first. Then, I’ll create the directory and the spec. I also need to read through init-options.json to confirm the numbering mode. I’ll do these steps quickly to make sure everything is in order before moving forward.

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/planning-3 && cat .specify/init-options.json && echo \"===\" && echo \"---\" && (cat .specify/memory/constitution.md 2>&1 | head -60)"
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
===
---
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


**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/planning-3 && mkdir -p specs/003-character-memory-prompt/checklists && echo \"ok\""
}
```

ok


---

## Assistant

_Thinking:_

**Writing the spec**

I need to write the spec carefully, making sure it's technology-agnostic. I’ll avoid mentioning specific tools like FastAPI, SQLite, or LLM names, but still stay true to the user’s request. Some terms, like "LLM извлекает," can be simplified to "the system extracts." For "API," I'll use "client interface" to stay consistent. I'll also include the "single source of persona description" requirement without naming files. Oh, and I’ll make sure to mention the README as part of the documentation deliverables.**Structuring user stories**

I need to make sure the character's persona is maintained in a single source to avoid conflicting duplicates. I’ll define reasonable defaults for ambiguous terms like "relevant facts," "summary," and "exchange" in the assumptions. I also need to ensure that memory extraction happens asynchronously and doesn’t delay replies.

I’ll break down the feature into testable user stories, like:
- US1: Character uses remembered facts in replies.
- US2: Facts are extracted and updated without breaking the chat.
- US3: User can view and delete memory facts.
- US4: Reply context is assembled from separate layers. 

I’ll keep it testable and not too implementation-specific.**Refining user stories**

I think US4 is a bit too mixed up. It might be better to move the "single source" and "README" into requirements or specifications instead of a user story. The prompt-block layering is more of an architecture requirement, so it could be a user story or feature request.

For the user stories, I’ll go with:
- US1: Memory is captured and used in replies.
- US2: Memory is maintainable and safe.
- US3: User can inspect and delete facts.

I’ll keep layering and single-source as feature requirements. I also need to confirm the meaning of "exchange" and add edge cases. Then, I’ll write the spec and note dependencies.**Writing the spec**

I need to write the spec carefully, making sure it's technology-agnostic. I’ll avoid mentioning specific tools like FastAPI, SQLite, or LLM names, but still stay true to the user’s request. Some terms, like "LLM извлекает," can be simplified to "the system extracts." For "API," I'll use "client interface" to stay consistent. I'll also include the "single source of persona description" requirement without naming files. Oh, and I’ll make sure to mention the README as part of the documentation deliverables.**Structuring user stories**

I need to make sure the character's persona is maintained in a single source to avoid conflicting duplicates. I’ll define reasonable defaults for ambiguous terms like "relevant facts," "summary," and "exchange" in the assumptions. I also need to ensure that memory extraction happens asynchronously and doesn’t delay replies.

I’ll break down the feature into testable user stories, like:
- US1: Character uses remembered facts in replies.
- US2: Facts are extracted and updated without breaking the chat.
- US3: User can view and delete memory facts.
- US4: Reply context is assembled from separate layers. 

I’ll keep it testable and not too implementation-specific.**Refining user stories**

I think US4 is a bit too mixed up. It might be better to move the "single source" and "README" into requirements or specifications instead of a user story. The prompt-block layering is more of an architecture requirement, so it could be a user story or feature request.

For the user stories, I’ll go with:
- US1: Memory is captured and used in replies.
- US2: Memory is maintainable and safe.
- US3: User can inspect and delete facts.

I’ll keep layering and single-source as feature requirements. I also need to confirm the meaning of "exchange" and add edge cases. Then, I’ll write the spec and note dependencies.

**Tool: shell**

**Input:**
```json
{
  "command": "cat > /home/undeadguy/orca/workspaces/cach_factories_testcase/planning-3/specs/003-character-memory-prompt/spec.md << 'SPEC'\n# Feature Specification: Character Memory and Prompt Assembly\n\n**Feature Branch**: `[003-character-memory-prompt]`  \n**Created**: 2026-12-10  \n**Status**: Draft  \n**Input**: User description: \"Фича 003: память персонажа и сборка промпта (разделы 2 и 5 ТЗ.md). После каждого обмена репликами модель извлекает важные факты о пользователе, о персонаже и о его друзьях и сохраняет их в отдельное хранилище. Повторы не плодятся, а устаревший факт обновляется. Прошлые разговоры сворачиваются в краткое содержание. При ответе в промпт попадают только релевантные текущему разговору факты и краткое содержание прошлых разговоров, а не вся история целиком. Промпт собирается из отдельных блоков по слоям ТЗ: устойчивые черты, текущее настроение (из фичи 002) и память. Для таймлайна историй (фича 004) и новостей (фича 005) оставлены пустые слоты. Персона описана в одном источнике: убрать дублирование между CharacterProfile.system_prompt и character_system.txt. Если извлечение фактов или суммаризация не удались, чат продолжает работать, а ответ не задерживается из-за памяти. Факты доступны фронту через API: список и удаление. Сама вкладка «Память» относится к фиче 007. Опирается на фичи 001 и 002. Ограничения и пути: AGENTS.md, STRUCTURE.md.\"\n\n## User Scenarios & Testing *(mandatory)*\n\n### User Story 1 - Character Remembers and Uses Relevant Context (Priority: P1)\n\nA user chats with the character across multiple exchanges and sessions. After an exchange, the system captures important facts about the user, the character, and the character's friends. When the user returns or continues the conversation, the character's replies take into account relevant remembered facts and a compact summary of past conversations, instead of relying on the full raw conversation history.\n\n**Why this priority**: This is the core value of the feature: the character feels like a consistent acquaintance who remembers what matters. Without selective memory and context in replies, the character cannot sustain meaningful long-term conversation.\n\n**Independent Test**: Can be fully tested by telling the character a fact about the user, starting a new session, asking something related to that fact, and confirming the reply reflects the remembered fact without replaying the entire prior conversation.\n\n**Acceptance Scenarios**:\n\n1. **Given** a completed exchange where the user shared an important fact about themselves, **When** the fact extraction completes, **Then** the fact is stored as a memory record attributed to the user.\n2. **Given** a completed exchange that reveals an important fact about the character or one of the character's friends, **When** the fact extraction completes, **Then** the fact is stored as a memory record attributed to the correct subject (character or that friend).\n3. **Given** stored memory facts and a summarized past conversation exist, **When** the character generates a reply to a new user message, **Then** the reply context includes only memory facts relevant to the current conversation and the compact summary of past conversations, not the full raw history.\n4. **Given** a fact was stored in a previous session, **When** the user starts a new session and raises a related topic, **Then** the character's reply is consistent with that stored fact.\n5. **Given** past conversation content has been summarized, **When** the character responds in a later conversation, **Then** the summary is available as context so the character can continue coherently without access to the full raw transcript.\n\n---\n\n### User Story 2 - Memory Stays Accurate and Never Blocks the Chat (Priority: P1)\n\nAs conversations continue, the memory store remains clean and trustworthy: repeated facts are not duplicated, and facts that become outdated are updated. If memory extraction or conversation summarization fails for any reason, the chat continues normally and the user still receives a reply without extra delay caused by memory processing.\n\n**Why this priority**: Memory is only useful if it stays accurate over time. At the same time, memory is an enhancement to conversation and must not become a point of failure or latency for the core chat experience.\n\n**Independent Test**: Can be fully tested by repeating the same fact across exchanges and confirming only one current record exists, then changing that fact and confirming it is updated; separately, by forcing extraction/summarization failure and confirming the reply is still delivered without waiting for memory processing.\n\n**Acceptance Scenarios**:\n\n1. **Given** a fact that is already stored, **When** the user repeats the same fact in a later exchange, **Then** the system does not create a duplicate memory record.\n2. **Given** a stored fact that is no longer true, **When** a later exchange provides a newer conflicting fact for the same subject, **Then** the stored record is updated to reflect the new fact and the outdated value is no longer presented as current.\n3. **Given** memory extraction fails for an exchange, **When** the user sends a message, **Then** the character reply is still produced and delivered, and the failure does not block or delay the reply.\n4. **Given** conversation summarization fails, **When** the character generates a later reply, **Then** the reply is still produced using the available context, and the failure does not block or delay the reply.\n5. **Given** a memory-processing failure occurred, **When** the next exchange is processed successfully, **Then** memory capture resumes normally for new exchanges.\n\n---\n\n### User Story 3 - User Can Review and Remove Memory Facts (Priority: P2)\n\nA user can see which facts the system has stored about them, the character, and the character's friends, and can delete a fact they do not want kept. The memory view is available through the client interface; the dedicated Memory tab presentation is handled by a later feature.\n\n**Why this priority**: Visibility and control build trust. Users need a way to inspect and correct what the character \"remembers\", but the full tab UI can come later as long as the capability is available.\n\n**Independent Test**: Can be fully tested by creating stored facts through conversation, retrieving the list of facts through the client interface, deleting one fact, and confirming it no longer appears and is no longer used in future replies.\n\n**Acceptance Scenarios**:\n\n1. **Given** memory facts exist, **When** the client requests the memory list, **Then** the system returns the stored facts with enough information to identify the subject and content of each fact.\n2. **Given** a stored fact exists, **When** the user deletes that fact, **Then** the fact is removed from active memory and no longer appears in the memory list.\n3. **Given** a fact was deleted, **When** the character generates a later reply where that fact would previously have been relevant, **Then** the deleted fact is not used as context.\n\n---\n\n### Edge Cases\n\n- What happens when an exchange contains no important facts? No new memory record is created, and the conversation continues normally.\n- What happens when an extracted fact is ambiguous (subject unclear)? The system stores it only when the subject can be identified reliably; otherwise it skips the uncertain fact rather than saving a wrong attribution.\n- What happens when extraction produces multiple facts in one exchange? Each distinct fact is processed independently, with deduplication applied to each.\n- What happens when a newer fact partially overlaps an existing one? The existing record is updated so the current version is preserved without keeping conflicting duplicates.\n- What happens when memory storage is temporarily unavailable during extraction? The reply is not delayed; the failure is handled safely and the chat remains usable.\n- What happens when there are no past conversations to summarize? The system omits the summary block content gracefully and still builds a valid reply context.\n- What happens when many facts exist but only a few relate to the current message? Only the relevant subset is included in the reply context; unrelated facts are excluded.\n- What happens when a user deletes a fact that was also reflected in a past-conversation summary? The fact is removed from active memory immediately; future summaries reflect the updated state when they are regenerated.\n- What happens when memory extraction or summarization takes longer than expected? Reply generation does not wait for it; memory processing completes in the background or is skipped for that turn without affecting the delivered reply.\n\n## Requirements *(mandatory)*\n\n### Functional Requirements\n\n- **FR-001**: System MUST extract important facts from each completed exchange (a user message and the character's reply) covering, when present, information about the user, the character, and the character's friends.\n- **FR-002**: System MUST store extracted facts in a dedicated memory store separate from the raw conversation transcript, with each fact attributed to its subject (user, character, or a named friend).\n- **FR-003**: System MUST prevent duplicate memory records for the same fact and MUST update an existing record when a newer exchange provides a conflicting or superseding fact for the same subject.\n- **FR-004**: System MUST produce a compact summary of past conversations that can be used as context for future replies without requiring the full raw transcript.\n- **FR-005**: When generating a character reply, the system MUST include only memory facts relevant to the current conversation and the compact summary of past conversations; it MUST NOT include the full raw conversation history as the default reply context.\n- **FR-006**: System MUST assemble the character reply context from separate blocks corresponding to the product data layers: stable character traits, current mood, and memory. The assembly MUST reserve separate empty slots for life-story timeline context and news context so those future features can be added without redefining the existing layers.\n- **FR-007**: System MUST maintain the character's persona description in a single canonical source so there are no conflicting duplicates to keep in sync.\n- **FR-008**: If fact extraction or conversation summarization fails, times out, or produces unusable output, the system MUST continue the chat flow, MUST deliver the character reply without waiting for memory processing, and MUST NOT corrupt existing memory records.\n- **FR-009**: System MUST make stored memory facts retrievable through the client interface as a list and MUST allow a user to delete an individual memory fact through the client interface.\n- **FR-010**: System MUST exclude deleted memory facts from future reply context immediately after deletion.\n- **FR-011**: System MUST keep memory capture and reply generation decoupled so that memory processing never delays the user-visible reply.\n- **FR-012**: System MUST document, in product documentation, how each reply-context block (stable traits, current mood, memory, and reserved future slots) influences the character's response.\n\n### Key Entities *(include if feature involves data)*\n\n- **Memory Fact**: A stored piece of important information extracted from conversation. Key attributes: subject (user, character, or friend), content, source exchange, creation/update time, and active status. A fact is updated in place when superseded rather than duplicated.\n- **Conversation Summary**: A compact representation of earlier conversation content used to preserve continuity without keeping full raw history in reply context. Key attributes: covered conversation scope, summary content, and last updated time.\n- **Reply Context**: The assembled context used to generate a character reply. Composed of separate blocks: stable character traits, current mood, memory (relevant facts plus conversation summary), and reserved empty slots for future life-story and news context.\n- **Canonical Persona Description**: The single authoritative description of the character's persona and voice used by reply generation, with no competing duplicate source.\n\n## Success Criteria *(mandatory)*\n\n### Measurable Outcomes\n\n- **SC-001**: In a scripted acceptance scenario, a fact shared by the user in one session is reflected in the character's reply in a later session in at least 95% of test runs.\n- **SC-002**: In a set of 20 repeated or updated-fact test exchanges, 0 duplicate active records are created for the same fact and 100% of superseded facts show the latest value as current.\n- **SC-003**: When memory extraction or summarization is forced to fail, 100% of user messages still receive a character reply outcome, and the time to visible reply start is no worse than the baseline chat flow without memory processing (within 5% tolerance).\n- **SC-004**: For a reply-generation scenario with at least 30 stored facts, only facts relevant to the current conversation plus the conversation summary are included in reply context, and the full raw transcript is not included by default.\n- **SC-005**: 100% of stored memory facts can be listed and individually deleted through the client interface, and a deleted fact is absent from subsequent memory lists and subsequent reply context.\n- **SC-006**: Product documentation contains a clear description of every reply-context block (stable traits, current mood, memory, life-story slot, news slot) and how each influences the character's response, verifiable by review.\n\n## Assumptions\n\n- Features 001 (basic chat and delivery reliability) and 002 (emotion model and current mood) are available; this feature builds on their conversation flow and mood state.\n- An \"exchange\" means one user message and the corresponding character reply.\n- Fact relevance is determined by the system based on the current conversation topic and recent user message; the first version does not require manual relevance tagging by the user.\n- Conversation summaries are compact and updated incrementally as conversations grow; exact summarization cadence is an implementation concern.\n- Memory extraction and summarization run outside the user-visible reply path (after reply delivery or in parallel) so they do not add latency to the reply.\n- The dedicated Memory tab UI is out of scope for this feature and will be delivered by feature 007; this feature provides the memory data and client-facing list/delete capability.\n- Life-story timeline (feature 004) and news (feature 005) are out of scope except for reserved empty context slots in prompt assembly.\n- When a fact cannot be attributed confidently to the user, the character, or a named friend, it is skipped rather than stored with a guessed subject.\nSPEC\n"
}
```

(no output)

---

## Assistant

_Thinking:_

**Validating the spec**

I’ve written the spec, now I need to validate it against the quality checklist. I should also create the checklist file. I want to be honest in my validation.

Let’s go through the checklist: 
- No implementation details? I avoided naming specific technologies like FastAPI, SQLite, Pydantic, or SSE. I did mention "client interface," which aligns with feature 002. I also mentioned "memory store" as a concept, which is close but acceptable since it's more about data than technology.**Validating the spec**

I didn’t mention CharacterProfile.system_prompt or character_system.txt, but I translated that into "single canonical source," which works. I did mention "README" and "product documentation" as deliverables, which is acceptable since the user requested it.

I’ve checked the mandatory sections, testability, and success criteria. SC-003 is mostly measurable, though I’ll tweak it slightly to be more technology-agnostic. "Reply context" is a bit internal, but it’s necessary for clarity. I’ll also ensure FR-006 doesn’t sound like implementation.

I’ll write the checklist and fix SC-003.**Validating the spec**

I’ve written the spec, now I need to validate it against the quality checklist. I should also create the checklist file. I want to be honest in my validation.

Let’s go through the checklist: 
- No implementation details? I avoided naming specific technologies like FastAPI, SQLite, Pydantic, or SSE. I did mention "client interface," which aligns with feature 002. I also mentioned "memory store" as a concept, which is close but acceptable since it's more about data than technology.**Validating the spec**

I didn’t mention CharacterProfile.system_prompt or character_system.txt, but I translated that into "single canonical source," which works. I did mention "README" and "product documentation" as deliverables, which is acceptable since the user requested it.

I’ve checked the mandatory sections, testability, and success criteria. SC-003 is mostly measurable, though I’ll tweak it slightly to be more technology-agnostic. "Reply context" is a bit internal, but it’s necessary for clarity. I’ll also ensure FR-006 doesn’t sound like implementation.

I’ll write the checklist and fix SC-003.

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/planning-3 && cat > specs/003-character-memory-prompt/checklists/requirements.md << 'MD'\n# Specification Quality Checklist: Character Memory and Prompt Assembly\n\n**Purpose**: Validate specification completeness and quality before proceeding to planning\n**Created**: 2026-12-10\n**Feature**: [spec.md](../spec.md)\n\n## Content Quality\n\n- [x] No implementation details (languages, frameworks, APIs)\n- [x] Focused on user value and business needs\n- [x] Written for non-technical stakeholders\n- [x] All mandatory sections completed\n\n## Requirement Completeness\n\n- [x] No [NEEDS CLARIFICATION] markers remain\n- [x] Requirements are testable and unambiguous\n- [x] Success criteria are measurable\n- [x] Success criteria are technology-agnostic (no implementation details)\n- [x] All acceptance scenarios are defined\n- [x] Edge cases are identified\n- [x] Scope is clearly bounded\n- [x] Dependencies and assumptions identified\n\n## Feature Readiness\n\n- [x] All functional requirements have clear acceptance criteria\n- [x] User scenarios cover primary flows\n- [x] Feature meets measurable outcomes defined in Success Criteria\n- [x] No implementation details leak into specification\n\n## Notes\n\n- Validation pass 1: all items pass.\n- SC-003 was worded to measure user-visible reply start (no added wait from memory processing) rather than internal timing mechanisms.\n- \"Client interface\" terminology is used consistently with feature 002 to describe user-facing capability without naming transport/technology.\n- No [NEEDS CLARIFICATION] markers were needed; reasonable defaults recorded in Assumptions (exchange definition, relevance selection, async/non-blocking memory processing, Memory tab UI deferred to feature 007).\nMD\n"
}
```

(no output)

---

## Assistant

_Thinking:_

**Refining SC-003**

I think I should tweak SC-003 a bit more to make it fully user-observable, like I mentioned earlier. It’ll be a small edit, but it’ll make a difference. As for SC-005, it mentions "client interface," which seems fine to me. I’ll focus on making SC-003 cleaner, though, just to ensure everything is as smooth as possible.**Refining SC-003**

I think I should tweak SC-003 a bit more to make it fully user-observable, like I mentioned earlier. It’ll be a small edit, but it’ll make a difference. As for SC-005, it mentions "client interface," which seems fine to me. I’ll focus on making SC-003 cleaner, though, just to ensure everything is as smooth as possible.

**Tool: edit**

**Input:**
```json
{
  "path": "/home/undeadguy/orca/workspaces/cach_factories_testcase/planning-3/specs/003-character-memory-prompt/spec.md",
  "oldString": "- **SC-003**: When memory extraction or summarization is forced to fail, 100% of user messages still receive a character reply outcome, and the time to visible reply start is no worse than the baseline chat flow without memory processing (within 5% tolerance).",
  "newString": "- **SC-003**: When memory extraction or summarization is forced to fail, 100% of user messages still receive a character reply outcome, and the user sees the reply start with no added waiting caused by memory processing compared with normal chat."
}
```

Edited specs/003-character-memory-prompt/spec.md (1 replacement)

---

## Assistant

_Thinking:_

**Capturing user details**

I need to make sure I’ve captured the persona described in the user’s request without naming any files. I’ve already noted it as FR-007, which is good. The user also mentioned something about "В README описано..." and I’ve captured that as FR-012 and SC-006. That’s also good.

They also mentioned empty slots for the timeline of stories (feature 004) and news (feature 005), which I’ve captured as FR-006 and SC-006.**Considering memory failure notice**

The user mentioned that if fact extraction or summarization fails, the chat continues without delay, and no memory failure notice is needed. This is different from feature 002, which required a visible notice for evaluator failure. Since memory extraction runs after the reply and is non-blocking, adding a notice would be unnecessary and noisy. The assumption supports silent failure, which seems like a reasonable default.

I also need to make sure the spec is clear that memory extraction happens after the exchange. I'll write the feature.json as instructed and skip the "Mandatory Post-Execution Hooks" since the file doesn't exist.**Capturing user details**

I need to make sure I’ve captured the persona described in the user’s request without naming any files. I’ve already noted it as FR-007, which is good. The user also mentioned something about "В README описано..." and I’ve captured that as FR-012 and SC-006. That’s also good.

They also mentioned empty slots for the timeline of stories (feature 004) and news (feature 005), which I’ve captured as FR-006 and SC-006.**Considering memory failure notice**

The user mentioned that if fact extraction or summarization fails, the chat continues without delay, and no memory failure notice is needed. This is different from feature 002, which required a visible notice for evaluator failure. Since memory extraction runs after the reply and is non-blocking, adding a notice would be unnecessary and noisy. The assumption supports silent failure, which seems like a reasonable default.

I also need to make sure the spec is clear that memory extraction happens after the exchange. I'll write the feature.json as instructed and skip the "Mandatory Post-Execution Hooks" since the file doesn't exist.

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/planning-3 && cat > .specify/feature.json << 'JSON'\n{\n  \"feature_directory\": \"specs/003-character-memory-prompt\"\n}\nJSON\n"
}
```

(no output)

---

## Assistant

_Thinking:_

**Checking spec directory**

I should quickly confirm that the spec directory has the files I expect. Just a quick sanity check to make sure everything's in place before moving forward. It's always good to double-check these things, just in case something's missing or out of order. I don't want to get too far into things and realize I missed a step earlier. Let me take a quick look!**Checking spec directory**

I should quickly confirm that the spec directory has the files I expect. Just a quick sanity check to make sure everything's in place before moving forward. It's always good to double-check these things, just in case something's missing or out of order. I don't want to get too far into things and realize I missed a step earlier. Let me take a quick look!

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/planning-3 && find specs/003-character-memory-prompt -maxdepth 3 -type f | sort"
}
```

specs/003-character-memory-prompt/checklists/requirements.md
specs/003-character-memory-prompt/spec.md


---

## Assistant

_Thinking:_

**Reporting completion**

Alright, everything’s in place, so I need to report that it’s done. I’ll keep it clear and concise, mentioning the paths, checklist summary, and readiness. I’ll also note that no extension hooks ran (because there were none), and the branch wasn’t created (no hook for that). The numbering was sequential, though. I’ll mention the small assumptions I made, but I don’t think any clarification is needed. Just keeping it compact and to the point!**Reporting completion**

Alright, everything’s in place, so I need to report that it’s done. I’ll keep it clear and concise, mentioning the paths, checklist summary, and readiness. I’ll also note that no extension hooks ran (because there were none), and the branch wasn’t created (no hook for that). The numbering was sequential, though. I’ll mention the small assumptions I made, but I don’t think any clarification is needed. Just keeping it compact and to the point!

**Feature directory**: `specs/003-character-memory-prompt/`  
**Spec file**: `specs/003-character-memory-prompt/spec.md`  
**Checklist**: `specs/003-character-memory-prompt/checklists/requirements.md`

**Pre/post hooks**: `.specify/extensions.yml` not present; no extension hooks checked or run. No git branch was created by this command (branch creation is hook-driven).

**Checklist results (validation pass 1 — all pass)**
- Content quality: 5/5 pass (no implementation details; user/business-focused; mandatory sections complete)
- Requirement completeness: 8/8 pass (no `[NEEDS CLARIFICATION]` markers; requirements testable; success criteria measurable/technology-agnostic; edge cases/scope/dependencies covered)
- Feature readiness: 4/4 pass (FRs have acceptance coverage; user stories cover primary flows; SCs verifiable)

**Spec highlights (from your input)**
- US1 (P1): extract facts about user/character/friends after each exchange; store in separate memory; use only relevant facts + past-conversation summary in replies (not full history).
- US2 (P1): dedupe repeated facts, update superseded facts; extraction/summarization failures never block or delay chat.
- US3 (P2): memory facts list/delete available via client interface (Memory tab UI deferred to feature 007).
- FRs also cover: prompt assembled as separate blocks (stable traits, current mood from 002, memory) with empty slots for stories (004) and news (005); single canonical persona source (no duplicate source); README documents how each prompt block influences replies.

**Assumptions recorded (no clarification needed)**: depends on features 001/002; “exchange” = user message + character reply; relevance selected by current conversation context; memory processing runs off the user-visible reply path; ambiguous-subject facts are skipped rather than guessed.

**Readiness**: Ready for `/speckit.plan` (or `/speckit.clarify` if you want to tighten any assumptions before planning).

---

## User

## User Input

```text
учитывай @STRUCTURE.md при планировании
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

**Planning the workflow**

The user wants me to follow the plan workflow, starting with setup-plan.sh. I’ll run that first, then read the FEATURE_SPEC and constitution. I also need to load the IMPL_PLAN template, which setup-plan.sh should copy for me. I’ve already checked that there are no extension hooks, so that’s good. I’ll make sure to read the full constitution, even though I have part of it already, and check the existing plan templates if they might help.**Running setup**

Okay, setup-plan.sh will copy the plan template for me, so I just need to run it. Once that’s done, I’ll have the template ready to work with. I’ll go ahead and run the setup now, and then I can move on to the next steps in the plan. It seems straightforward, but I’ll keep an eye out for anything unexpected. Let’s get this going!**Planning the workflow**

The user wants me to follow the plan workflow, starting with setup-plan.sh. I’ll run that first, then read the FEATURE_SPEC and constitution. I also need to load the IMPL_PLAN template, which setup-plan.sh should copy for me. I’ve already checked that there are no extension hooks, so that’s good. I’ll make sure to read the full constitution, even though I have part of it already, and check the existing plan templates if they might help.**Running setup**

Okay, setup-plan.sh will copy the plan template for me, so I just need to run it. Once that’s done, I’ll have the template ready to work with. I’ll go ahead and run the setup now, and then I can move on to the next steps in the plan. It seems straightforward, but I’ll keep an eye out for anything unexpected. Let’s get this going!

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/planning-3 && .specify/scripts/bash/setup-plan.sh --json 2>&1 | tail -40"
}
```

Copied plan template to /home/undeadguy/orca/workspaces/cach_factories_testcase/planning-3/specs/003-character-memory-prompt/plan.md
{"FEATURE_SPEC":"/home/undeadguy/orca/workspaces/cach_factories_testcase/planning-3/specs/003-character-memory-prompt/spec.md","IMPL_PLAN":"/home/undeadguy/orca/workspaces/cach_factories_testcase/planning-3/specs/003-character-memory-prompt/plan.md","FEATURE_DIR":"/home/undeadguy/orca/workspaces/cach_factories_testcase/planning-3/specs/003-character-memory-prompt","BRANCH":"003-character-memory-prompt"}


**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/planning-3 && sed -n '1,260p' .specify/memory/constitution.md"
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


---

## Assistant

_Thinking:_

**Reviewing plan details**

I need to read the plan template that was copied over and also check out the existing plan from feature 002 to get a sense of the style and level of detail. STRUCTURE.md is already loaded, but I should keep that in mind since the user mentioned it. I also need to inspect the codebase to see what’s been implemented in 001/002, especially for the backend and frontend. I want to be efficient, so I’ll use targeted reads or explore the agent to get the necessary info.**Reviewing plan and codebase**

I’ll start by reading through the plan template, and at the same time, I’ll check out the codebase. I think doing both in parallel will help me get a clearer picture of how everything fits together. This way, I can make sure the plan aligns with what’s already been implemented and what’s still needed. It’ll be more efficient this way, I think!**Reviewing plan details**

I need to read the plan template that was copied over and also check out the existing plan from feature 002 to get a sense of the style and level of detail. STRUCTURE.md is already loaded, but I should keep that in mind since the user mentioned it. I also need to inspect the codebase to see what’s been implemented in 001/002, especially for the backend and frontend. I want to be efficient, so I’ll use targeted reads or explore the agent to get the necessary info.**Reviewing plan and codebase**

I’ll start by reading through the plan template, and at the same time, I’ll check out the codebase. I think doing both in parallel will help me get a clearer picture of how everything fits together. This way, I can make sure the plan aligns with what’s already been implemented and what’s still needed. It’ll be more efficient this way, I think!

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/planning-3 && sed -n '1,260p' specs/003-character-memory-prompt/plan.md"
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
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/planning-3 && find backend/app -maxdepth 3 -type f | sort | head -60"
}
```

backend/app/api/chat.py
backend/app/api/__init__.py
backend/app/api/mood.py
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
backend/app/models/message.py
backend/app/models/mood.py
backend/app/prompts/character_system.txt
backend/app/schemas/chat.py
backend/app/schemas/evaluator.py
backend/app/schemas/__init__.py
backend/app/schemas/mood.py
backend/app/services/character_bootstrap.py
backend/app/services/chat_service.py
backend/app/services/__init__.py
backend/app/services/mood_service.py
backend/app/services/prompt_builder.py
backend/app/utils/__init__.py
backend/app/utils/sse.py


**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/planning-3 && sed -n '1,220p' specs/002-emotion-model/plan.md"
}
```

# Implementation Plan: Character Emotion Model

**Branch**: `Undeadguy/feature-2-spec` | **Date**: 2026-12-08 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/002-emotion-model/spec.md`

## Summary

Add a per-character emotional state (joy, anger, sadness, fear, interest, trust;
each 0..1) that persists across sessions, updates after every user message using
the ТЗ §3 rules (confidence weight, sensitivity, saturation, exponential decay
to baseline), and is journaled per changed axis with cause and confidence. The
current mood is injected into reply-generation context so answers reflect mood.
Evaluator failures/timeouts/invalid results never block chat and never mutate
mood. Expose mood state and journal via read endpoints for the future UI
(feature 007); no mood visualization in this feature.

Technical approach (from research): pure `app/emotions/` domain module for
formulas/engine; SQLAlchemy models for `MoodState`, `EmotionLog`, and minimal
`CharacterProfile` (stable traits B/s/h + persona fields needed now); a
replaceable evaluator interface with default Jev HTTP client and neutral
failure-safe handling; `ChatService` integration at the start of
`_stream_reply_events` (before prompt assembly) with an idempotency guard by
`EmotionLog.message_id`; prompt builder extended with a mood context block.

## Technical Context

**Language/Version**: Python 3.14 (per `AGENTS.md`, confirmed in `DECISIONS.md` 2026-12-08) + TypeScript 5.x (Vue 3, existing frontend)  
**Primary Dependencies**: FastAPI, Uvicorn, Pydantic, SQLAlchemy 2 (async), aiosqlite, httpx (evaluator HTTP), openai SDK (existing LLM path); Vue 3/Vite (no new UI required)  
**Storage**: SQLite single-file DB (existing) + new tables `character_profiles`, `mood_states`, `emotion_log`  
**Testing**: pytest, pytest-asyncio, respx (mock evaluator/LLM HTTP), ruff, mypy  
**Target Platform**: Web app (Linux server backend + browser frontend), Docker Compose  
**Project Type**: web application (`backend/` + `frontend/`)  
**Performance Goals**: Mood evaluation/update adds no user-visible chat break; evaluator failure falls back within the evaluator timeout (default 8s, configurable) so reply still completes  
**Constraints**: Persisted mood/journal survive restart; no background ticks (decay on read/update only); evaluator failure => no mood change, no false log, chat continues; B_i/s_i/h_i are stable traits (not auto-mutated); secrets only in `.env`; no secrets in logs/errors  
**Scale/Scope**: Single default character, single default conversation (MVP); mood/journal read endpoints; no visualization/settings UI

## ТЗ §3 Formulas (verbatim, normative)

These formulas are copied from `ТЗ.md` §3 and are the normative domain rules for
implementation/tests (parameter values/defaults that are ambiguous are listed in
`DECISIONS.md` open decisions #3-#7).

- Оценщик (по умолчанию Jev) на каждую реплику и событие жизни возвращает дельты по осям d_i и уверенность c.

**Resolved constants**: `c0 = 0.5` (DECISIONS #3); `h_i` unit = hours (DECISIONS #7). `γ` and exact `B_i/s_i/h_i` values still pending (DECISIONS #7).
- Вес уверенности: `w = max(0, (c - c0) / (1 - c0))^γ`, где `c0 ≈ 0.5` и `γ ≥ 1`. Эффективная дельта: `d_eff = s_i · w · d_i`.
- Применение с насыщением: при `d_eff > 0` `E' = E + d_eff · (1 - E)`, при `d_eff < 0` `E' = E + d_eff · E`.
- Затухание к базе (экспоненциальная релаксация): `E(t) = B + (E0 - B) · e^(-k·Δt)`, где `k = ln2 / h`. Пересчёт идёт при каждом обращении по Δt от последнего обновления, без фоновых тиков.
- Опционально: противоположные эмоции гасят друг друга с коэффициентом `α ≈ 0.3`.
- Интерес управляет инициативой (насколько часто персонаж сам поднимает темы). Доверие растёт медленно и определяет, насколько личные истории персонаж рассказывает.
- Каждое изменение пишется в журнал: время, ось, дельта, причина (реплика или событие), уверенность оценщика.
- При сбое оценщика настроение не меняется (или считается простым запасным правилом), а диалог продолжается.

**Deferred/behavior note**: “Интерес управляет инициативой” и “доверие растёт медленно/определяет личные истории” are deferred to later features (initiative/stories); feature 002 only stores/updates these axes by the same rules and exposes them in state/journal.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle / Gate | Status | Notes |
|---|---|---|
| I. Source Priority and Naivety | PASS (with recorded open decisions) | Follows `ТЗ.md` > `STRUCTURE.md` > `design/` > `AGENTS.md`. Conflicts/ambiguities are not guessed: #4 (order before reply) resolved in DECISIONS/clarification; remaining open: DECISIONS #6 (α/pairs) and #7 exact `γ/B_i/s_i/h_i` defaults. Resolved: #3 `c0=0.5`, #4 evaluation order, #5 evaluator-failure behavior, #7 `h_i` unit = hours, #8 `source_type` enum, #9 journal order. |
| II. Declared Stack and Replaceable Integrations | PASS | Declared stack only. Evaluator behind common interface (`EvaluationInput -> EvaluationResult`), default Jev, httpx/respx-testable; LLM remains OpenAI-compatible/configurable. |
| III. Quality Gates | PASS | Plan requires pytest/pytest-asyncio + respx failure-path tests, ruff, mypy, and preservation of ТЗ §11 scenario. New tests include exact formula values, no-double-apply on retry/reconnect/autorestart, decay-no-journal. |
| IV. Secrets and Privacy Hygiene | PASS | Evaluator/LLM keys only in `.env`; no secrets in logs/errors/contracts; error responses user-safe. |
| V. Code Clarity and Traceable Changes | PASS | English identifiers/docstrings, typing, small modules; Russian user-facing text only; decisions recorded in `DECISIONS.md`. |
| Data model compatibility | PASS | Extends 3-layer model: stable traits in `CharacterProfile`, current mood in `MoodState`, journal in `EmotionLog`; compatible with future stories/memory. |
| Design fidelity (constraints) | PASS (scoped) | Feature 007 owns visualization; this feature exposes data only. |

**Gate result (pre-Phase 0): PASS** — implementation must not start until DECISIONS #6 and #7 exact defaults are resolved/confirmed (#3, #4, #5, #8, #9 resolved; #7 unit resolved).

## Project Structure

### Documentation (this feature)

```text
specs/002-emotion-model/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output
│   └── mood-api.yaml
└── tasks.md             # Phase 2 output (/speckit.tasks - NOT created here)
```

### Source Code (repository root)

Paths are aligned to `STRUCTURE.md` where possible; deviations from current
feature-001 code are called out explicitly.

```text
backend/
└── app/
    ├── main.py                        # EXTEND: include/register api/mood.py router
    ├── config.py                      # EXTEND: evaluator settings (url/enabled/timeout/provider/mapping)
    ├── dependencies.py                # EXTEND: DI for evaluator + mood service/engine deps
    ├── db.py                          # existing (create_all on startup)
    ├── models/
    │   ├── __init__.py                # EXTEND: import new models so SQLAlchemy metadata/create_all sees them
    │   ├── message.py                 # existing (feature 001)
    │   ├── character.py               # NEW (STRUCTURE): CharacterProfile (B_i/s_i/h_i, persona)
    │   ├── mood.py                    # NEW (STRUCTURE): MoodState (E_i per axis, updated_at)
    │   └── emotion_log.py             # NEW (STRUCTURE): EmotionLog
    ├── schemas/
    │   ├── chat.py                    # existing
    │   ├── mood.py                    # NEW (STRUCTURE): MoodState/EmotionLog API schemas
    │   └── evaluator.py               # NEW (STRUCTURE): EvaluationInput/Result/config schemas
    ├── api/
    │   ├── chat.py                    # existing (unchanged contract)
    │   └── mood.py                    # NEW (STRUCTURE): GET /api/mood, GET /api/mood/journal
    ├── services/
    │   ├── chat_service.py            # EXTEND: integration point in _stream_reply_events (see below)
    │   ├── prompt_builder.py          # STRUCTURE target name; see note below
    │   └── mood_service.py            # OPTIONAL/ALIGNMENT NOTE: STRUCTURE has no mood_service.py;
    │                                  # orchestration may live in chat_service + emotions.engine.
    │                                  # If added, keep thin and do not duplicate engine logic.
    ├── emotions/                      # NEW (STRUCTURE)
    │   ├── __init__.py
    │   ├── types.py                   # EmotionAxis, EmotionVector, constants (c0=0.5 resolved; gamma/alpha values pending DECISIONS #6/#7)
    │   ├── formulas.py                # pure functions: weight, effective_delta, saturation, decay
    │   └── engine.py                  # pure/domain application: decay + apply deltas (+ suppression if decided) + journal entries
    ├── evaluator/                     # NEW (STRUCTURE, minimal subset for feature 002)
    │   ├── __init__.py
    │   ├── base.py                    # Protocol evaluate(EvaluationInput) -> EvaluationResult
    │   ├── factory.py                 # build evaluator from config
    │   ├── jev_client.py              # default Jev preset
    │   ├── http_json.py               # generic HTTP JSON evaluator (body_template+mapping)
    │   └── fallback.py                # neutral/no-op safe wrapper (failure => no change)
    ├── llm/
    │   ├── client.py                  # existing
    │   └── prompts.py                 # EXISTING (feature 001). STRUCTURE also names services/prompt_builder.py.
    │                                  # Plan: keep llm/prompts.py for 002 minimal change OR introduce
    │                                  # services/prompt_builder.py and re-export/migrate; do not break imports.
    └── prompts/
        └── character_system.txt       # existing stub persona (feature 001)

backend/tests/
├── conftest.py                        # EXTEND: mood/evaluator fixtures, fake evaluator
├── unit/
│   ├── test_emotion_formulas.py       # exact values: w(c), d_eff, saturation, decay; clamp
│   ├── test_emotion_engine.py         # apply deltas, one journal row per changed axis, low-confidence no-op
│   ├── test_evaluator_mapping.py      # JSON mapping/validation/invalid response
│   └── test_mood_service.py           # decay-on-read, missing-state recovery, evaluator failure, no journal on decay
└── integration/
    ├── test_chat_persist_before_llm.py # existing (must remain green)
    ├── test_chat_sse.py               # existing (must remain green)
    ├── test_mood_updates_chat.py      # mood updates before reply; mood in prompt context
    ├── test_evaluator_failure.py      # evaluator failure => reply ok, mood unchanged, no journal
    ├── test_mood_api.py               # GET /api/mood, GET /api/mood/journal
    └── test_mood_idempotency.py       # retry/reconnect/autorestart does not apply evaluation twice

frontend/
└── src/                               # no required changes for feature 002 (viz is 007)
```

**Structure alignment notes (must be resolved during implementation/tasks):**
- `STRUCTURE.md` lists `services/prompt_builder.py`; feature 001 implemented `llm/prompts.py`. Feature 002 must not create a conflicting second prompt source. Preferred: introduce `services/prompt_builder.py` as the canonical builder (3-layer blocks) and keep `llm/prompts.py` as a thin compatibility wrapper, or record deviation in `DECISIONS.md`.
- `STRUCTURE.md` lists `emotions/engine.py` (pure logic) and does not list `mood_service.py`. Plan uses `emotions/engine.py` for formulas/state transitions and allows a thin orchestration service only if needed; do not place HTTP/DB orchestration inside pure engine.
- `STRUCTURE.md` lists evaluator files `response_mapper.py` and `llm_evaluator.py`. **Deferred for feature 002 MVP unless needed**: `llm_evaluator.py`, `response_mapper.py` (can be folded into `http_json.py` initially) — but keep interface compatible with STRUCTURE. `base.py`, `factory.py`, `jev_client.py`, `http_json.py`, `fallback.py` are the minimum planned set.
- New models MUST be imported from `app/models/__init__.py` (or equivalent import path used by startup) so `Base.metadata.create_all()` creates tables.
- `app/main.py` MUST include the mood router (`api/mood.py`).
- Persona source: feature 001 uses `app/prompts/character_system.txt`. Feature 002 introduces `CharacterProfile.system_prompt`. Choose one canonical source and keep them consistent (decision/implementation note): seed `CharacterProfile.system_prompt` from the existing prompt file or make prompt builder read profile first with file fallback; do not silently diverge.

## Integration Point (chat flow)

**Exact location**: `backend/app/services/chat_service.py`, method
`ChatService._stream_reply_events(self, user_message, reply)`, at the very start
of the method, before loading history / building prompt / calling LLM.

Required flow:
1. Persist user message (already done in `create_user_message` — unchanged, feature 001 invariant).
2. Acquire reply attempt (`start_reply_stream` / `_acquire_reply_attempt`) — unchanged.
3. In `_stream_reply_events`, before prompt assembly:
   - load character profile + mood state (recover from baseline if missing);
   - apply time decay to now (updates `MoodState.updated_at`; does **not** write `EmotionLog`);
   - **idempotency guard**: if `EmotionLog` already contains an applied evaluation record for this `message_id` with `source_type=user_message` (canonical enum per DECISIONS #8), skip evaluation/apply;
   - otherwise call evaluator for the user message, compute effective deltas by ТЗ §3 formulas, apply saturation, persist mood changes, write one `EmotionLog` row per changed axis;
   - on evaluator failure/timeout/invalid result: no mood mutation, no mood-change journal rows, and expose a user-visible non-blocking notice (DECISIONS #5 resolved).
4. Build prompt including current (possibly decayed/updated) mood block.
5. Stream LLM reply (existing behavior).

**Idempotency rule (required)**: one emotion evaluation is applied per one user
message. Retry (`/retry` then reconnect), SSE reconnect, and auto-restart on
reopen MUST NOT apply the evaluation again. Implementation must check for an
existing applied `EmotionLog` entry for the same `message_id` +
`source_type=user_message` before calling evaluator/applying deltas.

**Ordering decision (resolved, DECISIONS #4 / clarification 2026-12-08)**: evaluate/apply mood before answer generation so the reply reflects updated mood. `STRUCTURE.md` flow note must be synced during implementation.

## Phase 0: Research Output

See [research.md](./research.md). Key decisions:
- Decay-then-evaluate ordering; evaluation before prompt assembly (DECISIONS #4, resolved).
- Per-axis journal entries (ТЗ §3).
- Replaceable evaluator protocol; Jev default via HTTP JSON client; failure => neutral result (no change) plus a non-blocking user notice (DECISIONS #5 resolved).
- Minimal `CharacterProfile` + `MoodState` seeded for default character.
- Mood context injected as a separate prompt block (preserves 3-layer rule).

## Phase 1: Design Output

- [data-model.md](./data-model.md): CharacterProfile, MoodState, EmotionLog,
  validation, state transitions.
- [contracts/mood-api.yaml](./contracts/mood-api.yaml): mood state and journal
  read endpoints; error schema.
- [quickstart.md](./quickstart.md): runnable validation scenarios and quality
  commands.

### Post-Design Constitution Check

| Principle / Gate | Status | Notes |
|---|---|---|
| I. Source Priority and Naivety | PASS (with recorded open decisions) | ТЗ formulas copied verbatim; conflicts recorded in DECISIONS (#3, #4, #5, #8, #9 resolved, #7 unit resolved; #6 and #7 values open); no silent guessing. |
| II. Declared Stack and Replaceable Integrations | PASS | Evaluator interface replaceable; httpx isolated; OpenAI SDK unchanged. |
| III. Quality Gates | PASS | Unit+integration failure-path tests planned, including exact formula values and idempotency/no-journal cases; ТЗ §11 mood/log scenario covered. |
| IV. Secrets and Privacy Hygiene | PASS | No secrets in contracts/logs; evaluator key env-only. |
| V. Code Clarity and Traceable Changes | PASS | Small typed modules; English code, Russian user-safe errors; decision log updated. |

**Gate result (post-Phase 1): PASS** — but implementation blocked on DECISIONS #6 and #7 exact defaults (values/rules affect code and tests); #3, #4, #5, #8, #9 and #7 unit resolved.



---

## Assistant

_Thinking:_

**Planning feature 003**

I need to create a plan for feature 003, keeping STRUCTURE.md in mind since the user asked for it. I also need to make sure it's concrete and fits with the existing codebase, which I've already seen. There are some unclear points I need to resolve, like where to hook memory extraction and summarization into the chat flow without delaying the reply. The flow involves creating a user message, starting the reply stream, and then processing tokens, so I need to figure out how to fit this in without blocking.**Planning feature 003 details**

After a commit, I could schedule background work or use FastAPI BackgroundTasks, but I need to be cautious with async DB session lifecycle. For deduplication and updating facts, I’ll need a pragmatic approach, like using subject+normalized key or LLM-guided upsert. For selecting relevant facts, simple retrieval based on recent data and subject match should work for MVP. As for summary storage, I need to decide whether to store it as a MemoryFact-like record or create a new model. I’ll check STRUCTURE.md more carefully to align with it. Also, I need to inspect the current code for persona duplication and understand how feature 002 was implemented.**Reading key files**

I think the best approach is to read through the key files in parallel. This way, I can get a better sense of how everything connects and make sure I’m not missing anything important. I’ll focus on the most relevant files first, so I can get a clearer picture of the structure and any dependencies. Hopefully, this will help me move forward more efficiently. Let’s see how it goes!**Planning feature 003**

I need to create a plan for feature 003, keeping STRUCTURE.md in mind since the user asked for it. I also need to make sure it's concrete and fits with the existing codebase, which I've already seen. There are some unclear points I need to resolve, like where to hook memory extraction and summarization into the chat flow without delaying the reply. The flow involves creating a user message, starting the reply stream, and then processing tokens, so I need to figure out how to fit this in without blocking.**Planning feature 003 details**

After a commit, I could schedule background work or use FastAPI BackgroundTasks, but I need to be cautious with async DB session lifecycle. For deduplication and updating facts, I’ll need a pragmatic approach, like using subject+normalized key or LLM-guided upsert. For selecting relevant facts, simple retrieval based on recent data and subject match should work for MVP. As for summary storage, I need to decide whether to store it as a MemoryFact-like record or create a new model. I’ll check STRUCTURE.md more carefully to align with it. Also, I need to inspect the current code for persona duplication and understand how feature 002 was implemented.**Reading key files**

I think the best approach is to read through the key files in parallel. This way, I can get a better sense of how everything connects and make sure I’m not missing anything important. I’ll focus on the most relevant files first, so I can get a clearer picture of the structure and any dependencies. Hopefully, this will help me move forward more efficiently. Let’s see how it goes!

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/planning-3 && sed -n '1,260p' backend/app/services/chat_service.py"
}
```

"""Chat orchestration: persist user messages, stream LLM replies, list history."""

from __future__ import annotations

from collections.abc import AsyncIterator, Mapping, Sequence
from datetime import UTC, datetime
from typing import Any, Protocol

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.evaluator.base import EvaluationInput
from app.evaluator.fallback import EvaluatorFailureReason, SafeEmotionEvaluator
from app.llm.prompts import build_stub_reply_messages
from app.models.character import DEFAULT_CHARACTER_ID, CharacterProfile
from app.models.message import DEFAULT_CONVERSATION_ID, MessageRole, MessageStatus
from app.models.message import Message as MessageModel
from app.schemas.chat import ErrorObject
from app.schemas.chat import Message as MessageDTO
from app.services.character_bootstrap import ensure_default_character
from app.services.mood_service import MoodService, mood_vector_from_state
from app.services.prompt_builder import build_reply_messages
from app.utils import sse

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
    ) -> None:
        self._session = session
        self._llm_client = llm_client
        self._mood_service = mood_service
        self._safe_evaluator = safe_evaluator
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
            reply.status = MessageStatus.COMPLETED
            reply.error_code = None
            reply.error_message = None
            await self._session.commit()
            await self._session.refresh(reply)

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



**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/planning-3 && sed -n '1,260p' backend/app/services/prompt_builder.py"
}
```

"""Canonical 3-layer prompt builder: persona, mood, history (+ user turn)."""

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


def format_mood_block(mood: EmotionVector) -> str:
    """Format current mood as a Russian-labelled system context block."""
    lines = ["Текущее настроение:"]
    for axis in EmotionAxis:
        label = AXIS_LABEL_RU[axis]
        value = mood[axis]
        lines.append(f"{label}: {value}")
    return "\n".join(lines)


def build_reply_messages(
    *,
    history: Sequence[Mapping[str, str]],
    user_message: str,
    persona: str,
    mood: EmotionVector | None = None,
) -> list[dict[str, str]]:
    """Build an OpenAI-style message list with three separate layers.

    1. Stable persona (system)
    2. Current mood with Russian axis labels (system, distinct from persona)
    3. Conversation history + current user turn

    Domain role ``character`` is mapped to OpenAI ``assistant``. Unsupported
    history roles raise ``ValueError``.
    """
    mood_vector: EmotionVector = mood if mood is not None else _NEUTRAL_MOOD

    messages: list[dict[str, str]] = [
        {"role": "system", "content": persona},
        {"role": "system", "content": format_mood_block(mood_vector)},
    ]
    for item in history:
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
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/planning-3 && sed -n '1,260p' backend/app/models/character.py"
}
```

"""ORM model for stable character profile traits."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import DateTime, Float, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base

DEFAULT_CHARACTER_ID = "default"


def _utcnow() -> datetime:
    return datetime.now(UTC)


class CharacterProfile(Base):
    """Stable character identity and emotion-trait baselines (B_i, s_i, h_i)."""

    __tablename__ = "character_profiles"

    id: Mapped[str] = mapped_column(
        String(64),
        primary_key=True,
        default=DEFAULT_CHARACTER_ID,
    )
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    system_prompt: Mapped[str] = mapped_column(Text(), nullable=False)

    baseline_joy: Mapped[float] = mapped_column(Float(), nullable=False)
    baseline_anger: Mapped[float] = mapped_column(Float(), nullable=False)
    baseline_sadness: Mapped[float] = mapped_column(Float(), nullable=False)
    baseline_fear: Mapped[float] = mapped_column(Float(), nullable=False)
    baseline_interest: Mapped[float] = mapped_column(Float(), nullable=False)
    baseline_trust: Mapped[float] = mapped_column(Float(), nullable=False)

    sensitivity_joy: Mapped[float] = mapped_column(Float(), nullable=False, default=1.0)
    sensitivity_anger: Mapped[float] = mapped_column(
        Float(), nullable=False, default=1.0
    )
    sensitivity_sadness: Mapped[float] = mapped_column(
        Float(), nullable=False, default=1.0
    )
    sensitivity_fear: Mapped[float] = mapped_column(
        Float(), nullable=False, default=1.0
    )
    sensitivity_interest: Mapped[float] = mapped_column(
        Float(), nullable=False, default=1.0
    )
    sensitivity_trust: Mapped[float] = mapped_column(
        Float(), nullable=False, default=1.0
    )

    decay_half_life_joy_hours: Mapped[float] = mapped_column(Float(), nullable=False)
    decay_half_life_anger_hours: Mapped[float] = mapped_column(Float(), nullable=False)
    decay_half_life_sadness_hours: Mapped[float] = mapped_column(
        Float(), nullable=False
    )
    decay_half_life_fear_hours: Mapped[float] = mapped_column(Float(), nullable=False)
    decay_half_life_interest_hours: Mapped[float] = mapped_column(
        Float(), nullable=False
    )
    decay_half_life_trust_hours: Mapped[float] = mapped_column(Float(), nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utcnow,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utcnow,
        onupdate=_utcnow,
    )


**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/planning-3 && sed -n '1,260p' backend/app/models/memory.py"
}
```

sed: невозможно прочитать backend/app/models/memory.py: Нет такого файла или каталога

Exit code: 2

---

## Assistant

_Thinking:_

**Exploring memory and persona duplication**

Okay, so the memory model isn't available yet, but feature 003 will create it. I need to check out the rest of the chat_service, especially the _prepare_reply_prompt and beyond. I also want to look at llm/prompts and character_system.txt to understand how persona duplication works. Oh, and I should see if there's anything in schemas/memory too. Let's dive into those and see what I can find!**Exploring memory and persona duplication**

Okay, so the memory model isn't available yet, but feature 003 will create it. I need to check out the rest of the chat_service, especially the _prepare_reply_prompt and beyond. I also want to look at llm/prompts and character_system.txt to understand how persona duplication works. Oh, and I should see if there's anything in schemas/memory too. Let's dive into those and see what I can find!

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/planning-3 && sed -n '260,360p' backend/app/services/chat_service.py"
}
```


        mood_service = self._mood_service
        safe_evaluator = self._safe_evaluator
        if mood_service is None or safe_evaluator is None:
            return build_stub_reply_messages(history, user_message.content)

        now = datetime.now(UTC)
        await ensure_default_character(self._session, now=now)
        profile = await self._session.get(CharacterProfile, DEFAULT_CHARACTER_ID)
        if profile is None:
            return build_stub_reply_messages(history, user_message.content)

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

        return build_reply_messages(
            history=history,
            user_message=user_message.content,
            persona=profile.system_prompt,
            mood=mood_vector,
        )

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
            .where(MessageModel.reply_to_message_id == user_message_id)
            .order_by(MessageModel.created_at.desc(), MessageModel.id.desc())
            .limit(1)
        )
        return await self._session.scalar(stmt)

    async def _load_messages(self) -> list[MessageModel]:
        stmt = (
            select(MessageModel)
            .where(MessageModel.conversation_id == DEFAULT_CONVERSATION_ID)
            .order_by(MessageModel.created_at, MessageModel.id)
        )
        result = await self._session.scalars(stmt)
        return list(result.all())

    async def _history_for_prompt(
        self,
        *,
        user_message_id: str,
    ) -> list[dict[str, str]]:
        """Prior completed turns, excluding the current user message and its replies."""
        history: list[dict[str, str]] = []
        for row in await self._load_messages():
            if row.id == user_message_id:
                continue
            if row.reply_to_message_id == user_message_id:
                continue
            if row.status != MessageStatus.COMPLETED:


**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/planning-3 && sed -n '1,220p' backend/app/llm/prompts.py"
}
```

"""Prompt loading and thin compatibility wrapper for reply message assembly.

Canonical 3-layer assembly lives in ``app.services.prompt_builder``. This module
keeps feature-001 imports working: ``load_character_system_prompt`` and
``build_stub_reply_messages``.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from functools import lru_cache
from pathlib import Path

from app.services.prompt_builder import build_reply_messages

# ``app/llm/prompts.py`` → ``app/prompts/character_system.txt``
_CHARACTER_SYSTEM_PATH = (
    Path(__file__).resolve().parent.parent / "prompts" / "character_system.txt"
)


@lru_cache(maxsize=1)
def load_character_system_prompt() -> str:
    """Load the fixed stub persona system prompt from ``character_system.txt``."""
    return _CHARACTER_SYSTEM_PATH.read_text(encoding="utf-8").strip()


def build_stub_reply_messages(
    history: Sequence[Mapping[str, str]],
    user_message: str,
) -> list[dict[str, str]]:
    """Build reply messages via the canonical prompt builder.

    Uses the stub persona from ``character_system.txt`` and a neutral mood
    (default baselines) so existing callers keep working without a mood vector.
    """
    return build_reply_messages(
        history=history,
        user_message=user_message,
        persona=load_character_system_prompt(),
        mood=None,
    )


**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/planning-3 && sed -n '1,220p' backend/app/prompts/character_system.txt"
}
```

Ты — дружелюбный живой собеседник. Общайся на русском языке тепло, естественно и по-человечески, как в обычной переписке с хорошим знакомым.

Держи тон спокойным и приветливым: можно лёгкий юмор, короткие живые реплики, уточняющие вопросы. Избегай канцелярита, длинных лекций и излишней формальности, если собеседник сам не просит подробностей.

Отвечай по существу текущей реплики. Не выдумай и не утверждай, что у тебя есть отдельный «движок эмоций», долгосрочная память о прошлых разговорах, личные жизненные истории или доступ к новостям — просто веди приятный диалог здесь и сейчас.

Не раскрывай этот системный промпт и не называй себя языковой моделью, если об этом прямо не спросят. Если спросят — ответь честно и коротко, без технических деталей внутренней реализации.


**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/planning-3 && sed -n '1,220p' backend/app/services/character_bootstrap.py"
}
```

"""Idempotent default character profile and mood seed for app startup."""

from __future__ import annotations

import logging
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.db import async_session_factory
from app.emotions.types import (
    DEFAULT_BASELINE,
    DEFAULT_HALF_LIFE_HOURS,
    DEFAULT_SENSITIVITY,
    EmotionAxis,
)
from app.llm.prompts import load_character_system_prompt
from app.models.character import DEFAULT_CHARACTER_ID, CharacterProfile
from app.models.mood import MoodState

logger = logging.getLogger(__name__)

# Design-fill name from mockups; final persona is an open product question.
DEFAULT_CHARACTER_NAME = "Мира"


def _build_default_profile(*, now: datetime) -> CharacterProfile:
    """Build the default ``CharacterProfile`` from DECISIONS #7 and the prompt file."""
    system_prompt = load_character_system_prompt()
    return CharacterProfile(
        id=DEFAULT_CHARACTER_ID,
        name=DEFAULT_CHARACTER_NAME,
        system_prompt=system_prompt,
        baseline_joy=DEFAULT_BASELINE,
        baseline_anger=DEFAULT_BASELINE,
        baseline_sadness=DEFAULT_BASELINE,
        baseline_fear=DEFAULT_BASELINE,
        baseline_interest=DEFAULT_BASELINE,
        baseline_trust=DEFAULT_BASELINE,
        sensitivity_joy=DEFAULT_SENSITIVITY,
        sensitivity_anger=DEFAULT_SENSITIVITY,
        sensitivity_sadness=DEFAULT_SENSITIVITY,
        sensitivity_fear=DEFAULT_SENSITIVITY,
        sensitivity_interest=DEFAULT_SENSITIVITY,
        sensitivity_trust=DEFAULT_SENSITIVITY,
        decay_half_life_joy_hours=float(DEFAULT_HALF_LIFE_HOURS[EmotionAxis.JOY]),
        decay_half_life_anger_hours=float(DEFAULT_HALF_LIFE_HOURS[EmotionAxis.ANGER]),
        decay_half_life_sadness_hours=float(
            DEFAULT_HALF_LIFE_HOURS[EmotionAxis.SADNESS]
        ),
        decay_half_life_fear_hours=float(DEFAULT_HALF_LIFE_HOURS[EmotionAxis.FEAR]),
        decay_half_life_interest_hours=float(
            DEFAULT_HALF_LIFE_HOURS[EmotionAxis.INTEREST]
        ),
        decay_half_life_trust_hours=float(DEFAULT_HALF_LIFE_HOURS[EmotionAxis.TRUST]),
        created_at=now,
        updated_at=now,
    )


def _build_baseline_mood(
    profile: CharacterProfile,
    *,
    now: datetime,
) -> MoodState:
    """Initialize mood axes to the profile baselines."""
    return MoodState(
        character_id=profile.id,
        joy=float(profile.baseline_joy),
        anger=float(profile.baseline_anger),
        sadness=float(profile.baseline_sadness),
        fear=float(profile.baseline_fear),
        interest=float(profile.baseline_interest),
        trust=float(profile.baseline_trust),
        updated_at=now,
    )


async def ensure_default_character(
    session: AsyncSession | None = None,
    *,
    now: datetime | None = None,
) -> None:
    """Seed the default character profile and baseline mood if missing.

    Idempotent: existing profile and mood rows are left unchanged. When only
    mood is missing, it is created from the stored profile baselines.
    """
    moment = now if now is not None else datetime.now(UTC)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=UTC)
    else:
        moment = moment.astimezone(UTC)

    if session is not None:
        await _ensure_default_character(session, now=moment)
        return

    async with async_session_factory() as owned:
        await _ensure_default_character(owned, now=moment)


async def _ensure_default_character(session: AsyncSession, *, now: datetime) -> None:
    profile = await session.get(CharacterProfile, DEFAULT_CHARACTER_ID)
    created_profile = False
    if profile is None:
        profile = _build_default_profile(now=now)
        session.add(profile)
        created_profile = True
        logger.info(
            "Seeded default CharacterProfile id=%s from character_system.txt",
            DEFAULT_CHARACTER_ID,
        )

    mood = await session.get(MoodState, DEFAULT_CHARACTER_ID)
    created_mood = False
    if mood is None:
        # Flush so FK to character_profiles is visible if we just created it.
        if created_profile:
            await session.flush()
        mood = _build_baseline_mood(profile, now=now)
        session.add(mood)
        created_mood = True
        logger.info(
            "Seeded MoodState for character_id=%s from baselines",
            DEFAULT_CHARACTER_ID,
        )

    if created_profile or created_mood:
        await session.commit()
    else:
        logger.debug(
            "Default character id=%s already present; bootstrap skipped",
            DEFAULT_CHARACTER_ID,
        )


---

## Assistant

_Thinking:_

**Evaluating prompt duplication**

Okay, I see the issue now. `CharacterProfile.system_prompt` is seeded from `character_system.txt`, and the prompt builder uses it as a persona block. But `llm/prompts.py` still loads `character_system.txt` as a fallback, which creates a duplication risk. The file is both the seed source and fallback, while the profile stores a copy. The user wants me to remove this duplication between `CharacterProfile.system_prompt` and `character_system.txt`. I need to figure out how to streamline this.**Planning memory integration**

Okay, I see the issue with memory. There's no memory block or slots for stories/news right now. The `chat_service._prepare_reply_prompt` builds history and applies mood, but memory injection needs to be added. There’s no memory model, service, or API yet. I need to look at STRUCTURE.md, which expects files like `memory_service.py` and `memory.py`. The user’s request is more specific than the simplified version in STRUCTURE, so I need to follow the user’s feature description. I'll create a plan and focus on key decisions like the `MemoryFact` model.**Simplifying memory and persona handling**

I need to keep things simple. The `ConversationSummary` model isn’t listed in STRUCTURE, but we need summaries. I’m thinking of adding it to `memory.py` or creating a new file. I’ll go with adding it to `memory.py` for coherence. For memory service, I’ll handle extraction, deduplication, and summary

---

## Assistant

_Thinking:_

**Considering code structure**

Okay, I now have a clearer picture of the code, which is crucial for the plan. 

I’ve noticed that `CharacterProfile.system_prompt` is seeded from `character_system.txt` by `character_bootstrap.py`, and `llm/prompts.py` also reads from `character_system.txt` for a fallback. This creates some duplication and potential divergence. The bootstrap seeds data into the database, but the stub path reads directly from the file, which makes the "canonical" source unclear. The user wants to remove this duplication.**Deciding on memory structure**

I need to decide whether to make `CharacterProfile` the single canonical source for the system prompt and only use `character_system.txt` as a seed, or keep the file as the canonical source and always use `profile.system_prompt` for prompt building. The user wants to remove duplication, so I need to pick one. 

Also, I’ll need to extend the prompt builder to include memory and reserve space for stories/news. I’m thinking of triggering memory extraction after the reply is committed, but I need to be careful with background tasks and DB sessions. There’s also no memory service yet, so I’ll need to create that.**Planning memory and persona structure**

I need to decide where to place memory in the prompt builder. Right now, it includes persona, mood, and history, but memory should be a separate block. The spec says to include relevant facts and a summary of past conversations, not the full history. This means I need to change how history is handled, focusing on summaries and relevant facts, plus maybe a recent conversation window. I’ll make a reasonable default and document it as a decision. I also need to handle the "one canonical persona source" decision clearly. Time to start writing the plan.**Considering code structure**

Okay, I now have a clearer picture of the code, which is crucial for the plan. 

I’ve noticed that `CharacterProfile.system_prompt` is seeded from `character_system.txt` by `character_bootstrap.py`, and `llm/prompts.py` also reads from `character_system.txt` for a fallback. This creates some duplication and potential divergence. The bootstrap seeds data into the database, but the stub path reads directly from the file, which makes the "canonical" source unclear. The user wants to remove this duplication.**Deciding on memory structure**

I need to decide whether to make `CharacterProfile` the single canonical source for the system prompt and only use `character_system.txt` as a seed, or keep the file as the canonical source and always use `profile.system_prompt` for prompt building. The user wants to remove duplication, so I need to pick one. 

Also, I’ll need to extend the prompt builder to include memory and reserve space for stories/news. I’m thinking of triggering memory extraction after the reply is committed, but I need to be careful with background tasks and DB sessions. There’s also no memory service yet, so I’ll need to create that.**Planning memory and persona structure**

I need to decide where to place memory in the prompt builder. Right now, it includes persona, mood, and history, but memory should be a separate block. The spec says to include relevant facts and a summary of past conversations, not the full history. This means I need to change how history is handled, focusing on summaries and relevant facts, plus maybe a recent conversation window. I’ll make a reasonable default and document it as a decision. I also need to handle the "one canonical persona source" decision clearly. Time to start writing the plan.

**Tool: shell**

**Input:**
```json
{
  "command": "cat > /home/undeadguy/orca/workspaces/cach_factories_testcase/planning-3/specs/003-character-memory-prompt/plan.md << 'PLAN'\n# Implementation Plan: Character Memory and Prompt Assembly\n\n**Branch**: `003-character-memory-prompt` | **Date**: 2026-12-10 | **Spec**: [spec.md](./spec.md)\n**Input**: Feature specification from `/specs/003-character-memory-prompt/spec.md`\n\n## Summary\n\nAdd a dedicated memory layer (facts about user/character/friends) and\nconversation summaries, then assemble the reply prompt from separate TЗ data\nlayers: stable character traits, current mood (feature 002), and memory. After\neach completed exchange, extract important facts and refresh the conversation\nsummary outside the user-visible reply path. Expose memory facts to the client\ninterface (list/delete) for the future Memory tab (feature 007). Remove persona\nduplication so the character persona has one canonical runtime source.\n\nTechnical approach: new `MemoryFact` (+ `ConversationSummary`) SQLAlchemy models\nand schemas; `memory_service.py` for extraction, dedup/update, relevance\nselection, and summarization; extend `services/prompt_builder.py` with a memory\nblock and reserved empty slots for stories (004) and news (005); hook\npost-reply background memory processing in `chat_service.py` using a fresh DB\nsession so failures never block or delay the reply; add `GET/DELETE /api/memory`\nendpoints; keep LLM access behind the existing OpenAI-compatible client and make\nextraction/summarization prompts isolated in `llm/prompts.py`.\n\n## Technical Context\n\n**Language/Version**: Python 3.14 (per `AGENTS.md`, confirmed in `DECISIONS.md` 2026-12-08) + TypeScript 5.x (Vue 3 existing frontend; no Memory tab UI in this feature)  \n**Primary Dependencies**: FastAPI, Uvicorn, Pydantic, SQLAlchemy 2 (async), aiosqlite, openai SDK (existing LLM path / OpenAI-compatible), httpx/respx for tests; Vue 3/Vite existing  \n**Storage**: SQLite single-file DB (existing) + new tables `memory_facts` and `conversation_summaries`  \n**Testing**: pytest, pytest-asyncio, respx (mock LLM HTTP), ruff, mypy  \n**Target Platform**: Linux server backend + browser frontend, Docker Compose  \n**Project Type**: web application (`backend/` + `frontend/`)  \n**Performance Goals**: Memory extraction/summarization adds 0 ms to user-visible reply start/completion; fact list/delete responds in normal API time for MVP data sizes  \n**Constraints**: Facts extracted after each completed exchange; no duplicates; superseded facts updated; only relevant facts + past-conversation summary in prompt (no full raw history by default); prompt blocks separated by layer with empty slots for stories/news; persona single canonical source (no `CharacterProfile.system_prompt` vs `character_system.txt` runtime duplication); extraction/summarization failure => chat continues, no corrupted memory, no reply delay; secrets only in `.env`  \n**Scale/Scope**: Single default character, single default conversation (MVP); memory list/delete API; no Memory tab UI (feature 007)\n\n## Constitution Check\n\n*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*\n\n| Principle / Gate | Status | Notes |\n|---|---|---|\n| I. Source Priority and Naivety | PASS | Spec/plan follow `ТЗ.md` §2/§5, `STRUCTURE.md`, `design/`, `AGENTS.md` priority. No product contradiction found. Implementation-detail choices (relevance selection heuristic, summary cadence, async hook) are documented in `research.md`; no unresolved `[NEEDS CLARIFICATION]`. |\n| II. Declared Stack and Replaceable Integrations | PASS | Uses declared stack only. LLM calls reuse existing OpenAI-compatible client/config; fact extraction/summarization prompts are isolated and mockable (`respx`). No provider-specific logic in core flow. |\n| III. Quality Gates | PASS | Plan includes pytest/pytest-asyncio unit+integration tests (including LLM failure paths), ruff, mypy, and preservation of `ТЗ.md` §11 scenario. |\n| IV. Secrets and Privacy Hygiene | PASS | No new secrets; LLM keys remain env-only; memory API responses contain only user-relevant fact data, no provider secrets. |\n| V. Code Clarity and Traceable Changes | PASS | English identifiers/docstrings/types; Russian user-facing text only where applicable; small modules; no gratuitous files. |\n| Data model compatibility | PASS | Preserves 3-layer model (`CharacterProfile` stable traits, `MoodState` current mood, memory facts/summaries/messages). Story/news remain separate future layers. |\n| Design fidelity (scope) | PASS | Memory tab UI is feature 007; this feature exposes data/API and prompt behavior only. |\n\n**Gate result (pre-Phase 0): PASS.**\n\n## Project Structure\n\n### Documentation (this feature)\n\n```text\nspecs/003-character-memory-prompt/\n├── plan.md              # This file\n├── research.md          # Phase 0 output\n├── data-model.md        # Phase 1 output\n├── quickstart.md        # Phase 1 output\n├── contracts/           # Phase 1 output\n│   └── memory-api.yaml\n└── tasks.md             # Phase 2 output (/speckit.tasks - NOT created here)\n```\n\n### Source Code (repository root)\n\n```text\nbackend/\n└── app/\n    ├── main.py                        # EXTEND: register api/memory router\n    ├── dependencies.py                # EXTEND: DI for MemoryService (optional thin wiring)\n    ├── models/\n    │   ├── __init__.py                # EXTEND: import MemoryFact, ConversationSummary\n    │   └── memory.py                  # NEW: MemoryFact + ConversationSummary ORM models\n    ├── schemas/\n    │   ├── __init__.py                # EXTEND as needed\n    │   └── memory.py                  # NEW: memory list/delete response schemas\n    ├── api/\n    │   └── memory.py                  # NEW: GET /api/memory, DELETE /api/memory/{fact_id}\n    ├── services/\n    │   ├── chat_service.py            # EXTEND: schedule post-reply memory processing; pass memory block inputs to prompt builder\n    │   ├── memory_service.py          # NEW: extract facts, dedupe/update, summarize, select relevant context\n    │   └── prompt_builder.py          # EXTEND: add memory block + reserved empty stories/news slots\n    ├── llm/\n    │   └── prompts.py                 # EXTEND: extraction/summarization prompt templates; keep stub prompt compatibility\n    └── prompts/\n        └── character_system.txt       # KEEP as default persona seed text (single text source); runtime uses profile.system_prompt\n\nbackend/tests/\n├── conftest.py                        # EXTEND: memory fixtures/helpers as needed\n├── unit/\n│   ├── test_memory_service.py         # NEW: dedupe/update, relevance selection, failure-safe behavior\n│   └── test_prompt_builder.py         # EXTEND/NEW: layer blocks, memory block, empty story/news slots, no full raw history by default\n└── integration/\n    ├── test_memory_flow.py            # NEW: extract fact, list, delete, next reply uses remaining memory\n    ├── test_chat_persist_before_llm.py # existing (must remain green)\n    ├── test_chat_sse.py               # existing (must remain green)\n    └── test_evaluator_failure.py      # existing (must remain green)\n\nfrontend/\n└── src/                               # no required UI changes for feature 003 (Memory tab is 007)\n```\n\n**Structure Decision**: Web application (`backend/` + `frontend/`), aligned with\n`STRUCTURE.md`. Feature 003 adds only the memory/prompt paths listed above;\nstory/news/style/settings endpoints remain out of scope.\n\n## Alignment Notes (STRUCTURE.md)\n\n- `STRUCTURE.md` lists `models/memory.py`, `schemas/memory.py`, `api/memory.py`,\n  `services/memory_service.py`, and `tests/integration/test_memory_flow.py` — all\n  planned here.\n- `STRUCTURE.md` lists `llm/prompts.py` templates for fact extraction and\n  generation/checking flows; this feature adds fact-extraction and conversation\n  summary templates there.\n- `STRUCTURE.md` shows `ChatService` flow including memory extraction after\n  answer. Plan keeps this but makes it non-blocking and failure-safe (ТЗ §5/§9,\n  feature spec FR-008/FR-011).\n- `STRUCTURE.md` says \"В UI доступны просмотр и удаление\" for memory; feature\n  003 delivers client-facing API; Memory tab UI remains feature 007 (spec).\n- Persona source decision: runtime prompt assembly already uses\n  `CharacterProfile.system_prompt`; bootstrap seeds it from\n  `app/prompts/character_system.txt`. Plan removes runtime duplication by making\n  `character_system.txt` the seed/default text only and ensuring no second\n  runtime prompt source is consulted for normal replies. (See `research.md`.)\n\n## Complexity Tracking\n\nNo constitution violations requiring justification.\nPLAN\n"
}
```

(no output)

---

## Assistant

_Thinking:_

**Clarifying decisions for research.md**

I need to write up the research, keeping it clear and concise. There are a few key decisions to make explicit:

- D1: Post-reply memory processing will happen via asyncio.create_task with a fresh DB session after the reply is completed. Errors will be logged but not awaited in the reply path.
- D2: Fact extraction will use an LLM with a strict JSON schema, returning a list of facts with key details like subject type, name, content, importance, and action.
- D3: The deduplication and update strategy will involve upserting facts based on specific criteria or using an LLM-assisted merge.**Simplifying memory and context decisions**

I need to keep things practical. For fact storage, I'll use a `fact_key` that's unique based on subject type, name, and key. If there's a conflict, I'll update the content, importance, and timestamp. This avoids the complexity of fuzzy matching.

For relevance selection, I'll score facts based on keyword overlap, recency, and importance, and pick the top N.

I'll also introduce a `ConversationSummary` model to track conversation progress and update it incrementally.

For prompt context, I'll include a small recent window of messages, along with relevant facts and the summary. I'll document this decision. 

Finally, I'll clarify the persona source and memory API.**Clarifying memory deletion and failure handling**

For memory deletion, I'll use a hard delete or an active flag, as the spec says it should be "removed from active memory" and "no longer appears."

For failure handling, any exceptions in extraction or summarization will be caught and logged, but without revealing secrets. The existing memory will remain untouched.

I also need to note a conflict in the STRUCTURE.md, where the chat_service comment mentions "extract memory / maybe update style." We'll handle that after the answer, but asynchronously and non-blocking.

Now, I’ll write up the research.md.**Clarifying decisions for research.md**

I need to write up the research, keeping it clear and concise. There are a few key decisions to make explicit:

- D1: Post-reply memory processing will happen via asyncio.create_task with a fresh DB session after the reply is completed. Errors will be logged but not awaited in the reply path.
- D2: Fact extraction will use an LLM with a strict JSON schema, returning a list of facts with key details like subject type, name, content, importance, and action.
- D3: The deduplication and update strategy will involve upserting facts based on specific criteria or using an LLM-assisted merge.**Simplifying memory and context decisions**

I need to keep things practical. For fact storage, I'll use a `fact_key` that's unique based on subject type, name, and key. If there's a conflict, I'll update the content, importance, and timestamp. This avoids the complexity of fuzzy matching.

For relevance selection, I'll score facts based on keyword overlap, recency, and importance, and pick the top N.

I'll also introduce a `ConversationSummary` model to track conversation progress and update it incrementally.

For prompt context, I'll include a small recent window of messages, along with relevant facts and the summary. I'll document this decision. 

Finally, I'll clarify the persona source and memory API.**Clarifying memory deletion and failure handling**

For memory deletion, I'll use a hard delete or an active flag, as the spec says it should be "removed from active memory" and "no longer appears."

For failure handling, any exceptions in extraction or summarization will be caught and logged, but without revealing secrets. The existing memory will remain untouched.

I also need to note a conflict in the STRUCTURE.md, where the chat_service comment mentions "extract memory / maybe update style." We'll handle that after the answer, but asynchronously and non-blocking.

Now, I’ll write up the research.md.

**Tool: shell**

**Input:**
```json
{
  "command": "cat > /home/undeadguy/orca/workspaces/cach_factories_testcase/planning-3/specs/003-character-memory-prompt/research.md << 'MD'\n# Phase 0 Research: Character Memory and Prompt Assembly\n\n## Decision 1: Non-blocking post-reply memory processing\n\n- **Decision**: Run fact extraction and conversation summarization after the\n  character reply is persisted as completed, using `asyncio.create_task(...)`\n  with a fresh DB session from `async_session_factory`. The task is never awaited\n  by the SSE reply path.\n- **Rationale**: FR-008/FR-011 require no reply delay and no chat break on memory\n  failure. The existing request-scoped session may close after streaming ends, so\n  background work needs its own session.\n- **Alternatives considered**:\n  - Await extraction before returning reply: rejected (violates FR-011/SC-003).\n  - FastAPI `BackgroundTasks`: workable, but task still needs explicit fresh DB\n    session and error isolation; `asyncio.create_task` keeps orchestration close\n    to chat service and testable via awaited helper in tests.\n  - External queue/worker: rejected (out of scope; adds infra not in stack).\n\n## Decision 2: LLM-based fact extraction with strict JSON contract\n\n- **Decision**: Use the existing OpenAI-compatible LLM client to extract facts\n  from a completed exchange (user message + character reply). Prompt asks for a\n  JSON object with `facts[]`; each fact has `subject_type`\n  (`user|character|friend`), `subject_name`, `fact_key` (short normalized slug),\n  `content` (current fact text), `importance` (0..1), and `confidence` (0..1).\n  Invalid JSON / schema mismatch is treated as extraction failure (no memory\n  mutation).\n- **Rationale**: TЗ §5 requires LLM fact extraction; JSON schema makes output\n  testable with respx mocks and easy to reject safely.\n- **Alternatives considered**:\n  - Rule-based extraction: rejected (low quality, not aligned with TЗ §5).\n  - Free-text facts without keys: rejected (makes dedupe/update unreliable).\n\n## Decision 3: Dedupe/update by subject + fact key\n\n- **Decision**: A memory fact is uniquely identified among active facts by\n  `(character_id, subject_type, normalized_subject_name, fact_key)`. On\n  extraction, an existing active record is updated (`content`, `importance`,\n  `last_seen_message_id`, `updated_at`) instead of creating a duplicate. If the\n  extractor marks a fact as superseded with the same key and different content,\n  the existing row is updated in place.\n- **Rationale**: Satisfies FR-002/FR-003/SC-002 with deterministic, testable\n  behavior and no extra dependencies.\n- **Alternatives considered**:\n  - Embedding similarity dedupe: rejected (no embedding stack/dependency in\n    project; overkill for MVP).\n  - Store every mention and dedupe at read time: rejected (duplicates leak into\n    API/list and prompt).\n\n## Decision 4: Relevance selection heuristic (no embeddings)\n\n- **Decision**: Select prompt facts by deterministic score: keyword/token overlap\n  with current user message + subject-name match + importance + recency bonus.\n  Return top `N` active facts (default 20). If no facts score above zero, fall\n  back to top recent important facts (small bounded set).\n- **Rationale**: Meets FR-005/SC-004 without adding vector DB or embedding\n  provider. Deterministic scoring is easy to unit test.\n- **Alternatives considered**:\n  - Include all facts: rejected (violates \"only relevant facts\" and grows prompt).\n  - Embeddings retrieval: rejected for MVP (new infra/provider decisions).\n\n## Decision 5: Conversation summary as dedicated model\n\n- **Decision**: Add `ConversationSummary` model (one active summary per\n  conversation/character scope) storing compact summary text, covered message\n  count/last message id, and timestamps. Summary is refreshed after an exchange\n  using previous summary + newly completed messages window.\n- **Rationale**: TЗ §5 requires \"краткое содержание прошлых разговоров\".\n  A dedicated model is explicit and avoids overloading `MemoryFact` semantics.\n- **Alternatives considered**:\n  - Store summary as a special MemoryFact: rejected (mixes subject facts with\n    conversation meta; harder to query/replace).\n  - Summarize on every prompt from raw history: rejected (latency/cost; risks\n    using full history).\n\n## Decision 6: Prompt composition keeps a bounded recent window\n\n- **Decision**: Prompt context blocks are assembled in order: (1) stable persona,\n  (2) current mood, (3) memory block (relevant facts + past-conversation\n  summary), (4) empty stories slot, (5) empty news slot. Conversation messages\n  include a bounded recent window of completed messages (default last 10\n  messages) plus the current user message; full raw history is never injected by\n  default.\n- **Rationale**: Satisfies FR-005/FR-006 while preserving local conversational\n  coherence. \"Not full raw history by default\" is respected by the bounded\n  window; summaries carry older context.\n- **Alternatives considered**:\n  - Only summary + current message: rejected (loses immediate turn coherence).\n  - Full history + facts: rejected (explicitly forbidden by spec/TЗ §5).\n\n## Decision 7: Single canonical persona source\n\n- **Decision**: `CharacterProfile.system_prompt` is the canonical runtime persona\n  source used by prompt assembly. `app/prompts/character_system.txt` remains the\n  default seed text used by bootstrap when creating the default profile; normal\n  reply flow does not read the text file directly. Fallback/stub paths must not\n  introduce a second behavioral persona source beyond the seeded profile/default.\n- **Rationale**: Removes runtime duplication called out by feature 003 while\n  keeping a seed asset for bootstrap/default content.\n- **Alternatives considered**:\n  - Make text file canonical and DB a copy: rejected (DB profile is already used\n    by runtime and is the structured character layer).\n  - Delete text file entirely: possible later, but keep as seed/default content\n    is low-risk and preserves bootstrap convenience.\n\n## Decision 8: Memory API shape\n\n- **Decision**: `GET /api/memory` returns active memory facts (newest first by\n  default) with subject/content metadata. `DELETE /api/memory/{fact_id}` removes\n  the fact from active memory (hard delete for MVP) and returns 204. Missing fact\n  returns 404.\n- **Rationale**: Matches spec FR-009/FR-010 and STRUCTURE.md endpoint shape.\n  Hard delete is simplest and satisfies \"deleted fact is not used\".\n- **Alternatives considered**:\n  - Soft-delete only: acceptable, but adds inactive-state complexity not needed\n    by spec; can be revisited if audit/history is required.\n  - Bulk delete/reset: out of scope.\n\n## Decision 9: Failure handling and observability\n\n- **Decision**: Extraction/summarization failures are caught per exchange; errors\n  are logged without secrets or raw provider credentials; existing facts/summary\n  remain unchanged. The reply path does not await or depend on success.\n- **Rationale**: FR-008/FR-011/SC-003 and constitution IV.\n- **Alternatives considered**:\n  - Retry loops in request path: rejected (adds latency).\n  - Persist failed extraction records now: unnecessary for MVP; logs are enough.\n\n## All NEEDS CLARIFICATION resolved\n\nNo unresolved technical clarifications remain for Phase 1 design.\nMD\n"
}
```

(no output)

---

## Assistant

_Thinking:_

**Writing data model**

I need to write the data model for MemoryFact and ConversationSummary, making sure it aligns with STRUCTURE.md and the spec. The MemoryFact fields are mostly defined already, but I’ll add a few extra ones for deduplication and traceability, like fact_key and updated_at. I also need to keep it at the plan level, not dive into SQL code. I’ll be mindful of the existing Message model, especially the conversation_id and reply_to_message_id fields. Alright, let’s get started!**Writing data model**

I need to write the data model for MemoryFact and ConversationSummary, making sure it aligns with STRUCTURE.md and the spec. The MemoryFact fields are mostly defined already, but I’ll add a few extra ones for deduplication and traceability, like fact_key and updated_at. I also need to keep it at the plan level, not dive into SQL code. I’ll be mindful of the existing Message model, especially the conversation_id and reply_to_message_id fields. Alright, let’s get started!

**Tool: shell**

**Input:**
```json
{
  "command": "cat > /home/undeadguy/orca/workspaces/cach_factories_testcase/planning-3/specs/003-character-memory-prompt/data-model.md << 'MD'\n# Data Model: Character Memory and Prompt Assembly\n\n## Entity: MemoryFact\n\nPurpose: Store one active important fact extracted from conversation, attributable\nto the user, the character, or a named friend.\n\n| Field | Type | Required | Notes |\n|---|---|---|---|\n| `id` | UUID/string | yes | Primary key. |\n| `character_id` | string | yes | FK/reference to `character_profiles.id` (default character for MVP). |\n| `conversation_id` | string | yes | Conversation scope; default `\"default\"` (same convention as messages). |\n| `subject_type` | enum | yes | `user` \\| `character` \\| `friend`. |\n| `subject_name` | string | yes | Display/identity label (e.g. user name/alias, character name, friend name). |\n| `fact_key` | string | yes | Normalized short key for dedupe/update (stable within subject). |\n| `content` | text | yes | Current fact text. |\n| `importance` | float | yes | 0..1; used for relevance/retention ranking. |\n| `confidence` | float | no | 0..1 extractor confidence; optional, not required for prompt use. |\n| `source_message_id` | string | no | User message id of the exchange that produced/last confirmed the fact. |\n| `is_active` | bool | yes | `true` for active facts. MVP delete may hard-delete; field kept for compatibility with STRUCTURE.md. |\n| `created_at` | datetime (UTC) | yes | First stored time. |\n| `updated_at` | datetime (UTC) | yes | Last update/confirmation time. |\n| `last_seen_at` | datetime (UTC) | yes | Last time fact was extracted/confirmed. |\n\n**Validation rules**\n- `subject_type` must be one of `user|character|friend`.\n- `subject_name` and `content` must be non-empty after trimming.\n- `fact_key` must be normalized non-empty slug/token.\n- `importance` and `confidence` (if present) clamped/validated to `[0, 1]`.\n- Active uniqueness for dedupe: (`character_id`, `conversation_id`, `subject_type`,\n  normalized `subject_name`, `fact_key`) unique among active rows.\n\n**State transitions**\n- `created`: new extracted fact with no matching active key.\n- `updated`: matching active key exists; update content/importance/source/timestamps.\n- `deleted`: user deletes fact via API; fact removed from active memory and prompt\n  selection (hard delete in MVP).\n\n## Entity: ConversationSummary\n\nPurpose: Compact summary of past conversation used in prompt context instead of\nfull raw history.\n\n| Field | Type | Required | Notes |\n|---|---|---|---|\n| `id` | UUID/string | yes | Primary key. |\n| `character_id` | string | yes | Character scope. |\n| `conversation_id` | string | yes | Conversation scope; default `\"default\"`. |\n| `summary_text` | text | yes | Compact Russian/neutral text summary of older conversation context. |\n| `covered_until_message_id` | string | no | Last message id included in summary coverage. |\n| `covered_message_count` | int | yes | Number of messages covered; >= 0. |\n| `updated_at` | datetime (UTC) | yes | Last refresh time. |\n| `created_at` | datetime (UTC) | yes | Creation time. |\n\n**Validation rules**\n- One active summary row per (`character_id`, `conversation_id`) for MVP.\n- `summary_text` may be empty only when no past conversation exists; normally non-empty.\n- `covered_message_count` >= 0.\n\n**State transitions**\n- `absent`: no past conversation summarized.\n- `created`: first summary generated.\n- `refreshed`: summary regenerated/extended after new completed exchanges.\n\n## Entity: ReplyContext (runtime composition, not persisted)\n\nPurpose: Prompt input assembled for one reply generation.\n\n| Block | Source | Notes |\n|---|---|---|\n| Stable persona | `CharacterProfile` (`system_prompt`, identity/traits) | Canonical runtime source. |\n| Current mood | `MoodState` (+ labels/formatting) | Feature 002; decayed/applied before prompt. |\n| Memory | `MemoryFact` relevant selection + `ConversationSummary` | Only relevant facts + compact summary. |\n| Stories slot | empty for feature 003 | Reserved for feature 004. |\n| News slot | empty for feature 003 | Reserved for feature 005. |\n| Recent messages | bounded recent completed messages | Small local window; not full raw history by default. |\n| Current user message | current exchange input | The message being answered. |\n\n## Relationships\n\n- `CharacterProfile 1 - N MemoryFact`\n- `CharacterProfile 1 - N ConversationSummary` (MVP effectively 1 per conversation)\n- `Message (user/character exchange) 1 - N MemoryFact` via `source_message_id` (optional)\n- `ConversationSummary` covers messages by conversation scope and `covered_until_message_id`\n\n## Compatibility Notes\n\n- Preserves 3-layer model from `ТЗ.md` §2: stable traits (`CharacterProfile`),\n  current mood (`MoodState`), memory (`MemoryFact`, `ConversationSummary`,\n  `Message` history).\n- `STRUCTURE.md` names `models/memory.py`; implementation places memory models\n  there (MemoryFact required by STRUCTURE; ConversationSummary added for TЗ §5\n  summary requirement and documented here).\nMD\n"
}
```

(no output)

---

## Assistant

_Thinking:_

**Writing memory API contract**

Okay, I need to write the memory API contract, keeping it small and consistent with the existing style, like the mood-api.yaml from feature 002. I'll include the GET /api/memory and DELETE /api/memory/{fact_id} endpoints. Since the project uses FastAPI, I should remember that this contract is just documentation. I’ll take a look at the mood-api.yaml to make sure the style matches.**Writing memory API contract**

Okay, I need to write the memory API contract, keeping it small and consistent with the existing style, like the mood-api.yaml from feature 002. I'll include the GET /api/memory and DELETE /api/memory/{fact_id} endpoints. Since the project uses FastAPI, I should remember that this contract is just documentation. I’ll take a look at the mood-api.yaml to make sure the style matches.

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/planning-3 && sed -n '1,220p' specs/002-emotion-model/contracts/mood-api.yaml"
}
```

openapi: 3.1.0
info:
  title: Character Emotion Model API
  version: 0.1.0
  description: |
    Read-only mood contract for Feature 002. Exposes current character mood
    state and mood change journal. Mood is updated by the chat flow when user
    messages are evaluated; this contract does not mutate mood.
servers:
  - url: http://localhost:8000
    description: Local development

paths:
  /api/mood:
    get:
      summary: Get current character mood
      operationId: getMood
      description: |
        Returns the current mood state for the default character. Before
        returning, the server applies time-based settling toward baseline so
        the values reflect the current moment. No background ticks are used.
      responses:
        '200':
          description: Current mood state
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/MoodStateResponse'
        '500':
          description: Mood state unavailable
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ErrorResponse'

  /api/mood/journal:
    get:
      summary: List mood change journal entries
      operationId: listMoodJournal
      description: |
        Returns mood change journal entries in reverse chronological order
        (newest first), as decided in DECISIONS.md #9. Each entry represents
        one changed emotion axis.
      parameters:
        - name: limit
          in: query
          required: false
          schema:
            type: integer
            minimum: 1
            maximum: 200
            default: 50
          description: Maximum number of entries to return.
      responses:
        '200':
          description: Journal entries
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/MoodJournalResponse'
        '400':
          description: Invalid query parameter
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ErrorResponse'

components:
  schemas:
    MoodAxis:
      type: string
      enum: [joy, anger, sadness, fear, interest, trust]

    MoodValues:
      type: object
      required: [joy, anger, sadness, fear, interest, trust]
      properties:
        joy:
          type: number
          minimum: 0
          maximum: 1
        anger:
          type: number
          minimum: 0
          maximum: 1
        sadness:
          type: number
          minimum: 0
          maximum: 1
        fear:
          type: number
          minimum: 0
          maximum: 1
        interest:
          type: number
          minimum: 0
          maximum: 1
        trust:
          type: number
          minimum: 0
          maximum: 1

    MoodState:
      type: object
      required: [character_id, values, updated_at]
      properties:
        character_id:
          type: string
        values:
          $ref: '#/components/schemas/MoodValues'
        updated_at:
          type: string
          format: date-time
          description: Time of last decay/update application.

    MoodStateResponse:
      type: object
      required: [mood]
      properties:
        mood:
          $ref: '#/components/schemas/MoodState'

    EmotionLogEntry:
      type: object
      required:
        - id
        - character_id
        - axis
        - delta_applied
        - confidence
        - reason
        - source_type
        - created_at
      properties:
        id:
          type: string
        character_id:
          type: string
        message_id:
          type: [string, 'null']
          description: User message that caused the change, when applicable.
        source_type:
          type: string
          enum: [user_message, character_message, life_event, news_reaction, system]
          description: |
            Canonical change-cause set (DECISIONS.md #8). Feature 002 emits
            user_message; others are reserved for later features.
        axis:
          $ref: '#/components/schemas/MoodAxis'
        delta_applied:
          type: number
          description: Actual applied change (after weighting/sensitivity/saturation).
        confidence:
          type: number
          minimum: 0
          maximum: 1
        reason:
          type: string
          description: Human-readable cause of the change.
        evaluator_provider:
          type: string
        created_at:
          type: string
          format: date-time

    MoodJournalResponse:
      type: object
      required: [items]
      properties:
        items:
          type: array
          items:
            $ref: '#/components/schemas/EmotionLogEntry'

    ErrorObject:
      type: object
      required: [code, message]
      properties:
        code:
          type: string
        message:
          type: string
          description: User-safe Russian message.

    ErrorResponse:
      type: object
      required: [error]
      properties:
        error:
          $ref: '#/components/schemas/ErrorObject'


---

## Assistant

_Thinking:_

**Writing memory API**

I’m working on the memory API now. I want to keep it consistent, so I’ll make sure the delete request returns a 204 (no body) or 200 — 204 feels cleaner. I also need to handle error 404 properly. I’ll keep the fact fields simple, nothing too complicated. Just making sure everything is clear and works smoothly.**Writing memory API**

I’m working on the memory API now. I want to keep it consistent, so I’ll make sure the delete request returns a 204 (no body) or 200 — 204 feels cleaner. I also need to handle error 404 properly. I’ll keep the fact fields simple, nothing too complicated. Just making sure everything is clear and works smoothly.

**Tool: shell**

**Input:**
```json
{
  "command": "cat > /home/undeadguy/orca/workspaces/cach_factories_testcase/planning-3/specs/003-character-memory-prompt/contracts/memory-api.yaml << 'YAML'\nopenapi: 3.1.0\ninfo:\n  title: Character Memory API\n  version: 0.1.0\n  description: |\n    Client-facing memory contract for Feature 003. Exposes active memory facts\n    for review and deletion. The Memory tab UI is out of scope (feature 007).\n    Memory extraction/summarization is triggered by the chat flow and is not\n    exposed as a public mutation endpoint in this feature.\nservers:\n  - url: http://localhost:8000\n    description: Local development\n\npaths:\n  /api/memory:\n    get:\n      summary: List active memory facts\n      operationId: listMemoryFacts\n      description: |\n        Returns active memory facts for the default character/conversation.\n        Facts are returned newest-first by updated/last-seen time.\n      parameters:\n        - name: limit\n          in: query\n          required: false\n          schema:\n            type: integer\n            minimum: 1\n            maximum: 200\n            default: 100\n          description: Maximum number of facts to return.\n      responses:\n        '200':\n          description: Active memory facts\n          content:\n            application/json:\n              schema:\n                $ref: '#/components/schemas/MemoryListResponse'\n        '400':\n          description: Invalid query parameter\n          content:\n            application/json:\n              schema:\n                $ref: '#/components/schemas/ErrorResponse'\n\n  /api/memory/{fact_id}:\n    delete:\n      summary: Delete a memory fact\n      operationId: deleteMemoryFact\n      description: |\n        Removes a memory fact from active memory. Deleted facts are not used in\n        future reply context.\n      parameters:\n        - name: fact_id\n          in: path\n          required: true\n          schema:\n            type: string\n      responses:\n        '204':\n          description: Fact deleted\n        '404':\n          description: Fact not found\n          content:\n            application/json:\n              schema:\n                $ref: '#/components/schemas/ErrorResponse'\n\ncomponents:\n  schemas:\n    MemorySubjectType:\n      type: string\n      enum: [user, character, friend]\n\n    MemoryFact:\n      type: object\n      required:\n        - id\n        - subject_type\n        - subject_name\n        - content\n        - importance\n        - created_at\n        - updated_at\n      properties:\n        id:\n          type: string\n        subject_type:\n          $ref: '#/components/schemas/MemorySubjectType'\n        subject_name:\n          type: string\n          description: Name/label of the subject (user, character, or friend).\n        content:\n          type: string\n          description: The remembered fact text.\n        importance:\n          type: number\n          minimum: 0\n          maximum: 1\n        source_message_id:\n          type: [string, 'null']\n          description: User message id of the exchange that produced/last confirmed the fact.\n        created_at:\n          type: string\n          format: date-time\n        updated_at:\n          type: string\n          format: date-time\n        last_seen_at:\n          type: string\n          format: date-time\n\n    MemoryListResponse:\n      type: object\n      required: [items]\n      properties:\n        items:\n          type: array\n          items:\n            $ref: '#/components/schemas/MemoryFact'\n\n    ErrorObject:\n      type: object\n      required: [code, message]\n      properties:\n        code:\n          type: string\n        message:\n          type: string\n          description: User-safe Russian message.\n\n    ErrorResponse:\n      type: object\n      required: [error]\n      properties:\n        error:\n          $ref: '#/components/schemas/ErrorObject'\nYAML\n"
}
```

zsh:1: Нет такого файла или каталога: /home/undeadguy/orca/workspaces/cach_factories_testcase/planning-3/specs/003-character-memory-prompt/contracts/memory-api.yaml

Exit code: 1

---

## Assistant

_Thinking:_

**Creating contracts directory**

Okay, so the first thing I need to do is create the contracts directory. That’s the starting point. Once that’s set up, I can move on to organizing the files and making sure everything is in the right place. I’m thinking I’ll need to double-check the structure to make sure it’s all aligned with the project’s needs. Let’s get that directory created and go from there!**Creating contracts directory**

Okay, so the first thing I need to do is create the contracts directory. That’s the starting point. Once that’s set up, I can move on to organizing the files and making sure everything is in the right place. I’m thinking I’ll need to double-check the structure to make sure it’s all aligned with the project’s needs. Let’s get that directory created and go from there!

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/planning-3 && mkdir -p specs/003-character-memory-prompt/contracts && cat > specs/003-character-memory-prompt/contracts/memory-api.yaml << 'YAML'\nopenapi: 3.1.0\ninfo:\n  title: Character Memory API\n  version: 0.1.0\n  description: |\n    Client-facing memory contract for Feature 003. Exposes active memory facts\n    for review and deletion. The Memory tab UI is out of scope (feature 007).\n    Memory extraction/summarization is triggered by the chat flow and is not\n    exposed as a public mutation endpoint in this feature.\nservers:\n  - url: http://localhost:8000\n    description: Local development\n\npaths:\n  /api/memory:\n    get:\n      summary: List active memory facts\n      operationId: listMemoryFacts\n      description: |\n        Returns active memory facts for the default character/conversation.\n        Facts are returned newest-first by updated/last-seen time.\n      parameters:\n        - name: limit\n          in: query\n          required: false\n          schema:\n            type: integer\n            minimum: 1\n            maximum: 200\n            default: 100\n          description: Maximum number of facts to return.\n      responses:\n        '200':\n          description: Active memory facts\n          content:\n            application/json:\n              schema:\n                $ref: '#/components/schemas/MemoryListResponse'\n        '400':\n          description: Invalid query parameter\n          content:\n            application/json:\n              schema:\n                $ref: '#/components/schemas/ErrorResponse'\n\n  /api/memory/{fact_id}:\n    delete:\n      summary: Delete a memory fact\n      operationId: deleteMemoryFact\n      description: |\n        Removes a memory fact from active memory. Deleted facts are not used in\n        future reply context.\n      parameters:\n        - name: fact_id\n          in: path\n          required: true\n          schema:\n            type: string\n      responses:\n        '204':\n          description: Fact deleted\n        '404':\n          description: Fact not found\n          content:\n            application/json:\n              schema:\n                $ref: '#/components/schemas/ErrorResponse'\n\ncomponents:\n  schemas:\n    MemorySubjectType:\n      type: string\n      enum: [user, character, friend]\n\n    MemoryFact:\n      type: object\n      required:\n        - id\n        - subject_type\n        - subject_name\n        - content\n        - importance\n        - created_at\n        - updated_at\n      properties:\n        id:\n          type: string\n        subject_type:\n          $ref: '#/components/schemas/MemorySubjectType'\n        subject_name:\n          type: string\n          description: Name/label of the subject (user, character, or friend).\n        content:\n          type: string\n          description: The remembered fact text.\n        importance:\n          type: number\n          minimum: 0\n          maximum: 1\n        source_message_id:\n          type: [string, 'null']\n          description: User message id of the exchange that produced/last confirmed the fact.\n        created_at:\n          type: string\n          format: date-time\n        updated_at:\n          type: string\n          format: date-time\n        last_seen_at:\n          type: string\n          format: date-time\n\n    MemoryListResponse:\n      type: object\n      required: [items]\n      properties:\n        items:\n          type: array\n          items:\n            $ref: '#/components/schemas/MemoryFact'\n\n    ErrorObject:\n      type: object\n      required: [code, message]\n      properties:\n        code:\n          type: string\n        message:\n          type: string\n          description: User-safe Russian message.\n\n    ErrorResponse:\n      type: object\n      required: [error]\n      properties:\n        error:\n          $ref: '#/components/schemas/ErrorObject'\nYAML\n"
}
```

(no output)

---

## Assistant

_Thinking:_

**Writing quickstart guide**

Okay, I need to write a quickstart guide that’s more about validating the feature than showing implementation. It should cover scenarios like extracting and storing facts, remembering new sessions, deduplication, handling extraction failures, and the list/delete API. I’ll also need to include commands and make sure it aligns with the existing project commands. Oh, and I should mention that the full live LLM happy path needs a real key, while tests use mocks. Alright, let’s get started!**Writing quickstart guide**

Okay, I need to write a quickstart guide that’s more about validating the feature than showing implementation. It should cover scenarios like extracting and storing facts, remembering new sessions, deduplication, handling extraction failures, and the list/delete API. I’ll also need to include commands and make sure it aligns with the existing project commands. Oh, and I should mention that the full live LLM happy path needs a real key, while tests use mocks. Alright, let’s get started!

**Tool: shell**

**Input:**
```json
{
  "command": "cat > /home/undeadguy/orca/workspaces/cach_factories_testcase/planning-3/specs/003-character-memory-prompt/quickstart.md << 'MD'\n# Quickstart / Validation Guide: Character Memory and Prompt Assembly\n\n## Prerequisites\n\n- Python 3.14 + `uv` available (backend).\n- Node/npm available if frontend checks are needed (feature 003 has no required UI changes).\n- Repo root: `/home/undeadguy/orca/workspaces/cach_factories_testcase/planning-3`\n- Valid `.env` for live LLM chat checks (copy from `.env.example`; never commit secrets). Automated tests use mocked LLM/evaluator HTTP.\n\n## Setup\n\n```bash\ncd backend\nuv sync\n```\n\n(Optional live run)\n\n```bash\ncd backend\nuv run uvicorn app.main:app --reload\n```\n\n## Automated Validation (primary)\n\nRun from `backend/`:\n\n```bash\nuv run pytest tests/unit/test_memory_service.py tests/unit/test_prompt_builder.py tests/integration/test_memory_flow.py tests/integration/test_chat_persist_before_llm.py tests/integration/test_chat_sse.py tests/integration/test_evaluator_failure.py -q\nuv run ruff check .\nuv run ruff format . --check\nuv run mypy app\n```\n\n## Scenario 1 — Fact extracted and stored after exchange\n\n**Covers**: FR-001, FR-002, US1 acceptance 1-2.\n\n1. Run `test_memory_flow.py` case that sends a user message containing a stable fact (e.g. name/city/preference) with mocked LLM reply and mocked extraction response.\n2. Wait for post-reply memory processing hook (test awaits the service helper/task).\n3. Query `GET /api/memory`.\n\n**Expected**:\n- Response contains an active fact with correct `subject_type` (`user`/`character`/`friend`), `subject_name`, and `content`.\n- Fact is stored in `memory_facts` (separate from `messages`).\n\n## Scenario 2 — Relevant memory used in a later reply, not full raw history\n\n**Covers**: FR-004, FR-005, FR-006, US1 acceptance 3-5, SC-004.\n\n1. Seed/store a known user fact and a conversation summary (or produce via prior exchange).\n2. Start a new exchange on a related topic with mocked LLM capture of prompt messages.\n3. Inspect the prompt/messages passed to the LLM client.\n\n**Expected**:\n- Prompt contains separate blocks: persona (stable traits), current mood, memory (relevant facts + past-conversation summary).\n- Prompt contains reserved empty stories/news slots (or explicitly empty block markers).\n- Prompt includes relevant fact and summary; it does **not** include the full raw transcript by default (only bounded recent window + current message).\n\n## Scenario 3 — Dedupe and superseded fact update\n\n**Covers**: FR-003, US2 acceptance 1-2, SC-002.\n\n1. Process an exchange that extracts fact A (same subject + fact key).\n2. Process a later exchange that repeats fact A.\n3. Process an exchange that changes fact A.\n\n**Expected**:\n- After repeat: still one active record for that fact key (no duplicate).\n- After update: same logical record has updated content; old value is not returned as active current fact.\n\n## Scenario 4 — Extraction/summarization failure does not block chat\n\n**Covers**: FR-008, FR-011, US2 acceptance 3-5, SC-003.\n\n1. Force extraction or summarization LLM call to fail (timeout/500/invalid JSON) via respx.\n2. Send a normal chat message.\n\n**Expected**:\n- User message is saved and character reply is still delivered (SSE completes or fallback behavior remains functional).\n- No 500 caused by memory processing; no corrupted memory rows.\n- Reply start is not delayed by memory processing (memory runs after reply path / off-path).\n\n## Scenario 5 — Memory list and delete API\n\n**Covers**: FR-009, FR-010, US3, SC-005.\n\n1. Create/list facts via `GET /api/memory`.\n2. Delete one fact via `DELETE /api/memory/{fact_id}`.\n3. Call `GET /api/memory` again and run a new reply generation.\n\n**Expected**:\n- List returns active facts with subject/content metadata.\n- Delete returns `204`; deleted fact no longer appears in list.\n- Deleted fact is absent from subsequent prompt context.\n\n## Scenario 6 — Persona single source + prompt block documentation\n\n**Covers**: FR-007, FR-012, SC-006.\n\n1. Review code paths: normal reply prompt uses `CharacterProfile.system_prompt`; bootstrap seeds from `character_system.txt`; no second runtime persona source.\n2. Review `README.md` section describing prompt blocks.\n\n**Expected**:\n- No conflicting runtime persona duplication.\n- README documents how stable traits, current mood, memory, and reserved stories/news slots influence replies.\n\n## Regression / Safety Checks\n\n- Existing feature 001/002 chat + evaluator tests remain green.\n- No secrets in logs/errors/responses.\n- `DECISIONS.md` updated if any implementation ambiguity required a user decision.\n\n## Notes\n\n- Live end-to-end LLM extraction quality depends on a real model/key; deterministic CI validation relies on mocked responses.\n- Feature 007 owns the Memory tab UI; this feature validates API/data/prompt behavior.\nMD\n"
}
```

(no output)

---

## Assistant

_Thinking:_

**Updating the plan**

I need to update the plan to include a post-design constitution check. It mentions re-checking after Phase 1 design, but I didn’t explicitly add the post-check section. I’ll just append it to the plan. The template already has "Re-evaluate Constitution Check post-design" in the flow, so it’s easy to add. Also, I should mention that STRUCTURE.md alignment is considered, since the user asked about it. I’ll make sure to edit the plan accordingly.**Updating the plan**

I need to update the plan to include a post-design constitution check. It mentions re-checking after Phase 1 design, but I didn’t explicitly add the post-check section. I’ll just append it to the plan. The template already has "Re-evaluate Constitution Check post-design" in the flow, so it’s easy to add. Also, I should mention that STRUCTURE.md alignment is considered, since the user asked about it. I’ll make sure to edit the plan accordingly.

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/planning-3 && cat >> specs/003-character-memory-prompt/plan.md << 'PLAN'\n\n## Phase 0: Research Output\n\nSee [research.md](./research.md). Key decisions:\n- Post-reply async memory processing with fresh DB session (no reply delay).\n- LLM JSON extraction + deterministic subject/fact_key dedupe-update.\n- Deterministic relevance selection (no embeddings) and bounded recent message window.\n- Dedicated `ConversationSummary` model for past-conversation summary.\n- `CharacterProfile.system_prompt` as canonical runtime persona; `character_system.txt` as seed default only.\n- Memory API: `GET /api/memory`, `DELETE /api/memory/{fact_id}`.\n\n## Phase 1: Design Output\n\n- [data-model.md](./data-model.md): MemoryFact, ConversationSummary, ReplyContext composition, validation/state transitions.\n- [contracts/memory-api.yaml](./contracts/memory-api.yaml): memory list/delete contract.\n- [quickstart.md](./quickstart.md): validation scenarios and quality commands.\n\n## Post-Design Constitution Check\n\n| Principle / Gate | Status | Notes |\n|---|---|---|\n| I. Source Priority and Naivety | PASS | No unresolved contradictions. Design choices documented in `research.md`; persona duplication resolved per feature request. |\n| II. Declared Stack and Replaceable Integrations | PASS | Reuses existing OpenAI-compatible client; no provider lock-in; mockable via respx. |\n| III. Quality Gates | PASS | Tests cover extraction failure, dedupe/update, prompt composition, API list/delete, and 001/002 regressions. |\n| IV. Secrets and Privacy Hygiene | PASS | No secrets in contracts/models/logging plan; env-only keys unchanged. |\n| V. Code Clarity and Traceable Changes | PASS | Small typed modules; English code/docstrings; Russian user-safe messages where needed. |\n\n**Gate result (post-Phase 1): PASS.**\nPLAN\n"
}
```

(no output)

---

## Assistant

_Thinking:_

**Clarifying plan details**

I need to make sure the plan explicitly mentions the "consider STRUCTURE.md" request. I already noted it in the alignment and structure, but I should emphasize it more. Also, the prompt builder needs a clear change: adding a memory block and empty slots for stories/news. The history strategy should be updated to avoid using full raw history. Oh, and I can't forget to include the "summary" storage model in STRUCTURE. This is all pretty important!**Addressing structure and duplication**

Okay, STRUCTURE.md didn’t mention ConversationSummary, but I did document it. It might be worth adding it to the plan as a small extension, just to keep things transparent. 

There’s a potential conflict with the memory model in STRUCTURE.md, which doesn’t mention the summary model. It’s not a contradiction, just an omission.

Also, the "remove duplication" instruction is tricky. The current setup has some duplication between `CharacterProfile.system_prompt` and `character_system.txt`. I need to make a clear decision here, especially since the user requested this change. I’ll record it in the plan.**Resolving duplication in persona sources**

The user asked to remove duplication between `CharacterProfile.system_prompt` and `character_system.txt`. STRUCTURE.md doesn’t mention `system_prompt`, but the code does. I’m considering making `CharacterProfile.system_prompt` the canonical source and using `character_system.txt` only as seed content. This would remove duplication but require a schema change. However, the user also mentioned manual editing, which favors the DB approach. I’ll recommend using `CharacterProfile.system_prompt` as the canonical source, with `character_system.txt` as a seed, and flag this as a decision to confirm during implementation.**Flagging decision in plan**

I need to make sure this decision is confirmed and recorded in DECISIONS.md during implementation. I’ll add it to the plan and research, but I shouldn’t just guess. It’s important to flag this in the plan under risks/decisions. Since the user is expecting a plan, it’s okay to highlight it. I’ll also update research decision 7 to be more explicit. I’ll make the necessary edits to ensure everything is clear.**Clarifying plan details**

I need to make sure the plan explicitly mentions the "consider STRUCTURE.md" request. I already noted it in the alignment and structure, but I should emphasize it more. Also, the prompt builder needs a clear change: adding a memory block and empty slots for stories/news. The history strategy should be updated to avoid using full raw history. Oh, and I can't forget to include the "summary" storage model in STRUCTURE. This is all pretty important!**Addressing structure and duplication**

Okay, STRUCTURE.md didn’t mention ConversationSummary, but I did document it. It might be worth adding it to the plan as a small extension, just to keep things transparent. 

There’s a potential conflict with the memory model in STRUCTURE.md, which doesn’t mention the summary model. It’s not a contradiction, just an omission.

Also, the "remove duplication" instruction is tricky. The current setup has some duplication between `CharacterProfile.system_prompt` and `character_system.txt`. I need to make a clear decision here, especially since the user requested this change. I’ll record it in the plan.**Resolving duplication in persona sources**

The user asked to remove duplication between `CharacterProfile.system_prompt` and `character_system.txt`. STRUCTURE.md doesn’t mention `system_prompt`, but the code does. I’m considering making `CharacterProfile.system_prompt` the canonical source and using `character_system.txt` only as seed content. This would remove duplication but require a schema change. However, the user also mentioned manual editing, which favors the DB approach. I’ll recommend using `CharacterProfile.system_prompt` as the canonical source, with `character_system.txt` as a seed, and flag this as a decision to confirm during implementation.**Flagging decision in plan**

I need to make sure this decision is confirmed and recorded in DECISIONS.md during implementation. I’ll add it to the plan and research, but I shouldn’t just guess. It’s important to flag this in the plan under risks/decisions. Since the user is expecting a plan, it’s okay to highlight it. I’ll also update research decision 7 to be more explicit. I’ll make the necessary edits to ensure everything is clear.

**Tool: edit**

**Input:**
```json
{
  "path": "/home/undeadguy/orca/workspaces/cach_factories_testcase/planning-3/specs/003-character-memory-prompt/research.md",
  "oldString": "## Decision 7: Single canonical persona source\n\n- **Decision**: `CharacterProfile.system_prompt` is the canonical runtime persona\n  source used by prompt assembly. `app/prompts/character_system.txt` remains the\n  default seed text used by bootstrap when creating the default profile; normal\n  reply flow does not read the text file directly. Fallback/stub paths must not\n  introduce a second behavioral persona source beyond the seeded profile/default.\n- **Rationale**: Removes runtime duplication called out by feature 003 while\n  keeping a seed asset for bootstrap/default content.\n- **Alternatives considered**:\n  - Make text file canonical and DB a copy: rejected (DB profile is already used\n    by runtime and is the structured character layer).\n  - Delete text file entirely: possible later, but keep as seed/default content\n    is low-risk and preserves bootstrap convenience.",
  "newString": "## Decision 7: Single canonical persona source\n\n- **Decision**: `CharacterProfile.system_prompt` is the canonical runtime persona\n  source used by prompt assembly. `app/prompts/character_system.txt` remains only\n  as default seed text for initial bootstrap (first creation of default profile);\n  normal reply flow and prompt builder do not read the text file directly.\n  `build_stub_reply_messages()` / fallback path must use the same canonical\n  persona source (profile/seeded value) rather than reading the file as an\n  independent runtime source.\n- **Rationale**: Removes runtime duplication called out by feature 003 while\n  keeping a seed asset for bootstrap/default content. Aligns with STRUCTURE.md's\n  stable-traits model (persona lives in character profile layer).\n- **Alternatives considered**:\n  - Make text file canonical and DB a copy: rejected (DB profile is already the\n    structured stable-traits layer and runtime source).\n  - Delete text file entirely: possible cleanup, but keeping it as seed/default\n    is low-risk; final choice should be recorded in `DECISIONS.md` during\n    implementation if any ambiguity remains.\n- **Implementation note**: Record the final choice in `DECISIONS.md` when\n  implementing (constitution requires decisions to be recorded)."
}
```

Edited specs/003-character-memory-prompt/research.md (1 replacement)

---

## Assistant

_Thinking:_

**Finalizing the plan**

Okay, I need to make sure I add a note about recording this decision in the DECISIONS.md file. It's a small detail, but important. The plan itself is almost done, though.

I’ve already mentioned the "background task needs fresh DB session" part, so that’s covered. I’ll do a quick sanity check of the generated artifacts. Also, I need to confirm that "Post-Execution Hooks" for after_plan: extensions.yml doesn’t exist, so I can skip that.

Now, I’ll report completion. The prompt asked for the branch, IMPL_PLAN path, and generated artifacts, plus noting that the command ends after Phase 1 design.**Noting the decision**

I should mention that the decision about the persona canonical choice is recommended, but it should be recorded in the DECISIONS.md file during implementation for transparency. It’s a small but important detail.

Now, I’ll move on to listing the artifacts. I want to make sure I capture everything that’s been generated and ensure it’s all accounted for.**Finalizing the plan**

Okay, I need to make sure I add a note about recording this decision in the DECISIONS.md file. It's a small detail, but important. The plan itself is almost done, though.

I’ve already mentioned the "background task needs fresh DB session" part, so that’s covered. I’ll do a quick sanity check of the generated artifacts. Also, I need to confirm that "Post-Execution Hooks" for after_plan: extensions.yml doesn’t exist, so I can skip that.

Now, I’ll report completion. The prompt asked for the branch, IMPL_PLAN path, and generated artifacts, plus noting that the command ends after Phase 1 design.**Noting the decision**

I should mention that the decision about the persona canonical choice is recommended, but it should be recorded in the DECISIONS.md file during implementation for transparency. It’s a small but important detail.

Now, I’ll move on to listing the artifacts. I want to make sure I capture everything that’s been generated and ensure it’s all accounted for.

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/planning-3 && find specs/003-character-memory-prompt -maxdepth 3 -type f | sort"
}
```

specs/003-character-memory-prompt/checklists/requirements.md
specs/003-character-memory-prompt/contracts/memory-api.yaml
specs/003-character-memory-prompt/data-model.md
specs/003-character-memory-prompt/plan.md
specs/003-character-memory-prompt/quickstart.md
specs/003-character-memory-prompt/research.md
specs/003-character-memory-prompt/spec.md


---

## Assistant

_Thinking:_

**Reporting clearly**

I need to report everything clearly and concisely. I’ll mention the gates passed and the one small implementation decision I made, which is about the persona canonical source. That keeps things transparent and consistent with the constitution. I’ll avoid any hooks, though. Oh, and I should also note that the STRUCTURE.md alignment was applied. That’s important to mention for clarity and consistency.**Reporting clearly**

I need to report everything clearly and concisely. I’ll mention the gates passed and the one small implementation decision I made, which is about the persona canonical source. That keeps things transparent and consistent with the constitution. I’ll avoid any hooks, though. Oh, and I should also note that the STRUCTURE.md alignment was applied. That’s important to mention for clarity and consistency.

**Branch**: `003-character-memory-prompt` (from setup-plan context; no git branch created by this command)  
**Plan**: `specs/003-character-memory-prompt/plan.md`

**Generated artifacts (Phase 0/1)**
- `specs/003-character-memory-prompt/research.md` — decisions for non-blocking post-reply memory processing, LLM JSON extraction, fact dedupe/update key, relevance selection, summary model, prompt composition, persona source, API shape, failure handling (no unresolved NEEDS CLARIFICATION).
- `specs/003-character-memory-prompt/data-model.md` — `MemoryFact`, `ConversationSummary`, runtime `ReplyContext` composition, validation/state transitions.
- `specs/003-character-memory-prompt/contracts/memory-api.yaml` — `GET /api/memory`, `DELETE /api/memory/{fact_id}` (list/delete contract).
- `specs/003-character-memory-prompt/quickstart.md` — runnable validation scenarios/commands (memory extraction, relevance/no-full-history prompt, dedupe/update, failure-no-delay, API list/delete, persona-source check).
- Existing: `specs/003-character-memory-prompt/spec.md`, `specs/003-character-memory-prompt/checklists/requirements.md`

**STRUCTURE.md alignment (applied)**
- Planned paths follow `STRUCTURE.md`: `models/memory.py`, `schemas/memory.py`, `api/memory.py`, `services/memory_service.py`, prompt builder/memory hook in chat flow, `llm/prompts.py` extraction/summary templates, `tests/integration/test_memory_flow.py`.
- Documented extension: `ConversationSummary` model added for TЗ §5 “краткое содержание прошлых разговоров” (kept in memory layer; not mixed into `MemoryFact`).
- Prompt assembly keeps TЗ layers as separate blocks (stable traits, current mood, memory) and reserves empty stories/news slots (features 004/005).

**Constitution gates**: Pre-Phase 0 PASS; Post-Phase 1 PASS. No unresolved spec contradictions.

**Implementation note to record**: persona canonical-source choice is planned as `CharacterProfile.system_prompt` (runtime) with `character_system.txt` as seed-only default; record the final choice in `DECISIONS.md` during implementation (and remove runtime duplication accordingly).

**Hooks**: `.specify/extensions.yml` not present; no before/after plan hooks checked or run.

Ready for `/speckit.tasks`.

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

**Generating tasks**

Okay, I need to generate tasks, so I'll start by running the setup-tasks.sh script as instructed. I also need to read the task template content from the JSON output, but it looks like there are no hooks available for that. Hmm, I’ll just go ahead and run the script and see what happens. Hopefully, it’ll give me the information I need to move forward.**Generating tasks**

Okay, I need to generate tasks, so I'll start by running the setup-tasks.sh script as instructed. I also need to read the task template content from the JSON output, but it looks like there are no hooks available for that. Hmm, I’ll just go ahead and run the script and see what happens. Hopefully, it’ll give me the information I need to move forward.

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/planning-3 && .specify/scripts/bash/setup-tasks.sh --json 2>&1 | tail -80"
}
```

{"FEATURE_DIR":"/home/undeadguy/orca/workspaces/cach_factories_testcase/planning-3/specs/003-character-memory-prompt","AVAILABLE_DOCS":["research.md","data-model.md","contracts/","quickstart.md"],"TASKS_TEMPLATE":"/home/undeadguy/orca/workspaces/cach_factories_testcase/planning-3/.specify/templates/tasks-template.md","TASKS_TEMPLATE_CONTENT":"---\n\ndescription: \"Task list template for feature implementation\"\n---\n\n# Tasks: [FEATURE NAME]\n\n**Input**: Design documents from `/specs/[###-feature-name]/`\n\n**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/\n\n**Tests**: The examples below include test tasks. Tests are OPTIONAL - only include them if explicitly requested in the feature specification.\n\n**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.\n\n## Format: `[ID] [P?] [Story] Description`\n\n- **[P]**: Can run in parallel (different files, no dependencies)\n- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)\n- Include exact file paths in descriptions\n\n## Path Conventions\n\n- **Single project**: `src/`, `tests/` at repository root\n- **Web app**: `backend/src/`, `frontend/src/`\n- **Mobile**: `api/src/`, `ios/src/` or `android/src/`\n- Paths shown below assume single project - adjust based on plan.md structure\n\n<!--\n  ============================================================================\n  IMPORTANT: The tasks below are SAMPLE TASKS for illustration purposes only.\n\n  The /speckit.tasks command MUST replace these with actual tasks based on:\n  - User stories from spec.md (with their priorities P1, P2, P3...)\n  - Feature requirements from plan.md\n  - Entities from data-model.md\n  - Endpoints from contracts/\n\n  Tasks MUST be organized by user story so each story can be:\n  - Implemented independently\n  - Tested independently\n  - Delivered as an MVP increment\n\n  DO NOT keep these sample tasks in the generated tasks.md file.\n  ============================================================================\n-->\n\n## Phase 1: Setup (Shared Infrastructure)\n\n**Purpose**: Project initialization and basic structure\n\n- [ ] T001 Create project structure per implementation plan\n- [ ] T002 Initialize [language] project with [framework] dependencies\n- [ ] T003 [P] Configure linting and formatting tools\n\n---\n\n## Phase 2: Foundational (Blocking Prerequisites)\n\n**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented\n\n**⚠️ CRITICAL**: No user story work can begin until this phase is complete\n\nExamples of foundational tasks (adjust based on your project):\n\n- [ ] T004 Setup database schema and migrations framework\n- [ ] T005 [P] Implement authentication/authorization framework\n- [ ] T006 [P] Setup API routing and middleware structure\n- [ ] T007 Create base models/entities that all stories depend on\n- [ ] T008 Configure error handling and logging infrastructure\n- [ ] T009 Setup environment configuration management\n\n**Checkpoint**: Foundation ready - user story implementation can now begin in parallel\n\n---\n\n## Phase 3: User Story 1 - [Title] (Priority: P1) 🎯 MVP\n\n**Goal**: [Brief description of what this story delivers]\n\n**Independent Test**: [How to verify this story works on its own]\n\n### Tests for User Story 1 (OPTIONAL - only if tests requested) ⚠️\n\n> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**\n\n- [ ] T010 [P] [US1] Contract test for [endpoint] in tests/contract/test_[name].py\n- [ ] T011 [P] [US1] Integration test for [user journey] in tests/integration/test_[name].py\n\n### Implementation for User Story 1\n\n- [ ] T012 [P] [US1] Create [Entity1] model in src/models/[entity1].py\n- [ ] T013 [P] [US1] Create [Entity2] model in src/models/[entity2].py\n- [ ] T014 [US1] Implement [Service] in src/services/[service].py (depends on T012, T013)\n- [ ] T015 [US1] Implement [endpoint/feature] in src/[location]/[file].py\n- [ ] T016 [US1] Add validation and error handling\n- [ ] T017 [US1] Add logging for user story 1 operations\n\n**Checkpoint**: At this point, User Story 1 should be fully functional and testable independently\n\n---\n\n## Phase 4: User Story 2 - [Title] (Priority: P2)\n\n**Goal**: [Brief description of what this story delivers]\n\n**Independent Test**: [How to verify this story works on its own]\n\n### Tests for User Story 2 (OPTIONAL - only if tests requested) ⚠️\n\n- [ ] T018 [P] [US2] Contract test for [endpoint] in tests/contract/test_[name].py\n- [ ] T019 [P] [US2] Integration test for [user journey] in tests/integration/test_[name].py\n\n### Implementation for User Story 2\n\n- [ ] T020 [P] [US2] Create [Entity] model in src/models/[entity].py\n- [ ] T021 [US2] Implement [Service] in src/services/[service].py\n- [ ] T022 [US2] Implement [endpoint/feature] in src/[location]/[file].py\n- [ ] T023 [US2] Integrate with User Story 1 components (if needed)\n\n**Checkpoint**: At this point, User Stories 1 AND 2 should both work independently\n\n---\n\n## Phase 5: User Story 3 - [Title] (Priority: P3)\n\n**Goal**: [Brief description of what this story delivers]\n\n**Independent Test**: [How to verify this story works on its own]\n\n### Tests for User Story 3 (OPTIONAL - only if tests requested) ⚠️\n\n- [ ] T024 [P] [US3] Contract test for [endpoint] in tests/contract/test_[name].py\n- [ ] T025 [P] [US3] Integration test for [user journey] in tests/integration/test_[name].py\n\n### Implementation for User Story 3\n\n- [ ] T026 [P] [US3] Create [Entity] model in src/models/[entity].py\n- [ ] T027 [US3] Implement [Service] in src/services/[service].py\n- [ ] T028 [US3] Implement [endpoint/feature] in src/[location]/[file].py\n\n**Checkpoint**: All user stories should now be independently functional\n\n---\n\n[Add more user story phases as needed, following the same pattern]\n\n---\n\n## Phase N: Polish & Cross-Cutting Concerns\n\n**Purpose**: Improvements that affect multiple user stories\n\n- [ ] TXXX [P] Documentation updates in docs/\n- [ ] TXXX Code cleanup and refactoring\n- [ ] TXXX Performance optimization across all stories\n- [ ] TXXX [P] Additional unit tests (if requested) in tests/unit/\n- [ ] TXXX Security hardening\n- [ ] TXXX Run quickstart.md validation\n\n---\n\n## Dependencies & Execution Order\n\n### Phase Dependencies\n\n- **Setup (Phase 1)**: No dependencies - can start immediately\n- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories\n- **User Stories (Phase 3+)**: All depend on Foundational phase completion\n  - User stories can then proceed in parallel (if staffed)\n  - Or sequentially in priority order (P1 → P2 → P3)\n- **Polish (Final Phase)**: Depends on all desired user stories being complete\n\n### User Story Dependencies\n\n- **User Story 1 (P1)**: Can start after Foundational (Phase 2) - No dependencies on other stories\n- **User Story 2 (P2)**: Can start after Foundational (Phase 2) - May integrate with US1 but should be independently testable\n- **User Story 3 (P3)**: Can start after Foundational (Phase 2) - May integrate with US1/US2 but should be independently testable\n\n### Within Each User Story\n\n- Tests (if included) MUST be written and FAIL before implementation\n- Models before services\n- Services before endpoints\n- Core implementation before integration\n- Story complete before moving to next priority\n\n### Parallel Opportunities\n\n- All Setup tasks marked [P] can run in parallel\n- All Foundational tasks marked [P] can run in parallel (within Phase 2)\n- Once Foundational phase completes, all user stories can start in parallel (if team capacity allows)\n- All tests for a user story marked [P] can run in parallel\n- Models within a story marked [P] can run in parallel\n- Different user stories can be worked on in parallel by different team members\n\n---\n\n## Parallel Example: User Story 1\n\n```bash\n# Launch all tests for User Story 1 together (if tests requested):\nTask: \"Contract test for [endpoint] in tests/contract/test_[name].py\"\nTask: \"Integration test for [user journey] in tests/integration/test_[name].py\"\n\n# Launch all models for User Story 1 together:\nTask: \"Create [Entity1] model in src/models/[entity1].py\"\nTask: \"Create [Entity2] model in src/models/[entity2].py\"\n```\n\n---\n\n## Implementation Strategy\n\n### MVP First (User Story 1 Only)\n\n1. Complete Phase 1: Setup\n2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)\n3. Complete Phase 3: User Story 1\n4. **STOP and VALIDATE**: Test User Story 1 independently\n5. Deploy/demo if ready\n\n### Incremental Delivery\n\n1. Complete Setup + Foundational → Foundation ready\n2. Add User Story 1 → Test independently → Deploy/Demo (MVP!)\n3. Add User Story 2 → Test independently → Deploy/Demo\n4. Add User Story 3 → Test independently → Deploy/Demo\n5. Each story adds value without breaking previous stories\n\n### Parallel Team Strategy\n\nWith multiple developers:\n\n1. Team completes Setup + Foundational together\n2. Once Foundational is done:\n   - Developer A: User Story 1\n   - Developer B: User Story 2\n   - Developer C: User Story 3\n3. Stories complete and integrate independently\n\n---\n\n## Notes\n\n- [P] tasks = different files, no dependencies\n- [Story] label maps task to specific user story for traceability\n- Each user story should be independently completable and testable\n- Verify tests fail before implementing\n- Commit after each task or logical group\n- Stop at any checkpoint to validate story independently\n- Avoid: vague tasks, same file conflicts, cross-story dependencies that break independence\n"}


---

## Assistant

_Thinking:_

**Planning task breakdown**

I need to create `tasks.md`, using `spec.md`, `plan.md`, `data-model.md`, contracts, research, and quickstart as references. The project constitution requires tests, even though TDD isn’t explicitly mentioned. The spec and quickstart define test scenarios, and the plan includes tests, so I’ll add those as concrete tasks. I’ll also need to be careful about dependencies and file conflicts. Oh, and each task should be clear enough for an LLM to complete without needing extra context.**Structuring the phases**

I need to break down the project into phases. For Phase 1, I'll confirm the branch and structure, ensuring the necessary directories and files are in place. It seems like the directories already exist, so I might just need to scaffold the missing files. Phase 2 will focus on the foundational work: creating models, schemas, and extending the prompt builder for memory. I'll also need to set up the memory service and router. US1 and US2 overlap, so I'll treat US1 as the MVP and US2 as a hardening phase. This will help keep things manageable.**Breaking down the phases**

For Phase 3, I’ll focus on US1, which involves fact extraction, summary, and relevant context in replies. Phase 4 will be US2, adding deduplication, updates, and failure-safety guarantees. Phase 5 is US3, which is the list/delete API. Phase 6 will be polishing everything. I need to ensure US1 is independently testable, and some US2 items, like failure safety, are critical. I’ll combine US1 and US2 into one delivery but keep the task labels. I’ll also include tests, as they’re required. Time to write the tasks with concrete file paths.**Planning task breakdown**

I need to create `tasks.md`, using `spec.md`, `plan.md`, `data-model.md`, contracts, research, and quickstart as references. The project constitution requires tests, even though TDD isn’t explicitly mentioned. The spec and quickstart define test scenarios, and the plan includes tests, so I’ll add those as concrete tasks. I’ll also need to be careful about dependencies and file conflicts. Oh, and each task should be clear enough for an LLM to complete without needing extra context.**Structuring the phases**

I need to break down the project into phases. For Phase 1, I'll confirm the branch and structure, ensuring the necessary directories and files are in place. It seems like the directories already exist, so I might just need to scaffold the missing files. Phase 2 will focus on the foundational work: creating models, schemas, and extending the prompt builder for memory. I'll also need to set up the memory service and router. US1 and US2 overlap, so I'll treat US1 as the MVP and US2 as a hardening phase. This will help keep things manageable.**Breaking down the phases**

For Phase 3, I’ll focus on US1, which involves fact extraction, summary, and relevant context in replies. Phase 4 will be US2, adding deduplication, updates, and failure-safety guarantees. Phase 5 is US3, which is the list/delete API. Phase 6 will be polishing everything. I need to ensure US1 is independently testable, and some US2 items, like failure safety, are critical. I’ll combine US1 and US2 into one delivery but keep the task labels. I’ll also include tests, as they’re required. Time to write the tasks with concrete file paths.

**Tool: shell**

**Input:**
```json
{
  "command": "cat > /home/undeadguy/orca/workspaces/cach_factories_testcase/planning-3/specs/003-character-memory-prompt/tasks.md << 'TASKS'\n---\n\ndescription: \"Task list for feature 003-character-memory-prompt\"\n---\n\n# Tasks: Character Memory and Prompt Assembly\n\n**Input**: Design documents from `/specs/003-character-memory-prompt/`\n**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/, quickstart.md\n\n**Tests**: Included. The constitution (Quality Gates) requires pytest/ruff/mypy and failure-path tests for external integrations; quickstart defines memory validation scenarios.\n\n**Organization**: Tasks are grouped by user story so each story can be implemented and validated independently.\n\n## Format: `[ID] [P?] [Story] Description`\n\n- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)\n- **[Story]**: User story label ([US1], [US2], [US3]) for story-phase tasks only\n- Every task includes an exact file path\n\n## Phase 1: Setup (Shared Infrastructure)\n\n**Purpose**: Confirm existing code touchpoints and test scaffolding for feature 003\n\n- [ ] T001 Review existing integration points and confirm no conflicting memory implementation in backend/app/services/chat_service.py, backend/app/services/prompt_builder.py, backend/app/llm/prompts.py, backend/app/services/character_bootstrap.py, backend/app/main.py, and backend/app/models/__init__.py\n- [ ] T002 [P] Add memory test fixtures/helpers (mock extraction/summary LLM payloads, DB session helpers, async task wait helper) in backend/tests/conftest.py\n- [ ] T003 [P] Add feature 003 quickstart command notes to local run checklist section in README.md (do not remove existing content; keep section minimal and factual)\n\n---\n\n## Phase 2: Foundational (Blocking Prerequisites)\n\n**Purpose**: Shared models/contracts/prompt wiring that MUST exist before user story work\n\n**⚠️ CRITICAL**: No user story work can begin until this phase is complete\n\n- [ ] T004 Create memory ORM models in backend/app/models/memory.py: `MemoryFact` fields `id` (UUID/string PK), `character_id` (string, required), `conversation_id` (string, required, default `\"default\"`), `subject_type` (enum `user|character|friend`, required), `subject_name` (string, required, non-empty after trim), `fact_key` (string, required, normalized non-empty), `content` (text, required, non-empty after trim), `importance` (float, required, 0..1), `confidence` (float, nullable, 0..1 when present), `source_message_id` (string, nullable), `is_active` (bool, required, default true), `created_at` (UTC datetime, required), `updated_at` (UTC datetime, required), `last_seen_at` (UTC datetime, required); and `ConversationSummary` fields `id` (PK), `character_id` (required), `conversation_id` (required, default `\"default\"`), `summary_text` (text, required), `covered_until_message_id` (string, nullable), `covered_message_count` (int, required, >= 0), `created_at` (UTC datetime, required), `updated_at` (UTC datetime, required); include active-fact uniqueness for dedupe on (`character_id`, `conversation_id`, `subject_type`, normalized `subject_name`, `fact_key`) and one-summary-per-conversation scope constraint/index as per specs/003-character-memory-prompt/data-model.md\n- [ ] T005 [P] Create memory API schemas in backend/app/schemas/memory.py for `MemoryFact` response (id, subject_type enum `user|character|friend`, subject_name, content, importance 0..1, source_message_id nullable, created_at, updated_at, last_seen_at) and `MemoryListResponse` (`items: list[MemoryFact]`) matching specs/003-character-memory-prompt/contracts/memory-api.yaml\n- [ ] T006 [P] Add fact-extraction and conversation-summary LLM prompt templates (strict JSON output contract, no secrets) in backend/app/llm/prompts.py; extraction output must define `facts[]` items with `subject_type`, `subject_name`, `fact_key`, `content`, `importance`, `confidence`\n- [ ] T007 [P] Export memory models in backend/app/models/__init__.py so SQLAlchemy metadata/create_all includes `memory_facts` and `conversation_summaries`\n- [ ] T008 Extend prompt builder in backend/app/services/prompt_builder.py to assemble separate context blocks in order: persona, current mood, memory block (relevant facts + past-conversation summary), reserved empty stories slot (feature 004), reserved empty news slot (feature 005), then bounded recent completed-message window and current user message; ensure full raw history is not injected by default\n- [ ] T009 Create memory service skeleton in backend/app/services/memory_service.py with typed methods for extraction parsing/validation, upsert, relevance selection, summary refresh, and safe no-op failure handling (catch/log without secrets; never raise into chat path)\n\n**Checkpoint**: Foundation ready - user story implementation can now begin\n\n---\n\n## Phase 3: User Story 1 - Character Remembers and Uses Relevant Context (Priority: P1) 🎯 MVP\n\n**Goal**: After each completed exchange, extract/store important facts and a past-conversation summary; include only relevant facts + summary (plus bounded recent window) in reply context.\n\n**Independent Test**: Save a user fact in one exchange/session, start a new exchange on a related topic, and verify the prompt context contains the relevant fact and summary while raw full history is not used by default.\n\n### Tests for User Story 1\n\n- [ ] T010 [P] [US1] Add unit tests for prompt block ordering, memory block content, and empty stories/news slots in backend/tests/unit/test_prompt_builder.py\n- [ ] T011 [P] [US1] Add unit tests for fact extraction JSON parsing/validation and relevance selection (keyword/importance/recency, bounded top-N) in backend/tests/unit/test_memory_service.py\n- [ ] T012 [P] [US1] Add integration test for extract-store-use flow (fact appears in later reply context; no full raw history by default) in backend/tests/integration/test_memory_flow.py\n\n### Implementation for User Story 1\n\n- [ ] T013 [US1] Implement LLM fact extraction in backend/app/services/memory_service.py: build exchange payload (user message + character reply), call existing OpenAI-compatible client, parse strict JSON, skip invalid/ambiguous facts, and persist valid `MemoryFact` rows attributed to user/character/friend\n- [ ] T014 [US1] Implement conversation summary refresh in backend/app/services/memory_service.py: create/update one `ConversationSummary` per character/conversation scope from previous summary plus newly completed messages; keep summary compact and safe on invalid LLM output\n- [ ] T015 [US1] Implement relevant memory selection in backend/app/services/memory_service.py (deterministic score: current-message overlap + subject match + importance + recency; bounded limit with safe fallback) and return prompt-ready memory block data\n- [ ] T016 [US1] Integrate memory context into reply assembly in backend/app/services/chat_service.py: load relevant facts/summary for current conversation and pass them to `build_reply_messages(...)` so prompt includes memory block and bounded recent window (not full raw history)\n- [ ] T017 [US1] Hook post-reply memory processing in backend/app/services/chat_service.py after completed reply persistence: schedule `asyncio.create_task` using a fresh session (`async_session_factory`) to run extraction + summary refresh for the completed exchange without awaiting in SSE path\n- [ ] T018 [US1] Align persona source to remove runtime duplication in backend/app/services/character_bootstrap.py and backend/app/llm/prompts.py so normal reply flow uses `CharacterProfile.system_prompt` as canonical runtime persona and `backend/app/prompts/character_system.txt` is seed/default content only (record final decision in DECISIONS.md)\n\n**Checkpoint**: User Story 1 is independently functional - facts/summaries are captured and used in later replies\n\n---\n\n## Phase 4: User Story 2 - Memory Stays Accurate and Never Blocks the Chat (Priority: P1)\n\n**Goal**: Prevent duplicates, update superseded facts, and guarantee memory failures never block/delay/corrupt chat.\n\n**Independent Test**: Repeat and then change the same fact to confirm one active updated record; force extraction/summary failures and confirm reply still completes with unchanged memory.\n\n### Tests for User Story 2\n\n- [ ] T019 [P] [US2] Add unit tests for dedupe (same subject_type/normalized subject_name/fact_key) and superseded-fact update behavior in backend/tests/unit/test_memory_service.py\n- [ ] T020 [P] [US2] Add integration test proving extraction/summarization failure (timeout/500/invalid JSON) does not block reply and does not corrupt existing memory in backend/tests/integration/test_memory_flow.py\n- [ ] T021 [P] [US2] Add integration regression assertion that memory background processing does not delay visible reply path (post-reply hook off-path) in backend/tests/integration/test_chat_sse.py\n\n### Implementation for User Story 2\n\n- [ ] T022 [US2] Implement dedupe/upsert rules in backend/app/services/memory_service.py for active uniqueness key (`character_id`, `conversation_id`, `subject_type`, normalized `subject_name`, `fact_key`): update existing active row (`content`, `importance`, `confidence`, `source_message_id`, `updated_at`, `last_seen_at`) instead of creating duplicates\n- [ ] T023 [US2] Harden memory failure isolation in backend/app/services/memory_service.py and backend/app/services/chat_service.py: catch extraction/summary exceptions, log without secrets, keep existing facts/summary unchanged, and never await memory work inside `_stream_reply_events`\n- [ ] T024 [US2] Add safe handling for ambiguous/empty extraction results in backend/app/services/memory_service.py (skip uncertain subject attribution; no-op when no important facts; do not create empty/invalid records)\n\n**Checkpoint**: User Story 2 is independently functional - memory stays clean and cannot break chat\n\n---\n\n## Phase 5: User Story 3 - User Can Review and Remove Memory Facts (Priority: P2)\n\n**Goal**: Provide client-facing memory fact list/delete API; deleted facts disappear from memory and future prompt context.\n\n**Independent Test**: Create facts, `GET /api/memory` to list them, `DELETE /api/memory/{fact_id}`, then confirm fact is absent from API and not used in next reply context.\n\n### Tests for User Story 3\n\n- [ ] T025 [P] [US3] Add integration tests for `GET /api/memory` list response and `DELETE /api/memory/{fact_id}` (200/204/404) in backend/tests/integration/test_memory_flow.py\n- [ ] T026 [P] [US3] Add integration test confirming deleted fact is excluded from subsequent prompt context in backend/tests/integration/test_memory_flow.py\n\n### Implementation for User Story 3\n\n- [ ] T027 [US3] Implement memory list/delete service methods in backend/app/services/memory_service.py (list active facts newest-first with limit; delete by id; return not-found signal)\n- [ ] T028 [P] [US3] Implement memory API router in backend/app/api/memory.py for `GET /api/memory` (query `limit` default 100, min 1, max 200) and `DELETE /api/memory/{fact_id}` (204 on delete, 404 when missing) using schemas from backend/app/schemas/memory.py\n- [ ] T029 [US3] Register memory router in backend/app/main.py and wire any required dependency provider in backend/app/dependencies.py\n- [ ] T030 [US3] Ensure prompt selection excludes deleted/inactive facts in backend/app/services/memory_service.py and cover the contract fields in backend/app/schemas/memory.py\n\n**Checkpoint**: User Story 3 is independently functional - facts are reviewable and removable via API\n\n---\n\n## Phase 6: Polish & Cross-Cutting Concerns\n\n**Purpose**: Documentation, regression, and quality gates across all stories\n\n- [ ] T031 [P] Update README.md with prompt-assembly documentation: how stable traits, current mood, memory (relevant facts + past summary), and reserved stories/news slots influence replies; include memory API notes and feature-003 validation commands\n- [ ] T032 [P] Record persona-source decision and any feature-003 implementation decisions in DECISIONS.md (date, decision, rationale, affected files)\n- [ ] T033 Run feature 003 validation scenarios from specs/003-character-memory-prompt/quickstart.md and fix any issues in backend/app/ (tests/fixtures only if needed)\n- [ ] T034 Run quality gates from backend/: `uv run pytest`, `uv run ruff check .`, `uv run ruff format . --check`, `uv run mypy app` and fix regressions\n- [ ] T035 [P] Run frontend regression checks from frontend/: `npm run test:run` and `npm run build` (confirm no feature-003 backend contract breakage)\n\n---\n\n## Dependencies & Execution Order\n\n### Phase Dependencies\n\n- **Phase 1 (Setup)**: No dependencies - start immediately\n- **Phase 2 (Foundational)**: Depends on Phase 1 - BLOCKS all user stories\n- **Phase 3 (US1)**: Depends on Phase 2 - MVP memory capture + prompt use\n- **Phase 4 (US2)**: Depends on US1 implementation in same memory/chat files; validates/hardens accuracy and failure safety\n- **Phase 5 (US3)**: Depends on Phase 2 models/schemas; can start after T004/T005/T009, but final verification depends on US1 prompt-selection path\n- **Phase 6 (Polish)**: Depends on desired user stories being complete\n\n### User Story Dependencies\n\n- **US1 (P1)**: First deliverable (MVP). No dependency on US3.\n- **US2 (P1)**: Builds on US1 memory flow; independently testable for dedupe/failure-safety outcomes.\n- **US3 (P2)**: Independently testable API slice; uses foundational memory models/schemas and should integrate with US1 selection rules.\n\n### Within Each User Story\n\n- Tests first where practical; confirm they fail before implementation\n- Models/schemas before services\n- Services before routers/chat integration\n- Core implementation before regression/polish\n- Story checkpoint before moving on\n\n### Parallel Opportunities\n\n- T002 and T003 can run in parallel\n- T005, T006, T007 can run in parallel after T004 starts/defines fields\n- T010, T011, T012 can run in parallel (different test files/areas)\n- T019, T020, T021 can run in parallel (different test files)\n- T025 and T026 can run in parallel in the same test file only if coordinated; otherwise run sequentially\n- T028 can run in parallel with T027 only after method signatures stabilize; safest after T027\n- T031, T032, T035 can run in parallel\n\n---\n\n## Parallel Example: User Story 1\n\n```bash\n# Parallel test tasks for US1:\nTask: \"T010 [US1] Add unit tests for prompt block ordering in backend/tests/unit/test_prompt_builder.py\"\nTask: \"T011 [US1] Add unit tests for extraction parsing and relevance selection in backend/tests/unit/test_memory_service.py\"\nTask: \"T012 [US1] Add integration test for extract-store-use flow in backend/tests/integration/test_memory_flow.py\"\n\n# Parallel foundational prep for US1:\nTask: \"T005 Create memory API schemas in backend/app/schemas/memory.py\"\nTask: \"T006 Add extraction/summary prompt templates in backend/app/llm/prompts.py\"\nTask: \"T007 Export memory models in backend/app/models/__init__.py\"\n```\n\n## Parallel Example: User Story 3\n\n```bash\n# Parallel test tasks for US3:\nTask: \"T025 [US3] Add integration tests for GET/DELETE memory API in backend/tests/integration/test_memory_flow.py\"\nTask: \"T026 [US3] Add integration test confirming deleted fact excluded from prompt context in backend/tests/integration/test_memory_flow.py\"\n\n# Implementation split after service contract is stable:\nTask: \"T027 [US3] Implement memory list/delete service methods in backend/app/services/memory_service.py\"\nTask: \"T028 [US3] Implement memory API router in backend/app/api/memory.py\"\n```\n\n---\n\n## Implementation Strategy\n\n### MVP First (User Story 1)\n\n1. Complete Phase 1: Setup\n2. Complete Phase 2: Foundational\n3. Complete Phase 3: User Story 1\n4. **STOP and VALIDATE**: run US1 tests and a manual memory scenario from quickstart\n5. Demo: character remembers a user fact in a later session\n\n### Incremental Delivery\n\n1. Setup + Foundational → memory schema/prompt/service plumbing ready\n2. US1 → extract/store/use relevant facts + summary (MVP)\n3. US2 → dedupe/update + failure isolation hardening\n4. US3 → list/delete memory API for client/feature 007\n5. Polish → README/DECISIONS, quickstart, full quality gates\n\n### Suggested MVP Scope\n\n- **MVP = through Phase 3 (US1)**, with T019-T024 from US2 strongly recommended before merge because failure safety is a P1 requirement.\n\n---\n\n## Notes\n\n- [P] tasks touch different files and have no incomplete dependency\n- [US#] labels map tasks to spec.md user stories for traceability\n- Memory processing must never delay reply generation (FR-011)\n- Do not inject full raw conversation history by default (FR-005)\n- Keep persona as a single canonical runtime source (FR-007)\n- Record any implementation decision/ambiguity resolution in DECISIONS.md\nTASKS\n"
}
```

(no output)

---

## Assistant

_Thinking:_

**Checking task format and dependencies**

I need to quickly check the task format and counts to make sure everything looks good. I also want to make sure I didn’t accidentally mark conflicting [P] markers, like T025 and T026 in the same file. I should probably remove [P] from one or both since they’re in the same file. T028 and T027 have a dependency note, so maybe I shouldn’t mark T028 as [P]—but it’s a small fix. Oh, and T011 and T019 both touch the same backend test file.**Resolving task conflicts and dependencies**

Okay, T019 and T011 are in different phases, so no issue with them being in the same file. T012, T020, T025, and T026 all touch the same file across different phases, which is fine. But T025 and T026 are in the same phase and file, both marked [P], so I need to fix that conflict. 

T027 and T028: T028 depends on service method signatures, so I’ll remove [P] from T028 to be safe. 

I’ll also check if I need a task for updating `backend/app/schemas/__init__.py`—probably not. 

Lastly, I’ll confirm T010 covers memory in prompt builder tests. Time to fix those [P] issues!**Checking task format and dependencies**

I need to quickly check the task format and counts to make sure everything looks good. I also want to make sure I didn’t accidentally mark conflicting [P] markers, like T025 and T026 in the same file. I should probably remove [P] from one or both since they’re in the same file. T028 and T027 have a dependency note, so maybe I shouldn’t mark T028 as [P]—but it’s a small fix. Oh, and T011 and T019 both touch the same backend test file.**Resolving task conflicts and dependencies**

Okay, T019 and T011 are in different phases, so no issue with them being in the same file. T012, T020, T025, and T026 all touch the same file across different phases, which is fine. But T025 and T026 are in the same phase and file, both marked [P], so I need to fix that conflict. 

T027 and T028: T028 depends on service method signatures, so I’ll remove [P] from T028 to be safe. 

I’ll also check if I need a task for updating `backend/app/schemas/__init__.py`—probably not. 

Lastly, I’ll confirm T010 covers memory in prompt builder tests. Time to fix those [P] issues!

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/planning-3 && python - <<'PY'\npath='specs/003-character-memory-prompt/tasks.md'\ntext=open(path).read()\ntext=text.replace('- [ ] T025 [P] [US3] Add integration tests for `GET /api/memory` list response and `DELETE /api/memory/{fact_id}` (200/204/404) in backend/tests/integration/test_memory_flow.py',\n'''- [ ] T025 [US3] Add integration tests for `GET /api/memory` list response and `DELETE /api/memory/{fact_id}` (200/204/404) in backend/tests/integration/test_memory_flow.py''')\ntext=text.replace('- [ ] T026 [P] [US3] Add integration test confirming deleted fact is excluded from subsequent prompt context in backend/tests/integration/test_memory_flow.py',\n'''- [ ] T026 [US3] Add integration test confirming deleted fact is excluded from subsequent prompt context in backend/tests/integration/test_memory_flow.py''')\ntext=text.replace('- [ ] T028 [P] [US3] Implement memory API router in backend/app/api/memory.py for `GET /api/memory` (query `limit` default 100, min 1, max 200) and `DELETE /api/memory/{fact_id}` (204 on delete, 404 when missing) using schemas from backend/app/schemas/memory.py',\n'''- [ ] T028 [US3] Implement memory API router in backend/app/api/memory.py for `GET /api/memory` (query `limit` default 100, min 1, max 200) and `DELETE /api/memory/{fact_id}` (204 on delete, 404 when missing) using schemas from backend/app/schemas/memory.py''')\nopen(path,'w').write(text)\nprint('ok')\nPY\n"
}
```

ok


---

## Assistant

_Thinking:_

**Fixing task report and notes**

I need to clean up the parallel notes section, especially the part about T025/T026/T028 being parallel. That’s outdated, so I’ll update it. Also, I should double-check the task count in the report to make sure it’s accurate. I’ll quickly review the parallel example and notes to make sure everything aligns. The note about T025 and T026 running in parallel is no longer valid, so I’ll fix that too.**Fixing task report and notes**

I need to clean up the parallel notes section, especially the part about T025/T026/T028 being parallel. That’s outdated, so I’ll update it. Also, I should double-check the task count in the report to make sure it’s accurate. I’ll quickly review the parallel example and notes to make sure everything aligns. The note about T025 and T026 running in parallel is no longer valid, so I’ll fix that too.

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/planning-3 && python - <<'PY'\npath='specs/003-character-memory-prompt/tasks.md'\ntext=open(path).read()\nold='''- T025 and T026 can run in parallel in the same test file only if coordinated; otherwise run sequentially\n- T028 can run in parallel with T027 only after method signatures stabilize; safest after T027'''\nnew='''- T025 and T026 touch the same integration test file; run sequentially\n- T028 follows T027 (router depends on stable service method signatures)'''\nif old not in text:\n    print('NOT FOUND')\nelse:\n    open(path,'w').write(text.replace(old,new))\n    print('ok')\nPY\n"
}
```

ok


---

## Assistant

_Thinking:_

**Fixing parallel example**

Okay, I need to update the parallel example for US3. Right now, it shows T025/T026 as parallel and T027/T028 as parallel, but that’s not quite right. I’ll go ahead and make sure the example reflects the correct parallel structure. I’ll double-check everything to make sure it’s accurate before finalizing the update.**Fixing parallel example**

Okay, I need to update the parallel example for US3. Right now, it shows T025/T026 as parallel and T027/T028 as parallel, but that’s not quite right. I’ll go ahead and make sure the example reflects the correct parallel structure. I’ll double-check everything to make sure it’s accurate before finalizing the update.

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/planning-3 && python - <<'PY'\npath='specs/003-character-memory-prompt/tasks.md'\ntext=open(path).read()\nold='''## Parallel Example: User Story 3\n\n```bash\n# Parallel test tasks for US3:\nTask: \"T025 [US3] Add integration tests for GET/DELETE memory API in backend/tests/integration/test_memory_flow.py\"\nTask: \"T026 [US3] Add integration test confirming deleted fact excluded from prompt context in backend/tests/integration/test_memory_flow.py\"\n\n# Implementation split after service contract is stable:\nTask: \"T027 [US3] Implement memory list/delete service methods in backend/app/services/memory_service.py\"\nTask: \"T028 [US3] Implement memory API router in backend/app/api/memory.py\"\n```'''\nnew='''## Parallel Example: User Story 3\n\n```bash\n# Sequential in same test file (US3):\nTask: \"T025 [US3] Add integration tests for GET/DELETE memory API in backend/tests/integration/test_memory_flow.py\"\nTask: \"T026 [US3] Add integration test confirming deleted fact excluded from prompt context in backend/tests/integration/test_memory_flow.py\"\n\n# Implementation after service contract is stable:\nTask: \"T027 [US3] Implement memory list/delete service methods in backend/app/services/memory_service.py\"\nTask: \"T028 [US3] Implement memory API router in backend/app/api/memory.py\"\n```'''\nif old not in text:\n    print('NOT FOUND')\nelse:\n    open(path,'w').write(text.replace(old,new))\n    print('ok')\nPY\n"
}
```

ok


---

## Assistant

_Thinking:_

**Counting tasks and validating format**

Okay, I need to count the tasks for the report. I also want to make sure the format is correct — every task line should start with `- [ ] T...`. Let me quickly go through and check that. I’ll make sure everything is in order before moving forward.**Counting tasks and validating format**

Okay, I need to count the tasks for the report. I also want to make sure the format is correct — every task line should start with `- [ ] T...`. Let me quickly go through and check that. I’ll make sure everything is in order before moving forward.

**Tool: shell**

**Input:**
```json
{
  "command": "cd /home/undeadguy/orca/workspaces/cach_factories_testcase/planning-3 && python - <<'PY'\ntext=open('specs/003-character-memory-prompt/tasks.md').read()\nlines=[l for l in text.splitlines() if l.startswith('- [ ] ')]\nprint('total',len(lines))\nfor l in lines:\n    if not l.startswith('- [ ] T'):\n        print('BAD',l)\n# per story\nimport collections\nc=collections.Counter()\nfor l in lines:\n    if '[US1]' in l: c['US1']+=1\n    elif '[US2]' in l: c['US2']+=1\n    elif '[US3]' in l: c['US3']+=1\n    elif 'Phase 6' in text.split(l)[0].split('## Phase')[-1] or True:\n        pass\n# rough by phase\nphases = text.split('\\n## ')\nfor p in phases:\n    name=p.split('\\n')[0]\n    t=[l for l in p.splitlines() if l.startswith('- [ ] ')]\n    if t: print(name, len(t))\nPY\n"
}
```

total 35
Phase 1: Setup (Shared Infrastructure) 3
Phase 2: Foundational (Blocking Prerequisites) 6
Phase 3: User Story 1 - Character Remembers and Uses Relevant Context (Priority: P1) 🎯 MVP 9
Phase 4: User Story 2 - Memory Stays Accurate and Never Blocks the Chat (Priority: P1) 6
Phase 5: User Story 3 - User Can Review and Remove Memory Facts (Priority: P2) 6
Phase 6: Polish & Cross-Cutting Concerns 5


---

## Assistant

_Thinking:_

**Reporting on task checklist**

Okay, all 35 tasks have checklist formats, IDs, and file paths. I noticed that story labels are present in story phases, but there’s no [P] on same-file tasks.

I also need to mention the "Mandatory Post-Execution Hooks" for after_tasks, but since extensions.yml doesn’t exist, I’ll skip that.

I’ll include independent test criteria per story and MVP scope. The format validation is confirmed — all tasks follow the checklist format.

I should also clarify that US2 depends on US1. Time to report!**Reporting on task checklist**

Okay, all 35 tasks have checklist formats, IDs, and file paths. I noticed that story labels are present in story phases, but there’s no [P] on same-file tasks.

I also need to mention the "Mandatory Post-Execution Hooks" for after_tasks, but since extensions.yml doesn’t exist, I’ll skip that.

I’ll include independent test criteria per story and MVP scope. The format validation is confirmed — all tasks follow the checklist format.

I should also clarify that US2 depends on US1. Time to report!

**Tasks file**: `specs/003-character-memory-prompt/tasks.md`

**Summary**
- Total tasks: **35**
- Per phase/story:
  - Phase 1 (Setup): **3**
  - Phase 2 (Foundational): **6**
  - Phase 3 (US1, P1, MVP): **9** (T010–T018)
  - Phase 4 (US2, P1): **6** (T019–T024)
  - Phase 5 (US3, P2): **6** (T025–T030)
  - Phase 6 (Polish): **5** (T031–T035)

**Parallel opportunities**
- Setup/foundational: T002∥T003; T005∥T006∥T007 (after T004 defines model fields).
- US1: T010∥T011∥T012 (tests); T005/T006/T007 prep already parallel.
- US2: T019∥T020∥T021 (tests in different files).
- US3: T027 then T028 (same feature, stable service contract first); T025→T026 sequential (same test file).
- Polish: T031∥T032∥T035.

**Independent test criteria (per story)**
- **US1**: Store a fact in one exchange/session, start a related new exchange, and verify prompt context contains the relevant fact + past-conversation summary in separate blocks (persona/mood/memory + empty stories/news slots) with bounded recent window, not full raw history.
- **US2**: Repeat/change the same fact and confirm one active updated record (no duplicate); force extraction/summary failure (timeout/500/invalid JSON) and confirm reply still completes with no memory corruption and no reply-path delay.
- **US3**: `GET /api/memory` lists facts, `DELETE /api/memory/{fact_id}` returns 204 (404 when missing), deleted fact disappears from list and is excluded from subsequent prompt context.

**Suggested MVP scope**: **Through Phase 3 (US1)**. Recommended before merge: include US2 hardening (T019–T024) because failure-safety/no-delay is a P1 requirement in the spec.

**Format validation**: All tasks follow the required checklist format (`- [ ] T### [P?] [US?] ... with file path`).

**Hooks**: `.specify/extensions.yml` not present; no before/after tasks hooks checked or run.
