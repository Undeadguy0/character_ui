# Data Model: Web Interface

This feature primarily exposes existing domain data through the web UI. It adds a small settings model for non-secret configuration and clarifies UI-facing view models.

## Existing entities reused (source of truth)

### Conversation Message (`backend/app/models/message.py`, `backend/app/schemas/chat.py`)
- **Fields**: `id`, `role` (`user|character`), `content`, `status` (`completed|pending|failed`), `reply_to_message_id`, `error_code`, `error_message`, `created_at`.
- **UI use**: chat timeline user/character bubbles, typing/error states, retry target.
- **Validation**: user message content non-empty; retry only for failed user message flow; no duplicate user message on retry.
- **Planned extension**: support a distinct chat timeline item type for real news cards (`news_card`) with structured metadata (source name, original URL, title/summary) so chat can satisfy TZ §10 three message types. Fiction remains labeled as fiction (not news_card).

### Mood State (`backend/app/models/mood.py`, `/api/mood`)
- **Fields**: character id, six emotion axes (`joy`, `anger`, `sadness`, `fear`, `interest`, `trust`) in [0,1], `updated_at`.
- **UI use**: character panel mood summary and emotional-background progress bars.

### Mood Journal Entry (`backend/app/models/emotion_log.py`, `/api/mood/journal`)
- **Fields**: `id`, `character_id`, `message_id?`, `source_type`, `axis`, `delta_applied`, `confidence`, `reason`, `evaluator_provider?`, `created_at`.
- **UI use**: journal list (newest first), reason/axis/delta/confidence display.

### Memory Fact (`backend/app/models/memory.py`, `/api/memory`)
- **Fields**: `id`, `subject_type`, `subject_name`, `content`, `importance`, `source_message_id?`, `created_at`, `updated_at`, `last_seen_at`.
- **UI use**: Memory tab list and delete action.

### Story Event (`backend/app/models/story.py`, `/api/stories`)
- **Fields**: `id`, `character_id`, `happened_at`, `gap_start_at/end_at`, `title`, `content`, `is_fiction` (true), `participants[]`, `contradiction_note?`, `mood_effect_summary?`, `created_at`.
- **UI use**: fiction-labeled story/timeline display; must never be rendered as real news.

### News Source / News Item (`backend/app/models/news.py`, `/api/news`)
- **NewsSource fields**: `id`, `character_id`, `name`, `feed_url`, `scope`, `enabled`, status timestamps/errors.
- **NewsItem fields**: `id`, `source_id`, `title`, `summary?`, `original_url`, `published_at?`, `fetched_at`.
- **UI use**: News tab list, refresh, source management; chat news cards link to `original_url`.

### Style Profile / Style Change Event (`backend/app/models/style.py`, `/api/style`)
- **StyleProfile fields**: parameter values + corridor min/max/default for `initiative`, `verbosity`, `formality`, `humor`, `topic_focus`; sensitivity/half-life overrides; `updated_at`.
- **StyleChangeEvent fields**: `id`, `created_at`, `trigger`, `reason`, `message_id?`, `parameter`, `old_value`, `new_value`, `applied`.
- **UI use**: Style tab current values, "what changed and why" history, reset action; chat feedback controls.

## New/extended backend entity (settings)

### App Settings (non-secret) (`backend/app/models/settings.py` - planned)
- **Purpose**: Persist editable non-secret UI settings.
- **Fields**:
  - `id` (single default row)
  - `llm_provider_kind` (string/enum, e.g. `openai_compatible`)
  - `llm_base_url` (string, optional/non-secret)
  - `llm_model` (string)
  - `evaluator_provider_kind` (string/enum: `jev|http_json|openai_compatible|rule_based|neutral` or configured subset)
  - `evaluator_display_name` (string)
  - `evaluator_config` (JSON, non-secret: mapping/request template without secrets)
  - `updated_at`
- **Validation**:
  - No secret fields stored (no API keys/tokens/passwords).
  - Unknown provider kinds rejected with actionable validation error.
  - URLs validated as HTTP(S) where applicable.
- **State**: single-row config (upsert semantics).

### Secret Credential Status (derived, not persisted as secret)
- **Purpose**: Safe UI status for secrets managed outside client.
- **Fields (API response only)**:
  - `llm_api_key_configured: boolean`
  - `evaluator_api_key_configured: boolean` (or per-provider slots as needed)
  - `secrets_storage_mode` (e.g. `env_write_only`) for UI/help text
- **Rule**: never include secret value, masked value, or hash reversible by client.

## Frontend view models

### ChatTimelineItem
- **Fields**: `kind` (`user|character|news_card|story`), `id`, `created_at`, `status`, `content/title/summary`, `source_name?`, `source_url?`, `is_fiction`, `feedback?`, `error?`.
- **State transitions**:
  - user message: `draft(local)` -> `completed(saved)` 
  - character reply: `pending/typing` -> `streaming` -> `completed` | `failed`
  - failed reply: `failed` -> `pending` on retry (same user message id)

### FeedbackState
- **Fields**: `message_id`, `value` (`up|down`), `pending`, `error?`.
- **Rule**: one visible selected state per character message after successful submission.

### SettingsFormState
- **Fields**: non-secret editable settings + write-only secret inputs (`llmApiKeyInput`, `evaluatorApiKeyInput`) + configured statuses.
- **Rule**: secret inputs start empty on load; after save success clear inputs and refresh configured status only.

## Relationships

- A Character has one current MoodState, many MoodJournal entries, many MemoryFacts, many StoryEvents, many NewsSources, many NewsItems (through sources), one StyleProfile, many StyleChangeEvents, and one App Settings record (global/default).
- Conversation Messages belong to the default conversation and may reference a reply target (`reply_to_message_id`).
- Style feedback references a character message (`message_id`).
- News cards reference a NewsItem/source URL; stories reference StoryEvent and are fiction-labeled.
