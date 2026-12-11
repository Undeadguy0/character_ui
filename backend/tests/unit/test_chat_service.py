"""Unit tests for chat service (US1 / T025, US2 / T043, 008 / T024)."""

from __future__ import annotations

import asyncio
from typing import Any

# Register ORM tables on Base.metadata before db_engine create_all.
import app.models.character  # noqa: F401
import app.models.character_friend  # noqa: F401
import app.models.conversation  # noqa: F401
import app.models.emotion_log  # noqa: F401
import app.models.memory  # noqa: F401
import app.models.message  # noqa: F401
import app.models.mood  # noqa: F401
import pytest
from app.models.character import CharacterProfile
from app.models.character_friend import CharacterFriend
from app.models.conversation import Conversation
from app.models.message import Message, MessageRole, MessageStatus
from app.services.chat_service import ChatService
from app.services.memory_service import MemoryContext
from sqlalchemy.ext.asyncio import AsyncSession

from tests.conftest import FakeLLMClient


def make_character_profile(
    *,
    character_id: str = "char-1",
    name: str = "Алиса",
    system_prompt: str = "",
    backstory: str | None = "Выросла в портовом городе и любит море.",
    lore: str | None = "Ведёт дневник путешествий.",
    city: str | None = "Калининград",
    country: str | None = "Россия",
) -> CharacterProfile:
    """Create a minimal valid character profile for unit tests."""
    return CharacterProfile(
        id=character_id,
        name=name,
        system_prompt=system_prompt,
        backstory=backstory,
        lore=lore,
        city=city,
        country=country,
        baseline_joy=0.5,
        baseline_anger=0.1,
        baseline_sadness=0.1,
        baseline_fear=0.1,
        baseline_interest=0.5,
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


async def seed_character_context(
    db_session: AsyncSession,
    *,
    character_id: str = "char-1",
    conversation_id: str = "conv-1",
    name: str = "Алиса",
    system_prompt: str = "",
    friends: list[dict[str, str | None]] | None = None,
) -> tuple[CharacterProfile, Conversation]:
    """Persist a character + conversation (and optional friends) for tests."""
    profile = make_character_profile(
        character_id=character_id,
        name=name,
        system_prompt=system_prompt,
    )
    conversation = Conversation(
        id=conversation_id,
        character_id=character_id,
        title="Тестовый чат",
    )
    db_session.add(profile)
    db_session.add(conversation)
    for friend in friends or []:
        db_session.add(
            CharacterFriend(
                character_id=character_id,
                name=friend["name"],
                relationship=friend.get("relationship"),
                notes=friend.get("notes"),
            )
        )
    await db_session.commit()
    await db_session.refresh(profile)
    await db_session.refresh(conversation)
    return profile, conversation


class RecordingMemoryService:
    """Memory service test double that records explicit context arguments."""

    def __init__(self) -> None:
        self.load_calls: list[dict[str, Any]] = []
        self.process_calls: list[dict[str, Any]] = []

    async def load_memory_context(self, *args: Any, **kwargs: Any) -> MemoryContext:
        self.load_calls.append({"args": args, "kwargs": kwargs})
        return MemoryContext(facts=[], summary_text=None)

    async def process_completed_exchange(self, *args: Any, **kwargs: Any) -> None:
        self.process_calls.append({"args": args, "kwargs": kwargs})


async def _drain_background_tasks() -> None:
    """Give scheduled background tasks a chance to run."""
    await asyncio.sleep(0)
    await asyncio.sleep(0)


async def test_create_user_message_is_persisted(
    db_session: AsyncSession,
    fake_llm: FakeLLMClient,
) -> None:
    """Validated user text is stored as a completed user message before reply."""
    await seed_character_context(
        db_session, character_id="char-1", conversation_id="conv-1"
    )
    service = ChatService(session=db_session, llm_client=fake_llm)

    message = await service.create_user_message(
        "Привет!",
        character_id="char-1",
        conversation_id="conv-1",
    )

    assert message.role == "user"
    assert message.status == "completed"
    assert message.content == "Привет!"
    assert message.id
    assert message.reply_to_message_id is None
    assert message.error is None

    history = await service.list_messages(
        character_id="char-1",
        conversation_id="conv-1",
    )
    assert len(history) == 1
    assert history[0].id == message.id
    assert history[0].content == "Привет!"
    assert history[0].status == "completed"


async def test_generate_reply_returns_completed_character_message(
    db_session: AsyncSession,
    fake_llm: FakeLLMClient,
) -> None:
    """Stub LLM chunks are assembled into a completed character reply."""
    await seed_character_context(
        db_session,
        character_id="char-1",
        conversation_id="conv-1",
        name="Алиса",
        friends=[
            {
                "name": "Борис",
                "relationship": "старый друг",
                "notes": "инженер",
            }
        ],
    )
    fake_llm.chunks = ["Привет! ", "Как дела?"]
    memory = RecordingMemoryService()
    service = ChatService(
        session=db_session,
        llm_client=fake_llm,
        memory_service=memory,
    )
    user_message = await service.create_user_message(
        "Здравствуй",
        character_id="char-1",
        conversation_id="conv-1",
    )

    reply = await service.generate_reply(
        user_message.id,
        character_id="char-1",
        conversation_id="conv-1",
    )

    assert reply.role == "character"
    assert reply.status == "completed"
    assert reply.content == "Привет! Как дела?"
    assert reply.reply_to_message_id == user_message.id
    assert reply.error is None
    assert reply.id
    assert reply.id != user_message.id

    assert len(fake_llm.calls) == 1
    prompt = fake_llm.calls[0]
    assert [m["role"] for m in prompt[:2]] == ["system", "system"]
    # Persona fallback is wired through prompt builder when system_prompt is empty.
    from app.llm.prompts import load_character_system_prompt

    assert prompt[0]["content"] == load_character_system_prompt()
    # Character meta block contains explicit character identity/friends.
    meta = prompt[1]["content"]
    assert "Имя: Алиса" in meta
    assert "Биография: Выросла в портовом городе и любит море." in meta
    assert "Борис" in meta
    assert "старый друг" in meta

    history = await service.list_messages(
        character_id="char-1",
        conversation_id="conv-1",
    )
    assert [item.role for item in history] == ["user", "character"]
    character = history[1]
    assert character.id == reply.id
    assert character.content == "Привет! Как дела?"
    assert character.status == "completed"
    assert character.reply_to_message_id == user_message.id

    await _drain_background_tasks()
    assert len(memory.process_calls) == 1
    process_kwargs = memory.process_calls[0]["kwargs"]
    assert process_kwargs["character_id"] == "char-1"
    assert process_kwargs["conversation_id"] == "conv-1"
    assert process_kwargs["character_name"] == "Алиса"
    assert process_kwargs["known_friends"] == ["Борис"]
    assert process_kwargs["character_name"] != "Персонаж"


async def test_pending_to_failed_discards_partial_content(
    db_session: AsyncSession,
    fake_llm: FakeLLMClient,
) -> None:
    """pending → failed clears partial buffer; error fields are user-safe."""
    await seed_character_context(
        db_session, character_id="char-1", conversation_id="conv-1"
    )
    partial = "Обрывок ответа"
    fake_llm.chunks = [partial]
    fake_llm.fail_after = 1
    service = ChatService(session=db_session, llm_client=fake_llm)
    user_message = await service.create_user_message(
        "Упади пожалуйста",
        character_id="char-1",
        conversation_id="conv-1",
    )

    events: list[str] = []
    async for event in service.stream_reply(
        user_message.id,
        character_id="char-1",
        conversation_id="conv-1",
    ):
        events.append(event)

    assert any("reply_failed" in event for event in events)
    assert not any("reply_completed" in event for event in events)

    history = await service.list_messages(
        character_id="char-1",
        conversation_id="conv-1",
    )
    character_messages = [item for item in history if item.role == "character"]
    assert len(character_messages) == 1
    failed = character_messages[0]
    assert failed.status == "failed"
    assert failed.content == ""
    assert failed.content != partial
    assert failed.reply_to_message_id == user_message.id
    assert failed.error is not None
    assert failed.error.code == "reply_generation_failed"
    assert failed.error.message
    assert "api_key" not in failed.error.message.lower()


async def test_failed_to_pending_retry_same_user_message(
    db_session: AsyncSession,
    fake_llm: FakeLLMClient,
) -> None:
    """failed → pending retry targets the same user message; no duplicate user row."""
    await seed_character_context(
        db_session, character_id="char-1", conversation_id="conv-1"
    )
    fake_llm.chunks = ["Сбой"]
    fake_llm.fail_after = 1
    service = ChatService(session=db_session, llm_client=fake_llm)
    user_message = await service.create_user_message(
        "Нужен retry",
        character_id="char-1",
        conversation_id="conv-1",
    )

    async for _event in service.stream_reply(
        user_message.id,
        character_id="char-1",
        conversation_id="conv-1",
    ):
        pass

    history_after_fail = await service.list_messages(
        character_id="char-1",
        conversation_id="conv-1",
    )
    failed_replies = [
        item
        for item in history_after_fail
        if item.role == "character" and item.status == "failed"
    ]
    assert len(failed_replies) == 1

    pending_reply = await service.retry_reply(
        user_message.id,
        character_id="char-1",
        conversation_id="conv-1",
    )
    assert pending_reply.role == "character"
    assert pending_reply.status == "pending"
    assert pending_reply.reply_to_message_id == user_message.id
    assert pending_reply.content == ""
    assert pending_reply.error is None

    history_after_retry = await service.list_messages(
        character_id="char-1",
        conversation_id="conv-1",
    )
    user_rows = [item for item in history_after_retry if item.role == "user"]
    assert len(user_rows) == 1
    assert user_rows[0].id == user_message.id

    pending_replies = [
        item
        for item in history_after_retry
        if item.role == "character" and item.status == "pending"
    ]
    assert len(pending_replies) == 1
    assert pending_replies[0].id == pending_reply.id
    assert pending_replies[0].reply_to_message_id == user_message.id


async def test_pending_interrupted_restarts_on_generate(
    db_session: AsyncSession,
    fake_llm: FakeLLMClient,
) -> None:
    """An orphaned pending reply is restarted for the same user message."""
    await seed_character_context(
        db_session, character_id="char-1", conversation_id="conv-1"
    )
    fake_llm.chunks = ["После ", "рестарта"]
    service = ChatService(session=db_session, llm_client=fake_llm)
    user_message = await service.create_user_message(
        "Доресай",
        character_id="char-1",
        conversation_id="conv-1",
    )

    orphan = Message(
        role=MessageRole.CHARACTER,
        content="недописано",
        status=MessageStatus.PENDING,
        reply_to_message_id=user_message.id,
        conversation_id="conv-1",
    )
    db_session.add(orphan)
    await db_session.commit()
    await db_session.refresh(orphan)

    reply = await service.generate_reply(
        user_message.id,
        character_id="char-1",
        conversation_id="conv-1",
    )

    assert reply.role == "character"
    assert reply.status == "completed"
    assert reply.content == "После рестарта"
    assert reply.reply_to_message_id == user_message.id

    history = await service.list_messages(
        character_id="char-1",
        conversation_id="conv-1",
    )
    user_rows = [item for item in history if item.role == "user"]
    assert len(user_rows) == 1
    assert user_rows[0].id == user_message.id

    pending = [
        item
        for item in history
        if item.role == "character" and item.status == "pending"
    ]
    assert pending == []
    completed = [
        item
        for item in history
        if item.role == "character" and item.status == "completed"
    ]
    assert len(completed) == 1
    assert completed[0].content == "После рестарта"


@pytest.mark.parametrize("content", ["", "   ", "\t\n"])
async def test_empty_or_whitespace_user_message_rejected(
    db_session: AsyncSession,
    fake_llm: FakeLLMClient,
    content: str,
) -> None:
    """Service rejects empty/whitespace-only user content (FR-013)."""
    await seed_character_context(
        db_session, character_id="char-1", conversation_id="conv-1"
    )
    service = ChatService(session=db_session, llm_client=fake_llm)

    with pytest.raises(ValueError):
        await service.create_user_message(
            content,
            character_id="char-1",
            conversation_id="conv-1",
        )

    history = await service.list_messages(
        character_id="char-1",
        conversation_id="conv-1",
    )
    assert history == []
