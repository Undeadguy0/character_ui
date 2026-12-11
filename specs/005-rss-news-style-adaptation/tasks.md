# Tasks: RSS News and Style Adaptation

**Input**: Design documents from `/specs/005-rss-news-style-adaptation/`
**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included (required by constitution for external-integration failure scenarios and by feature quality gates).

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Add missing dependency and prepare feature module scaffolding.

- [X] T001 Add `feedparser` dependency in `backend/pyproject.toml` and refresh `backend/uv.lock` (keep existing stack/dependencies unchanged otherwise)
- [X] T002 [P] Create feature module placeholders `backend/app/models/news.py`, `backend/app/models/style.py`, `backend/app/schemas/news.py`, `backend/app/schemas/style.py`, `backend/app/services/news_service.py`, `backend/app/services/style_service.py`, `backend/app/api/news.py`, `backend/app/api/style.py` with minimal docstrings/exports

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core data/prompt/DI wiring that MUST be complete before user story work.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T003 Define ORM models in `backend/app/models/news.py`: `NewsSource` (`id` UUID string PK, `character_id` FK to `character_profiles.id` required indexed, `name` required non-empty, `feed_url` required http/https URL, `scope` required enum `city|country`, `enabled` bool default true, `last_fetched_at` nullable datetime(tz), `last_success_at` nullable datetime(tz), `last_error` nullable text, `created_at` required datetime(tz), `updated_at` required datetime(tz); unique per character+feed_url) and `NewsItem` (`id` UUID string PK, `source_id` FK required indexed, `character_id` FK required indexed, `external_id` nullable string, `title` required non-empty, `summary` nullable text, `original_url` required valid http/https URL, `published_at` nullable datetime(tz), `fetched_at` required datetime(tz), `content_hash` required string; dedupe uniqueness on `source_id`+`original_url` and/or `source_id`+`content_hash`)
- [X] T004 [P] Define ORM models in `backend/app/models/style.py`: `StyleProfile` (one per character; unique/indexed `character_id` FK; required bounded current values for `initiative`,`verbosity`,`formality`,`humor`,`topic_focus`; required per-parameter `min`/`max` corridors with invariant `min <= current <= max`; optional `sensitivity_overrides` JSON nullable/empty=defaults; optional `half_life_overrides` JSON nullable/empty=defaults; optional `sensitivity_min/max` JSON; optional `half_life_min/max` JSON; `B_i` not stored/mutable here; timestamps required) and `StyleChangeEvent` (`id` UUID PK, `character_id` required indexed, `created_at` required datetime(tz), `trigger` required enum `feedback_positive|feedback_negative|explicit_request|reset|system_rule`, `reason` required text, `message_id` nullable, `parameter` required string, `old_value` nullable JSON/text, `new_value` nullable JSON/text, `applied` required bool, `meta` nullable JSON)
- [X] T005 Export new models in `backend/app/models/__init__.py` and ensure SQLAlchemy metadata import path includes them via `backend/app/db.py`/model package usage
- [X] T006 [P] Add Pydantic schemas in `backend/app/schemas/news.py` for source create/update/list responses and news item/list/refresh responses per `specs/005-rss-news-style-adaptation/contracts/news-api.md` (fields include `original_url`, `published_at`, `fetched_at`, source status/error)
- [X] T007 [P] Add Pydantic schemas in `backend/app/schemas/style.py` for profile, history, feedback request/response, explicit request, reset response per `specs/005-rss-news-style-adaptation/contracts/style-api.md` (feedback `value` enum `"up"|"down"`, history newest-first, corridor/default fields)
- [X] T008 Extend prompt builder in `backend/app/services/prompt_builder.py` to add optional `style=` and `news=` args (backward compatible defaults), render stable style block and real-news slot per `specs/005-rss-news-style-adaptation/contracts/prompt-context.md` (order: persona, mood, memory, style, stories, news, recent window, current message; empty news keeps reserved slot)
- [X] T009 Add DI providers in `backend/app/dependencies.py` for `NewsService` and `StyleService` and wire router imports/includes in `backend/app/main.py` for `app.api.news` and `app.api.style`

**Checkpoint**: Foundation ready - user story implementation can now begin.

---

## Phase 3: User Story 1 - Character Discusses Real Local News (Priority: P1) 🎯 MVP

**Goal**: Fetch/store real RSS news, expose it via API, inject it into prompt news slot, and keep chat working on RSS failure.

**Independent Test**: Configure one source, refresh news, `GET /api/news` shows item with `original_url`; chat reply can use stored news context; invalid RSS source refresh reports error but chat/send/reply still works and cached news remain.

### Tests for User Story 1

