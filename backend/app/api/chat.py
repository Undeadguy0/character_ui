"""Chat HTTP routes: persist messages, history, and SSE reply streaming."""

from __future__ import annotations

from fastapi import APIRouter, status
from fastapi.responses import JSONResponse, StreamingResponse

from app.dependencies import ChatServiceDep
from app.schemas.chat import (
    CreateMessageRequest,
    ErrorObject,
    ErrorResponse,
    MessageListResponse,
    MessageResponse,
    RetryAcceptedResponse,
)
from app.services.chat_service import (
    ChatServiceError,
    MessageNotFoundError,
    ReplyConflictError,
)

router = APIRouter(prefix="/api/chat", tags=["chat"])


def _error_response(status_code: int, *, code: str, message: str) -> JSONResponse:
    """Build a contract-shaped ErrorResponse JSON body."""
    payload = ErrorResponse(error=ErrorObject(code=code, message=message))
    return JSONResponse(status_code=status_code, content=payload.model_dump())


@router.post(
    "/messages",
    status_code=status.HTTP_201_CREATED,
    response_model=None,
)
async def create_message(
    body: CreateMessageRequest,
    chat_service: ChatServiceDep,
) -> MessageResponse | JSONResponse:
    """Persist a user message before reply generation starts."""
    try:
        message = await chat_service.create_user_message(body.content)
    except ValueError:
        return _error_response(
            status.HTTP_400_BAD_REQUEST,
            code="invalid_message",
            message="Сообщение не может быть пустым.",
        )
    return MessageResponse(message=message)


@router.get("/messages", response_model=MessageListResponse)
async def list_messages(chat_service: ChatServiceDep) -> MessageListResponse:
    """Return conversation history in chronological order."""
    messages = await chat_service.list_messages()
    return MessageListResponse(messages=messages)


@router.get("/messages/{message_id}/reply/stream", response_model=None)
async def stream_reply(
    message_id: str,
    chat_service: ChatServiceDep,
) -> StreamingResponse | JSONResponse:
    """Stream character reply SSE events for a persisted user message."""
    try:
        events = await chat_service.start_reply_stream(message_id)
    except MessageNotFoundError as exc:
        return _error_response(
            status.HTTP_404_NOT_FOUND,
            code=exc.code,
            message=exc.message,
        )
    except ReplyConflictError as exc:
        return _error_response(
            status.HTTP_409_CONFLICT,
            code=exc.code,
            message=exc.message,
        )
    return StreamingResponse(
        events,
        media_type="text/event-stream",
    )


@router.post(
    "/messages/{message_id}/retry",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=None,
)
async def retry_reply(
    message_id: str,
    chat_service: ChatServiceDep,
) -> RetryAcceptedResponse | JSONResponse:
    """Accept a retry for a failed reply on the same user message."""
    try:
        await chat_service.retry_reply(message_id)
    except MessageNotFoundError as exc:
        return _error_response(
            status.HTTP_404_NOT_FOUND,
            code=exc.code,
            message=exc.message,
        )
    except ReplyConflictError as exc:
        return _error_response(
            status.HTTP_409_CONFLICT,
            code=exc.code,
            message=exc.message,
        )
    except ChatServiceError as exc:
        return _error_response(
            status.HTTP_400_BAD_REQUEST,
            code=exc.code,
            message=exc.message,
        )

    return RetryAcceptedResponse(
        message_id=message_id,
        status="pending",
        stream_url=f"/api/chat/messages/{message_id}/reply/stream",
    )
