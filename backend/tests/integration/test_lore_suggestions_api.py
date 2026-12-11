"""Integration: lore suggestion API (Feature 009 / US3 / T023).

Covers ``specs/009-finish-multi-character/contracts/lore-suggestions-api.md``:

- ``POST /api/characters/{character_id}/lore-suggestions`` creates a pending
  suggestion only on explicit request.
- ``GET`` lists suggestions newest-first and supports ``status`` filtering.
- ``POST .../{suggestion_id}/accept`` applies whitelisted fields transactionally
  and audits current/proposed values.
- ``POST .../{suggestion_id}/reject`` does not mutate the profile.
- Failure/no-op generation returns a clear error and creates no row.
- A missing character returns 404.
"""

from __future__ import annotations

from typing import Any

import pytest
from app.models.character import CharacterProfile
from app.models.lore_suggestion import LoreSuggestion, LoreSuggestionStatus
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tests.conftest import FakeLLMClient


async def _create_character(
    client: AsyncClient, *, name: str = "Мира"
) -> dict[str, Any]:
    """Create a character via the public API and return its payload."""
    response = await client.post(
        "/api/characters",
        json={
            "name": name,
            "backstory": "Живёт у моря.",
            "lore": "Любит шторм.",
            "city": "Калининград",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["character"]


async def _suggestion_count(
    session_factory: async_sessionmaker[AsyncSession],
) -> int:
    """Count persisted lore suggestion rows."""
    async with session_factory() as session:
        result = await session.execute(select(LoreSuggestion))
        return len(list(result.scalars().all()))


async def test_generate_creates_pending_suggestion(
    client: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """Explicit POST creates one pending suggestion for the character."""
    character = await _create_character(client)

    response = await client.post(
        f"/api/characters/{character['id']}/lore-suggestions",
        json={"focus": "добавь деталь о работе"},
    )

    assert response.status_code == 201, response.text
    suggestion = response.json()["suggestion"]
    assert suggestion["character_id"] == character["id"]
    assert suggestion["status"] == "pending"
    assert suggestion["proposed_fields"]["lore"] == "Новая деталь лора."
    assert suggestion["reason"] == "Тестовая правка лора."
    assert suggestion["decided_at"] is None
    assert suggestion["current_fields"]["lore"] == "Любит шторм."
    assert await _suggestion_count(session_factory) == 1


async def test_generation_uses_llm_with_character_context(
    client: AsyncClient,
    fake_llm: FakeLLMClient,
) -> None:
    """The generation prompt carries the character's profile to the model."""
    character = await _create_character(client)

    response = await client.post(
        f"/api/characters/{character['id']}/lore-suggestions", json={}
    )
    assert response.status_code == 201, response.text
    assert fake_llm.generate_calls, "LLM was not called for lore generation"
    prompt = " ".join(
        str(item.get("content", "")) for item in fake_llm.generate_calls[0]
    )
    assert "Мира" in prompt
    assert "Любит шторм." in prompt


async def test_list_is_newest_first_and_filters_by_status(
    client: AsyncClient,
) -> None:
    """GET returns newest-first items and honours the status filter."""
    character = await _create_character(client)
    base_url = f"/api/characters/{character['id']}/lore-suggestions"

    first = (await client.post(base_url, json={})).json()["suggestion"]
    second = (await client.post(base_url, json={})).json()["suggestion"]

    listed = await client.get(base_url)
    assert listed.status_code == 200
    ids = [item["id"] for item in listed.json()["items"]]
    assert ids == [second["id"], first["id"]]

    accept = await client.post(f"{base_url}/{second['id']}/accept")
    assert accept.status_code == 200

    only_pending = await client.get(f"{base_url}?status=pending")
    pending_ids = [item["id"] for item in only_pending.json()["items"]]
    assert pending_ids == [first["id"]]

    only_accepted = await client.get(f"{base_url}?status=accepted")
    accepted_ids = [item["id"] for item in only_accepted.json()["items"]]
    assert accepted_ids == [second["id"]]


async def test_accept_applies_fields_and_audits(
    client: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """Accept applies whitelisted fields and records the audit snapshot."""
    character = await _create_character(client)
    base_url = f"/api/characters/{character['id']}/lore-suggestions"

    created = (await client.post(base_url, json={})).json()["suggestion"]
    response = await client.post(f"{base_url}/{created['id']}/accept")

    assert response.status_code == 200, response.text
    payload = response.json()
    suggestion = payload["suggestion"]
    assert suggestion["status"] == "accepted"
    assert suggestion["decided_at"] is not None
    assert suggestion["current_fields"]["lore"] == "Любит шторм."
    assert payload["character"]["lore"] == "Новая деталь лора."

    async with session_factory() as session:
        stored = await session.get(LoreSuggestion, created["id"])
        assert stored is not None
        character_row = await session.get(CharacterProfile, character["id"])
        assert character_row is not None
        assert character_row.lore == "Новая деталь лора."


async def test_reject_does_not_mutate_profile(
    client: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """Reject marks the suggestion rejected and leaves lore untouched."""
    character = await _create_character(client)
    base_url = f"/api/characters/{character['id']}/lore-suggestions"

    created = (await client.post(base_url, json={})).json()["suggestion"]
    response = await client.post(f"{base_url}/{created['id']}/reject")

    assert response.status_code == 200, response.text
    assert response.json()["suggestion"]["status"] == "rejected"

    fetched = await client.get(f"/api/characters/{character['id']}")
    assert fetched.json()["character"]["lore"] == "Любит шторм."

    async with session_factory() as session:
        stored = await session.get(LoreSuggestion, created["id"])
        assert stored is not None
        assert stored.status is LoreSuggestionStatus.REJECTED


async def test_generation_failure_creates_no_row(
    client: AsyncClient,
    fake_llm: FakeLLMClient,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """An LLM failure yields a clear error and no persisted suggestion."""
    character = await _create_character(client)
    base_url = f"/api/characters/{character['id']}/lore-suggestions"

    fake_llm.generate_error = RuntimeError("model down")
    response = await client.post(base_url, json={})

    assert response.status_code == 422, response.text
    assert response.json()["error"]["code"] == "generation_failed"
    assert await _suggestion_count(session_factory) == 0


async def test_no_meaningful_changes_returns_no_suggestions(
    client: AsyncClient,
    fake_llm: FakeLLMClient,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """An unchanged proposal is reported as ``no_suggestions`` and not stored."""
    character = await _create_character(client)
    base_url = f"/api/characters/{character['id']}/lore-suggestions"

    fake_llm.generate_response = '{"proposed_fields": {"lore": "Любит шторм."}}'
    response = await client.post(base_url, json={})

    assert response.status_code == 422, response.text
    assert response.json()["error"]["code"] == "no_suggestions"
    assert await _suggestion_count(session_factory) == 0


async def test_unknown_character_returns_404(client: AsyncClient) -> None:
    """A missing character returns 404 for create/list/accept/reject."""
    missing = "00000000-0000-0000-0000-000000000000"
    base_url = f"/api/characters/{missing}/lore-suggestions"

    assert (await client.post(base_url, json={})).status_code == 404
    assert (await client.get(base_url)).status_code == 404
    assert (await client.post(f"{base_url}/any/accept")).status_code == 404
    assert (await client.post(f"{base_url}/any/reject")).status_code == 404


async def test_accept_reject_unknown_suggestion_returns_404(
    client: AsyncClient,
) -> None:
    """Unknown suggestion ids are reported as not found for the character."""
    character = await _create_character(client)
    base_url = f"/api/characters/{character['id']}/lore-suggestions"

    accept = await client.post(f"{base_url}/missing-suggestion/accept")
    assert accept.status_code == 404
    assert accept.json()["error"]["code"] == "lore_suggestion_not_found"

    reject = await client.post(f"{base_url}/missing-suggestion/reject")
    assert reject.status_code == 404


async def test_decided_suggestion_cannot_transition_again(
    client: AsyncClient,
) -> None:
    """An already-decided suggestion returns 409 on a second decision."""
    character = await _create_character(client)
    base_url = f"/api/characters/{character['id']}/lore-suggestions"

    created = (await client.post(base_url, json={})).json()["suggestion"]
    accept = await client.post(f"{base_url}/{created['id']}/accept")
    assert accept.status_code == 200

    again = await client.post(f"{base_url}/{created['id']}/reject")
    assert again.status_code == 409
    assert again.json()["error"]["code"] == "lore_suggestion_not_pending"


@pytest.mark.parametrize("decision", ["accept", "reject"])
async def test_suggestion_is_scoped_to_character(
    client: AsyncClient,
    decision: str,
) -> None:
    """A suggestion cannot be decided through another character's scope."""
    character_a = await _create_character(client, name="Алиса")
    character_b = await _create_character(client, name="Боб")

    created = (
        await client.post(
            f"/api/characters/{character_a['id']}/lore-suggestions", json={}
        )
    ).json()["suggestion"]

    response = await client.post(
        f"/api/characters/{character_b['id']}/lore-suggestions/"
        f"{created['id']}/{decision}"
    )
    assert response.status_code == 404
