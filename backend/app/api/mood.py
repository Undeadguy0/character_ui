"""Mood HTTP routes: current decayed mood state and change journal (read-only)."""

from __future__ import annotations

from fastapi import APIRouter, Query, status
from fastapi.responses import JSONResponse

from app.dependencies import CharacterByIdDep, MoodServiceDep
from app.schemas.chat import ErrorObject, ErrorResponse
from app.schemas.mood import (
    EmotionLogEntry,
    MoodJournalResponse,
    MoodStateResponse,
    MoodValues,
)
from app.schemas.mood import MoodState as MoodStateSchema

router = APIRouter(prefix="/api", tags=["mood"])

_JOURNAL_LIMIT_MIN = 1
_JOURNAL_LIMIT_MAX = 200
_JOURNAL_LIMIT_DEFAULT = 50


def _error_response(status_code: int, *, code: str, message: str) -> JSONResponse:
    """Build a contract-shaped ErrorResponse JSON body."""
    payload = ErrorResponse(error=ErrorObject(code=code, message=message))
    return JSONResponse(status_code=status_code, content=payload.model_dump())


@router.get(
    "/characters/{character_id}/mood",
    response_model=MoodStateResponse,
)
async def get_mood(
    character: CharacterByIdDep,
    mood_service: MoodServiceDep,
) -> MoodStateResponse:
    """Return the character mood after time-based settling toward baseline."""
    state = await mood_service.read_state(character.id)
    return MoodStateResponse(
        mood=MoodStateSchema(
            character_id=state.character_id,
            values=MoodValues(
                joy=state.joy,
                anger=state.anger,
                sadness=state.sadness,
                fear=state.fear,
                interest=state.interest,
                trust=state.trust,
            ),
            updated_at=state.updated_at,
        ),
    )


@router.get("/characters/{character_id}/mood/journal", response_model=None)
async def get_mood_journal(
    character: CharacterByIdDep,
    mood_service: MoodServiceDep,
    limit: int = Query(default=_JOURNAL_LIMIT_DEFAULT),
) -> MoodJournalResponse | JSONResponse:
    """Return mood journal entries newest-first (created_at desc, id tie-break)."""
    if limit < _JOURNAL_LIMIT_MIN or limit > _JOURNAL_LIMIT_MAX:
        return _error_response(
            status.HTTP_400_BAD_REQUEST,
            code="invalid_limit",
            message=(
                f"Параметр limit должен быть от {_JOURNAL_LIMIT_MIN} "
                f"до {_JOURNAL_LIMIT_MAX}."
            ),
        )

    rows = await mood_service.list_journal(character.id, limit=limit)
    items = [
        EmotionLogEntry(
            id=row.id,
            character_id=row.character_id,
            message_id=row.message_id,
            source_type=row.source_type.value,
            axis=row.axis.value,
            delta_applied=row.delta_applied,
            confidence=row.confidence,
            reason=row.reason,
            evaluator_provider=row.evaluator_provider,
            created_at=row.created_at,
        )
        for row in rows
    ]
    return MoodJournalResponse(items=items)
