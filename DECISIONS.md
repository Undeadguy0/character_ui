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
- **Почему**: приоритет источников — исходное ТЗ выше `tasks.md`; 0.1 выглядит как арифметическая опечатка.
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
2. **Остальные открытые вопросы дизайна** — см. `design/README.md`, раздел «Open questions (Открытые вопросы)»: платформа (веб или нативное), RSS-источники, оценщик эмоций, хранение ключей, модерация историй, онбординг при первом запуске, локализация, история сообщений, уведомления. Исходное ТЗ описывает «веб-приложение», но вопрос платформы в дизайне формально не закрыт.

## Открытые решения (Feature 002, требуется решение пользователя)

3. ~~**Порог уверенности оценщика `c0` (ТЗ §3).**~~ **Решено (2026-12-09, clarify feature 002): `c0 = 0.5`** (значение из исходного ТЗ, приоритетнее `design/`). Значение остаётся настраиваемым; дефолт — 0.5; `design/README.md` (0.75) считается отклонением, не применяется.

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

9. ~~**Порядок выдачи журнала.**~~ **Решено (2026-12-09, clarify feature 002): вариант A — newest first (reverse chronological)** с параметром `limit` для старых записей. Это канонический порядок API `/api/mood/journal`; при обновлении `STRUCTURE.md` зафиксировать. Для отладки хронологический порядок можно получить, отсортировав результат на клиенте (отдельного параметра `order` не вводим — вариант C отклонён).

## Открытые вопросы (Feature 007, требуется решение пользователя)

10. ~~**Оценщик Jev через System One (Feature 007).**~~ **Решено (пользователь, 2026-12-11)**: модель `jev-1.14` (переопределяется через `EVALUATOR_MODEL`); тип вопросов `score` с 5 градациями (`delta = score/4*2-1`); confidence — среднее по осям с валидным ответом; провайдер в `EvaluationResult.provider` — `jev`; старый `jev_client.py` удалён, `kind=jev` целиком переведён на `JevSystemOneEvaluator`; `EVALUATOR_ENABLED` остаётся `true`. Реализация: `backend/app/evaluator/systemone.py`, тесты `tests/unit/test_evaluator_systemone.py` и `tests/integration/test_evaluator_systemone_flow.py`.

### 2026-12-11 — Несколько персонажей, чаты и мета-блок персонажа (Feature 008)

- **Решено (пользователь, 2026-12-11)**:
  1. Создание персонажей — через API и UI-форму на новом экране «Персонажи».
  2. Поля персонажа структурированные: `name`, `system_prompt`, `backstory`, `lore`, отдельные `city`/`country` и отдельная таблица друзей с отношениями (`CharacterFriend`); имя обязательно, остальное может быть пустым.
  3. Настроение, память, истории, новости и стиль разделяются по `character_id`; чаты — по `conversation_id`.
  4. Старые эндпоинты `/api/chat/*` удаляются; новые — `/api/characters/*` и `/api/conversations/*`.
  5. LLM может предлагать правки lore, но применяет их только пользователь через `accept`/`reject`; прямое изменение lore моделью запрещено.
  6. Удаление персонажа каскадное (вместе со всеми чатами и данными), с подтверждением в UI.
  7. «Мира» сохраняется при миграции как первый пользовательский персонаж, доступный через новый API.
- **Почему**: пользователь запросил создание персонажей/чатов и чтобы промпт содержал мету персонажа (вопрос «как тебя зовут?» сейчас не работает: `name` хранится, но в промпт не попадает, а seed-текст запрещает личные истории).
- **Перекрывает**: решение 2026-12-08 «Conversation table в Feature 001 не создаём» — в Feature 008 вводится полноценная сущность `Conversation`; открытый вопрос про имя «Мира» считается закрытым (имя остаётся как демо-значение).
- **Затрагивает**: `Conversation`/`Message`/`CharacterProfile`/`CharacterFriend`/`LoreSuggestion`, `chat_service.py`, `prompt_builder.py`, `api/chat.py` (удаление), новые `api/characters.py`/`api/conversations.py`, UI.
- **Детали и критерии приёмки**: `specs/008-multi-character-and-conversations/spec.md`. Код до отдельной задачи не писать.

### 2026-12-11 — Уточнения Feature 008 (spec refinement)

- **Решено**:
  1. `Conversation.id` — `String(64)`: новые чаты получают UUID-строку, мигрированный default-чат сохраняет id=`"default"` (без переписывания `messages.conversation_id`).
  2. Существующие API `mood/memory/news/stories/style` переводятся под `/api/characters/{character_id}/...` (или эквивалентный явный character-context) и старые пути без контекста удаляются вместе с `/api/chat/*`; `/api/settings` остаётся глобальным.
  3. Lore-предложения создаются только по явному действию пользователя (кнопка/UI → POST), без автоматической генерации после каждого сообщения.
  4. Каскадное удаление персонажа включает emotion_log, style_change_events, friends, lore_suggestions; `app_settings` не затрагивается.
  5. Память (MemoryFact) и сводки (ConversationSummary) и истории (StoryEvent) — **по персонажу** (`character_id`), общие для всех чатов персонажа; сообщения остаются по `conversation_id`. Это осознанно меняет scope Feature 003 (раньше память была conversation-scoped).
  6. Миграция существующей SQLite-БД — через **Alembic** (версионированные миграции; SQLite batch mode где нужно).
  7. Reply-промпт: meta-блок персонажа — отдельное system-сообщение сразу после persona и перед mood; порядок блоков фиксируется тестом. Если `system_prompt` пуст, persona = seed `character_system.txt`.
  8. Допустимо состояние «ноль персонажей»: удаление последнего персонажа разрешено; UI показывает пустое состояние «Создать персонажа»; bootstrap/reply path не создают замену молча.
- **Почему**: закрыть внутренние противоречия и гэпы в `specs/008-multi-character-and-conversations/spec.md` перед планированием (противоречие UUID/"default", незакрытая судьба per-character API, неясный триггер lore, неполный список каскада, конфликт scope памяти/историй, отсутствие механизма миграции, неопределённость prompt composition, поведение при удалении последнего персонажа).
- **Затрагивает**: `specs/008-multi-character-and-conversations/spec.md`, будущие `plan.md/tasks.md` для Feature 008; контракт Feature 003 (memory scope) — уточняется этой фичей.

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

## 2026-12-11: Минимальный compat-fix после Phase 2 моделей (Feature 008)

- **Решение:** После T004/T005 (смена scope моделей: memory/summary/story стали character-scope, `conversation_id` убран из ORM этих моделей) выполнить минимальный compatibility-fix в `memory_service.py`/`story_service.py` и затронутых memory/story тестах/роутерах схем, чтобы фаза 2 прошла gate (`pytest/ruff/mypy`) без полного рефактора.
- **Причина:** План tasks.md переносит полный рефактор сервисов/тестов на T028/T029/T043, но правило оркестрации требует зелёные проверки после каждой фазы. Вариант выбран пользователем (option 1).
- **Затронутые файлы:** `backend/app/services/memory_service.py`, `backend/app/services/story_service.py`, `backend/app/api/memory.py`, `backend/app/api/style.py`, `backend/tests/unit/test_memory_service.py`, `backend/tests/unit/test_story_service.py`, `backend/tests/integration/test_memory_flow.py`, `backend/tests/integration/test_story_api.py`, `backend/tests/integration/test_story_failure_safe.py`, `backend/tests/integration/test_story_generation_flow.py`.
- **Следствие:** Полный character/conversation рефактор и обновление контрактов остаются за T028/T029/T043 и последующими фазами.
