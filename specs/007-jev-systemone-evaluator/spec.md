# ТЗ: оценщик эмоций Jev через System One (OpenCode Go)

**Дата:** 2026-12-11
**Статус:** проект решения, требуется подтверждение открытых вопросов
**Приоритет источников:** `ТЗ.md` §3 → `STRUCTURE.md` → `DECISIONS.md` → этот файл.
**Ограничение:** это ТЗ описывает только подключение конкретной реализации оценщика к уже существующему интерфейсу. Домен эмоций, движок, БД, чат и UI не меняются.

---

## 1. Проблема

### 1.1. Что настроено сейчас

В `.env` (локально, не в репозитории):

```dotenv
OPENAI_BASE_URL=https://opencode.ai/inference/go/openai/v1   # исправлено 2026-12-11
OPENAI_MODEL=glm-5.3-flash
OPENAI_SESSION_ID=ses_cach_factories_testcase                 # добавлено 2026-12-11
EVALUATOR_ENABLED=true
EVALUATOR_PROVIDER_KIND=jev
EVALUATOR_URL=https://opencode.ai/inference/openai/v1         # <-- проблема
EVALUATOR_API_KEY=<тот же ключ Go>
```

LLM с базовым URL `https://opencode.ai/inference/go/openai/v1` и заголовком `x-opencode-session` работает: стриминг ответа персонажа подтверждён через `POST /api/chat/messages` → `GET .../reply/stream`.

### 1.2. В чём конкретно несовместимость

Текущий `provider_kind=jev` реализован в `backend/app/evaluator/jev_client.py` как пресет над `HttpJsonEvaluator`:

- **Отправляет** `POST EVALUATOR_URL` с телом `{ "text": ..., "context": ..., "source": ... }`.
- **Ожидает в ответе** `{ "confidence": float, "deltas": {axis: float} }`.

Сейчас `EVALUATOR_URL` указывает на chat completions (`.../openai/v1`). Провайдер отвечает 200, но в формате `chat.completion` (`choices[0].message.content`), а не `{confidence, deltas}`. Маппер не находит пути → ответ считается невалидным → `EvaluationResult` нейтральный → в SSE уходит событие `evaluation_unavailable` после **каждой** реплики, настроение никогда не меняется, записей в журнале нет.

Кроме того, у OpenCode Go chat-эндпоинт требует заголовок `x-opencode-session`; у decision-эндпоинта (`systemone`) это требование отсутствует (документация: decision/embedding-запросы не требуют сессии).

### 1.3. Какой API реально предоставляет Jev

Согласно документации OpenCode Console/Go:

- Endpoints:
  - pay-as-you-go: `https://opencode.ai/inference/systemone/v1/systemone`
  - **Go**: `https://opencode.ai/inference/go/systemone/v1/systemone`
  - совместимый вариант `/openai/v1/decisions` ожидает другой формат входа (`input`: string | messages), поэтому для нашего контракта не подходит.
- Модели: `jev-1.14`, `jev-1.13`, `jev-1.13-free` (ограниченно бесплатная).
- Формат запроса (System One):

```json
{
  "model": "jev-1.14",
  "state": "<текст для оценки>",
  "questions": {
    "joy": {
      "type": "score",
      "instructions": "How much joy is expressed?",
      "criteria": ["None", "Moderate", "Strong"]
    }
  }
}
```

- Поддерживаемые типы вопросов: `noul` (да/нет → `{"noul": 0.98}`), `choice` (класс → выбранный ключ), `score` (рубрика → `{"score": 0.33, "confidence": 0.5, "legend": {...}, "probabilities": {...}}`).

Эмпирически подтверждённые ответы Go-эндпоинта (тестовые запросы 2026-12-11):

```json
{"model":"jev-1.14","answers":{"joy":{"type":"score","score":0,"confidence":1,"legend":{"0":"None","1":"Moderate","2":"Strong"},"probabilities":{"0":1,"1":0,"2":0}}},"usage":{...}}
```

```json
{"model":"jev-1.14","answers":{"joy":{"type":"noul","noul":0.98},"trust":{"type":"score","score":0.33,"confidence":0.5,"legend":{"0":"None","1":"Moderate","2":"Strong"},"probabilities":{"0":0.8,"1":0.07,"2":0.13}}},"usage":{...}}
```

