"""Integration: characters CRUD API (Feature 008 / US1 / T011).

Covers contracts in
specs/008-multi-character-and-conversations/contracts/characters-api.md:
- POST /api/characters (name required, optional fields/friends)
- GET /api/characters (list)
- GET /api/characters/{character_id}
- PATCH /api/characters/{character_id} (partial update, friends declarative replace)
- DELETE /api/characters/{character_id} (204, cascades related rows)

Also covers US1 acceptance: deleting the last character leaves zero characters and
no default character is recreated on subsequent list/get.
"""

from __future__ import annotations

from datetime import UTC, datetime

from app.models.character import CharacterProfile
from app.models.character_friend import CharacterFriend
from app.models.conversation import Conversation
from app.models.emotion_log import EmotionAxis, EmotionLog, EmotionSourceType
from app.models.lore_suggestion import LoreSuggestion, LoreSuggestionStatus
from app.models.memory import ConversationSummary, MemoryFact, MemorySubjectType
from app.models.message import Message, MessageRole, MessageStatus, MessageType
from app.models.mood import MoodState
from app.models.news import NewsItem, NewsSource
from app.models.story import StoryEvent
from app.models.style import StyleChangeEvent, StyleProfile
from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker


def _utcnow() -> datetime:
    return datetime.now(UTC)


async def _count(session: AsyncSession, model: type[object]) -> int:
    result = await session.execute(select(func.count()).select_from(model))
    return int(result.scalar_one())


async def _seed_related_rows(
    session: AsyncSession,
    *,
    character_id: str,
) -> dict[str, str]:
    """Create one row per character-scoped table to verify cascade delete.

    Returns created ids for the conversation/message (useful for assertions).
    """
    now = _utcnow()

    conversation = Conversation(
        id="conv-cascade-1",
        character_id=character_id,
        title="Чат для каскада",
        created_at=now,
        updated_at=now,
    )
    session.add(conversation)
    await session.flush()

    message = Message(
        id="msg-cascade-1",
        conversation_id=conversation.id,
        role=MessageRole.USER,
        content="Привет",
        status=MessageStatus.COMPLETED,
        message_type=MessageType.MESSAGE,
        created_at=now,
        updated_at=now,
    )
    session.add(message)
    await session.flush()

    existing_mood = await session.get(MoodState, character_id)
    if existing_mood is None:
        session.add(
            MoodState(
                character_id=character_id,
                joy=0.5,
                anger=0.1,
                sadness=0.1,
                fear=0.1,
                interest=0.5,
                trust=0.5,
                updated_at=now,
            )
        )
    session.add(
        MemoryFact(
            id="fact-cascade-1",
            character_id=character_id,
            subject_type=MemorySubjectType.USER,
            subject_name="Алексей",
            fact_key="favorite_color",
            content="Любит синий",
            importance=0.8,
            confidence=0.9,
            source_message_id=message.id,
            is_active=True,
            created_at=now,
            updated_at=now,
            last_seen_at=now,
        )
    )
    session.add(
        ConversationSummary(
            id="summary-cascade-1",
            character_id=character_id,
            summary_text="Короткая сводка.",
            covered_until_message_id=message.id,
            covered_message_count=1,
            created_at=now,
            updated_at=now,
        )
    )
    session.add(
        StoryEvent(
            id="story-cascade-1",
            character_id=character_id,
            happened_at=now,
            gap_start_at=now,
            gap_end_at=now,
            title="Прогулка",
            content="Гуляла у моря.",
            is_fiction=True,
            participants=["друг"],
            mood_effect_summary="спокойствие",
            contradiction_note=None,
            is_intimate=False,
            source_kind="generated_gap_event",
            created_at=now,
        )
    )

    source = NewsSource(
        id="news-source-cascade-1",
        character_id=character_id,
        name="Тестовый источник",
        feed_url="https://example.test/rss.xml",
        scope="city",
        enabled=True,
        created_at=now,
        updated_at=now,
    )
    session.add(source)
    await session.flush()
    session.add(
        NewsItem(
            id="news-item-cascade-1",
            source_id=source.id,
            character_id=character_id,
            external_id="ext-1",
            title="Новость",
            summary="Сводка",
            original_url="https://example.test/news/1",
            published_at=now,
            fetched_at=now,
            content_hash="hash-cascade-1",
        )
    )

    existing_style_row = (
        await session.execute(
            select(StyleProfile).where(StyleProfile.character_id == character_id)
        )
    ).scalar_one_or_none()
    if existing_style_row is None:
        session.add(
            StyleProfile(
                id="style-cascade-1",
                character_id=character_id,
                initiative=0.5,
                initiative_min=0.0,
                initiative_max=1.0,
                verbosity=0.5,
                verbosity_min=0.0,
                verbosity_max=1.0,
                formality=0.5,
                formality_min=0.0,
                formality_max=1.0,
                humor=0.5,
                humor_min=0.0,
                humor_max=1.0,
                topic_focus=0.5,
                topic_focus_min=0.0,
                topic_focus_max=1.0,
                created_at=now,
                updated_at=now,
            )
        )
    session.add(
        StyleChangeEvent(
            id="style-event-cascade-1",
            character_id=character_id,
            trigger="explicit_request",
            reason="test cascade",
            message_id=message.id,
            parameter="verbosity",
            old_value=0.4,
            new_value=0.5,
            applied=True,
            meta={"test": True},
            created_at=now,
        )
    )
    session.add(
        LoreSuggestion(
            id="lore-cascade-1",
            character_id=character_id,
            source_message_id=message.id,
            proposed_fields={"lore": "Новый лор"},
            current_fields={"lore": "Старый лор"},
            reason="test cascade",
            status=LoreSuggestionStatus.PENDING,
            created_at=now,
        )
    )
    session.add(
        CharacterFriend(
            id="friend-cascade-1",
            character_id=character_id,
            name="Алексей",
            relationship="друг",
            notes="из теста",
            created_at=now,
            updated_at=now,
        )
    )
    session.add(
        EmotionLog(
            id="emotion-cascade-1",
            character_id=character_id,
            message_id=message.id,
            source_type=EmotionSourceType.USER_MESSAGE,
            axis=EmotionAxis.JOY,
            delta_applied=0.1,
            confidence=0.9,
            reason="test cascade",
            evaluator_provider="test",
            created_at=now,
        )
    )

    await session.commit()
    return {"conversation_id": conversation.id, "message_id": message.id}


