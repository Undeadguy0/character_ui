# Живой собеседник

Чат-бот-персонаж с личной историей и динамическим настроением. Подробности стека и команд — в `AGENTS.md`, структура — в `STRUCTURE.md`, требования — в `ТЗ.md`.

## Три слоя данных персонажа

При сборке ответа LLM контекст собирается отдельными блоками в фиксированном порядке (`backend/app/services/prompt_builder.py`, `build_reply_messages(...)`):

1. **Устойчивые черты персонажа** (system) — каноническая персона из `CharacterProfile.system_prompt` (seed по умолчанию берётся из `backend/app/prompts/character_system.txt` при bootstrap). Задаёт характер, манеру речи и границы роли; меняется только вручную.
2. **Текущее настроение** (system) — блок «Текущее настроение» с русскими подписями 6 осей (`joy/anger/sadness/fear/interest/trust`) из `MoodState` после применения decay. Влияет на тон, эмоциональную окраску и открытость ответа.
3. **Память** (system) — блок «Память персонажа» из двух частей:
   - **Релевантные факты** (`MemoryFact`) — только факты, отобранные под текущий запрос (детерминированный скоринг: совпадение с текстом сообщения/тема + важность + давность), с ограничением top-N; неактивные/удалённые факты не попадают.
   - **Краткое содержание прошлых разговоров** (`ConversationSummary`) — компактная сводка вместо полной сырой истории.
   Этот блок помогает персонажу помнить важное о пользователе/себе/друзьях и сохранять связность между сессиями, не раздувая промпт.
4. **Зарезервированный слот историй** (system, feature 004) — явный пустой placeholder «Сюжетные истории (слот, feature 004): (пока нет)», если историй нет.
5. **Зарезервированный слот новостей** (system, feature 005) — явный пустой placeholder «Новости (слот, feature 005): (пока нет)», если новостей нет.
6. **Ограниченное окно недавних сообщений** — только последние завершённые сообщения диалога (`max_history_messages`, по умолчанию 10), а не вся сырая история целиком.
7. **Текущее сообщение пользователя** — последний `user`-turn.

| Слой данных | Модель | Что хранит | Влияние на ответ |
|-------------|--------|------------|------------------|
| Устойчивые черты | `CharacterProfile` | Персона (`system_prompt`), базовые уровни `B_i`, чувствительность `s_i`, период полураспада `h_i` (часы) по 6 осям | Характер и манера речи |
| Текущее настроение | `MoodState` | Вектор `E_i` ∈ [0, 1] и `updated_at` | Тон и открытость ответа |
| Память | `MemoryFact`, `ConversationSummary` | Извлечённые важные факты и сводка прошлых разговоров (отдельно от сырого транскрипта `Message`) | Персональная связность без передачи полной истории |
| Диалог | `Message` | История переписки | Только bounded recent window + текущее сообщение |

Оси эмоций: `joy`, `anger`, `sadness`, `fear`, `interest`, `trust`.

## Эмоциональная модель (ТЗ §3)

Оценщик по реплике возвращает дельты `d_i` и уверенность `c`. Движок (`emotions/`) применяет формулы; при сбое оценщика настроение не меняется, диалог продолжается.

Основной оценщик — **Jev System One** (`kind=jev`, `backend/app/evaluator/systemone.py`): на каждую реплику отправляет шесть `score`-вопросов (`EVALUATOR_MODEL`, по умолчанию `jev-1.14`) на `EVALUATOR_URL` (`https://opencode.ai/inference/go/systemone/v1/systemone` для Go) и переводит ответы в знаковые дельты. `http_json` и нейтральный fallback остаются как заменяемые альтернативы.

### Формулы

