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