async def _assert_no_character_rows(
    session_factory: async_sessionmaker[AsyncSession],
    *,
    character_id: str,
) -> None:
    """Assert character and all character-owned rows are gone."""
    async with session_factory() as session:
        character = await session.get(CharacterProfile, character_id)
        assert character is None

        # Direct character-owned tables.
        for model, field_name in [
            (Conversation, "character_id"),
            (MoodState, "character_id"),
            (MemoryFact, "character_id"),
            (ConversationSummary, "character_id"),
            (StoryEvent, "character_id"),
            (NewsSource, "character_id"),
            (NewsItem, "character_id"),
            (StyleProfile, "character_id"),
            (StyleChangeEvent, "character_id"),
            (LoreSuggestion, "character_id"),
            (CharacterFriend, "character_id"),
            (EmotionLog, "character_id"),
        ]:
            stmt = (
                select(func.count())
                .select_from(model)
                .where(getattr(model, field_name) == character_id)
            )
            count = int((await session.execute(stmt)).scalar_one())
            assert count == 0, f"{model.__name__} rows leaked for deleted character"

        # Messages belong to the character's conversations; after cascade there
        # must be no orphaned rows for the deleted conversation.
        msg_count = await _count(session, Message)
        assert msg_count == 0


async def test_create_character_returns_201_and_persists_fields(
    client: AsyncClient,
) -> None:
    """POST /api/characters creates a character with name and optional fields."""
    response = await client.post(
        "/api/characters",
        json={
            "name": "Мира",
            "system_prompt": "Ты Мира.",
            "backstory": "Живёт у моря.",
            "lore": "Любит шторм.",
            "city": "Калининград",
            "country": "Россия",
            "friends": [{"name": "Алексей", "relationship": "друг", "notes": "сосед"}],
        },
    )

    assert response.status_code == 201
    payload = response.json()
    assert "character" in payload
    character = payload["character"]

    assert isinstance(character["id"], str) and character["id"]
    assert character["name"] == "Мира"
    assert character["system_prompt"] == "Ты Мира."
    assert character["backstory"] == "Живёт у моря."
    assert character["lore"] == "Любит шторм."
    assert character["city"] == "Калининград"
    assert character["country"] == "Россия"
    assert isinstance(character["created_at"], str) and character["created_at"]
    assert isinstance(character["updated_at"], str) and character["updated_at"]

    friends = character["friends"]
    assert isinstance(friends, list)
    assert len(friends) == 1
    assert friends[0]["name"] == "Алексей"
    assert friends[0]["relationship"] == "друг"
    assert friends[0]["notes"] == "сосед"
    assert isinstance(friends[0]["id"], str) and friends[0]["id"]


