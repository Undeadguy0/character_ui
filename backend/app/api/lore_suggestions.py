"""Lore suggestion HTTP routes.

These endpoints allow explicit, user-requested lore/profile suggestions.
Suggestions are never generated implicitly during chat and canon is mutated
only after an explicit accept action.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Annotated

from fastapi import APIRouter, Body, Depends, Query, status
from fastapi.responses import JSONResponse

from app.dependencies import CharacterByIdDep, DbSession
from app.models.lore_suggestion import LoreSuggestionStatus as LoreSuggestionStatusModel
from app.schemas.character import Character as CharacterSchema
from app.schemas.chat import ErrorObject, ErrorResponse
from app.schemas.lore_suggestion import (
    LORE_SUGGESTION_GENERATION_FAILED,
    LORE_SUGGESTION_NO_SUGGESTIONS,
    CreateLoreSuggestionRequest,
    LoreSuggestionDecisionResponse,
    LoreSuggestionListResponse,
    LoreSuggestionResponse,
)
from app.schemas.lore_suggestion import (
    LoreSuggestion as LoreSuggestionSchema,
)
from app.schemas.lore_suggestion import (
    LoreSuggestionStatus as LoreSuggestionStatusLiteral,
)

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/characters/{character_id}/lore-suggestions",
    tags=["lore-suggestions"],
)

_OPTIONAL_CREATE_BODY = Body(default=None)

if TYPE_CHECKING:
    from app.models.character import CharacterProfile
    from app.models.lore_suggestion import LoreSuggestion as LoreSuggestionModel
    from app.services.lore_suggestion_service import LoreSuggestionService
else:
    CharacterProfile = object  # type: ignore[assignment,misc]
    LoreSuggestionModel = object  # type: ignore[assignment,misc]
    LoreSuggestionService = object  # type: ignore[assignment,misc]


def get_lore_suggestion_service(session: DbSession) -> LoreSuggestionService:
    """Build a lore suggestion service bound to the request DB session."""
    from app.services.lore_suggestion_service import (
        LoreSuggestionService as _LoreSuggestionService,
    )

    return _LoreSuggestionService(session=session)


LoreSuggestionServiceDep = Annotated[
    LoreSuggestionService, Depends(get_lore_suggestion_service)
]

if TYPE_CHECKING:
    from app.services.lore_suggestion_service import (
        LoreSuggestionGenerationError,
        LoreSuggestionNotFoundError,
        LoreSuggestionStateError,
    )
else:
    try:
        from app.services.lore_suggestion_service import (
            LoreSuggestionGenerationError,
            LoreSuggestionNotFoundError,
            LoreSuggestionStateError,
        )
    except Exception:  # pragma: no cover - T025 may land in parallel

        class LoreSuggestionGenerationError(Exception):
            """Fallback: generation failed and no suggestion row was created."""

            def __init__(self, code: str, message: str) -> None:
                self.code = code
                self.message = message
                super().__init__(message)

        class LoreSuggestionNotFoundError(Exception):
            """Fallback: suggestion does not exist for the character."""

        class LoreSuggestionStateError(Exception):
            """Fallback: suggestion is not in a valid state for the operation."""


def _error_response(status_code: int, *, code: str, message: str) -> JSONResponse:
    """Build a contract-shaped ErrorResponse JSON body."""
    payload = ErrorResponse(error=ErrorObject(code=code, message=message))
    return JSONResponse(status_code=status_code, content=payload.model_dump())


def _to_suggestion_schema(suggestion: LoreSuggestionModel) -> LoreSuggestionSchema:
    """Convert an ORM lore suggestion to the API schema."""
    return LoreSuggestionSchema(
        id=suggestion.id,
        character_id=suggestion.character_id,
        status=suggestion.status.value,
        reason=suggestion.reason,
        proposed_fields=dict(suggestion.proposed_fields or {}),
        current_fields=(
            dict(suggestion.current_fields)
            if suggestion.current_fields is not None
            else None
        ),
        source_message_id=suggestion.source_message_id,
        created_at=suggestion.created_at,
        decided_at=suggestion.decided_at,
        applied_by=suggestion.applied_by,
    )


def _to_character_schema(profile: CharacterProfile) -> CharacterSchema:
    """Convert an ORM character profile to the API schema.

    Friends are not loaded here; decision responses only need the profile fields.
    """
    return CharacterSchema(
        id=profile.id,
        name=profile.name,
        system_prompt=profile.system_prompt,
        backstory=profile.backstory,
        lore=profile.lore,
        city=profile.city,
        country=profile.country,
        friends=[],
        created_at=profile.created_at,
        updated_at=profile.updated_at,
    )


def _unpack_decision_result(
    result: LoreSuggestionModel | tuple[LoreSuggestionModel, CharacterProfile],
) -> tuple[LoreSuggestionModel, CharacterProfile | None]:
    """Normalize service decision result to (suggestion, character|None).

    The service may return a suggestion directly or a ``(suggestion, character)``
    tuple. Accepting both keeps the router compatible with T025 implementations.
    """
    if isinstance(result, tuple):
        suggestion, character = result
        return suggestion, character
    return result, None


@router.post("", response_model=None, status_code=status.HTTP_201_CREATED)
async def create_lore_suggestion(
    character: CharacterByIdDep,
    lore_suggestion_service: LoreSuggestionServiceDep,
    request: CreateLoreSuggestionRequest | None = _OPTIONAL_CREATE_BODY,
) -> LoreSuggestionResponse | JSONResponse:
    """Generate a pending lore/profile suggestion for a character.

    This endpoint is explicit and user-triggered. On success it returns a newly
    created pending suggestion. If no meaningful changes are detected or model
    generation fails, it returns 422 with a clear detail code and creates no row.
    """
    payload = request or CreateLoreSuggestionRequest()
    try:
        suggestion = await lore_suggestion_service.generate_suggestion(
            character_id=character.id,
            source_message_id=payload.source_message_id,
            focus=payload.focus,
        )
    except LoreSuggestionGenerationError as exc:
        code = (
            LORE_SUGGESTION_NO_SUGGESTIONS
            if exc.code == LORE_SUGGESTION_NO_SUGGESTIONS
            else LORE_SUGGESTION_GENERATION_FAILED
        )
        message = (
            "Нет осмысленных предложений по изменению профиля или lore."
            if code == LORE_SUGGESTION_NO_SUGGESTIONS
            else "Не удалось сформировать предложение по lore. Попробуйте позже."
        )
        return _error_response(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            code=code,
            message=message,
        )
    except Exception:
        logger.exception(
            "Unexpected error while generating lore suggestion for character %s",
            character.id,
        )
        return _error_response(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            code="internal_error",
            message="Не удалось создать предложение по lore.",
        )

    return LoreSuggestionResponse(suggestion=_to_suggestion_schema(suggestion))


@router.get("", response_model=None)
async def list_lore_suggestions(
    character: CharacterByIdDep,
    lore_suggestion_service: LoreSuggestionServiceDep,
    status_filter: Annotated[
        LoreSuggestionStatusLiteral | None, Query(alias="status")
    ] = None,
) -> LoreSuggestionListResponse | JSONResponse:
    """List lore suggestions for a character, newest first."""
    try:
        service_status = (
            LoreSuggestionStatusModel(status_filter)
            if status_filter is not None
            else None
        )
        items = await lore_suggestion_service.list_suggestions(
            character_id=character.id,
            status=service_status,
        )
    except Exception:
        logger.exception(
            "Failed to list lore suggestions for character %s", character.id
        )
        return _error_response(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            code="internal_error",
            message="Не удалось загрузить предложения по lore.",
        )

    return LoreSuggestionListResponse(
        items=[_to_suggestion_schema(item) for item in items]
    )


@router.post("/{suggestion_id}/accept", response_model=None)
async def accept_lore_suggestion(
    suggestion_id: str,
    character: CharacterByIdDep,
    lore_suggestion_service: LoreSuggestionServiceDep,
) -> LoreSuggestionDecisionResponse | JSONResponse:
    """Accept a pending lore suggestion and apply whitelisted profile fields."""
    try:
        result = await lore_suggestion_service.accept_suggestion(
            character_id=character.id,
            suggestion_id=suggestion_id,
        )
    except LoreSuggestionNotFoundError:
        return _error_response(
            status.HTTP_404_NOT_FOUND,
            code="lore_suggestion_not_found",
            message="Предложение по lore не найдено.",
        )
    except LoreSuggestionStateError:
        return _error_response(
            status.HTTP_409_CONFLICT,
            code="lore_suggestion_not_pending",
            message="Предложение по lore уже рассмотрено.",
        )
    except Exception:
        logger.exception(
            "Failed to accept lore suggestion %s for character %s",
            suggestion_id,
            character.id,
        )
        return _error_response(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            code="internal_error",
            message="Не удалось принять предложение по lore.",
        )

    suggestion, updated_character = _unpack_decision_result(result)
    return LoreSuggestionDecisionResponse(
        suggestion=_to_suggestion_schema(suggestion),
        character=(
            _to_character_schema(updated_character)
            if updated_character is not None
            else None
        ),
    )


@router.post("/{suggestion_id}/reject", response_model=None)
async def reject_lore_suggestion(
    suggestion_id: str,
    character: CharacterByIdDep,
    lore_suggestion_service: LoreSuggestionServiceDep,
) -> LoreSuggestionDecisionResponse | JSONResponse:
    """Reject a pending lore suggestion without mutating character canon."""
    try:
        result = await lore_suggestion_service.reject_suggestion(
            character_id=character.id,
            suggestion_id=suggestion_id,
        )
    except LoreSuggestionNotFoundError:
        return _error_response(
            status.HTTP_404_NOT_FOUND,
            code="lore_suggestion_not_found",
            message="Предложение по lore не найдено.",
        )
    except LoreSuggestionStateError:
        return _error_response(
            status.HTTP_409_CONFLICT,
            code="lore_suggestion_not_pending",
            message="Предложение по lore уже рассмотрено.",
        )
    except Exception:
        logger.exception(
            "Failed to reject lore suggestion %s for character %s",
            suggestion_id,
            character.id,
        )
        return _error_response(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            code="internal_error",
            message="Не удалось отклонить предложение по lore.",
        )

    suggestion, updated_character = _unpack_decision_result(result)
    return LoreSuggestionDecisionResponse(
        suggestion=_to_suggestion_schema(suggestion),
        character=(
            _to_character_schema(updated_character)
            if updated_character is not None
            else None
        ),
    )


__all__ = ["router"]
