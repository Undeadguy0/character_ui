"""Integration: story generation failures are non-fatal and never persist junk.

Covers feature 004 / US2 / T018:
- Generation failure or invalid JSON does not break chat reply and stores no
  broken StoryEvent rows or invented LIFE_EVENT mood journal entries.
- Consistency-check failure/invalid JSON rejects the candidate (no timeline row).
- Evaluator failure keeps a valid stored StoryEvent but records no invented
  LIFE_EVENT mood changes.

These tests exercise the real StoryService/ChatService orchestration with a test
DB and deterministic fakes (no network).
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from app.evaluator.base import EvaluationInput, EvaluationResult
from app.evaluator.fallback import SafeEmotionEvaluator, wrap_evaluator
from app.models.character import DEFAULT_CHARACTER_ID
from app.models.conversation import Conversation
from app.models.emotion_log import EmotionLog, EmotionSourceType
from app.models.message import (
    DEFAULT_CONVERSATION_ID,
    Message,
    MessageRole,
    MessageStatus,
)
from app.models.story import StoryEvent
from app.services.character_bootstrap import ensure_default_character
from app.services.chat_service import ChatService
from app.services.mood_service import MoodService
from app.services.story_service import StoryService
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tests.conftest import (
    FakeLLMClient,
    make_story_contradiction_payload,
    make_story_generation_payload,
    open_db_session,
    utc_dt,
)


class SequencedLLMClient(FakeLLMClient):
    """Fake LLM supporting stream_chat replies and sequenced generate_chat calls.

    ``generate_chat`` returns/raises items from ``generate_outcomes`` in order.
    Each outcome may be:
    - a string (returned as-is)
    - a Mapping (JSON-dumped)
    - an Exception instance (raised)
    """

    def __init__(
        self,
        chunks: Sequence[str] | None = None,
        *,
        generate_outcomes: Sequence[object] | None = None,
    ) -> None:
        super().__init__(chunks=chunks)
        self.generate_outcomes: list[object] = list(generate_outcomes or [])
        self.generate_calls: list[list[dict[str, Any]]] = []

    async def generate_chat(
        self,
        messages: Sequence[Mapping[str, Any]],
        *,
        model: str | None = None,
    ) -> str:
        del model
        recorded = [dict(item) for item in messages]
        self.generate_calls.append(recorded)
        if not self.generate_outcomes:
            # Background memory processing may call generate_chat after story
            # assertions; return a safe no-op payload so it stays fail-safe.
            joined = "\n".join(
                str(item.get("content", "")) for item in recorded
            ).lower()
            if "summary_text" in joined or "свод" in joined or "summary" in joined:
                return json.dumps({"summary_text": ""}, ensure_ascii=False)
            return json.dumps({"facts": []}, ensure_ascii=False)
        outcome = self.generate_outcomes.pop(0)
        if isinstance(outcome, BaseException):
            raise outcome
        if isinstance(outcome, str):
            return outcome
        if isinstance(outcome, Mapping):
            return json.dumps(dict(outcome), ensure_ascii=False)
        raise TypeError(f"Unsupported generate_chat outcome: {type(outcome)!r}")


def _is_story_generation_or_check_call(
    messages: Sequence[Mapping[str, Any]],
) -> bool:
    """Return True when a generate_chat call belongs to story generation/check."""
    joined = "\n".join(str(m.get("content", "")) for m in messages).lower()
    return (
        "fictional off-screen life events" in joined
        or "consistent with a character" in joined
    )


def _story_calls(llm: SequencedLLMClient) -> list[list[dict[str, Any]]]:
    """Filter generate_chat calls to story generation/consistency-check calls."""
    return [c for c in llm.generate_calls if _is_story_generation_or_check_call(c)]


class NoopEmotionEvaluator:
    """Evaluator that returns a valid neutral-ish result (no mood deltas)."""

    async def evaluate(self, input: EvaluationInput) -> EvaluationResult:
        del input
        return EvaluationResult(
            deltas={},
            confidence=0.0,
            raw={"ok": True},
            provider="test-noop",
        )


class RaisingEmotionEvaluator:
    """Evaluator that always fails unexpectedly."""

    async def evaluate(self, input: EvaluationInput) -> EvaluationResult:
        del input
        raise RuntimeError("simulated evaluator crash")


async def _ensure_default_conversation(
    session: AsyncSession,
    *,
    character_id: str = DEFAULT_CHARACTER_ID,
    conversation_id: str = DEFAULT_CONVERSATION_ID,
) -> Conversation:
    """Ensure a conversation row exists for service-level chat tests."""
    existing = await session.get(Conversation, conversation_id)
    if existing is not None:
        return existing
    conversation = Conversation(
        id=conversation_id,
        character_id=character_id,
        title="Тестовый чат",
    )
    session.add(conversation)
    await session.flush()
    return conversation


async def _seed_previous_user_message(
    session_factory: async_sessionmaker[AsyncSession],
    *,
    content: str = "Привет, как дела?",
    created_at: datetime | None = None,
    conversation_id: str = DEFAULT_CONVERSATION_ID,
) -> str:
    """Insert a completed past user message to create a meaningful gap anchor."""
    moment = created_at or (datetime.now(UTC) - timedelta(hours=2))
    async with open_db_session(session_factory) as session:
        await ensure_default_character(session)
        await _ensure_default_conversation(session, conversation_id=conversation_id)
        message = Message(
            role=MessageRole.USER,
            content=content,
            status=MessageStatus.COMPLETED,
            conversation_id=conversation_id,
            created_at=moment,
        )
        session.add(message)
        await session.commit()
        await session.refresh(message)
        return message.id


async def _count_story_events(
    session_factory: async_sessionmaker[AsyncSession],
    *,
    character_id: str = DEFAULT_CHARACTER_ID,
) -> int:
    async with open_db_session(session_factory) as session:
        result = await session.execute(
            select(StoryEvent).where(StoryEvent.character_id == character_id)
        )
        return len(list(result.scalars().all()))


async def _list_life_event_emotion_logs(
    session_factory: async_sessionmaker[AsyncSession],
    *,
    character_id: str = DEFAULT_CHARACTER_ID,
) -> list[EmotionLog]:
    async with open_db_session(session_factory) as session:
        result = await session.execute(
            select(EmotionLog).where(
                EmotionLog.character_id == character_id,
                EmotionLog.source_type == EmotionSourceType.LIFE_EVENT,
            )
        )
        return list(result.scalars().all())


def _make_chat_service(
    session: AsyncSession,
    *,
    llm: FakeLLMClient,
    safe_evaluator: SafeEmotionEvaluator,
) -> ChatService:
    mood_service = MoodService(session=session)
    story_service = StoryService(
        session=session,
        llm_client=llm,
        mood_service=mood_service,
        safe_evaluator=safe_evaluator,
    )
    return ChatService(
        session=session,
        llm_client=llm,
        mood_service=mood_service,
        safe_evaluator=safe_evaluator,
        story_service=story_service,
    )


@pytest.mark.asyncio
async def test_generation_invalid_json_does_not_break_chat_or_persist_story(
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """Invalid generation JSON is fail-safe: chat completes, no story/log rows."""
    await _seed_previous_user_message(
        session_factory,
        created_at=datetime.now(UTC) - timedelta(hours=2),
    )

    llm = SequencedLLMClient(
        chunks=["Ответ ", "после сбоя истории."],
        generate_outcomes=["{not-valid-json"],  # generation fails to parse
    )
    safe_evaluator = wrap_evaluator(NoopEmotionEvaluator())

    async with open_db_session(session_factory) as session:
        await ensure_default_character(session)
        await _ensure_default_conversation(session)
        service = _make_chat_service(session, llm=llm, safe_evaluator=safe_evaluator)

        user_message = await service.create_user_message(
            "Я вернулся",
            character_id=DEFAULT_CHARACTER_ID,
            conversation_id=DEFAULT_CONVERSATION_ID,
        )
        reply = await service.generate_reply(
            user_message.id,
            character_id=DEFAULT_CHARACTER_ID,
            conversation_id=DEFAULT_CONVERSATION_ID,
        )

    assert reply.role == MessageRole.CHARACTER
    assert reply.status == MessageStatus.COMPLETED
    assert reply.content == "Ответ после сбоя истории."
    assert reply.error is None

    assert await _count_story_events(session_factory) == 0
    assert await _list_life_event_emotion_logs(session_factory) == []

    # Only the story-generation attempt should have been made (no consistency check).
    # Memory post-processing may also use generate_chat in background; ignore it.
    assert len(_story_calls(llm)) == 1


@pytest.mark.asyncio
async def test_generation_exception_does_not_break_chat_or_persist_story(
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """Generation exception is fail-safe: chat completes, no story/log rows."""
    await _seed_previous_user_message(
        session_factory,
        created_at=datetime.now(UTC) - timedelta(hours=3),
    )

    llm = SequencedLLMClient(
        chunks=["Все в порядке."],
        generate_outcomes=[RuntimeError("simulated generation outage")],
    )
    safe_evaluator = wrap_evaluator(NoopEmotionEvaluator())

    async with open_db_session(session_factory) as session:
        await ensure_default_character(session)
        await _ensure_default_conversation(session)
        service = _make_chat_service(session, llm=llm, safe_evaluator=safe_evaluator)

        user_message = await service.create_user_message(
            "Что нового?",
            character_id=DEFAULT_CHARACTER_ID,
            conversation_id=DEFAULT_CONVERSATION_ID,
        )
        reply = await service.generate_reply(
            user_message.id,
            character_id=DEFAULT_CHARACTER_ID,
            conversation_id=DEFAULT_CONVERSATION_ID,
        )

    assert reply.status == MessageStatus.COMPLETED
    assert reply.content == "Все в порядке."
    assert reply.error is None

    assert await _count_story_events(session_factory) == 0
    assert await _list_life_event_emotion_logs(session_factory) == []


@pytest.mark.asyncio
async def test_consistency_check_invalid_json_rejects_candidate_no_timeline_row(
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """Valid generation but invalid consistency-check JSON must not persist event."""
    await _seed_previous_user_message(
        session_factory,
        created_at=datetime.now(UTC) - timedelta(hours=2),
    )

    generation_payload = make_story_generation_payload(
        event_overrides={
            "happened_at": (datetime.now(UTC) - timedelta(minutes=30)).isoformat(),
            "title": "Прогулка у моря",
            "content": "Вышла прогуляться к морю и подышать воздухом.",
        }
    )
    llm = SequencedLLMClient(
        chunks=["Я тут."],
        generate_outcomes=[
            generation_payload,  # generation OK
            "{broken-json",  # consistency check invalid JSON => reject
        ],
    )
    safe_evaluator = wrap_evaluator(NoopEmotionEvaluator())

    async with open_db_session(session_factory) as session:
        await ensure_default_character(session)
        await _ensure_default_conversation(session)
        service = _make_chat_service(session, llm=llm, safe_evaluator=safe_evaluator)

        user_message = await service.create_user_message(
            "Я снова здесь",
            character_id=DEFAULT_CHARACTER_ID,
            conversation_id=DEFAULT_CONVERSATION_ID,
        )
        reply = await service.generate_reply(
            user_message.id,
            character_id=DEFAULT_CHARACTER_ID,
            conversation_id=DEFAULT_CONVERSATION_ID,
        )

    # Chat must continue normally.
    assert reply.status == MessageStatus.COMPLETED
    assert reply.content == "Я тут."
    assert reply.error is None

    # Candidate rejected by fail-safe consistency check => no broken timeline row.
    assert await _count_story_events(session_factory) == 0
    assert await _list_life_event_emotion_logs(session_factory) == []
    assert len(_story_calls(llm)) == 2


@pytest.mark.asyncio
async def test_consistency_check_exception_rejects_candidate_no_timeline_row(
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """Consistency-check exception rejects candidate; no broken event is stored."""
    await _seed_previous_user_message(
        session_factory,
        created_at=datetime.now(UTC) - timedelta(hours=2),
    )

    generation_payload = make_story_generation_payload(
        event_overrides={
            "happened_at": (datetime.now(UTC) - timedelta(minutes=45)).isoformat(),
            "title": "Чай на кухне",
            "content": "Сделала чай и немного отдохнула.",
        }
    )
    llm = SequencedLLMClient(
        chunks=["Продолжаем общение."],
        generate_outcomes=[
            generation_payload,
            RuntimeError("consistency checker unavailable"),
        ],
    )
    safe_evaluator = wrap_evaluator(NoopEmotionEvaluator())

    async with open_db_session(session_factory) as session:
        await ensure_default_character(session)
        await _ensure_default_conversation(session)
        service = _make_chat_service(session, llm=llm, safe_evaluator=safe_evaluator)

        user_message = await service.create_user_message(
            "Привет",
            character_id=DEFAULT_CHARACTER_ID,
            conversation_id=DEFAULT_CONVERSATION_ID,
        )
        reply = await service.generate_reply(
            user_message.id,
            character_id=DEFAULT_CHARACTER_ID,
            conversation_id=DEFAULT_CONVERSATION_ID,
        )

    assert reply.status == MessageStatus.COMPLETED
    assert reply.content == "Продолжаем общение."
    assert await _count_story_events(session_factory) == 0
    assert await _list_life_event_emotion_logs(session_factory) == []


@pytest.mark.asyncio
async def test_evaluator_failure_keeps_valid_story_without_invented_mood_change(
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """Valid story is stored, but evaluator failure must not invent mood changes."""
    await _seed_previous_user_message(
        session_factory,
        created_at=utc_dt(2026, 12, 10, 8, 0, 0),
    )

    generation_payload = make_story_generation_payload(
        event_overrides={
            "happened_at": "2026-12-10T09:00:00Z",
            "title": "Утренний кофе",
            "content": "Сходила за кофе и подумала о планах на день.",
            "mood_hint": "calm_positive",
        }
    )
    consistency_payload = make_story_contradiction_payload(
        is_consistent=True,
        safe_to_store=True,
        needs_explanation=False,
    )
    llm = SequencedLLMClient(
        chunks=["ok"],
        generate_outcomes=[generation_payload, consistency_payload],
    )
    # Evaluator fails => SafeEmotionEvaluator returns failed outcome, no journal.
    safe_evaluator = wrap_evaluator(RaisingEmotionEvaluator())

    async with open_db_session(session_factory) as session:
        await ensure_default_character(session)
        mood_service = MoodService(session=session)
        story_service = StoryService(
            session=session,
            llm_client=llm,
            mood_service=mood_service,
            safe_evaluator=safe_evaluator,
        )

        result = await story_service.generate_for_gap(
            character_id=DEFAULT_CHARACTER_ID,
            conversation_id=DEFAULT_CONVERSATION_ID,
            now=utc_dt(2026, 12, 10, 10, 0, 0),
            exclude_message_id=None,
        )

    # Generation/check succeeded and event was stored.
    assert result.skipped_reason is None
    assert result.created == 1
    assert len(result.items) == 1
    assert result.items[0].title == "Утренний кофе"

    async with open_db_session(session_factory) as session:
        rows = list(
            (
                await session.execute(
                    select(StoryEvent).where(
                        StoryEvent.character_id == DEFAULT_CHARACTER_ID
                    )
                )
            )
            .scalars()
            .all()
        )
        assert len(rows) == 1
        assert rows[0].content == "Сходила за кофе и подумала о планах на день."
        assert rows[0].is_fiction is True

    # No invented LIFE_EVENT mood changes.
    life_event_logs = await _list_life_event_emotion_logs(session_factory)
    assert life_event_logs == []