async def test_create_character_requires_name(client: AsyncClient) -> None:
    """POST /api/characters rejects missing/blank name."""
    missing = await client.post("/api/characters", json={"system_prompt": "x"})
    assert missing.status_code == 422

    blank = await client.post("/api/characters", json={"name": "   "})
    assert blank.status_code in {400, 422}


async def test_list_get_patch_and_replace_friends(client: AsyncClient) -> None:
    """Characters list/get/patch work; patch replaces friends declaratively."""
    create_a = await client.post(
        "/api/characters",
        json={
            "name": "Алиса",
            "city": "Москва",
            "friends": [{"name": "Борис", "relationship": "коллега", "notes": ""}],
        },
    )
    create_b = await client.post(
        "/api/characters",
        json={"name": "Боб", "country": "Россия"},
    )
    assert create_a.status_code == 201
    assert create_b.status_code == 201
    char_a = create_a.json()["character"]
    char_b = create_b.json()["character"]

    list_response = await client.get("/api/characters")
    assert list_response.status_code == 200
    items = list_response.json()["items"]
    ids = {item["id"] for item in items}
    assert char_a["id"] in ids
    assert char_b["id"] in ids
    names_by_id = {item["id"]: item["name"] for item in items}
    assert names_by_id[char_a["id"]] == "Алиса"
    assert names_by_id[char_b["id"]] == "Боб"

    get_response = await client.get(f"/api/characters/{char_a['id']}")
    assert get_response.status_code == 200
    got = get_response.json()["character"]
    assert got["id"] == char_a["id"]
    assert got["name"] == "Алиса"
    assert got["city"] == "Москва"

    patch_response = await client.patch(
        f"/api/characters/{char_a['id']}",
        json={
            "name": "Алиса Обновлённая",
            "lore": "Новый лор",
            "friends": [
                {"name": "Вера", "relationship": "подруга", "notes": "новая"},
                {"name": "Глеб", "relationship": "брат", "notes": None},
            ],
        },
    )
    assert patch_response.status_code == 200
    patched = patch_response.json()["character"]
    assert patched["id"] == char_a["id"]
    assert patched["name"] == "Алиса Обновлённая"
    assert patched["lore"] == "Новый лор"
    # Unspecified field should remain unchanged (partial patch).
    assert patched["city"] == "Москва"

    patched_friends = patched["friends"]
    assert len(patched_friends) == 2
    assert {f["name"] for f in patched_friends} == {"Вера", "Глеб"}
    # Declarative replace: old friend must be gone.
    assert all(f["name"] != "Борис" for f in patched_friends)

    get_after_patch = await client.get(f"/api/characters/{char_a['id']}")
    assert get_after_patch.status_code == 200
    after = get_after_patch.json()["character"]
    assert {f["name"] for f in after["friends"]} == {"Вера", "Глеб"}


async def test_delete_character_cascades_related_rows_and_allows_zero_state(
    client: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """DELETE removes character and related rows; last delete leaves empty list."""
    create = await client.post(
        "/api/characters",
        json={"name": "Удаляемый", "city": "Калининград"},
    )
    assert create.status_code == 201
    character_id = create.json()["character"]["id"]

    async with session_factory() as session:
        await _seed_related_rows(session, character_id=character_id)

    # Sanity check: rows actually exist before delete.
    async with session_factory() as session:
        assert await session.get(CharacterProfile, character_id) is not None
        assert await _count(session, Conversation) >= 1
        assert await _count(session, Message) >= 1
        assert await _count(session, MoodState) >= 1
        assert await _count(session, MemoryFact) >= 1
        assert await _count(session, ConversationSummary) >= 1
        assert await _count(session, StoryEvent) >= 1
        assert await _count(session, NewsSource) >= 1
        assert await _count(session, NewsItem) >= 1
        assert await _count(session, StyleProfile) >= 1
        assert await _count(session, StyleChangeEvent) >= 1
        assert await _count(session, LoreSuggestion) >= 1
        assert await _count(session, CharacterFriend) >= 1
        assert await _count(session, EmotionLog) >= 1

    delete_response = await client.delete(f"/api/characters/{character_id}")
    assert delete_response.status_code == 204

    get_deleted = await client.get(f"/api/characters/{character_id}")
    assert get_deleted.status_code == 404

    await _assert_no_character_rows(session_factory, character_id=character_id)

    # Deleting the last/only character leaves zero characters and must not
    # recreate a default on subsequent reads.
    list_response = await client.get("/api/characters")
    assert list_response.status_code == 200
    payload = list_response.json()
    assert payload["items"] == []

    list_again = await client.get("/api/characters")
    assert list_again.status_code == 200
    assert list_again.json()["items"] == []
