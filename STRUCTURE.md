# Структура проекта «Живой собеседник»

Ориентировочная структура для реализации по исходному заданию на предложенном стеке.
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
├── LICENSE                          # GNU GPL v3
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
│       │   ├── character_friend.py  # CharacterFriend: имя, отношения, заметки
│       │   ├── conversation.py      # Conversation: чат пользователя с одним персонажем
│       │   ├── lore_suggestion.py   # LoreSuggestion: предложенные правки lore + аудит
│       │   ├── mood.py              # MoodState: E_i по 6 осям + updated_at (по персонажу)
│       │   ├── message.py           # Message: роль, тип (user|character|news_card|system),
│       │   │                        #   текст, meta, статус, created_at, conversation_id
│       │   ├── memory.py            # MemoryFact: subject(user/character/friend),
│       │   │                        #   content, importance, source, created_at, is_active
│       │   ├── story.py             # StoryEvent: таймлайн, is_fiction=true, участники,
│       │   │                        #   mood_effect, contradiction_note
│       │   ├── emotion_log.py       # EmotionLog: axis, delta_applied, reason, source_type
│       │   │                        #   (user_message|character_message|life_event|news_reaction|system), confidence, created_at
│       │   ├── style.py             # StyleProfile: initiative/length/formality/humor/topics,
│       │   │                        #   коридоры min/max, аудит изменений
│       │   ├── news.py              # NewsSource/NewsItem: источник, url, title, summary,
│       │   │                        #   published_at, fetched_at, content_hash (по персонажу)
│       │   └── settings.py          # AppSettings: LLM/RSS/evaluator конфиг (секреты не храним)
│       │
│       ├── schemas/                 # Pydantic-схемы API и внутренних контрактов
│       │   ├── chat.py              # сообщения, SSE-события, retry
│       │   ├── character.py         # персонаж, друзья, CRUD
│       │   ├── conversation.py      # чаты персонажа
│       │   ├── lore_suggestion.py   # предложения lore, статусы, коды ошибок
│       │   ├── mood.py
│       │   ├── memory.py
│       │   ├── story.py
│       │   ├── news.py
│       │   ├── style.py
│       │   ├── evaluator.py         # конфиг оценщика, маппинг ответа, тестовый запрос/ответ
│       │   └── settings.py
│       │
│       ├── api/                     # HTTP-роутеры (тонкие, вызывают services)
│       │   ├── characters.py        # /api/characters: CRUD персонажей и друзей
│       │   ├── conversations.py     # /api/characters/{id}/conversations,
│       │   │                        #   /api/conversations/{id}/messages + SSE/retry
│       │   ├── lore_suggestions.py  # /api/characters/{id}/lore-suggestions (+ accept/reject)
│       │   ├── mood.py              # /api/characters/{id}/mood, /mood/journal
│       │   ├── memory.py            # /api/characters/{id}/memory/facts (GET/DELETE)
│       │   ├── stories.py           # /api/characters/{id}/stories, /stories/generate
│       │   ├── news.py              # /api/characters/{id}/news (+ sources, refresh)
│       │   ├── style.py             # /api/characters/{id}/style (+ feedback/reset/history)
│       │   └── settings.py          # GET/PUT /api/settings (глобальные)
│       │
│       ├── services/                # бизнес-логика / оркестрация
│       │   ├── character_service.py # CRUD персонажа, каскадное удаление, друзья
│       │   ├── conversation_service.py # CRUD чатов и сообщений
│       │   ├── lore_suggestion_service.py # генерация/accept/reject lore, аудит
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
│       │   ├── systemone.py          # Jev System One (kind=jev): 6 score-вопросов → дельты
│       │   ├── http_json.py         # generic HTTP JSON evaluator (body_template + mapping)
│       │   └── fallback.py          # neutral / rule_based fallback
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
│       │   ├── test_prompt_builder.py   # 3 слоя отдельными блоками + мета персонажа
│       │   ├── test_lore_suggestion_service.py # whitelist, accept/reject, no-row при сбое
│       │   ├── test_style_service.py    # коридоры, B_i не меняется, reset
│       │   └── test_news_service.py     # RSS parse/кэш, отделение от вымышленных историй
│       └── integration/
│           ├── test_characters_api.py           # CRUD персонажей, каскад, нулевое состояние
│           ├── test_conversations_api.py        # чаты и сообщения персонажа
│           ├── test_character_data_isolation.py # изоляция mood/stories/news/style
│           ├── test_lore_suggestions_api.py     # генерация, accept/reject, безопасный сбой
│           ├── test_chat_persist_before_llm.py  # user message сохранён до вызова LLM
│           ├── test_chat_sse.py                 # стриминг, ошибка, retry
│           ├── test_evaluator_failure.py        # сбой оценщика -> настроение не меняется, ответ есть
│           └── test_memory_flow.py              # извлечение факта, показ, удаление, учёт в новом диалоге
└── frontend/
    ├── Dockerfile
    ├── package.json
    ├── vite.config.ts
    ├── tsconfig.json
    ├── index.html
    └── src/
        ├── main.ts
        ├── App.vue                  # layout: персонажи + чат + панель персонажа + вкладки
        ├── api/
        │   ├── client.ts            # базовый fetch, ошибки, запрет утечки ключей
        │   ├── characters.ts        # CRUD персонажей
        │   ├── conversations.ts     # чаты и сообщения
        │   ├── chat.ts              # отправка сообщения + чтение SSE-потока
        │   ├── loreSuggestions.ts   # предложения lore + accept/reject
        │   ├── mood.ts / memory.ts / stories.ts / news.ts / style.ts
        │   └── settings.ts
        ├── types/                   # TS-типы (зеркало backend schemas)
        ├── stores/                  # Pinia: characters, chat, loreSuggestions, mood, memory,
        │                            #   news, style, settings
        ├── composables/
        │   ├── useChatStream.ts     # SSE/stream, состояние "печатает…", retry
        │   └── useTheme.ts          # light/dark
        ├── components/
        │   ├── characters/
        │   │   ├── CharacterList.vue      # список/выбор персонажа, пустое состояние
        │   │   ├── CharacterForm.vue      # создание/редактирование
        │   │   ├── CharacterCard.vue      # карточка персонажа
        │   │   └── LoreSuggestionsPanel.vue # запрос/принятие/отклонение правок lore
        │   ├── chat/
        │   │   ├── ChatView.vue
        │   │   ├── ChatPanel.vue          # выбор чата, история выбранного чата
        │   │   ├── MessageList.vue
        │   │   ├── MessageBubble.vue      # user / character
        │   │   ├── NewsCard.vue           # карточка новости (ссылка на оригинал)
        │   │   ├── ChatInput.vue
        │   │   └── TypingIndicator.vue
        │   ├── character/
        │   │   ├── CharacterPanel.vue
        │   │   ├── MoodBars.vue           # скрываемые прогресс-бары эмоций
        │   │   └── EmotionJournal.vue     # ось, дельта, причина, уверенность, время
        │   ├── tabs/
        │   │   ├── MemoryTab.vue          # просмотр/удаление фактов
        │   │   ├── NewsTab.vue            # новости + управление RSS-источниками персонажа
        │   │   ├── StyleTab.vue           # параметры, "что изменилось и почему", сброс
        │   │   └── SettingsTab.vue        # LLM, RSS, evaluator + тест оценщика
        │   └── common/
        │       ├── ErrorBanner.vue        # ошибка + кнопка "Повторить"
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
- **Инициатива/доверие**: параметр стиля `initiative` управляет частотой собственных тем, `trust` влияет на глубину личных историй; оба учитываются в промпте и генерации.
- **Память**: факты извлекаются после обмена репликами и попадают в контекст следующего ответа; в UI доступны просмотр и удаление.
- **Истории и новости разделены**: `StoryEvent` помечен как вымысел, `NewsSource`/`NewsItem` содержат URL источника; в UI и промпте это разные сущности.
- **Надёжность**: сообщение пользователя сохраняется до вызова LLM; при сбоях LLM/оценщика/RSS диалог не теряется, UI показывает ошибку и «Повторить».
- **Мульти-персонажность**: персонажи, их чаты и данные (`character_id`) разделены; правки lore применяются только после явного `accept`; удаление персонажа каскадное.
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
- `jev` — Jev System One (`POST /systemone`, 6 `score`-вопросов, `EVALUATOR_MODEL`, по умолчанию `jev-1.14`); дельта считается как `score/(len(criteria)-1)*2-1`, confidence — среднее по осям.
- `http_json` — любой JSON HTTP API с настраиваемым маппингом.
- `rule_based` / `neutral` — локальный fallback (используется и как деградация при сбое оценщика).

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

- Сообщение пользователя сохранять в БД **до** вызова LLM.
- Пересчёт затухания эмоций делать при обращении по `Δt` от `updated_at` (без фоновых тиков).
- Генерацию событий «между разговорами» запускать при открытии/возобновлении сессии (по разнице времени), а не cron-воркером.
- Ключи API брать из `.env`/переменных окружения; в API ответах и логах секреты маскировать.
- В README описать: архитектуру, три слоя данных, формулы эмоций, как feedback меняет стиль/параметры и где проходят границы (B_i не меняется).