---

## 2. Цель

Реализовать одну полноценную версию оценщика Jev, которая разговаривает с System One и при этом **не меняет** зафиксированный в `STRUCTURE.md` и коде интерфейс «реплика + контекст → дельты + уверенность». Остальные реализации (`http_json`, `fallback`, `disabled`) остаются на месте; Jev — просто ещё одна реализация того же протокола.

---

## 3. Что нужно сделать

### 3.1. Конфигурация

1. Добавить поле настроек (новое, с дефолтом):

| Поле | Переменная окружения | Дефолт | Назначение |
|---|---|---|---|
| `evaluator_model` | `EVALUATOR_MODEL` | `jev-1.14` | модель System One для оценщика |

2. В `.env.example` (без секретов) добавить:

```dotenv
EVALUATOR_PROVIDER_KIND=jev
# Go: https://opencode.ai/inference/go/systemone/v1/systemone
# Pay-as-you-go: https://opencode.ai/inference/systemone/v1/systemone
EVALUATOR_URL=
EVALUATOR_MODEL=jev-1.14
EVALUATOR_API_KEY=
```

3. Локальный `.env` пользователя (не коммитится): `EVALUATOR_URL=https://opencode.ai/inference/go/systemone/v1/systemone`.

4. `Settings.safe_repr()` должно включать `evaluator_model` и по-прежнему маскировать `evaluator_api_key`.

### 3.2. Новая реализация оценщика

Создать `backend/app/evaluator/systemone.py`: класс `JevSystemOneEvaluator`, реализующий `EmotionEvaluator` из `base.py`:

- Вход — существующий `EvaluationInput(text, source, context, mood_snapshot)`.
- Запрос: `POST settings.evaluator_url`, `Authorization: Bearer <api_key>`, `Content-Type: application/json`, таймаут `evaluator_timeout_sec` (по умолчанию 8 с). Заголовок `x-opencode-session` **не отправляется** (decision-эндпоинт его не требует).
- Тело запроса: `state` собирается детерминированно из `text`, `context`, `source`, `mood_snapshot`; `questions` — по одному вопросу на каждую из шести осей (`joy`, `anger`, `sadness`, `fear`, `interest`, `trust`).
- Ответ: разбор `answers.<axis>`; supported types `score` и `noul`; неизвестные оси игнорируются; нечисловые/внедиапазонные значения → ошибка валидации (дальше её перехватит `fallback.py`).
- Выход — существующий `EvaluationResult(deltas, confidence, raw, provider)`, дельты клампятся в `[-1, 1]`, confidence — в `[0, 1]`. `raw` хранить только безопасные поля ответа (без ключа).
- Секреты не попадают в `repr`, логи и текст исключений (использовать `mask_secret`).

### 3.3. Подключение через фабрику

`backend/app/evaluator/factory.py`:

- `kind=jev` → новый `JevSystemOneEvaluator` (это и есть «версия под Jev»).
- `kind=http_json` → 기존 `HttpJsonEvaluator` (универсальный HTTP JSON-провайдер).
- `evaluator_enabled=false` → `DisabledEvaluator` (без изменений).
- Старый `jev_client.py` (пресет над chat-completions-совместимым JSON) либо удалить, либо явно пометить устаревшим и оставить под отдельным `kind=legacy_jev`. **Требуется решение пользователя** (см. §6).

Интерфейс `EmotionEvaluator`, `emotions/engine.py`, `mood_service.py`, `chat_service.py`, `api/mood.py`, схемы и БД **не меняются**.

### 3.4. Маппинг ответа Jev во внутренние дельты

Предложение (требует подтверждения — см. §6):

1. Использовать вопросы типа `score` с 5-пунктовой рубрикой, например `["сильно ниже", "ниже", "нейтрально", "выше", "сильно выше"]`.
2. Нормировать `score` в `[-1, 1]`: `delta = score / (len(criteria) - 1) * 2 - 1`.
3. `confidence` оценки = среднее арифметическое `answers[axis].confidence` по осям с валидным ответом, clamp `[0, 1]`.
4. Если оценщик вернул `noul` вместо `score`: `delta = 2 * noul - 1`, confidence = `abs(2 * noul - 1)` (или `1.0` — на выбор, см. §6).
5. Отсутствующая ось = «нет изменения» (ноль дельты, без записи в журнал) — как уже указано в FR-004/FR-008 фичи 002.

