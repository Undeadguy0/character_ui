"""Unit tests for chat service happy path (US1 / T025)."""

from __future__ import annotations

from app.services.chat_service import ChatService
from sqlalchemy.ext.asyncio import AsyncSession

from tests.conftest import FakeLLMClient


async def test_create_user_message_is_persisted(
    db_session: AsyncSession,
    fake_llm: FakeLLMClient,
) -> None:
    """Validated user text is stored as a completed user message before reply."""
    service = ChatService(session=db_session, llm_client=fake_llm)

    message = await service.create_user_message("Привет!")

    assert message.role == "user"
    assert message.status == "completed"
    assert message.content == "Привет!"
    assert message.id
    assert message.reply_to_message_id is None
    assert message.error is None

    history = await service.list_messages()
    assert len(history) == 1
    assert history[0].id == message.id
    assert history[0].content == "Привет!"
    assert history[0].status == "completed"


async def test_generate_reply_returns_completed_character_message(
    db_session: AsyncSession,
    fake_llm: FakeLLMClient,
) -> None:
    """Stub LLM chunks are assembled into a completed character reply."""
    fake_llm.chunks = ["Привет! ", "Как дела?"]
    service = ChatService(session=db_session, llm_client=fake_llm)
    user_message = await service.create_user_message("Здравствуй")

    reply = await service.generate_reply(user_message.id)

    assert reply.role == "character"
    assert reply.status == "completed"
    assert reply.content == "Привет! Как дела?"
    assert reply.reply_to_message_id == user_message.id
    assert reply.error is None
    assert reply.id
    assert reply.id != user_message.id

    assert len(fake_llm.calls) == 1

    history = await service.list_messages()
    assert [item.role for item in history] == ["user", "character"]
    character = history[1]
    assert character.id == reply.id
    assert character.content == "Привет! Как дела?"
    assert character.status == "completed"
    assert character.reply_to_message_id == user_message.id
