# Phase 0 Research: Character Memory and Prompt Assembly

## Decision 1: Non-blocking post-reply memory processing

- **Decision**: Run fact extraction and conversation summarization after the
  character reply is persisted as completed, using `asyncio.create_task(...)`
  with a fresh DB session from `async_session_factory`. The task is never awaited
  by the SSE reply path.
- **Rationale**: FR-008/FR-011 require no reply delay and no chat break on memory
  failure. The existing request-scoped session may close after streaming ends, so
  background work needs its own session.
- **Alternatives considered**:
  - Await extraction before returning reply: rejected (violates FR-011/SC-003).
  - FastAPI `BackgroundTasks`: workable, but task still needs explicit fresh DB
    session and error isolation; `asyncio.create_task` keeps orchestration close
    to chat service and testable via awaited helper in tests.
  - External queue/worker: rejected (out of scope; adds infra not in stack).

## Decision 2: LLM-based fact extraction with strict JSON contract

- **Decision**: Use the existing OpenAI-compatible LLM client to extract facts
  from a completed exchange (user message + character reply). Prompt asks for a
  JSON object with `facts[]`; each fact has `subject_type`
  (`user|character|friend`), `subject_name`, `fact_key` (short normalized slug),
  `content` (current fact text), `importance` (0..1), and `confidence` (0..1).
  Invalid JSON / schema mismatch is treated as extraction failure (no memory
  mutation).
- **Rationale**: TЗ §5 requires LLM fact extraction; JSON schema makes output
  testable with respx mocks and easy to reject safely.
- **Alternatives considered**:
  - Rule-based extraction: rejected (low quality, not aligned with TЗ §5).
  - Free-text facts without keys: rejected (makes dedupe/update unreliable).

## Decision 3: Dedupe/update by subject + fact key

- **Decision**: A memory fact is uniquely identified among active facts by
  `(character_id, subject_type, normalized_subject_name, fact_key)`. On
  extraction, an existing active record is updated (`content`, `importance`,
  `last_seen_message_id`, `updated_at`) instead of creating a duplicate. If the
  extractor marks a fact as superseded with the same key and different content,
  the existing row is updated in place.
- **Rationale**: Satisfies FR-002/FR-003/SC-002 with deterministic, testable
  behavior and no extra dependencies.
- **Alternatives considered**:
  - Embedding similarity dedupe: rejected (no embedding stack/dependency in
    project; overkill for MVP).
  - Store every mention and dedupe at read time: rejected (duplicates leak into
    API/list and prompt).

## Decision 4: Relevance selection heuristic (no embeddings)

- **Decision**: Select prompt facts by deterministic score: keyword/token overlap
  with current user message + subject-name match + importance + recency bonus.
  Return top `N` active facts (default 20). If no facts score above zero, fall
  back to top recent important facts (small bounded set).
- **Rationale**: Meets FR-005/SC-004 without adding vector DB or embedding
  provider. Deterministic scoring is easy to unit test.
- **Alternatives considered**:
  - Include all facts: rejected (violates "only relevant facts" and grows prompt).
  - Embeddings retrieval: rejected for MVP (new infra/provider decisions).

## Decision 5: Conversation summary as dedicated model

- **Decision**: Add `ConversationSummary` model (one active summary per
  conversation/character scope) storing compact summary text, covered message
  count/last message id, and timestamps. Summary is refreshed after an exchange
  using previous summary + newly completed messages window.
- **Rationale**: TЗ §5 requires "краткое содержание прошлых разговоров".
  A dedicated model is explicit and avoids overloading `MemoryFact` semantics.
- **Alternatives considered**:
  - Store summary as a special MemoryFact: rejected (mixes subject facts with
    conversation meta; harder to query/replace).
  - Summarize on every prompt from raw history: rejected (latency/cost; risks
    using full history).

## Decision 6: Prompt composition keeps a bounded recent window

- **Decision**: Prompt context blocks are assembled in order: (1) stable persona,
  (2) current mood, (3) memory block (relevant facts + past-conversation
  summary), (4) empty stories slot, (5) empty news slot. Conversation messages
  include a bounded recent window of completed messages (default last 10
  messages) plus the current user message; full raw history is never injected by
  default.
- **Rationale**: Satisfies FR-005/FR-006 while preserving local conversational
  coherence. "Not full raw history by default" is respected by the bounded
  window; summaries carry older context.
- **Alternatives considered**:
  - Only summary + current message: rejected (loses immediate turn coherence).
  - Full history + facts: rejected (explicitly forbidden by spec/TЗ §5).

## Decision 7: Single canonical persona source

- **Decision**: `CharacterProfile.system_prompt` is the canonical runtime persona
  source used by prompt assembly. `app/prompts/character_system.txt` remains only
  as default seed text for initial bootstrap (first creation of default profile);
  normal reply flow and prompt builder do not read the text file directly.
  `build_stub_reply_messages()` / fallback path must use the same canonical
  persona source (profile/seeded value) rather than reading the file as an
  independent runtime source.
- **Rationale**: Removes runtime duplication called out by feature 003 while
  keeping a seed asset for bootstrap/default content. Aligns with STRUCTURE.md's
  stable-traits model (persona lives in character profile layer).
- **Alternatives considered**:
  - Make text file canonical and DB a copy: rejected (DB profile is already the
    structured stable-traits layer and runtime source).
  - Delete text file entirely: possible cleanup, but keeping it as seed/default
    is low-risk; final choice should be recorded in `DECISIONS.md` during
    implementation if any ambiguity remains.
- **Implementation note**: Record the final choice in `DECISIONS.md` when
  implementing (constitution requires decisions to be recorded).

## Decision 8: Memory API shape

- **Decision**: `GET /api/memory` returns active memory facts (newest first by
  default) with subject/content metadata. `DELETE /api/memory/{fact_id}` removes
  the fact from active memory (hard delete for MVP) and returns 204. Missing fact
  returns 404.
- **Rationale**: Matches spec FR-009/FR-010 and STRUCTURE.md endpoint shape.
  Hard delete is simplest and satisfies "deleted fact is not used".
- **Alternatives considered**:
  - Soft-delete only: acceptable, but adds inactive-state complexity not needed
    by spec; can be revisited if audit/history is required.
  - Bulk delete/reset: out of scope.

## Decision 9: Failure handling and observability

- **Decision**: Extraction/summarization failures are caught per exchange; errors
  are logged without secrets or raw provider credentials; existing facts/summary
  remain unchanged. The reply path does not await or depend on success.
- **Rationale**: FR-008/FR-011/SC-003 and constitution IV.
- **Alternatives considered**:
  - Retry loops in request path: rejected (adds latency).
  - Persist failed extraction records now: unnecessary for MVP; logs are enough.

## All NEEDS CLARIFICATION resolved

No unresolved technical clarifications remain for Phase 1 design.
