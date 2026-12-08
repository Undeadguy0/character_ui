"""Chat HTTP routes: persist messages, history, and SSE reply streaming."""

from __future__ import annotations

from fastapi import APIRouter, status
from fastapi.responses import StreamingResponse

from app.dependencies import ChatServiceDep
from app.schemas.chat import (
    CreateMessageRequest,
    MessageListResponse,
    MessageResponse,
)

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post(
    "/messages",
    status_code=status.HTTP_201_CREATED,
    response_model=MessageResponse,
)
async def create_message(
    body: CreateMessageRequest,
    chat_service: ChatServiceDep,
) -> MessageResponse:
    """Persist a user message before reply generation starts."""
    message = await chat_service.create_user_message(body.content)
    return MessageResponse(message=message)


@router.get("/messages", response_model=MessageListResponse)
async def list_messages(chat_service: ChatServiceDep) -> MessageListResponse:
    """Return conversation history in chronological order."""
    messages = await chat_service.list_messages()
    return MessageListResponse(messages=messages)


@router.get("/messages/{message_id}/reply/stream")
async def stream_reply(
    message_id: str,
    chat_service: ChatServiceDep,
) -> StreamingResponse:
    """Stream character reply SSE events for a persisted user message."""
    return StreamingResponse(
        chat_service.stream_reply(message_id),
        media_type="text/event-stream",
    )
