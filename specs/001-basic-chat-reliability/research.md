# Research: Basic Chat and Delivery Reliability

## Decision 1: Python runtime version

- **Decision**: Target Python 3.14 as declared in `AGENTS.md`, but treat the
  version as **pending confirmation** per `DECISIONS.md` #1 before dependency
  lock-in.
- **Rationale**: The constitution and `AGENTS.md` declare Python 3.14. The only
  recorded risk is dependency compatibility. Locking dependencies (`uv.lock`) is
  the point where the version becomes binding.
- **Alternatives considered**:
  - **Python 3.12/3.13 now**: safer ecosystem compatibility, but contradicts the
    declared stack without a recorded decision.
  - **Guess and lock now**: rejected by Constitution Principle I (no guessing).

**Action**: confirm Python version before the first `uv lock`/dependency freeze;
record the result in `DECISIONS.md`.

## Decision 2: Streaming delivery for gradual replies

- **Decision**: Use server-to-client event streaming for character replies, with
  explicit event types for reply start/chunk/completion/failure.
- **Rationale**: The spec requires gradual reply display and a typing indicator.
  The constitution/stack mandates SSE via `EventSource` for the web UI. SSE fits
  one-way token/chunk streaming over HTTP and is simple to retry on the client.
- **Alternatives considered**:
  - **WebSocket**: bidirectional, but unnecessary for this feature and adds
    connection/state complexity.
  - **Long polling**: simpler fallback, but poor fit for progressive text.

## Decision 3: Persist-before-generate message durability

- **Decision**: Persist the user message as a committed record before any reply
  generation call. Create a reply attempt record in `pending` state before
  streaming starts; transition to `completed` or `failed` atomically at the end.
- **Rationale**: Satisfies FR-003/FR-007/SC-001. A committed user-message row is
  the source of truth that survives model/network/server failures.
- **Alternatives considered**:
  - **Persist after successful generation**: rejected; loses the user message on
    failure.
  - **Client-only optimistic state**: rejected; lost on reload/restart.

## Decision 4: Retry identity and duplicate prevention

- **Decision**: Retry targets a specific user message (by message id) and creates
  a new reply attempt for that same message; it MUST NOT create a new user
  message. The UI disables send/retry while an attempt is in flight.
- **Rationale**: Directly satisfies FR-010/FR-011/FR-014/SC-002. Message-id-based
  retry makes the operation idempotent with respect to user-message creation.
- **Alternatives considered**:
  - **Retry by resubmitting message text**: rejected; risks duplicate user
    messages.
  - **Client-generated dedupe key only**: useful as defense-in-depth, but server
    message identity is still required.

## Decision 5: Interrupted in-progress reply recovery on reopen

- **Decision**: On chat load, if the latest conversation state shows a user
  message whose latest reply attempt is `pending` (interrupted by reload/restart),
  the server/client flow automatically starts a new generation attempt for that
  same message. If automatic restart fails, the UI shows failed state + Retry.
- **Rationale**: Satisfies clarification Q2 and FR-018/SC-007. A `pending`
  attempt that is no longer actively streaming is treated as interrupted.
- **Alternatives considered**:
  - **Mark interrupted as failed and require manual Retry**: simpler, but
    conflicts with accepted clarification.
  - **Background worker resume**: unnecessary for single-conversation MVP.

## Decision 6: Partial output handling on failure

- **Decision**: The client may buffer/display chunks during streaming, but on a
  failure event/disconnect it MUST discard the partial reply text and render only
  the error state plus Retry. Successful retry/completion replaces the failed
  attempt outcome.
- **Rationale**: Satisfies clarification Q1 and FR-017. Prevents mixed/partial
  replies from being mistaken for final answers.
- **Alternatives considered**:
  - **Keep partial visible**: rejected by clarification.
  - **Persist partial chunks as final text**: rejected; creates incoherent final
    messages.

## Decision 7: Stub persona

- **Decision**: Use a fixed, local character instruction (stub persona) in the
  reply-generation service. No mood/memory/story/news inputs.
- **Rationale**: FR-015 and feature scope explicitly defer those systems.
- **Alternatives considered**:
  - **Hardcoded canned replies**: simpler but would not validate real generation
    flow.
  - **Full persona model now**: out of scope.

## Decision 8: API/error contract style

- **Decision**: Use JSON for normal API responses and explicit SSE event payloads
  for streaming. Errors returned to UI include a stable machine-readable code and
  a user-safe message; no secrets/provider internals.
- **Rationale**: Supports testable UI states (FR-009/FR-010) and Constitution
  Principle IV (no secret leakage).
- **Alternatives considered**:
  - **Plain-text errors**: insufficient for deterministic UI handling.
  - **Leaking provider error bodies**: rejected for security/UX.
