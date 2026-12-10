# Живой собеседник

Чат-бот-персонаж с личной историей и динамическим настроением. Подробности стека и команд — в `AGENTS.md`, структура — в `STRUCTURE.md`, требования — в `ТЗ.md`.

## Три слоя данных персонажа

При сборке ответа LLM каждый слой идёт **отдельным блоком** промпта (`prompt_builder.py`):

| Слой | Модель | Что хранит | Влияние на ответ |
|------|--------|------------|------------------|
| Устойчивые черты | `CharacterProfile` | Персона (`system_prompt`), базовые уровни `B_i`, чувствительность `s_i`, период полураспада `h_i` (часы) по 6 осям | Первый system-блок: характер и манера речи. Меняется только вручную |
| Текущее настроение | `MoodState` | Вектор `E_i` ∈ [0, 1] и `updated_at` | Второй system-блок: «Текущее настроение» с русскими подписями осей — тон и открытость ответа |
| Память / диалог | `Message` (+ будущие факты/истории) | История переписки | Сообщения user/assistant после mood-блока |

Оси эмоций: `joy`, `anger`, `sadness`, `fear`, `interest`, `trust`.

## Эмоциональная модель (ТЗ §3)

Оценщик по реплике возвращает дельты `d_i` и уверенность `c`. Движок (`emotions/`) применяет формулы; при сбое оценщика настроение не меняется, диалог продолжается.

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
3. Промпт: persona + mood-блок + история → стрим ответа.

Чтение состояния (после decay):

- `GET /api/mood` — текущие `E_i` и `updated_at`
- `GET /api/mood/journal?limit=` — журнал изменений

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

Команды быстрой проверки (полные сценарии и ожидаемые результаты: `specs/003-character-memory-prompt/quickstart.md`):

```bash
cd backend
uv run pytest tests/unit/test_memory_service.py tests/unit/test_prompt_builder.py tests/integration/test_memory_flow.py tests/integration/test_chat_persist_before_llm.py tests/integration/test_chat_sse.py tests/integration/test_evaluator_failure.py -q
uv run ruff check .
uv run ruff format . --check
uv run mypy app
```
