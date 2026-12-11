# Quickstart / Validation: Feature 008

## Prerequisites

- Python 3.14 + uv
- Node/npm for frontend
- `.env` configured (no secrets committed)
- Existing SQLite DB may already contain default data (Mira/default conversation/messages)

## 1. Migrate DB (Alembic)

From `backend/`:

```bash
uv sync
uv run alembic upgrade head
```

Expected:
- migration applies cleanly on clean DB and on existing pre-008 DB;
- existing `default` character data is preserved;
- migrated conversation `default` exists for migrated messages.

## 2. Run backend

From `backend/`:

```bash
uv run uvicorn app.main:app --reload
```

Expected: app starts without recreating deleted characters.

## 3. Run frontend

From `frontend/`:

```bash
npm install
npm run dev
```

## 4. Validation scenarios

### A. Create two characters and chats
1. Open Characters screen.
2. Create character A (name + bio/lore/city/country/friends).
3. Create character B with different data.
4. Create/open a chat for A and a chat for B.

Expected:
- both characters appear in list;
- each character has its own chats;
- messages do not mix across chats/characters.

### B. Persona meta reaches prompt
1. In character A chat ask: “Как тебя зовут?”
2. Ask about city/friends/lore.

Expected:
- answer uses character A name and stored facts;
- if a field is missing, answer says it does not know (no contradiction).

(Automated check: integration test inspects prompt/messages passed to fake LLM and asserts meta block contains name/bio/lore.)

### C. Memory shared per character, isolated across characters
1. In character A chat tell a fact about yourself.
2. Start a new chat for character A and ask about that fact.
3. Ask in character B chat.

Expected:
- A remembers in new chat (character-scope memory);
- B does not receive A’s memory.

### D. Lore suggestion confirm flow
1. Trigger “Предложить правки” for a character.
2. Verify suggestion appears as pending.
3. Accept suggestion.

Expected:
- profile updated only after accept;
- audit fields/status recorded;
- reject path leaves profile unchanged.

### E. Delete last character (zero state)
1. Delete all characters (confirm in UI).

Expected:
- deletion succeeds;
- UI shows empty state “Создать персонажа”;
- no automatic recreation of Mira/default;
- reload does not recreate deleted character.

### F. Existing TZ §11 smoke (regression)
- memory fact persists across sessions;
- mood change/journal visible;
- story remains fictional and separated from news;
- real news has source link;
- style feedback/reset works.

## 5. Automated checks

From `backend/`:

```bash
uv run pytest
uv run ruff check .
uv run ruff format .
uv run mypy app
```

From `frontend/` (if UI touched):

```bash
npm run test
npm run build
```

## Artifacts

- Plan: `specs/008-multi-character-and-conversations/plan.md`
- Research: `specs/008-multi-character-and-conversations/research.md`
- Data model: `specs/008-multi-character-and-conversations/data-model.md`
- Contracts: `specs/008-multi-character-and-conversations/contracts/`
