"""Memory HTTP routes: list and delete active memory facts."""

from __future__ import annotations

from fastapi import APIRouter, Query, Response, status
from fastapi.responses import JSONResponse

from app.dependencies import DbSession, MemoryServiceDep
from app.models.character import DEFAULT_CHARACTER_ID
from app.models.message import DEFAULT_CONVERSATION_ID
from app.schemas.chat import ErrorObject, ErrorResponse
from app.schemas.memory import MemoryFact as MemoryFactSchema
from app.schemas.memory import MemoryListResponse

router = APIRouter(prefix="/api/memory", tags=["memory"])

_LIMIT_MIN = 1
_LIMIT_MAX = 200
_LIMIT_DEFAULT = 100


def _error_response(status_code: int, *, code: str, message: str) -> JSONResponse:
    """Build a contract-shaped ErrorResponse JSON body."""
    payload = ErrorResponse(error=ErrorObject(code=code, message=message))
    return JSONResponse(status_code=status_code, content=payload.model_dump())


@router.get("", response_model=None)
async def list_memory_facts(
    db: DbSession,
    memory_service: MemoryServiceDep,
    limit: int = Query(default=_LIMIT_DEFAULT),
) -> MemoryListResponse | JSONResponse:
    """Return active memory facts for the default character/conversation."""
    if limit < _LIMIT_MIN or limit > _LIMIT_MAX:
        return _error_response(
            status.HTTP_400_BAD_REQUEST,
            code="invalid_limit",
            message=(f"Параметр limit должен быть от {_LIMIT_MIN} до {_LIMIT_MAX}."),
        )

    facts = await memory_service.list_active_facts(
        db,
        character_id=DEFAULT_CHARACTER_ID,
        conversation_id=DEFAULT_CONVERSATION_ID,
        limit=limit,
    )
    items = [
        MemoryFactSchema(
            id=fact.id,
            character_id=fact.character_id,
            subject_type=fact.subject_type.value,
            subject_name=fact.subject_name,
            content=fact.content,
            importance=fact.importance,
            source_message_id=fact.source_message_id,
            created_at=fact.created_at,
            updated_at=fact.updated_at,
            last_seen_at=fact.last_seen_at,
        )
        for fact in facts
    ]
    return MemoryListResponse(items=items)


@router.delete(
    "/{fact_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
)
async def delete_memory_fact(
    fact_id: str,
    db: DbSession,
    memory_service: MemoryServiceDep,
) -> Response | JSONResponse:
    """Delete a memory fact from active memory."""
    deleted = await memory_service.delete_fact(
        db,
        fact_id=fact_id,
        character_id=DEFAULT_CHARACTER_ID,
        conversation_id=DEFAULT_CONVERSATION_ID,
    )
    if not deleted:
        return _error_response(
            status.HTTP_404_NOT_FOUND,
            code="memory_fact_not_found",
            message="Факт памяти не найден.",
        )

    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