- [X] T010 [P] [US1] Add unit tests for RSS normalization/dedupe/invalid-item handling in `backend/tests/unit/test_news_service.py` (skip items without valid original link; dedupe by source+link/hash; normalize title/summary/published_at)
- [X] T011 [P] [US1] Add integration test for news source CRUD + list/refresh contract in `backend/tests/integration/test_news_api.py` per `specs/005-rss-news-style-adaptation/contracts/news-api.md`
- [X] T012 [P] [US1] Add integration test for RSS failure safety in `backend/tests/integration/test_news_failure_safe.py` (unreachable/timeout/invalid feed does not break `POST /api/news/refresh` result for other sources, keeps cached items, and chat still works)

### Implementation for User Story 1

- [X] T013 [US1] Implement `NewsService` in `backend/app/services/news_service.py`: source CRUD helpers, async fetch with httpx timeout, feedparser parse, normalization, dedupe/upsert, per-source status/error updates (`last_fetched_at`, `last_success_at`, `last_error`), and safe no-raise-per-source refresh behavior
- [X] T014 [US1] Implement news API router in `backend/app/api/news.py` for `GET /api/news`, `POST /api/news/refresh`, `GET /api/news/sources`, `POST /api/news/sources`, `PATCH /api/news/sources/{source_id}`, `DELETE /api/news/sources/{source_id}` with validation/errors matching `specs/005-rss-news-style-adaptation/contracts/news-api.md`
- [X] T015 [US1] Integrate news prompt context in `backend/app/services/chat_service.py`: load relevant cached news best-effort and pass `news=` to `build_reply_messages(...)`; RSS/news read failures must not block message persistence or reply generation
- [X] T016 [US1] Add prompt-builder/news separation cases in `backend/tests/unit/test_prompt_builder.py` (real news block rendered in news slot; empty slot preserved; stories and news remain separate blocks)

**Checkpoint**: User Story 1 is independently functional and testable.

---

## Phase 4: User Story 2 - User Shapes Communication Style with Feedback (Priority: P2)

**Goal**: Apply bounded style changes from thumbs feedback and explicit requests, audit every change, and inject active style into prompt.

**Independent Test**: Submit `POST /api/style/feedback` and `POST /api/style/requests`; profile values change only within corridors, `B_i` unchanged, `s_i/h_i` (if adjusted) within limits; history records what/why; next reply prompt includes style block.

### Tests for User Story 2

- [X] T017 [P] [US2] Add unit tests for style rules in `backend/tests/unit/test_style_service.py` (corridor clamp `min <= current <= max`, no B_i mutation, bounded s_i/h_i overlay adjustments only, explicit-request mapping for Russian phrases, no-op when at corridor limit)
- [X] T018 [P] [US2] Add integration tests for feedback/explicit-request APIs in `backend/tests/integration/test_style_api.py` per `specs/005-rss-news-style-adaptation/contracts/style-api.md` (accept up/down, 404 unknown/non-character message, 422 invalid value, auditable applied_changes/history)
- [X] T019 [P] [US2] Add integration test for prompt/style application in `backend/tests/integration/test_chat_news_style_prompt.py` (active style profile is injected into prompt context; chat still replies)

### Implementation for User Story 2

- [X] T020 [US2] Implement `StyleService` in `backend/app/services/style_service.py`: default profile bootstrap, corridor-clamped feedback/explicit-request updates, Russian explicit-request rule mapping (initiative/verbosity/formality/humor/topic_focus), auditable `StyleChangeEvent` writes (what/why/old/new/trigger/message_id), and B_i immutable + bounded s_i/h_i overlay handling
- [X] T021 [US2] Implement style API router in `backend/app/api/style.py` for `GET /api/style`, `POST /api/style/feedback`, and `POST /api/style/requests` per `specs/005-rss-news-style-adaptation/contracts/style-api.md`
- [X] T022 [US2] Integrate style prompt context in `backend/app/services/chat_service.py`: load style profile best-effort (default when missing) and pass `style=` to `build_reply_messages(...)` without blocking/failing chat
- [X] T023 [US2] Add prompt-builder style block cases in `backend/tests/unit/test_prompt_builder.py` (style block present/stable with defaults and updated values; block order preserved)

**Checkpoint**: User Stories 1 and 2 both work independently.

---

## Phase 5: User Story 3 - User Reviews and Resets Style Adaptation (Priority: P3)

**Goal**: Expose style history and one-action reset with persistence across sessions.

**Independent Test**: After US2 changes, `GET /api/style/history` shows newest-first entries with what/why; restart service/process keeps profile/history; `POST /api/style/reset` restores defaults in one action and records reset event.

### Tests for User Story 3

- [X] T024 [P] [US3] Add integration tests for history ordering and reset behavior in `backend/tests/integration/test_style_api.py` (newest-first, limit/offset, reset restores defaults, reset event recorded, B_i unchanged, s_i/h_i overrides cleared)
- [X] T025 [P] [US3] Add persistence/restart coverage in `backend/tests/integration/test_style_api.py` or `backend/tests/integration/test_chat_news_style_prompt.py` (profile/history remain available after session restart using persisted DB)

