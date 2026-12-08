"""Chat orchestration: persist user messages, stream LLM replies, list history."""

from __future__ import annotations

from collections.abc import AsyncIterator, Mapping, Sequence
from typing import Any, Protocol

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.llm.prompts import build_stub_reply_messages
from app.models.message import DEFAULT_CONVERSATION_ID, MessageRole, MessageStatus
from app.models.message import Message as MessageModel
from app.schemas.chat import ErrorObject
from app.schemas.chat import Message as MessageDTO
from app.utils import sse


class SupportsStreamChat(Protocol):
    """Minimal LLM client surface used by ChatService."""

    def stream_chat(
        self,
        messages: Sequence[Mapping[str, Any]],
        *,
        model: str | None = None,
    ) -> AsyncIterator[str]: ...


class ChatService:
    """Persist-before-generate chat flow for the default conversation."""

    def __init__(
        self,
        *,
        session: AsyncSession,
        llm_client: SupportsStreamChat,
    ) -> None:
        self._session = session
        self._llm_client = llm_client

    async def create_user_message(self, content: str) -> MessageDTO:
        """Store a completed user message before reply generation starts."""
        message = MessageModel(
            role=MessageRole.USER,
            content=content,
            status=MessageStatus.COMPLETED,
            conversation_id=DEFAULT_CONVERSATION_ID,
        )
        self._session.add(message)
        await self._session.commit()
        await self._session.refresh(message)
        return self._to_dto(message)

    async def generate_reply(self, user_message_id: str) -> MessageDTO:
        """Create a pending character reply, stream the LLM, persist completed."""
        async for _event in self.stream_reply(user_message_id):
            pass
        reply = await self._latest_reply_for(user_message_id)
        if reply is None:
            msg = f"No character reply found for user message {user_message_id!r}"
            raise RuntimeError(msg)
        return self._to_dto(reply)

    async def stream_reply(self, user_message_id: str) -> AsyncIterator[str]:
        """Yield SSE events while generating a character reply."""
        user_message = await self._get_user_message(user_message_id)
        reply = MessageModel(
            role=MessageRole.CHARACTER,
            content="",
            status=MessageStatus.PENDING,
            reply_to_message_id=user_message.id,
            conversation_id=user_message.conversation_id,
        )
        self._session.add(reply)
        await self._session.commit()
        await self._session.refresh(reply)

        yield sse.reply_started(
            message_id=user_message.id,
            reply_message_id=reply.id,
        )

        history = await self._history_for_prompt(user_message_id=user_message.id)
        prompt_messages = build_stub_reply_messages(history, user_message.content)

        parts: list[str] = []
        async for delta in self._llm_client.stream_chat(prompt_messages):
            parts.append(delta)
            yield sse.reply_chunk(
                message_id=user_message.id,
                reply_message_id=reply.id,
                delta=delta,
            )

        content = "".join(parts)
        reply.content = content
        reply.status = MessageStatus.COMPLETED
        await self._session.commit()
        await self._session.refresh(reply)

        yield sse.reply_completed(
            message_id=user_message.id,
            reply_message_id=reply.id,
            content=content,
        )

    async def list_messages(self) -> list[MessageDTO]:
        """Return default-conversation messages in chronological order."""
        rows = await self._load_messages()
        return [self._to_dto(row) for row in rows]

    async def _get_user_message(self, user_message_id: str) -> MessageModel:
        message = await self._session.get(MessageModel, user_message_id)
        if message is None or message.role != MessageRole.USER:
            raise ValueError(f"User message not found: {user_message_id!r}")
        return message

    async def _latest_reply_for(self, user_message_id: str) -> MessageModel | None:
        stmt = (
            select(MessageModel)
            .where(MessageModel.reply_to_message_id == user_message_id)
            .order_by(MessageModel.created_at.desc(), MessageModel.id.desc())
            .limit(1)
        )
        return await self._session.scalar(stmt)

    async def _load_messages(self) -> list[MessageModel]:
        stmt = (
            select(MessageModel)
            .where(MessageModel.conversation_id == DEFAULT_CONVERSATION_ID)
            .order_by(MessageModel.created_at, MessageModel.id)
        )
        result = await self._session.scalars(stmt)
        return list(result.all())

    async def _history_for_prompt(
        self,
        *,
        user_message_id: str,
    ) -> list[dict[str, str]]:
        """Prior completed turns, excluding the current user message and its replies."""
        history: list[dict[str, str]] = []
        for row in await self._load_messages():
            if row.id == user_message_id:
                continue
            if row.reply_to_message_id == user_message_id:
                continue
            if row.status != MessageStatus.COMPLETED:
                continue
            history.append({"role": str(row.role), "content": row.content})
        return history

    @staticmethod
    def _to_dto(row: MessageModel) -> MessageDTO:
        error: ErrorObject | None = None
        if row.error_code is not None:
            error = ErrorObject(
                code=row.error_code,
                message=row.error_message or "",
            )
        return MessageDTO(
            id=row.id,
            role=row.role.value,  # type: ignore[arg-type]
            content=row.content,
            status=row.status.value,  # type: ignore[arg-type]
            reply_to_message_id=row.reply_to_message_id,
            error=error,
            created_at=row.created_at,
        )
