"""Unit: lore suggestion service (Feature 009 / US3 / T024).

Covers whitelist enforcement, no direct apply, status transitions, and the
no-row guarantee when generation fails or produces no meaningful changes.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from typing import Any

import pytest
from app.models.character import CharacterProfile
from app.models.character_friend import CharacterFriend
from app.models.lore_suggestion import LoreSuggestion, LoreSuggestionStatus
from app.services.character_service import CharacterService
from app.services.lore_suggestion_service import (
    LoreSuggestionGenerationError,
    LoreSuggestionNotFoundError,
    LoreSuggestionService,
    LoreSuggestionStateError,
)
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from tests.conftest import FakeLLMClient


async def _make_character(
    session: AsyncSession,
    *,
    name: str = "Мира",
    lore: str | None = "Любит шторм.",
) -> CharacterProfile:
    """Persist a character for service-level tests."""
    character = await CharacterService(session=session).create_character(
        name=name,
        backstory="Живёт у моря.",
        lore=lore,
        city="Калининград",
    )
    await session.commit()
    await session.refresh(character)
    return character


async def _count_suggestions(session: AsyncSession) -> int:
    """Count persisted lore suggestions."""
    result = await session.execute(select(LoreSuggestion))
    return len(list(result.scalars().all()))


class _StubLLM:
    """Minimal generate_chat double returning a fixed raw response."""

    def __init__(
        self,
        response: str | None = None,
        *,
        error: BaseException | None = None,
    ) -> None:
        self.response = response
        self.error = error
        self.calls: list[list[Mapping[str, Any]]] = []

    async def generate_chat(
        self,
        messages: Sequence[Mapping[str, Any]],
        *,
        model: str | None = None,
    ) -> str:
        del model
        self.calls.append([dict(item) for item in messages])
        if self.error is not None:
            raise self.error
        return self.response or '{"proposed_fields": {"lore": "Новый лор."}}'


def _proposal_response(fields: dict[str, Any], reason: str | None = None) -> str:
    """Build a JSON proposal payload string."""
    payload: dict[str, Any] = {"proposed_fields": fields}
    if reason is not None:
        payload["reason"] = reason
    return json.dumps(payload, ensure_ascii=False)


@pytest.mark.asyncio
async def test_generate_ignores_non_whitelisted_fields(
    db_session: AsyncSession,
) -> None:
    """Unknown fields from the model are dropped; whitelisted ones are kept."""
    character = await _make_character(db_session)
    llm = _StubLLM(
        _proposal_response(
            {"lore": "Новый лор.", "favourite_food": "пирог"},
            reason="Обновление лора",
        )
    )
    service = LoreSuggestionService(session=db_session, llm_client=llm)

    suggestion = await service.generate_suggestion(character_id=character.id)

    assert suggestion.status is LoreSuggestionStatus.PENDING
    assert suggestion.proposed_fields == {"lore": "Новый лор."}
    assert suggestion.reason == "Обновление лора"
    # Character canon is untouched until an explicit accept.
    assert character.lore == "Любит шторм."


@pytest.mark.asyncio
async def test_generate_skips_unchanged_values(
    db_session: AsyncSession,
) -> None:
    """A proposal equal to the current profile is a no-op with no row."""
    character = await _make_character(db_session)
    service = LoreSuggestionService(
        session=db_session,
        llm_client=_StubLLM(_proposal_response({"lore": "Любит шторм."})),
    )

    with pytest.raises(LoreSuggestionGenerationError) as exc_info:
        await service.generate_suggestion(character_id=character.id)

    assert exc_info.value.code == "no_suggestions"
    assert await _count_suggestions(db_session) == 0


@pytest.mark.asyncio
async def test_generate_without_llm_creates_no_row(
    db_session: AsyncSession,
) -> None:
    """No LLM client means a clear failure and no persisted suggestion."""
    character = await _make_character(db_session)
    service = LoreSuggestionService(session=db_session, llm_client=None)

    with pytest.raises(LoreSuggestionGenerationError) as exc_info:
        await service.generate_suggestion(character_id=character.id)

    assert exc_info.value.code == "generation_failed"
    assert await _count_suggestions(db_session) == 0


@pytest.mark.asyncio
async def test_generate_llm_error_creates_no_row(db_session: AsyncSession) -> None:
    """An LLM error maps to generation failure without a row."""
    character = await _make_character(db_session)
    service = LoreSuggestionService(
        session=db_session, llm_client=_StubLLM(error=RuntimeError("down"))
    )

    with pytest.raises(LoreSuggestionGenerationError) as exc_info:
        await service.generate_suggestion(character_id=character.id)

    assert exc_info.value.code == "generation_failed"
    assert await _count_suggestions(db_session) == 0


@pytest.mark.asyncio
async def test_generate_invalid_payload_creates_no_row(
    db_session: AsyncSession,
) -> None:
    """Malformed model output is reported as a generation failure."""
    character = await _make_character(db_session)
    service = LoreSuggestionService(
        session=db_session, llm_client=_StubLLM("not json at all")
    )

    with pytest.raises(LoreSuggestionGenerationError) as exc_info:
        await service.generate_suggestion(character_id=character.id)

    assert exc_info.value.code == "generation_failed"
    assert await _count_suggestions(db_session) == 0


@pytest.mark.asyncio
async def test_generate_empty_name_is_rejected(db_session: AsyncSession) -> None:
    """A blank required name is an invalid proposal, not a silent apply."""
    character = await _make_character(db_session)
    service = LoreSuggestionService(
        session=db_session, llm_client=_StubLLM(_proposal_response({"name": "   "}))
    )

    with pytest.raises(LoreSuggestionGenerationError) as exc_info:
        await service.generate_suggestion(character_id=character.id)

    assert exc_info.value.code == "generation_failed"
    assert await _count_suggestions(db_session) == 0


@pytest.mark.asyncio
async def test_accept_applies_and_keeps_audit_snapshot(
    db_session: AsyncSession,
) -> None:
    """Accept applies fields, records the snapshot, and marks accepted."""
    character = await _make_character(db_session)
    service = LoreSuggestionService(
        session=db_session,
        llm_client=_StubLLM(_proposal_response({"lore": "Новый лор."})),
    )
    suggestion = await service.generate_suggestion(character_id=character.id)

    accepted, updated = await service.accept_suggestion(
        character_id=character.id, suggestion_id=suggestion.id
    )

    assert accepted.status is LoreSuggestionStatus.ACCEPTED
    assert accepted.decided_at is not None
    assert accepted.current_fields == {"lore": "Любит шторм."}
    assert accepted.proposed_fields == {"lore": "Новый лор."}
    assert updated.lore == "Новый лор."


@pytest.mark.asyncio
async def test_reject_keeps_character_unchanged(db_session: AsyncSession) -> None:
    """Reject only marks the suggestion; canon stays intact."""
    character = await _make_character(db_session)
    service = LoreSuggestionService(
        session=db_session,
        llm_client=_StubLLM(_proposal_response({"backstory": "Новая история."})),
    )
    suggestion = await service.generate_suggestion(character_id=character.id)

    rejected = await service.reject_suggestion(
        character_id=character.id, suggestion_id=suggestion.id
    )

    assert rejected.status is LoreSuggestionStatus.REJECTED
    assert rejected.decided_at is not None
    await db_session.refresh(character)
    assert character.backstory == "Живёт у моря."


@pytest.mark.asyncio
async def test_double_decision_raises_state_error(db_session: AsyncSession) -> None:
    """A decided suggestion cannot be accepted or rejected again."""
    character = await _make_character(db_session)
    service = LoreSuggestionService(
        session=db_session,
        llm_client=_StubLLM(_proposal_response({"lore": "Новый лор."})),
    )
    suggestion = await service.generate_suggestion(character_id=character.id)
    await service.accept_suggestion(
        character_id=character.id, suggestion_id=suggestion.id
    )

    with pytest.raises(LoreSuggestionStateError):
        await service.reject_suggestion(
            character_id=character.id, suggestion_id=suggestion.id
        )


@pytest.mark.asyncio
async def test_unknown_suggestion_raises_not_found(db_session: AsyncSession) -> None:
    """Unknown suggestion ids raise ``LoreSuggestionNotFoundError``."""
    character = await _make_character(db_session)
    service = LoreSuggestionService(session=db_session, llm_client=_StubLLM())

    with pytest.raises(LoreSuggestionNotFoundError):
        await service.accept_suggestion(
            character_id=character.id, suggestion_id="missing"
        )


@pytest.mark.asyncio
async def test_suggestion_of_other_character_is_not_found(
    db_session: AsyncSession,
) -> None:
    """Suggestions are scoped: another character's suggestion is not found."""
    owner = await _make_character(db_session, name="Алиса")
    other = await _make_character(db_session, name="Боб", lore="Свой лор.")
    service = LoreSuggestionService(
        session=db_session,
        llm_client=_StubLLM(_proposal_response({"lore": "Лор Алисы."})),
    )
    suggestion = await service.generate_suggestion(character_id=owner.id)

    with pytest.raises(LoreSuggestionNotFoundError):
        await service.accept_suggestion(
            character_id=other.id, suggestion_id=suggestion.id
        )


@pytest.mark.asyncio
async def test_prompt_includes_character_and_friends(
    db_session: AsyncSession,
) -> None:
    """Generation prompt carries the character profile and known friends."""
    character = await _make_character(db_session)
    db_session.add(
        CharacterFriend(character_id=character.id, name="Алексей", relationship="друг")
    )
    await db_session.commit()
    llm = _StubLLM(_proposal_response({"lore": "Новый лор."}))
    service = LoreSuggestionService(session=db_session, llm_client=llm)

    await service.generate_suggestion(character_id=character.id)

    assert llm.calls, "the LLM should receive a generation prompt"
    prompt = " ".join(str(item.get("content", "")) for item in llm.calls[0])
    assert "Мира" in prompt
    assert "Алексей" in prompt


@pytest.mark.asyncio
async def test_conftest_fake_llm_supports_generate_chat() -> None:
    """FakeLLMClient exposes the non-streaming surface used by lore service."""
    fake = FakeLLMClient(generate_response='{"proposed_fields": {}}')
    result = await fake.generate_chat([{"role": "user", "content": "x"}])
    assert result == '{"proposed_fields": {}}'
    assert fake.generate_calls
