"""Integration tests: user message persisted before LLM (US2 / T040)."""

from __future__ import annotations

from collections.abc import AsyncIterator, Mapping, Sequence
from datetime import UTC, datetime
from typing import Any

from app.models.character import CharacterProfile
from app.models.conversation import Conversation
from app.models.message import Message, MessageRole, MessageStatus
from app.services.chat_service import ChatService
from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tests.conftest import FakeLLMClient


class _AssertPersistedThenFailLLM:
    """LLM double that asserts the user row is committed, then fails."""

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        *,
        expected_content: str,
    ) -> None:
        self._session_factory = session_factory
        self._expected_content = expected_content
        self.calls: list[list[Mapping[str, Any]]] = []
        self.saw_committed_user_message = False

    async def stream_chat(
        self,
        messages: Sequence[Mapping[str, Any]],
        *,
        model: str | None = None,
    ) -> AsyncIterator[str]:
        del model
        self.calls.append([dict(item) for item in messages])
        async with self._session_factory() as session:
            stmt = (
                select(func.count())
                .select_from(Message)
                .where(
                    Message.role == MessageRole.USER,
                    Message.content == self._expected_content,
                    Message.status == MessageStatus.COMPLETED,
                )
            )
            count = await session.scalar(stmt)
            self.saw_committed_user_message = count == 1
        raise RuntimeError("simulated LLM failure after persist check")
        yield  # pragma: no cover — makes this an async generator


async def test_user_message_committed_before_llm_call(
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """User message is committed in DB before the LLM client is invoked."""
    expected = "Сообщение до LLM"
    observing_llm = _AssertPersistedThenFailLLM(
        session_factory,
        expected_content=expected,
    )

    now = datetime.now(UTC)
    character_id = "char-persist"
    conversation_id = "conv-persist"
    async with session_factory() as session:
        session.add(
            CharacterProfile(
                id=character_id,
                name="Тест",
                system_prompt="",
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
                created_at=now,
                updated_at=now,
            )
        )
        session.add(
            Conversation(
                id=conversation_id,
                character_id=character_id,
                title="Тест",
                created_at=now,
                updated_at=now,
            )
        )
        await session.commit()

    async with session_factory() as session:
        service = ChatService(session=session, llm_client=observing_llm)
        user_message = await service.create_user_message(
            expected,
            character_id=character_id,
            conversation_id=conversation_id,
        )
        assert user_message.status == "completed"
        assert observing_llm.calls == []

        events: list[str] = []
        try:
            async for event in service.stream_reply(
                user_message.id,
                character_id=character_id,
                conversation_id=conversation_id,
            ):
                events.append(event)
        except RuntimeError as exc:
            assert "simulated LLM failure" in str(exc)

    assert observing_llm.calls, "LLM must be invoked during stream_reply"
    assert observing_llm.saw_committed_user_message, (
        "user message must already be committed when LLM runs"
    )

    async with session_factory() as session:
        service = ChatService(session=session, llm_client=FakeLLMClient())
        history = await service.list_messages(
            character_id=character_id,
            conversation_id=conversation_id,
        )
    user_rows = [row for row in history if row.role == "user"]
    assert len(user_rows) == 1
    assert user_rows[0].id == user_message.id
    assert user_rows[0].content == expected
    assert user_rows[0].status == "completed"


async def test_llm_failure_still_leaves_user_message_in_history(
    client: AsyncClient,
    fake_llm: FakeLLMClient,
) -> None:
    """After a failed reply stream, the original user message remains in history."""
    fake_llm.chunks = ["Частичный "]
    fake_llm.fail_after = 1

    char_resp = await client.post(
        "/api/characters",
        json={"name": "Тест", "city": "Калининград", "country": "Россия"},
    )
    assert char_resp.status_code == 201
    character_id = char_resp.json()["character"]["id"]
    conv_resp = await client.post(
        f"/api/characters/{character_id}/conversations",
        json={"title": "Тест"},
    )
    assert conv_resp.status_code == 201
    conversation_id = conv_resp.json()["conversation"]["id"]

    create_response = await client.post(
        f"/api/conversations/{conversation_id}/messages",
        json={"content": "Не потеряй меня"},
    )
    assert create_response.status_code == 201
    message_id = create_response.json()["message"]["id"]
    assert fake_llm.calls == []

    pre_history = await client.get(f"/api/conversations/{conversation_id}/messages")
    assert pre_history.status_code == 200
    pre_messages = pre_history.json()["messages"]
    assert len(pre_messages) == 1
    assert pre_messages[0]["id"] == message_id
    assert pre_messages[0]["role"] == "user"
    assert pre_messages[0]["status"] == "completed"

    try:
        async with client.stream(
            "GET",
            f"/api/conversations/{conversation_id}/messages/{message_id}/reply/stream",
        ) as stream_response:
            assert stream_response.status_code == 200
            async for _text in stream_response.aiter_text():
                pass
    except Exception:
        # Unhandled LLM errors may abort the ASGI stream until failure handling
        # (T044/T046) emits reply_failed cleanly.
        pass

    assert len(fake_llm.calls) == 1

    history_response = await client.get(
        f"/api/conversations/{conversation_id}/messages"
    )
    assert history_response.status_code == 200
    messages = history_response.json()["messages"]
    user_messages = [item for item in messages if item["role"] == "user"]
    assert len(user_messages) == 1
    assert user_messages[0]["id"] == message_id
    assert user_messages[0]["content"] == "Не потеряй меня"
    assert user_messages[0]["status"] == "completed"
