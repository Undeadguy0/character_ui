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
- Source priority MUST follow this order: исходное ТЗ > `STRUCTURE.md` > `design/`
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
  `uv run mypy app` passes; the verification scenario from the original task specification, section 11 is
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
  section 12 of the original task specification, while remaining free of secrets.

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
  preserve the three-layer character model defined by the original task specification (stable traits,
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

- Read before acting: `STRUCTURE.md`, `DECISIONS.md`, `AGENTS.md`; for
  UI work also read `design/README.md`, `design/STYLEGUIDE.md`,
  `design/tokens.css`, and relevant files in `design/mockups/`.
- Before creating new structure, follow `STRUCTURE.md`; if a deviation is needed,
  record it in `DECISIONS.md`.
- Backend work runs from `backend/` (`uv sync`, `uv run uvicorn app.main:app
  --reload`, `uv run pytest`, `uv run ruff check .`, `uv run ruff format .`,
  `uv run mypy app`). Frontend work runs from `frontend/` (`npm install`,
  `npm run dev`, `npm run build`).
- Every completed task MUST leave tests/lint/types in a passing state and MUST
  keep the original task specification section 11 scenario intact.
- When a contradiction or material ambiguity is found, stop and ask the user,
  then record the resolution in `DECISIONS.md` before relying on it.

## Governance

- This constitution supersedes local habits and ad-hoc agent instructions for
  repository process. `STRUCTURE.md`, `design/`, and `AGENTS.md`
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
  `DECISIONS.md`; functional requirements come from the original task specification and are refined in `specs/`.

**Version**: 1.0.0 | **Ratified**: 2026-12-08 | **Last Amended**: 2026-12-08
