"""Unit tests for StoryService gap generation and disclosure rules (feature 004).

Covers task-specified cases:
- T023: gap threshold, no-previous-interaction no-op, idempotent same-gap,
  bounded gap event creation.
- T024: contradiction rejection vs explained-contradiction acceptance and
  grounding inputs passed to checker/generation.
- T025: trust/interest disclosure selection (is_intimate filtering, initiative
  instruction mode).
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from app.models.character import DEFAULT_CHARACTER_ID, CharacterProfile
from app.models.memory import MemoryFact, MemorySubjectType
from app.models.message import (
    DEFAULT_CONVERSATION_ID,
    Message,
    MessageRole,
    MessageStatus,
)
from app.models.mood import MoodState
from app.models.story import StoryEvent
from app.services.story_service import (
    DEFAULT_MEANINGFUL_GAP_MINUTES,
    StoryService,
)
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from tests.conftest import (
    make_story_contradiction_payload,
    make_story_generation_payload,
    utc_dt,
)


@dataclass
class _FakeEvalOutcome:
    failed: bool = True
    result: Any = None
    reason_code: str | None = "test_eval_unavailable"


class FakeSafeEvaluator:
    """Evaluator double; defaults to fail-safe (no mood change)."""

    def __init__(self, *, outcome: _FakeEvalOutcome | None = None) -> None:
        self.outcome = outcome or _FakeEvalOutcome()
        self.inputs: list[Any] = []

    async def evaluate(self, evaluation_input: Any) -> _FakeEvalOutcome:
        self.inputs.append(evaluation_input)
        return self.outcome


class FakeMoodService:
    """Mood service double used by story generation mood-impact hook."""

    def __init__(self, state: MoodState | None = None) -> None:
        self.state = state
        self.get_calls: list[dict[str, Any]] = []
        self.record_calls: list[dict[str, Any]] = []

    async def get_or_create_state(
        self,
        character_id: str,
        now: datetime | None = None,
    ) -> MoodState:
        self.get_calls.append({"character_id": character_id, "now": now})
        if self.state is None:
            raise RuntimeError("mood state unavailable")
        return self.state

    async def record_evaluation(self, **kwargs: Any) -> None:
        self.record_calls.append(kwargs)


class FakeGenerateChatLLM:
    """LLM double for StoryService.generate_chat (non-streaming)."""

    def __init__(self, responses: list[str] | None = None) -> None:
        self._responses = list(responses or [])
        self.calls: list[dict[str, Any]] = []

    async def generate_chat(
        self,
        messages: list[dict[str, Any]],
        *,
        model: str | None = None,
    ) -> str:
        self.calls.append(
            {
                "messages": [dict(m) for m in messages],
                "model": model,
            }
        )
        if not self._responses:
            raise AssertionError("FakeGenerateChatLLM has no queued responses")
        return self._responses.pop(0)


def make_profile(
    *,
    character_id: str = DEFAULT_CHARACTER_ID,
    name: str = "Мира",
    system_prompt: str = "Ты Мира из Калининграда. Тёплая и любопытная.",
) -> CharacterProfile:
    """Create a CharacterProfile with deterministic emotion defaults."""
    return CharacterProfile(
        id=character_id,
        name=name,
        system_prompt=system_prompt,
        baseline_joy=0.5,
        baseline_anger=0.1,
        baseline_sadness=0.2,
        baseline_fear=0.1,
        baseline_interest=0.6,
        baseline_trust=0.5,
        sensitivity_joy=1.0,
        sensitivity_anger=1.0,
        sensitivity_sadness=1.0,
        sensitivity_fear=1.0,
        sensitivity_interest=1.0,
        sensitivity_trust=1.0,
        decay_half_life_joy_hours=24.0,
        decay_half_life_anger_hours=24.0,
        decay_half_life_sadness_hours=24.0,
        decay_half_life_fear_hours=24.0,
        decay_half_life_interest_hours=24.0,
        decay_half_life_trust_hours=24.0,
    )


def make_mood_state(
    *,
    character_id: str = DEFAULT_CHARACTER_ID,
    joy: float = 0.5,
    anger: float = 0.1,
    sadness: float = 0.2,
    fear: float = 0.1,
    interest: float = 0.5,
    trust: float = 0.5,
    updated_at: datetime | None = None,
) -> MoodState:
    return MoodState(
        character_id=character_id,
        joy=joy,
        anger=anger,
        sadness=sadness,
        fear=fear,
        interest=interest,
        trust=trust,
        updated_at=updated_at or datetime(2026, 12, 10, 12, 0, tzinfo=UTC),
    )


def make_user_message(
    *,
    conversation_id: str = DEFAULT_CONVERSATION_ID,
    content: str = "Привет",
    created_at: datetime,
    message_id: str | None = None,
) -> Message:
    msg = Message(
        conversation_id=conversation_id,
        role=MessageRole.USER,
        content=content,
        status=MessageStatus.COMPLETED,
        created_at=created_at,
        updated_at=created_at,
    )
    if message_id is not None:
        msg.id = message_id
    return msg


def make_story_event(
    *,
    character_id: str = DEFAULT_CHARACTER_ID,
    conversation_id: str = DEFAULT_CONVERSATION_ID,
    happened_at: datetime,
    gap_start_at: datetime,
    gap_end_at: datetime,
    title: str = "Событие",
    content: str = "Что-то произошло.",
    participants: list[str] | None = None,
    is_intimate: bool = False,
    contradiction_note: str | None = None,
) -> StoryEvent:
    _ = conversation_id
    return StoryEvent(
        character_id=character_id,
        happened_at=happened_at,
        gap_start_at=gap_start_at,
        gap_end_at=gap_end_at,
        title=title,
        content=content,
        is_fiction=True,
        participants=participants,
        is_intimate=is_intimate,
        contradiction_note=contradiction_note,
        source_kind="generated_gap_event",
    )


async def _count_story_events(
    session: AsyncSession,
    *,
    character_id: str = DEFAULT_CHARACTER_ID,
    conversation_id: str = DEFAULT_CONVERSATION_ID,
) -> int:
    _ = conversation_id
    result = await session.execute(
        select(func.count())
        .select_from(StoryEvent)
        .where(StoryEvent.character_id == character_id)
    )
    return int(result.scalar_one())


def _messages_dump(llm: FakeGenerateChatLLM) -> str:
    """Flatten recorded LLM messages to a searchable string."""
    parts: list[str] = []
    for call in llm.calls:
        for msg in call["messages"]:
            parts.append(str(msg.get("role", "")))
            parts.append(str(msg.get("content", "")))
    return "\n".join(parts)


class TestStoryServiceGapDetectionAndIdempotency:
    """T023: gap threshold, no-op, idempotency, bounded event creation."""

    async def test_gap_smaller_than_default_threshold_is_skipped(
        self, db_session: AsyncSession
    ) -> None:
        anchor = utc_dt(2026, 12, 10, 10, 0, 0)
        now = anchor + timedelta(minutes=DEFAULT_MEANINGFUL_GAP_MINUTES - 1)
        db_session.add(make_user_message(created_at=anchor))
        await db_session.commit()

        llm = FakeGenerateChatLLM(responses=[])
        service = StoryService(
            session=db_session,
            llm_client=llm,
            mood_service=FakeMoodService(state=make_mood_state()),
            safe_evaluator=FakeSafeEvaluator(),
        )

        result = await service.generate_for_gap(
            character_id=DEFAULT_CHARACTER_ID,
            conversation_id=DEFAULT_CONVERSATION_ID,
            now=now,
        )

        assert result.created == 0
        assert result.skipped_reason == "gap_too_small"
        assert result.items == []
        assert llm.calls == []
        assert await _count_story_events(db_session) == 0

    async def test_no_previous_interaction_is_noop(
        self, db_session: AsyncSession
    ) -> None:
        llm = FakeGenerateChatLLM(responses=[])
        service = StoryService(
            session=db_session,
            llm_client=llm,
            mood_service=FakeMoodService(state=make_mood_state()),
            safe_evaluator=FakeSafeEvaluator(),
        )

        result = await service.generate_for_gap(
            character_id=DEFAULT_CHARACTER_ID,
            conversation_id=DEFAULT_CONVERSATION_ID,
            now=utc_dt(2026, 12, 10, 12, 0, 0),
        )

        assert result.created == 0
        assert result.skipped_reason == "no_previous_interaction"
        assert result.items == []
        assert llm.calls == []
        assert await _count_story_events(db_session) == 0

    async def test_same_gap_processed_twice_is_idempotent_no_duplicates(
        self, db_session: AsyncSession
    ) -> None:
        anchor = utc_dt(2026, 12, 10, 8, 0, 0)
        now = anchor + timedelta(hours=2)
        profile = make_profile()
        mood = make_mood_state()
        db_session.add_all([profile, mood, make_user_message(created_at=anchor)])
        await db_session.commit()

        generation_payload = json.dumps(
            make_story_generation_payload(
                events=[
                    {
                        "happened_at": "2026-12-10T09:00:00Z",
                        "title": "Утренний кофе",
                        "content": "Сходила за кофе и подумала о планах.",
                        "participants": [],
                        "is_intimate": False,
                        "mood_hint": "calm",
                    },
                    {
                        "happened_at": "2026-12-10T09:40:00Z",
                        "title": "Короткая прогулка",
                        "content": "Проветрилась у дома перед делами.",
                        "participants": ["сосед"],
                        "is_intimate": False,
                        "mood_hint": "light",
                    },
                ]
            ),
            ensure_ascii=False,
        )
        # One generation response + one consistency-check response per event.
        llm = FakeGenerateChatLLM(
            responses=[
                generation_payload,
                json.dumps(make_story_contradiction_payload(), ensure_ascii=False),
                json.dumps(make_story_contradiction_payload(), ensure_ascii=False),
                # Second run should not consume any response.
            ]
        )
        service = StoryService(
            session=db_session,
            llm_client=llm,
            mood_service=FakeMoodService(state=mood),
            safe_evaluator=FakeSafeEvaluator(),
        )

        first = await service.generate_for_gap(
            character_id=DEFAULT_CHARACTER_ID,
            conversation_id=DEFAULT_CONVERSATION_ID,
            now=now,
        )
        second = await service.generate_for_gap(
            character_id=DEFAULT_CHARACTER_ID,
            conversation_id=DEFAULT_CONVERSATION_ID,
            now=now,
        )

        assert first.created == 2
        assert first.skipped_reason is None
        assert len(first.items) == 2
        assert second.created == 0
        assert second.skipped_reason == "already_processed"
        assert second.items == []
        # Only the first run should have called LLM (generation + 2 checks).
        assert len(llm.calls) == 3
        assert await _count_story_events(db_session) == 2

        rows = list(
            (
                await db_session.scalars(
                    select(StoryEvent).order_by(StoryEvent.happened_at.asc())
                )
            ).all()
        )
        assert len(rows) == 2
        assert {row.title for row in rows} == {"Утренний кофе", "Короткая прогулка"}
        for row in rows:
            gap_start = row.gap_start_at
            gap_end = row.gap_end_at
            happened_at = row.happened_at
            if gap_start.tzinfo is None:
                gap_start = gap_start.replace(tzinfo=UTC)
            if gap_end.tzinfo is None:
                gap_end = gap_end.replace(tzinfo=UTC)
            if happened_at.tzinfo is None:
                happened_at = happened_at.replace(tzinfo=UTC)
            assert gap_start == anchor
            assert gap_end == now
            assert anchor <= happened_at <= now
            assert row.is_fiction is True

    async def test_bounded_gap_event_creation_stores_valid_events_in_gap(
        self, db_session: AsyncSession
    ) -> None:
        """Generation stores bounded valid events; out-of-window/invalid are skipped."""
        anchor = utc_dt(2026, 12, 10, 7, 0, 0)
        now = anchor + timedelta(hours=3)  # meaningful gap (3h)
        profile = make_profile()
        mood = make_mood_state()
        db_session.add_all([profile, mood, make_user_message(created_at=anchor)])
        await db_session.commit()

        # 3 candidates: one valid, one far outside gap (should be dropped by
        # structural validation), one missing title (dropped). Only 1 stored.
        generation_payload = json.dumps(
            make_story_generation_payload(
                events=[
                    {
                        "happened_at": "2026-12-10T08:30:00Z",
                        "title": "Завтрак",
                        "content": "Спокойно позавтракала и почитала.",
                        "participants": ["Аня"],
                        "is_intimate": False,
                        "mood_hint": "calm",
                    },
                    {
                        "happened_at": "2026-12-01T08:30:00Z",  # outside gap window
                        "title": "Старое событие",
                        "content": "Не должно сохраниться.",
                        "participants": [],
                        "is_intimate": False,
                        "mood_hint": "neutral",
                    },
                    {
                        "happened_at": "2026-12-10T09:00:00Z",
                        "title": "   ",
                        "content": "Нет заголовка — невалидно.",
                        "participants": [],
                        "is_intimate": False,
                        "mood_hint": "neutral",
                    },
                ]
            ),
            ensure_ascii=False,
        )
        llm = FakeGenerateChatLLM(
            responses=[
                generation_payload,
                json.dumps(make_story_contradiction_payload(), ensure_ascii=False),
                # no more responses needed: invalid candidates are not checked
            ]
        )
        service = StoryService(
            session=db_session,
            llm_client=llm,
            mood_service=FakeMoodService(state=mood),
            safe_evaluator=FakeSafeEvaluator(),
        )

        result = await service.generate_for_gap(
            character_id=DEFAULT_CHARACTER_ID,
            conversation_id=DEFAULT_CONVERSATION_ID,
            now=now,
        )

        assert result.created == 1
        assert result.skipped_reason is None
        assert len(result.items) == 1
        stored = result.items[0]
        assert stored.title == "Завтрак"
        assert stored.participants == ["Аня"]
        stored_gap_start = stored.gap_start_at
        stored_gap_end = stored.gap_end_at
        stored_happened_at = stored.happened_at
        if stored_gap_start.tzinfo is None:
            stored_gap_start = stored_gap_start.replace(tzinfo=UTC)
        if stored_gap_end.tzinfo is None:
            stored_gap_end = stored_gap_end.replace(tzinfo=UTC)
        if stored_happened_at.tzinfo is None:
            stored_happened_at = stored_happened_at.replace(tzinfo=UTC)
        assert stored_gap_start == anchor
        assert stored_gap_end == now
        assert anchor <= stored_happened_at <= now
        # 1 generation + 1 consistency check for the only structurally valid event.
        assert len(llm.calls) == 2
        assert await _count_story_events(db_session) == 1


class TestStoryServiceConsistencyAndGrounding:
    """T024: contradiction handling and grounding inputs passed to LLM."""

    async def _seed_grounding_context(
        self,
        db_session: AsyncSession,
        *,
        character_id: str = DEFAULT_CHARACTER_ID,
        conversation_id: str = DEFAULT_CONVERSATION_ID,
    ) -> tuple[CharacterProfile, MoodState, StoryEvent]:
        _ = conversation_id
        profile = make_profile(character_id=character_id)
        mood = make_mood_state(character_id=character_id)
        friend = MemoryFact(
            character_id=character_id,
            subject_type=MemorySubjectType.FRIEND,
            subject_name="Олег",
            fact_key="friend_name",
            content="Олег — друг Миры из Калининграда.",
            importance=0.9,
            confidence=0.9,
            is_active=True,
            created_at=utc_dt(2026, 12, 9, 12, 0, 0),
            updated_at=utc_dt(2026, 12, 9, 12, 0, 0),
            last_seen_at=utc_dt(2026, 12, 9, 12, 0, 0),
        )
        timeline_event = make_story_event(
            character_id=character_id,
            happened_at=utc_dt(2026, 12, 9, 18, 0, 0),
            gap_start_at=utc_dt(2026, 12, 9, 10, 0, 0),
            gap_end_at=utc_dt(2026, 12, 9, 18, 0, 0),
            title="Вечерняя прогулка",
            content="Гуляла по набережной и слушала море.",
            participants=["Олег"],
            is_intimate=False,
        )
        db_session.add_all([profile, mood, friend, timeline_event])
        await db_session.commit()
        return profile, mood, timeline_event

    async def test_contradiction_rejected_when_not_explained(
        self, db_session: AsyncSession
    ) -> None:
        await self._seed_grounding_context(db_session)
        anchor = utc_dt(2026, 12, 10, 8, 0, 0)
        now = anchor + timedelta(hours=2)
        db_session.add(make_user_message(created_at=anchor))
        await db_session.commit()
        before_count = await _count_story_events(db_session)

        generation_payload = json.dumps(
            make_story_generation_payload(
                event_overrides={
                    "happened_at": "2026-12-10T09:00:00Z",
                    "title": "Поездка в другой город",
                    "content": "Уехала в Москву на весь день.",
                    "participants": ["Олег"],
                    "is_intimate": False,
                }
            ),
            ensure_ascii=False,
        )
        rejection_payload = json.dumps(
            make_story_contradiction_payload(
                is_consistent=False,
                contradiction="Противоречит установленному месту/возможностям.",
                needs_explanation=False,
                explanation="",
                safe_to_store=False,
            ),
            ensure_ascii=False,
        )
        llm = FakeGenerateChatLLM(responses=[generation_payload, rejection_payload])
        service = StoryService(
            session=db_session,
            llm_client=llm,
            mood_service=FakeMoodService(state=make_mood_state()),
            safe_evaluator=FakeSafeEvaluator(),
        )

        result = await service.generate_for_gap(
            character_id=DEFAULT_CHARACTER_ID,
            conversation_id=DEFAULT_CONVERSATION_ID,
            now=now,
        )

        assert result.created == 0
        assert result.skipped_reason == "no_valid_events"
        assert result.items == []
        # No new row persisted (seeded timeline event remains the only one).
        assert await _count_story_events(db_session) == before_count
        rows = list((await db_session.scalars(select(StoryEvent))).all())
        assert not any(row.title == "Поездка в другой город" for row in rows)
        # generation + consistency check were called
        assert len(llm.calls) == 2

    async def test_explained_contradiction_accepted_and_grounding_passed(
        self, db_session: AsyncSession
    ) -> None:
        profile, mood, timeline_event = await self._seed_grounding_context(db_session)
        anchor = utc_dt(2026, 12, 10, 8, 0, 0)
        now = anchor + timedelta(hours=2)
        db_session.add(make_user_message(created_at=anchor))
        await db_session.commit()

        generation_payload = json.dumps(
            make_story_generation_payload(
                event_overrides={
                    "happened_at": "2026-12-10T09:30:00Z",
                    "title": "Неожиданный звонок",
                    "content": "Олег позвонил и рассказал неожиданную новость.",
                    "participants": ["Олег"],
                    "is_intimate": False,
                }
            ),
            ensure_ascii=False,
        )
        explained_payload = json.dumps(
            make_story_contradiction_payload(
                is_consistent=False,
                contradiction="Имя друга упомянуто в неожиданном контексте.",
                needs_explanation=True,
                explanation="Это объяснимо: друзья иногда звонят внезапно.",
                safe_to_store=True,
            ),
            ensure_ascii=False,
        )
        llm = FakeGenerateChatLLM(responses=[generation_payload, explained_payload])
        service = StoryService(
            session=db_session,
            llm_client=llm,
            mood_service=FakeMoodService(state=mood),
            safe_evaluator=FakeSafeEvaluator(),
        )

        result = await service.generate_for_gap(
            character_id=DEFAULT_CHARACTER_ID,
            conversation_id=DEFAULT_CONVERSATION_ID,
            now=now,
        )

        assert result.created == 1
        assert result.skipped_reason is None
        assert len(result.items) == 1
        stored = result.items[0]
        assert stored.title == "Неожиданный звонок"
        # Explanation/contradiction note is stored for explained contradiction.
        assert stored.contradiction_note == (
            "Это объяснимо: друзья иногда звонят внезапно."
        )

        rows = list((await db_session.scalars(select(StoryEvent))).all())
        # Includes pre-seeded timeline event + newly stored one.
        assert len(rows) == 2
        saved = next(row for row in rows if row.title == "Неожиданный звонок")
        assert saved.contradiction_note == (
            "Это объяснимо: друзья иногда звонят внезапно."
        )

        # Grounding inputs must be present in generation and checker calls.
        assert len(llm.calls) == 2
        generation_dump = "\n".join(
            str(m.get("content", "")) for m in llm.calls[0]["messages"]
        )
        checker_dump = "\n".join(
            str(m.get("content", "")) for m in llm.calls[1]["messages"]
        )

        # Persona / identity grounding.
        assert profile.system_prompt in generation_dump
        assert profile.system_prompt in checker_dump
        assert profile.name in generation_dump
        assert profile.name in checker_dump

        # Traits summary grounding (builder always includes Name: ...).
        assert "Name:" in generation_dump
        assert "Name:" in checker_dump

        # Friends grounding.
        assert "Олег" in generation_dump
        assert "Олег" in checker_dump

        # Timeline grounding (existing event title/content visible to model).
        assert timeline_event.title in generation_dump
        assert timeline_event.title in checker_dump
