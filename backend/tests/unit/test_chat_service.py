"""Unit tests for chat service (US1 / T025, US2 / T043)."""

from __future__ import annotations

import pytest
from app.models.message import (
    DEFAULT_CONVERSATION_ID,
    Message,
    MessageRole,
    MessageStatus,
)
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


async def test_pending_to_failed_discards_partial_content(
    db_session: AsyncSession,
    fake_llm: FakeLLMClient,
) -> None:
    """pending → failed clears partial buffer; error fields are user-safe."""
    partial = "Обрывок ответа"
    fake_llm.chunks = [partial]
    fake_llm.fail_after = 1
    service = ChatService(session=db_session, llm_client=fake_llm)
    user_message = await service.create_user_message("Упади пожалуйста")

    events: list[str] = []
    async for event in service.stream_reply(user_message.id):
        events.append(event)

    assert any("reply_failed" in event for event in events)
    assert not any("reply_completed" in event for event in events)

    history = await service.list_messages()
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
    fake_llm.chunks = ["Сбой"]
    fake_llm.fail_after = 1
    service = ChatService(session=db_session, llm_client=fake_llm)
    user_message = await service.create_user_message("Нужен retry")

    async for _event in service.stream_reply(user_message.id):
        pass

    history_after_fail = await service.list_messages()
    failed_replies = [
        item
        for item in history_after_fail
        if item.role == "character" and item.status == "failed"
    ]
    assert len(failed_replies) == 1

    pending_reply = await service.retry_reply(user_message.id)
    assert pending_reply.role == "character"
    assert pending_reply.status == "pending"
    assert pending_reply.reply_to_message_id == user_message.id
    assert pending_reply.content == ""
    assert pending_reply.error is None

    history_after_retry = await service.list_messages()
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
    fake_llm.chunks = ["После ", "рестарта"]
    service = ChatService(session=db_session, llm_client=fake_llm)
    user_message = await service.create_user_message("Доресай")

    orphan = Message(
        role=MessageRole.CHARACTER,
        content="недописано",
        status=MessageStatus.PENDING,
        reply_to_message_id=user_message.id,
        conversation_id=DEFAULT_CONVERSATION_ID,
    )
    db_session.add(orphan)
    await db_session.commit()
    await db_session.refresh(orphan)

    reply = await service.generate_reply(user_message.id)

    assert reply.role == "character"
    assert reply.status == "completed"
    assert reply.content == "После рестарта"
    assert reply.reply_to_message_id == user_message.id

    history = await service.list_messages()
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
    service = ChatService(session=db_session, llm_client=fake_llm)

    with pytest.raises(ValueError):
        await service.create_user_message(content)

    history = await service.list_messages()
    assert history == []
