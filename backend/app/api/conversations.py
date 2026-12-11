"""Conversation and conversation-scoped chat HTTP routes.

Implements conversation CRUD and conversation message listing for Feature 008.
Chat send/stream/retry endpoints are added later (T023).
"""

from __future__ import annotations

from fastapi import APIRouter, status
from fastapi.responses import JSONResponse, Response
from sqlalchemy import select

from app.dependencies import ConversationServiceDep, DbSession
from app.models.conversation import Conversation as ConversationModel
from app.models.message import Message as MessageModel
from app.schemas.chat import (
    ErrorObject,
    ErrorResponse,
    Message,
    MessageListResponse,
)
from app.schemas.conversation import (
    Conversation,
    ConversationCreateRequest,
    ConversationListResponse,
    ConversationResponse,
    ConversationUpdateRequest,
)
from app.services.character_service import CharacterNotFoundError
from app.services.conversation_service import (
    ConversationNotFoundError,
    ConversationService,
)

router = APIRouter(tags=["conversations"])


def _error_response(status_code: int, *, code: str, message: str) -> JSONResponse:
    """Build a contract-shaped error envelope."""
    payload = ErrorResponse(error=ErrorObject(code=code, message=message))
    return JSONResponse(status_code=status_code, content=payload.model_dump())


def _to_conversation_dto(conversation: ConversationModel) -> Conversation:
    """Map ORM conversation to API schema."""
    return Conversation(
        id=conversation.id,
        character_id=conversation.character_id,
        title=conversation.title,
        created_at=conversation.created_at,
        updated_at=conversation.updated_at,
    )


def _to_message_dto(message: MessageModel) -> Message:
    """Map ORM message to API schema."""
    error: ErrorObject | None = None
    if message.error_code is not None or message.error_message is not None:
        error = ErrorObject(
            code=message.error_code or "unknown_error",
            message=message.error_message or "Произошла ошибка.",
        )
    return Message(
        id=message.id,
        role=message.role.value,
        content=message.content,
        status=message.status.value,
        type=message.message_type.value,
        reply_to_message_id=message.reply_to_message_id,
        error=error,
        source_name=message.source_name,
        original_url=message.original_url,
        title=message.title,
        summary=message.summary,
        is_fiction=message.is_fiction,
        created_at=message.created_at,
    )


async def _get_conversation_or_404(
    service: ConversationService,
    conversation_id: str,
) -> ConversationModel | JSONResponse:
    """Return conversation or a 404 JSON error response."""
    try:
        return await service.get_conversation(conversation_id)
    except ConversationNotFoundError:
        return _error_response(
            status.HTTP_404_NOT_FOUND,
            code="conversation_not_found",
            message="Чат не найден.",
        )


@router.get(
    "/api/characters/{character_id}/conversations",
    response_model=None,
)
async def list_conversations(
    character_id: str,
    conversation_service: ConversationServiceDep,
) -> ConversationListResponse | JSONResponse:
    """Return conversations for a character, newest updated first."""
    try:
        conversations = await conversation_service.list_conversations(character_id)
    except CharacterNotFoundError:
        return _error_response(
            status.HTTP_404_NOT_FOUND,
            code="character_not_found",
            message="Персонаж не найден.",
        )
    return ConversationListResponse(
        items=[_to_conversation_dto(conversation) for conversation in conversations]
    )


@router.post(
    "/api/characters/{character_id}/conversations",
    response_model=None,
    status_code=status.HTTP_201_CREATED,
)
async def create_conversation(
    character_id: str,
    body: ConversationCreateRequest,
    conversation_service: ConversationServiceDep,
) -> ConversationResponse | JSONResponse:
    """Create a new conversation for an existing character."""
    try:
        conversation = await conversation_service.create_conversation(
            character_id=character_id,
            title=body.title,
        )
    except CharacterNotFoundError:
        return _error_response(
            status.HTTP_404_NOT_FOUND,
            code="character_not_found",
            message="Персонаж не найден.",
        )
    return ConversationResponse(conversation=_to_conversation_dto(conversation))


@router.patch("/api/conversations/{conversation_id}", response_model=None)
async def patch_conversation(
    conversation_id: str,
    body: ConversationUpdateRequest,
    conversation_service: ConversationServiceDep,
) -> ConversationResponse | JSONResponse:
    """Update mutable conversation fields."""
    try:
        conversation = await conversation_service.update_conversation(
            conversation_id,
            title=body.title,
        )
    except ConversationNotFoundError:
        return _error_response(
            status.HTTP_404_NOT_FOUND,
            code="conversation_not_found",
            message="Чат не найден.",
        )
    return ConversationResponse(conversation=_to_conversation_dto(conversation))


@router.delete("/api/conversations/{conversation_id}", response_model=None)
async def delete_conversation(
    conversation_id: str,
    conversation_service: ConversationServiceDep,
) -> Response | JSONResponse:
    """Delete a conversation and its messages only."""
    try:
        await conversation_service.delete_conversation(conversation_id)
    except ConversationNotFoundError:
        return _error_response(
            status.HTTP_404_NOT_FOUND,
            code="conversation_not_found",
            message="Чат не найден.",
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/api/conversations/{conversation_id}/messages", response_model=None)
async def list_conversation_messages(
    conversation_id: str,
    conversation_service: ConversationServiceDep,
    session: DbSession,
) -> MessageListResponse | JSONResponse:
    """Return conversation messages in chronological order."""
    conversation = await _get_conversation_or_404(conversation_service, conversation_id)
    if isinstance(conversation, JSONResponse):
        return conversation

    stmt = (
        select(MessageModel)
        .where(MessageModel.conversation_id == conversation.id)
        .order_by(MessageModel.created_at.asc(), MessageModel.id.asc())
    )
    rows = list((await session.scalars(stmt)).all())
    return MessageListResponse(messages=[_to_message_dto(row) for row in rows])
