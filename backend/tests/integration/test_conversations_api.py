"""Integration tests for character-scoped conversation management (US1 / T012).

Covers the conversation CRUD contract:
- create/list conversations under a character;
- patch conversation title;
- delete conversation removes messages but keeps character-level data;
- ownership/character context is enforced.
"""

from __future__ import annotations

from datetime import UTC, datetime

from app.models.character import CharacterProfile
from app.models.conversation import Conversation
from app.models.memory import ConversationSummary, MemoryFact, MemorySubjectType
from app.models.message import Message, MessageRole, MessageStatus, MessageType
from app.models.mood import MoodState
from app.models.news import NewsItem, NewsSource
from app.models.story import StoryEvent
from app.models.style import StyleProfile
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker


def _utcnow() -> datetime:
    return datetime.now(UTC)


async def _seed_character(
    session_factory: async_sessionmaker[AsyncSession],
    *,
    character_id: str = "char-1",
    name: str = "Мира",
) -> CharacterProfile:
    async with session_factory() as session:
        character = CharacterProfile(
            id=character_id,
            name=name,
            system_prompt="",
            backstory=None,
            lore=None,
            city="Калининград",
            country="Россия",
            baseline_joy=0.5,
            baseline_anger=0.2,
            baseline_sadness=0.2,
            baseline_fear=0.2,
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
            created_at=_utcnow(),
            updated_at=_utcnow(),
        )
        session.add(character)
        await session.commit()
        await session.refresh(character)
        return character


async def _seed_character_level_data(
    session_factory: async_sessionmaker[AsyncSession],
    *,
    character_id: str,
) -> dict[str, str]:
    """Seed representative character-scoped rows.

    Returns IDs useful for post-delete assertions.
    """
    now = _utcnow()
    async with session_factory() as session:
        mood = MoodState(
            character_id=character_id,
            joy=0.7,
            anger=0.1,
            sadness=0.1,
            fear=0.1,
            interest=0.8,
            trust=0.6,
            updated_at=now,
        )
        fact = MemoryFact(
            character_id=character_id,
            subject_type=MemorySubjectType.USER,
            subject_name="Алексей",
            fact_key="favorite_color",
            content="Любит синий цвет",
            importance=0.8,
            confidence=0.9,
            source_message_id=None,
            is_active=True,
            created_at=now,
            updated_at=now,
            last_seen_at=now,
        )
        summary = ConversationSummary(
            character_id=character_id,
            summary_text="Короткая сводка.",
            covered_until_message_id=None,
            covered_message_count=2,
            created_at=now,
            updated_at=now,
        )
        story = StoryEvent(
            character_id=character_id,
            happened_at=now,
            gap_start_at=now,
            gap_end_at=now,
            title="Прогулка",
            content="Прогулялась у моря.",
            is_fiction=True,
            participants=["знакомый"],
            mood_effect_summary=None,
            contradiction_note=None,
            is_intimate=False,
            source_kind="generated_gap_event",
            created_at=now,
        )
        source = NewsSource(
            character_id=character_id,
            name="Городские новости",
            feed_url="https://example.com/news.xml",
            scope="city",
            enabled=True,
            last_fetched_at=None,
            last_success_at=None,
            last_error=None,
            created_at=now,
            updated_at=now,
        )
        session.add_all([mood, fact, summary, story, source])
        await session.flush()

        item = NewsItem(
            source_id=source.id,
            character_id=character_id,
            external_id="ext-1",
            title="Новость дня",
            summary="Коротко о главном.",
            original_url="https://example.com/news/1",
            published_at=now,
            fetched_at=now,
            content_hash="hash-1",
        )
        style = StyleProfile(
            character_id=character_id,
            initiative=0.5,
            initiative_min=0.0,
            initiative_max=1.0,
            verbosity=0.5,
            verbosity_min=0.0,
            verbosity_max=1.0,
            formality=0.4,
            formality_min=0.0,
            formality_max=1.0,
            humor=0.4,
            humor_min=0.0,
            humor_max=1.0,
            topic_focus=0.5,
            topic_focus_min=0.0,
            topic_focus_max=1.0,
            sensitivity_overrides=None,
            half_life_overrides=None,
            sensitivity_min_max=None,
            half_life_min_max=None,
            created_at=now,
            updated_at=now,
        )
        session.add_all([item, style])
        await session.commit()
        return {
            "mood_character_id": character_id,
            "fact_id": fact.id,
            "summary_id": summary.id,
            "story_id": story.id,
            "source_id": source.id,
            "news_item_id": item.id,
            "style_id": style.id,
        }