1. **Вес уверенности** (`c0 = 0.5`, `γ = 1` по умолчанию, DECISIONS #3/#7):

   `w = max(0, (c − c0) / (1 − c0))^γ`

   При `c ≤ c0` вес нулевой — оценка не меняет настроение.

2. **Эффективная дельта**: `d_eff = s_i · w · d_i`

3. **Насыщение** (saturate):

   - при `d_eff > 0`: `E' = E + d_eff · (1 − E)`
   - при `d_eff < 0`: `E' = E + d_eff · E`

4. **Затухание к базе** (decay, без фоновых тиков — при чтении/обновлении по `Δt` от `updated_at`):

   `E(t) = B + (E0 − B) · e^(−k·Δt)`, где `k = ln2 / h`, **`h` в часах**.

5. **Подавление противоположных** (DECISIONS #6): `α = 0.3`, пары только `joy ↔ sadness` и `anger ↔ fear` (`interest`/`trust` без пары). После saturate: противоположная ось гасится пропорционально приросту; затем clamp в `[0, 1]`. Порядок в engine: decay → saturate → suppression → clamp + журнал.

### Дефолты профиля (DECISIONS #7)

- `B_i = 0.5`, `s_i = 1.0` для всех осей  
- `h_i` (часы): joy/anger/sadness/fear = 3, interest = 6, trust = 36  

### Журнал (`EmotionLog`)

Каждое реальное изменение оси — одна запись (затухание в журнал **не** пишется). Поля: `created_at`, `axis`, `delta_applied`, `reason`, `confidence`, `source_type`, `message_id` (для реплик), `evaluator_provider`.

`source_type`: `user_message` | `character_message` | `life_event` | `news_reaction` | `system`. Feature 002 пишет в основном `user_message` (и отдельные строки с reason вроде `suppression`).

Порядок API журнала: newest first (`limit`).

## Поток в чате и API

1. Сообщение пользователя сохраняется.  
2. Decay настроения → оценка (идемпотентно по `message_id`) → apply → журнал.  
3. Промпт: persona + mood + память (релевантные факты + summary) + пустые слоты stories/news + bounded recent window + текущее сообщение → стрим ответа.
4. После завершённого ответа memory processing (извлечение фактов/обновление summary) запускается в фоне и не блокирует SSE-ответ.

Чтение состояния (после decay), всё в контексте персонажа:

- `GET /api/characters` / `POST /api/characters` — список и создание персонажей
- `GET/PATCH/DELETE /api/characters/{character_id}` — карточка, правки, каскадное удаление
- `GET/POST /api/characters/{character_id}/conversations` — чаты персонажа
- `GET/POST /api/conversations/{conversation_id}/messages` — история и отправка сообщения
- `GET /api/conversations/{conversation_id}/messages/{message_id}/reply/stream` — SSE-ответ
- `POST /api/conversations/{conversation_id}/messages/{message_id}/retry` — повтор ответа
- `GET /api/characters/{character_id}/mood` · `/mood/journal?limit=` — настроение и журнал
- `GET /api/characters/{character_id}/memory/facts?limit=` · `DELETE .../facts/{fact_id}` — память
- `GET /api/characters/{character_id}/stories` · `POST .../stories/generate` — истории
- `GET /api/characters/{character_id}/news` · `/news/sources` · `POST /news/refresh` — новости и RSS
- `GET /api/characters/{character_id}/style` · `/style/history` · `POST /style/feedback|requests|reset`
- `GET/POST /api/characters/{character_id}/lore-suggestions` · `POST .../{id}/accept|reject` — правки lore только по подтверждению
- `GET/PUT /api/settings` — глобальные настройки (не секреты в ответе)

Старые `GET /api/mood`, `/api/memory`, `/api/news`, `/api/style`, `/api/stories` и `/api/chat/*` удалены — они отвечали «персонажу по умолчанию».

## Запуск (кратко)

```bash
# backend
cd backend && uv sync && uv run uvicorn app.main:app --reload

# frontend
cd frontend && npm install && npm run dev

# всё вместе
docker compose up --build
```

Секреты провайдеров — только в `.env` (см. `.env.example`, если есть).

## Локальная проверка

### Feature 003 (память и сборка промпта)

**Что проверяем:** после завершённого обмена извлекаются/обновляются важные факты и сводка разговора; в промпт попадают только релевантные факты + summary + bounded recent window (без полной сырой истории); сбои extraction/summary не ломают чат; факты можно посмотреть и удалить через API.

**Memory API (контракт: `specs/003-character-memory-prompt/contracts/memory-api.yaml`; пути с 008/009 — по персонажу):**

- `GET /api/characters/{character_id}/memory/facts?limit=100` — активные memory facts персонажа (новые первыми). `limit` опционален, по умолчанию `100`, допустимый диапазон `1..200`; невалидный `limit` → `400`.
- `DELETE /api/characters/{character_id}/memory/facts/{fact_id}` — удаляет факт из активной памяти персонажа. Успех: `204`; отсутствующий персонаж/факт: `404`. Удалённый факт не возвращается списком и не используется в будущей сборке промпта.

Команды быстрой проверки (полные сценарии и ожидаемые результаты: `specs/003-character-memory-prompt/quickstart.md`):

```bash
cd backend
uv run pytest tests/unit/test_memory_service.py tests/unit/test_prompt_builder.py tests/integration/test_memory_flow.py tests/integration/test_chat_persist_before_llm.py tests/integration/test_chat_sse.py tests/integration/test_evaluator_failure.py -q
uv run ruff check .
uv run ruff format . --check
uv run mypy app
```

Ручная smoke-проверка API (при запущенном backend):

```bash
curl "http://localhost:8000/api/characters/<character_id>/memory/facts?limit=50"
curl -X DELETE "http://localhost:8000/api/characters/<character_id>/memory/facts/<fact_id>"
```