### 3.5. Тесты

- `backend/tests/unit/test_evaluator_systemone.py`:
  - тело запроса содержит `state` и ровно 6 вопросов;
  - маппинг `score` и `noul` в дельты и confidence;
  - неизвестные оси игнорируются; невалидный JSON/диапазон → исключение;
  - ключ не появляется в `repr`, логах и тексте ошибки.
- `backend/tests/integration/test_evaluator_systemone_flow.py` (respx/mock, без реального HTTP):
  - успешная оценка меняет настроение и пишет журнал;
  - ошибка/таймаут/невалидный ответ → настроение не меняется, журнал пуст, SSE содержит ровно одно `evaluation_unavailable`;
  - повтор/реконнект того же сообщения не применяет оценку дважды (регрессия фичи 002).
- Прогнать полный gate: `uv run pytest`, `uv run ruff check .`, `uv run ruff format . --check`, `uv run mypy app`.

---

## 4. Критерии приёмки

1. При валидном ответе Jev дельты всех шести осей попадают в движок эмоций, настроение меняется в ожидаемом направлении и остаётся в `[0, 1]`.
2. Каждое изменение пишется в `EmotionLog` с `source_type=user_message`, причиной, confidence и провайдером — без изменений формата журнала.
3. При сбое Jev (401/402/429/таймаут/невалидный JSON) чат отвечает, настроение не меняется, journal пуст, пользователь видит одно неблокирующее уведомление.
4. После каждой успешной реплики `evaluation_unavailable` **не** появляется.
5. Секреты (`OPENAI_API_KEY`, `EVALUATOR_API_KEY`) не попадают в логи, API-ответы и текст исключений.
6. Регрессия фич 001–006 зелёная.

---

## 5. Что НЕ делать в рамках этого ТЗ

- Не менять формулы эмоций, suppression, decay, порог `c0`, дефолты `B_i/s_i/h_i`.
- Не менять ORM-модели и миграции (схема уже поддерживает все нужные поля).
- Не добавлять UI-элементы.
- Не переписывать общий `http_json` оценщик.
- Не добавлять зависимостей: `httpx` уже есть.

---

## 6. Открытые вопросы (нужно решение пользователя)

1. **Модель:** `jev-1.14` (платная, но входит в Go-лимит; проверено status=200) или `jev-1.13-free` (ограниченно бесплатная)? Предложение: `jev-1.14`, с возможностью переопределить через `EVALUATOR_MODEL`.
2. **Тип вопросов:** предложенный `score` с 5 градациями или пары `noul` (отдельно «рост оси», отдельно «падение оси»)? `noul` даёт нативный 0..1, но позволяет только положительную или только отрицательную дельту на вопрос; `score` естественнее для знаковой дельты.
3. **Confidence:** среднее по осям или консервативное минимальное значение? Предложение: среднее; при `c <= c0 = 0.5` движок всё равно даст вес 0 по уже принятому решению.
4. **Имя провайдера в `EvaluationResult.provider`:** `jev` (совместимо с текущими логами/тестами) или `jev_systemone`? Предложение: `jev`.
5. **Судьба `jev_client.py`:** удалить старый HTTP-JSON-пресет или оставить как `legacy_jev` для обратной совместимости? Предложение: заменить текущую реализацию `kind=jev` на System One, старый файл удалить (он не используется нигде, кроме фабрики).
6. **Политика до выкатки:** пока не реализовано, оставить `EVALUATOR_ENABLED=true` (каждая реплика показывает уведомление) или временно поставить `false` (уведомлений нет, настроение не меняется)?

---

## 7. Ссылки

- OpenCode Go: https://opencode.ai/docs/console/go/
- OpenCode Console models / Jev: https://opencode.ai/docs/console/models#jev
- Base URLs: https://opencode.ai/docs/console/harnesses#base-urls
- TypeSafe AI (типы вопросов System One): https://docs.typesafe.ai/
- Внутренние документы: `ТЗ.md` §3, `STRUCTURE.md` (раздел «Оценщик эмоций»), `DECISIONS.md` (#3, #5, #8, #9), `specs/002-emotion-model/spec.md`.