### Implementation for User Story 3

- [X] T026 [US3] Implement history and reset operations in `backend/app/services/style_service.py` (newest-first pagination `limit` default 50 max 200, `offset` default 0; reset restores defaults and clears s_i/h_i overrides; records reset event)
- [X] T027 [US3] Implement `GET /api/style/history` and `POST /api/style/reset` endpoints in `backend/app/api/style.py` per `specs/005-rss-news-style-adaptation/contracts/style-api.md`
- [X] T028 [US3] Ensure style profile bootstrap/load path uses persisted defaults in `backend/app/services/style_service.py` and `backend/app/dependencies.py` so adaptation survives restarts and reset affects next prompt

**Checkpoint**: All user stories are independently functional.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Cross-story hardening, docs, and final validation.

- [X] T029 [P] Update feature-facing docs/comments in `specs/005-rss-news-style-adaptation/quickstart.md` and `README.md` only if implementation details/commands changed during delivery (keep Russian user-facing text guidance)
- [X] T030 Run focused tests for feature files (`backend/tests/unit/test_news_service.py`, `backend/tests/unit/test_style_service.py`, `backend/tests/unit/test_prompt_builder.py`, `backend/tests/integration/test_news_api.py`, `backend/tests/integration/test_news_failure_safe.py`, `backend/tests/integration/test_style_api.py`, `backend/tests/integration/test_chat_news_style_prompt.py`)
- [X] T031 Run full quality gates from `backend/`: `uv run pytest`, `uv run ruff check .`, `uv run ruff format . --check`, `uv run mypy app`; fix regressions without breaking ТЗ §11 scenario
- [X] T032 Manual smoke validation per `specs/005-rss-news-style-adaptation/quickstart.md` (RSS refresh/failure safety, style feedback/request/reset persistence) and record any material decision/conflict in `DECISIONS.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 (Setup)**: no dependencies.
- **Phase 2 (Foundational)**: depends on Phase 1; blocks all user stories.
- **Phase 3 (US1)**: depends on Phase 2; MVP.
- **Phase 4 (US2)**: depends on Phase 2; independent of US1 except shared prompt-builder file coordination.
- **Phase 5 (US3)**: depends on US2 style profile/history/reset foundations.
- **Phase 6 (Polish)**: depends on completed desired stories.

### User Story Dependencies

- **US1 (P1)**: after Foundational only.
- **US2 (P2)**: after Foundational only (can run parallel with US1, but coordinate shared files: `prompt_builder.py`, `chat_service.py`, `dependencies.py`, `main.py`).
- **US3 (P3)**: after US2 (uses style profile/events/reset semantics).

### Within Each User Story

- Tests first (must fail before implementation).
- Models/schemas before services.
- Services before API endpoints.
- API/service before chat integration.
- Story checkpoint before next priority.

### Parallel Opportunities

- T002 can run parallel with T001.
- T004, T006, T007 can run in parallel after T003 starts/defines shared conventions (different files).
- US1 tests T010-T012 can run in parallel.
- US2 tests T017-T019 can run in parallel.
- US1 and US2 implementation can proceed in parallel after Foundational if shared-file edits are coordinated.

## Parallel Example: User Story 1

```bash
Task: "T010 [US1] Unit tests in backend/tests/unit/test_news_service.py"
Task: "T011 [US1] Integration tests in backend/tests/integration/test_news_api.py"
Task: "T012 [US1] Failure-safety integration test in backend/tests/integration/test_news_failure_safe.py"
```

## Parallel Example: User Story 2

```bash
Task: "T017 [US2] Unit tests in backend/tests/unit/test_style_service.py"
Task: "T018 [US2] Integration tests in backend/tests/integration/test_style_api.py"
Task: "T019 [US2] Prompt/style integration test in backend/tests/integration/test_chat_news_style_prompt.py"
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational.
3. Complete Phase 3: US1.
4. **STOP and VALIDATE**: run US1 tests + manual news/refresh/chat-failure scenarios.
5. Demo: real news with source links, RSS failure does not break chat.

### Incremental Delivery

1. Setup + Foundational -> foundation ready.
2. US1 -> real news + safe refresh (MVP).
3. US2 -> feedback/explicit request adaptation with audit.
4. US3 -> history review/reset/persistence.
5. Polish -> full gates and quickstart validation.

### Notes

- [P] means different files / no incomplete dependency.
- Every task has an explicit file path.
- Keep RSS/news separate from fictional stories in storage, API, and prompt context.
- Never change `B_i`; only bounded `s_i/h_i` adjustments allowed.
- Do not log secrets or feed credentials.