async def _seed_conversation_with_messages(
    session_factory: async_sessionmaker[AsyncSession],
    *,
    character_id: str,
    conversation_id: str = "conv-1",
) -> Conversation:
    now = _utcnow()
    async with session_factory() as session:
        conversation = Conversation(
            id=conversation_id,
            character_id=character_id,
            title="Первый чат",
            created_at=now,
            updated_at=now,
        )
        session.add(conversation)
        await session.flush()
        session.add_all(
            [
                Message(
                    conversation_id=conversation_id,
                    role=MessageRole.USER,
                    content="Привет",
                    status=MessageStatus.COMPLETED,
                    message_type=MessageType.MESSAGE,
                ),
                Message(
                    conversation_id=conversation_id,
                    role=MessageRole.CHARACTER,
                    content="Привет!",
                    status=MessageStatus.COMPLETED,
                    message_type=MessageType.MESSAGE,
                ),
            ]
        )
        await session.commit()
        await session.refresh(conversation)
        return conversation


async def test_create_and_list_conversations_for_character(
    client: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """POST creates a conversation; GET lists it under the same character."""
    await _seed_character(session_factory, character_id="char-1", name="Мира")

    create_response = await client.post(
        "/api/characters/char-1/conversations",
        json={"title": "Утренний чат"},
    )
    assert create_response.status_code == 201
    created = create_response.json()["conversation"]
    assert created["character_id"] == "char-1"
    assert created["title"] == "Утренний чат"
    assert created["id"]
    assert created["created_at"]
    assert created["updated_at"]

    list_response = await client.get("/api/characters/char-1/conversations")
    assert list_response.status_code == 200
    items = list_response.json()["items"]
    assert len(items) == 1
    assert items[0]["id"] == created["id"]
    assert items[0]["character_id"] == "char-1"
    assert items[0]["title"] == "Утренний чат"


async def test_patch_conversation_title(
    client: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """PATCH /api/conversations/{id} updates the conversation title."""
    await _seed_character(session_factory, character_id="char-1")
    await _seed_conversation_with_messages(
        session_factory,
        character_id="char-1",
        conversation_id="conv-1",
    )

    response = await client.patch(
        "/api/conversations/conv-1",
        json={"title": "Новое название"},
    )
    assert response.status_code == 200
    payload = response.json()["conversation"]
    assert payload["id"] == "conv-1"
    assert payload["character_id"] == "char-1"
    assert payload["title"] == "Новое название"

    list_response = await client.get("/api/characters/char-1/conversations")
    assert list_response.status_code == 200
    items = list_response.json()["items"]
    assert len(items) == 1
    assert items[0]["title"] == "Новое название"


async def test_delete_conversation_removes_messages_but_keeps_character_data(
    client: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """Deleting a conversation removes its messages but not character-level data."""
    await _seed_character(session_factory, character_id="char-1", name="Мира")
    seeded = await _seed_character_level_data(session_factory, character_id="char-1")
    await _seed_conversation_with_messages(
        session_factory,
        character_id="char-1",
        conversation_id="conv-1",
    )

    # Sanity: messages exist before delete.
    async with session_factory() as session:
        before = list(
            (
                await session.scalars(
                    select(Message).where(Message.conversation_id == "conv-1")
                )
            ).all()
        )
        assert len(before) == 2

    delete_response = await client.delete("/api/conversations/conv-1")
    assert delete_response.status_code == 204

    # Conversation is gone.
    get_messages = await client.get("/api/conversations/conv-1/messages")
    assert get_messages.status_code == 404

    list_response = await client.get("/api/characters/char-1/conversations")
    assert list_response.status_code == 200
    assert list_response.json()["items"] == []

    # Character-level data remains.
    async with session_factory() as session:
        character = await session.get(CharacterProfile, "char-1")
        assert character is not None

        mood = await session.get(MoodState, "char-1")
        assert mood is not None

        fact = await session.get(MemoryFact, seeded["fact_id"])
        assert fact is not None
        assert fact.character_id == "char-1"

        summary = await session.get(ConversationSummary, seeded["summary_id"])
        assert summary is not None
        assert summary.character_id == "char-1"

        story = await session.get(StoryEvent, seeded["story_id"])
        assert story is not None
        assert story.character_id == "char-1"

        source = await session.get(NewsSource, seeded["source_id"])
        assert source is not None
        assert source.character_id == "char-1"

        news_item = await session.get(NewsItem, seeded["news_item_id"])
        assert news_item is not None
        assert news_item.character_id == "char-1"

        style = await session.get(StyleProfile, seeded["style_id"])
        assert style is not None
        assert style.character_id == "char-1"

        remaining_messages = list(
            (
                await session.scalars(
                    select(Message).where(Message.conversation_id == "conv-1")
                )
            ).all()
        )
        assert remaining_messages == []

        remaining_conversation = await session.get(Conversation, "conv-1")
        assert remaining_conversation is None


async def test_conversation_ownership_enforced(
    client: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """Conversation operations enforce character context/ownership."""
    await _seed_character(session_factory, character_id="char-a", name="Алиса")
    await _seed_character(session_factory, character_id="char-b", name="Боб")
    await _seed_conversation_with_messages(
        session_factory,
        character_id="char-a",
        conversation_id="conv-a",
    )
    await _seed_conversation_with_messages(
        session_factory,
        character_id="char-b",
        conversation_id="conv-b",
    )

    # List is scoped to the requested character.
    list_a = await client.get("/api/characters/char-a/conversations")
    list_b = await client.get("/api/characters/char-b/conversations")
    assert list_a.status_code == 200
    assert list_b.status_code == 200
    ids_a = {item["id"] for item in list_a.json()["items"]}
    ids_b = {item["id"] for item in list_b.json()["items"]}
    assert ids_a == {"conv-a"}
    assert ids_b == {"conv-b"}

    # Unknown character context returns 404 (no silent fallback).
    missing_list = await client.get("/api/characters/missing-char/conversations")
    assert missing_list.status_code == 404

    missing_create = await client.post(
        "/api/characters/missing-char/conversations",
        json={"title": "Не должно работать"},
    )
    assert missing_create.status_code == 404

    # Unknown conversation returns 404.
    missing_patch = await client.patch(
        "/api/conversations/missing-conv",
        json={"title": "Нет такого"},
    )
    assert missing_patch.status_code == 404

    missing_delete = await client.delete("/api/conversations/missing-conv")
    assert missing_delete.status_code == 404

    missing_messages = await client.get("/api/conversations/missing-conv/messages")
    assert missing_messages.status_code == 404


async def test_get_conversation_messages_returns_only_target_conversation(
    client: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """GET /api/conversations/{id}/messages returns only that conversation."""
    await _seed_character(session_factory, character_id="char-a", name="Алиса")
    await _seed_character(session_factory, character_id="char-b", name="Боб")
    await _seed_conversation_with_messages(
        session_factory,
        character_id="char-a",
        conversation_id="conv-a",
    )
    await _seed_conversation_with_messages(
        session_factory,
        character_id="char-b",
        conversation_id="conv-b",
    )

    response = await client.get("/api/conversations/conv-a/messages")
    assert response.status_code == 200
    messages = response.json()["messages"]
    assert len(messages) == 2
    assert [m["content"] for m in messages] == ["Привет", "Привет!"]
    assert all("conversation_id" not in m for m in messages)

    # The other conversation has its own messages; no leakage through conv-a.
    other = await client.get("/api/conversations/conv-b/messages")
    assert other.status_code == 200
    other_messages = other.json()["messages"]
    assert len(other_messages) == 2
    assert {m["content"] for m in other_messages} == {"Привет", "Привет!"}
