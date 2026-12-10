"""Unit tests for memory extraction parsing and relevance selection."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from app.models.memory import MemoryFact, MemorySubjectType
from app.services.memory_service import (
    DEFAULT_RECENT_IMPORTANT_FALLBACK_LIMIT,
    ExtractedFactCandidate,
    FactExtractionResult,
    MemoryService,
)
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from tests.conftest import make_fact_extraction_payload, make_memory_fact_item


def make_memory_fact(
    *,
    fact_id: str,
    content: str,
    subject_type: MemorySubjectType = MemorySubjectType.USER,
    subject_name: str = "Алексей",
    fact_key: str = "fact_key",
    importance: float = 0.5,
    is_active: bool = True,
    created_at: datetime | None = None,
    updated_at: datetime | None = None,
    last_seen_at: datetime | None = None,
    character_id: str = "char-1",
    conversation_id: str = "default",
) -> MemoryFact:
    """Create a MemoryFact ORM instance for deterministic selection tests."""
    now = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)
    created = created_at or now
    updated = updated_at or created
    seen = last_seen_at or updated
    return MemoryFact(
        id=fact_id,
        character_id=character_id,
        conversation_id=conversation_id,
        subject_type=subject_type,
        subject_name=subject_name,
        fact_key=fact_key,
        content=content,
        importance=importance,
        confidence=None,
        source_message_id=None,
        is_active=is_active,
        created_at=created,
        updated_at=updated,
        last_seen_at=seen,
    )


class TestParseExtractionPayload:
    """Tests for MemoryService.parse_extraction_payload."""

    def test_valid_payload_produces_fact_candidates(self) -> None:
        service = MemoryService()
        payload = make_fact_extraction_payload(
            fact_overrides={
                "subject_type": "user",
                "subject_name": "  Алексей  ",
                "fact_key": "Favorite-Color",
                "content": "  Любит синий цвет  ",
                "importance": 0.8,
                "confidence": 0.95,
            }
        )

        result = service.parse_extraction_payload(payload)

        assert isinstance(result, FactExtractionResult)
        assert result.facts == [
            ExtractedFactCandidate(
                subject_type=MemorySubjectType.USER,
                subject_name="Алексей",
                fact_key="favorite_color",
                content="Любит синий цвет",
                importance=0.8,
                confidence=0.95,
            )
        ]

    def test_accepts_json_string_payload(self) -> None:
        service = MemoryService()
        payload = '{"facts": [{"subject_type": "character", "subject_name": "Мира", '
        payload += '"fact_key": "city", "content": "Живет в Калининграде", '
        payload += '"importance": 0.9, "confidence": 1.0}]}'

        result = service.parse_extraction_payload(payload)

        assert len(result.facts) == 1
        assert result.facts[0].subject_type is MemorySubjectType.CHARACTER
        assert result.facts[0].subject_name == "Мира"
        assert result.facts[0].fact_key == "city"

    def test_invalid_json_returns_empty_safe_result(self) -> None:
        service = MemoryService()

        result = service.parse_extraction_payload("{not-json")

        assert result.facts == []

    def test_non_object_payload_returns_empty_safe_result(self) -> None:
        service = MemoryService()

        result = service.parse_extraction_payload('["not", "an", "object"]')

        assert result.facts == []

    def test_missing_facts_list_returns_empty_safe_result(self) -> None:
        service = MemoryService()

        result = service.parse_extraction_payload({"foo": "bar"})

        assert result.facts == []

    def test_empty_facts_list_is_safe(self) -> None:
        service = MemoryService()

        result = service.parse_extraction_payload(
            make_fact_extraction_payload(facts=[])
        )

        assert result.facts == []

    def test_invalid_items_are_skipped_and_valid_items_kept(self) -> None:
        service = MemoryService()
        valid = make_memory_fact_item(
            subject_type="friend",
            subject_name="Олег",
            fact_key="job",
            content="Работает дизайнером",
            importance=0.7,
            confidence=0.8,
        )
        payload = {
            "facts": [
                "not-a-dict",
                {"subject_type": "user"},  # missing required fields
                {**valid, "importance": 2.0},  # invalid importance
                valid,
            ]
        }

        result = service.parse_extraction_payload(payload)

        assert len(result.facts) == 1
        assert result.facts[0].subject_type is MemorySubjectType.FRIEND
        assert result.facts[0].subject_name == "Олег"
        assert result.facts[0].content == "Работает дизайнером"

    @pytest.mark.parametrize(
        "bad_subject_type",
        [None, "", "unknown", "assistant", "someone_else", 123, "ambiguous"],
    )
    def test_unknown_or_ambiguous_subject_type_is_skipped(
        self, bad_subject_type: object
    ) -> None:
        service = MemoryService()
        payload = make_fact_extraction_payload(
            fact_overrides={"subject_type": bad_subject_type}
        )

        result = service.parse_extraction_payload(payload)

        assert result.facts == []

    def test_missing_or_empty_subject_name_is_skipped(self) -> None:
        service = MemoryService()
        missing_name = make_memory_fact_item()
        del missing_name["subject_name"]
        payload = make_fact_extraction_payload(
            facts=[
                missing_name,
                make_memory_fact_item(subject_name="   "),
                make_memory_fact_item(
                    subject_name="Мира", fact_key="city", content="Живет в Калининграде"
                ),
            ]
        )

        result = service.parse_extraction_payload(payload)

        assert len(result.facts) == 1
        assert result.facts[0].subject_name == "Мира"

    def test_missing_or_invalid_content_or_fact_key_is_skipped(self) -> None:
        service = MemoryService()
        missing_content = make_memory_fact_item()
        del missing_content["content"]
        missing_key = make_memory_fact_item(subject_name="Другой")
        del missing_key["fact_key"]
        payload = make_fact_extraction_payload(
            facts=[
                missing_content,
                make_memory_fact_item(subject_name="Пустой", content="   "),
                missing_key,
                make_memory_fact_item(
                    subject_name="Нужный", fact_key="!!!", content="ok"
                ),
                make_memory_fact_item(
                    subject_name="Хороший", fact_key="hobby", content="Любит гитару"
                ),
            ]
        )

        result = service.parse_extraction_payload(payload)

        assert len(result.facts) == 1
        assert result.facts[0].content == "Любит гитару"

    def test_invalid_confidence_is_treated_as_absent(self) -> None:
        service = MemoryService()
        payload = make_fact_extraction_payload(fact_overrides={"confidence": "high"})

        result = service.parse_extraction_payload(payload)

        assert len(result.facts) == 1
        assert result.facts[0].confidence is None


class TestSelectRelevantFacts:
    """Tests for MemoryService.select_relevant_facts."""

    def test_keyword_overlap_with_current_message_matters(self) -> None:
        service = MemoryService()
        now = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)
        relevant = make_memory_fact(
            fact_id="fact-guitar",
            content="Пользователь любит играть на гитаре",
            fact_key="hobby_guitar",
            importance=0.4,
            last_seen_at=now - timedelta(days=5),
            updated_at=now - timedelta(days=5),
        )
        irrelevant = make_memory_fact(
            fact_id="fact-color",
            content="Пользователь любит синий цвет",
            fact_key="favorite_color",
            importance=0.9,
            last_seen_at=now,
            updated_at=now,
        )

        selected = service.select_relevant_facts(
            facts=[irrelevant, relevant],
            current_message="Я снова беру гитару на выходных",
            limit=10,
            now=now,
        )

        assert [fact.id for fact in selected][0] == "fact-guitar"

    def test_importance_influences_ranking_when_overlap_is_equal(self) -> None:
        service = MemoryService()
        now = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)
        low = make_memory_fact(
            fact_id="low",
            content="Пользователь любит кофе по утрам",
            fact_key="coffee_habit",
            importance=0.2,
            last_seen_at=now,
            updated_at=now,
        )
        high = make_memory_fact(
            fact_id="high",
            content="Пользователь любит кофе вечером",
            fact_key="coffee_evening",
            importance=0.95,
            last_seen_at=now,
            updated_at=now,
        )

        selected = service.select_relevant_facts(
            facts=[low, high],
            current_message="Расскажи что-нибудь про кофе",
            limit=10,
            now=now,
        )

        assert [fact.id for fact in selected[:2]] == ["high", "low"]

    def test_recency_influences_ranking_when_other_signals_equal(self) -> None:
        service = MemoryService()
        now = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)
        older = make_memory_fact(
            fact_id="older",
            content="Пользователь работает в офисе",
            fact_key="work_place",
            importance=0.6,
            last_seen_at=now - timedelta(days=30),
            updated_at=now - timedelta(days=30),
        )
        recent = make_memory_fact(
            fact_id="recent",
            content="Пользователь работает удаленно",
            fact_key="work_mode",
            importance=0.6,
            last_seen_at=now - timedelta(hours=1),
            updated_at=now - timedelta(hours=1),
        )

        selected = service.select_relevant_facts(
            facts=[older, recent],
            current_message="Как проходит работа сегодня?",
            limit=10,
            now=now,
        )

        assert [fact.id for fact in selected[:2]] == ["recent", "older"]

    def test_bounded_top_n_limit_is_respected(self) -> None:
        service = MemoryService()
        now = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)
        facts = [
            make_memory_fact(
                fact_id=f"fact-{index}",
                content=f"Пользователь любит проект {index}",
                fact_key=f"project_{index}",
                importance=0.9 - (index * 0.01),
                last_seen_at=now - timedelta(minutes=index),
                updated_at=now - timedelta(minutes=index),
            )
            for index in range(5)
        ]

        selected = service.select_relevant_facts(
            facts=facts,
            current_message="Как идет проект?",
            limit=2,
            now=now,
        )

        assert len(selected) == 2
        assert [fact.id for fact in selected] == ["fact-0", "fact-1"]

    def test_fallback_to_recent_important_facts_when_no_keyword_match(self) -> None:
        service = MemoryService()
        now = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)
        facts = [
            make_memory_fact(
                fact_id="low-old",
                content="Пользователь любит чай",
                fact_key="tea",
                importance=0.2,
                last_seen_at=now - timedelta(days=10),
                updated_at=now - timedelta(days=10),
            ),
            make_memory_fact(
                fact_id="high-old",
                content="Пользователь живет в Москве",
                fact_key="city",
                importance=0.9,
                last_seen_at=now - timedelta(days=2),
                updated_at=now - timedelta(days=2),
            ),
            make_memory_fact(
                fact_id="high-recent",
                content="Пользователя зовут Алексей",
                fact_key="name",
                importance=0.9,
                last_seen_at=now - timedelta(hours=1),
                updated_at=now - timedelta(hours=1),
            ),
            make_memory_fact(
                fact_id="mid-recent",
                content="Пользователь работает инженером",
                fact_key="job",
                importance=0.6,
                last_seen_at=now - timedelta(hours=2),
                updated_at=now - timedelta(hours=2),
            ),
        ]

        selected = service.select_relevant_facts(
            facts=facts,
            current_message="Совсем другая тема без совпадений",
            limit=10,
            now=now,
        )

        assert [fact.id for fact in selected] == [
            "high-recent",
            "high-old",
            "mid-recent",
            "low-old",
        ]
        assert len(selected) <= DEFAULT_RECENT_IMPORTANT_FALLBACK_LIMIT

    def test_fallback_respects_bounded_limit(self) -> None:
        service = MemoryService()
        now = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)
        facts = [
            make_memory_fact(
                fact_id=f"fact-{index}",
                content=f"Факт {index}",
                fact_key=f"fact_{index}",
                importance=1.0 - (index * 0.01),
                last_seen_at=now - timedelta(minutes=index),
                updated_at=now - timedelta(minutes=index),
            )
            for index in range(8)
        ]

        selected = service.select_relevant_facts(
            facts=facts,
            current_message="no overlap at all",
            limit=3,
            now=now,
        )

        assert [fact.id for fact in selected] == ["fact-0", "fact-1", "fact-2"]

    def test_inactive_facts_are_ignored(self) -> None:
        service = MemoryService()
        now = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)
        inactive = make_memory_fact(
            fact_id="inactive",
            content="Пользователь любит гитару",
            fact_key="hobby",
            importance=1.0,
            is_active=False,
            last_seen_at=now,
            updated_at=now,
        )
        active = make_memory_fact(
            fact_id="active",
            content="Пользователь любит пианино",
            fact_key="music",
            importance=0.2,
            last_seen_at=now,
            updated_at=now,
        )

        selected = service.select_relevant_facts(
            facts=[inactive, active],
            current_message="Я играю на гитаре",
            limit=10,
            now=now,
        )

        assert [fact.id for fact in selected] == ["active"]

    def test_zero_limit_returns_empty_list(self) -> None:
        service = MemoryService()
        now = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)
        facts = [
            make_memory_fact(
                fact_id="fact-1",
                content="Пользователь любит гитару",
                fact_key="hobby",
                importance=0.9,
                last_seen_at=now,
                updated_at=now,
            )
        ]

        selected = service.select_relevant_facts(
            facts=facts,
            current_message="гитара",
            limit=0,
            now=now,
        )

        assert selected == []


class FakeMemoryLLMClient:
    """Minimal LLM client for memory-service unit tests.

    Provides ``generate_chat`` so MemoryService uses the direct completion path.
    """

    def __init__(self, responses: list[str]) -> None:
        self._responses = list(responses)
        self.calls: list[list[dict[str, object]]] = []

    async def generate_chat(
        self,
        messages: list[dict[str, object]],
        *,
        model: str | None = None,
    ) -> str:
        del model
        self.calls.append([dict(item) for item in messages])
        if not self._responses:
            raise AssertionError("FakeMemoryLLMClient has no more responses")
        return self._responses.pop(0)


class TestUpsertFactDedupeAndSuperseded:
    """Tests for MemoryService.upsert_fact dedupe/update semantics (US2/T019)."""

    @pytest.mark.asyncio
    async def test_dedupe_same_subject_type_normalized_name_and_fact_key(
        self,
        db_session: AsyncSession,
    ) -> None:
        service = MemoryService()
        now = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)
        later = now + timedelta(minutes=5)

        first = ExtractedFactCandidate(
            subject_type=MemorySubjectType.USER,
            subject_name="  Алексей  ",
            fact_key="Favorite-Color",
            content="Любит синий цвет",
            importance=0.8,
            confidence=0.9,
        )
        duplicate = ExtractedFactCandidate(
            subject_type=MemorySubjectType.USER,
            subject_name="Алексей",
            fact_key="favorite_color",
            content="Любит синий цвет",
            importance=0.7,
            confidence=0.8,
        )

        created = await service.upsert_fact(
            db_session,
            character_id="char-1",
            conversation_id="default",
            candidate=first,
            source_message_id="msg-1",
            now=now,
        )
        await db_session.commit()

        updated = await service.upsert_fact(
            db_session,
            character_id="char-1",
            conversation_id="default",
            candidate=duplicate,
            source_message_id="msg-2",
            now=later,
        )
        await db_session.commit()

        assert created is not None
        assert updated is not None
        assert updated.id == created.id

        count = await db_session.scalar(select(func.count()).select_from(MemoryFact))
        assert count == 1

        stored = (await db_session.scalars(select(MemoryFact))).one()
        assert stored.subject_type is MemorySubjectType.USER
        assert stored.subject_name == "Алексей"
        assert stored.fact_key == "favorite_color"
        assert stored.is_active is True

    @pytest.mark.asyncio
    async def test_superseded_fact_updates_existing_active_row(
        self,
        db_session: AsyncSession,
    ) -> None:
        service = MemoryService()
        created_at = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)
        updated_at = datetime(2026, 12, 10, 12, 30, tzinfo=UTC)

        original = ExtractedFactCandidate(
            subject_type=MemorySubjectType.USER,
            subject_name="Алексей",
            fact_key="city",
            content="Живет в Москве",
            importance=0.6,
            confidence=0.7,
        )
        superseding = ExtractedFactCandidate(
            subject_type=MemorySubjectType.USER,
            subject_name=" Алексей ",
            fact_key="city",
            content="Живет в Калининграде",
            importance=0.95,
            confidence=0.99,
        )

        first = await service.upsert_fact(
            db_session,
            character_id="char-1",
            conversation_id="default",
            candidate=original,
            source_message_id="msg-old",
            now=created_at,
        )
        await db_session.commit()
        assert first is not None
        original_id = first.id
        original_created_at = first.created_at

        second = await service.upsert_fact(
            db_session,
            character_id="char-1",
            conversation_id="default",
            candidate=superseding,
            source_message_id="msg-new",
            now=updated_at,
        )
        await db_session.commit()

        assert second is not None
        assert second.id == original_id

        facts = (await db_session.scalars(select(MemoryFact))).all()
        assert len(facts) == 1

        stored = facts[0]
        assert stored.id == original_id
        assert stored.content == "Живет в Калининграде"
        assert stored.importance == pytest.approx(0.95)
        assert stored.confidence == pytest.approx(0.99)
        assert stored.source_message_id == "msg-new"
        assert stored.is_active is True
        assert stored.created_at == original_created_at

        stored_updated_at = stored.updated_at
        stored_last_seen_at = stored.last_seen_at
        if stored_updated_at.tzinfo is None:
            stored_updated_at = stored_updated_at.replace(tzinfo=UTC)
        if stored_last_seen_at.tzinfo is None:
            stored_last_seen_at = stored_last_seen_at.replace(tzinfo=UTC)
        assert stored_updated_at == updated_at
        assert stored_last_seen_at == updated_at

    @pytest.mark.asyncio
    async def test_different_fact_key_creates_separate_record(
        self,
        db_session: AsyncSession,
    ) -> None:
        service = MemoryService()
        now = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)

        city = ExtractedFactCandidate(
            subject_type=MemorySubjectType.USER,
            subject_name="Алексей",
            fact_key="city",
            content="Живет в Калининграде",
            importance=0.8,
            confidence=0.9,
        )
        hobby = ExtractedFactCandidate(
            subject_type=MemorySubjectType.USER,
            subject_name="Алексей",
            fact_key="hobby",
            content="Любит гитару",
            importance=0.7,
            confidence=0.9,
        )

        await service.upsert_fact(
            db_session,
            character_id="char-1",
            conversation_id="default",
            candidate=city,
            source_message_id="msg-1",
            now=now,
        )
        await service.upsert_fact(
            db_session,
            character_id="char-1",
            conversation_id="default",
            candidate=hobby,
            source_message_id="msg-1",
            now=now,
        )
        await db_session.commit()

        count = await db_session.scalar(select(func.count()).select_from(MemoryFact))
        assert count == 2

    @pytest.mark.asyncio
    async def test_process_completed_exchange_updates_fact_without_duplicate(
        self,
        db_session: AsyncSession,
    ) -> None:
        """process_completed_exchange should upsert extracted facts (no duplicates)."""
        extraction_payload_first = (
            '{"facts":[{"subject_type":"user","subject_name":"Алексей","fact_key":"city",'
            '"content":"Живет в Москве","importance":0.8,"confidence":0.9}]}'
        )
        extraction_payload_second = (
            '{"facts":[{"subject_type":"user","subject_name":"Алексей","fact_key":"city",'
            '"content":"Живет в Калининграде","importance":0.9,"confidence":0.95}]}'
        )
        summary_payload = '{"summary_text":"Пользователь сообщил город проживания."}'

        now = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)
        later = now + timedelta(minutes=10)

        service = MemoryService(
            llm_client=FakeMemoryLLMClient([extraction_payload_first, summary_payload])
        )
        await service.process_completed_exchange(
            db_session,
            character_id="char-1",
            conversation_id="default",
            user_message_id="msg-1",
            user_message="Я живу в Москве.",
            character_reply="Понял, запомнил.",
            now=now,
        )

        service_second = MemoryService(
            llm_client=FakeMemoryLLMClient([extraction_payload_second, summary_payload])
        )
        await service_second.process_completed_exchange(
            db_session,
            character_id="char-1",
            conversation_id="default",
            user_message_id="msg-2",
            user_message="Я переехал в Калининград.",
            character_reply="Ого, новое место!",
            now=later,
        )

        facts = (
            await db_session.scalars(
                select(MemoryFact).where(MemoryFact.character_id == "char-1")
            )
        ).all()
        assert len(facts) == 1

        stored = facts[0]
        assert stored.subject_type is MemorySubjectType.USER
        assert stored.subject_name == "Алексей"
        assert stored.fact_key == "city"
        assert stored.content == "Живет в Калининграде"
        assert stored.importance == pytest.approx(0.9)
        assert stored.confidence == pytest.approx(0.95)
        assert stored.source_message_id == "msg-2"
        assert stored.is_active is True

        last_seen_at = stored.last_seen_at
        updated_at = stored.updated_at
        if last_seen_at.tzinfo is None:
            last_seen_at = last_seen_at.replace(tzinfo=UTC)
        if updated_at.tzinfo is None:
            updated_at = updated_at.replace(tzinfo=UTC)
        assert last_seen_at == later
        assert updated_at == later
