"""Timeline HTTP routes: list fictional life stories and trigger gap generation."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Body, Query, status
from fastapi.responses import JSONResponse

from app.dependencies import StoryServiceDep
from app.models.character import DEFAULT_CHARACTER_ID
from app.models.message import DEFAULT_CONVERSATION_ID
from app.models.story import StoryEvent
from app.schemas.chat import ErrorObject, ErrorResponse
from app.schemas.story import (
    StoryEvent as StoryEventSchema,
)
from app.schemas.story import (
    StoryGenerateRequest,
    StoryGenerateResponse,
    StoryTimelineResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/stories", tags=["stories"])

_LIMIT_MIN = 1
_LIMIT_MAX = 200
_LIMIT_DEFAULT = 50
_OPTIONAL_GENERATE_BODY = Body(default=None)


def _error_response(status_code: int, *, code: str, message: str) -> JSONResponse:
    """Build a contract-shaped ErrorResponse JSON body."""
    payload = ErrorResponse(error=ErrorObject(code=code, message=message))
    return JSONResponse(status_code=status_code, content=payload.model_dump())


def _to_story_schema(event: StoryEvent) -> StoryEventSchema:
    """Map an ORM story event to the API schema."""
    return StoryEventSchema(
        id=event.id,
        character_id=event.character_id,
        happened_at=event.happened_at,
        gap_start_at=event.gap_start_at,
        gap_end_at=event.gap_end_at,
        title=event.title,
        content=event.content,
        is_fiction=True,
        participants=list(event.participants or []),
        contradiction_note=event.contradiction_note,
        mood_effect_summary=event.mood_effect_summary,
        created_at=event.created_at,
    )


@router.get("", response_model=None)
async def list_stories(
    story_service: StoryServiceDep,
    limit: int = Query(default=_LIMIT_DEFAULT),
) -> StoryTimelineResponse | JSONResponse:
    """Return fictional timeline entries for the default character."""
    if limit < _LIMIT_MIN or limit > _LIMIT_MAX:
        return _error_response(
            status.HTTP_400_BAD_REQUEST,
            code="invalid_limit",
            message=(
                f"Параметр limit должен быть от {_LIMIT_MIN} до {_LIMIT_MAX}."
            ),
        )

    try:
        events = await story_service.list_stories(
            character_id=DEFAULT_CHARACTER_ID,
            conversation_id=DEFAULT_CONVERSATION_ID,
            limit=limit,
        )
    except Exception:
        logger.exception("Failed to list story timeline")
        return _error_response(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            code="internal_error",
            message="Не удалось загрузить таймлайн историй.",
        )

    return StoryTimelineResponse(items=[_to_story_schema(event) for event in events])


@router.post("/generate", response_model=None)
async def generate_stories(
    story_service: StoryServiceDep,
    request: StoryGenerateRequest | None = _OPTIONAL_GENERATE_BODY,
) -> StoryGenerateResponse | JSONResponse:
    """Generate fictional life stories for the elapsed interaction gap."""
    payload = request or StoryGenerateRequest()

    try:
        result = await story_service.generate_for_gap(
            character_id=DEFAULT_CHARACTER_ID,
            conversation_id=DEFAULT_CONVERSATION_ID,
            now=payload.now,
        )
    except Exception:
        logger.exception("Failed to generate stories for interaction gap")
        return _error_response(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            code="internal_error",
            message="Не удалось сгенерировать истории персонажа.",
        )

    return StoryGenerateResponse(
        created=result.created,
        skipped_reason=result.skipped_reason,
        items=[_to_story_schema(event) for event in result.items],
    )
