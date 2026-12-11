"""HTTP routes for style profile, feedback, explicit requests, and reset."""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, Query, status
from fastapi.responses import JSONResponse

from app.dependencies import CharacterByIdDep, DbSession, StyleServiceDep
from app.models.style import StyleChangeEvent as StyleChangeEventModel
from app.models.style import StyleProfile as StyleProfileModel
from app.schemas.chat import ErrorObject, ErrorResponse
from app.schemas.style import (
    StyleAppliedChange,
    StyleChangeEvent,
    StyleFeedbackRequest,
    StyleFeedbackResponse,
    StyleHistoryResponse,
    StyleParameter,
    StyleProfileResponse,
    StyleRequestRequest,
    StyleRequestResponse,
    StyleResetEvent,
    StyleResetResponse,
)
from app.services.style_service import (
    STYLE_DEFAULTS,
    STYLE_PARAMETER_NAMES,
    StyleInvalidFeedbackValueError,
    StyleMessageNotCharacterError,
    StyleMessageNotFoundError,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/characters/{character_id}/style", tags=["style"])

_DEFAULT_HISTORY_LIMIT = 50
_HISTORY_LIMIT_MIN = 0
_HISTORY_LIMIT_MAX = 200
_HISTORY_OFFSET_MIN = 0


def _error_response(status_code: int, *, code: str, message: str) -> JSONResponse:
    """Build a contract-shaped ErrorResponse JSON body."""
    payload = ErrorResponse(error=ErrorObject(code=code, message=message))
    return JSONResponse(status_code=status_code, content=payload.model_dump())


def _to_profile_response(profile: StyleProfileModel) -> StyleProfileResponse:
    """Map an ORM style profile to the API response shape."""
    parameters: dict[str, StyleParameter] = {}
    for name in STYLE_PARAMETER_NAMES:
        defaults = STYLE_DEFAULTS[name]
        parameters[name] = StyleParameter(
            value=float(getattr(profile, name)),
            min=float(getattr(profile, f"{name}_min")),
            max=float(getattr(profile, f"{name}_max")),
            default=float(defaults["value"]),
        )

    sensitivity_overrides: dict[str, float] = {
        str(k): float(v)
        for k, v in (profile.sensitivity_overrides or {}).items()
        if isinstance(v, (int, float)) and not isinstance(v, bool)
    }
    half_life_overrides: dict[str, float] = {
        str(k): float(v)
        for k, v in (profile.half_life_overrides or {}).items()
        if isinstance(v, (int, float)) and not isinstance(v, bool)
    }

    return StyleProfileResponse(
        character_id=profile.character_id,
        parameters=parameters,  # type: ignore[arg-type]
        sensitivity_overrides=sensitivity_overrides,
        half_life_overrides=half_life_overrides,
        updated_at=profile.updated_at,
    )


def _to_applied_change(change: Any) -> StyleAppliedChange:
    """Map a service-level applied change to the API schema."""
    return StyleAppliedChange(
        parameter=change.parameter,
        old_value=change.old_value,
        new_value=change.new_value,
        reason=change.reason,
    )


def _to_history_event(event: StyleChangeEventModel) -> StyleChangeEvent:
    """Map an ORM style change event to the API schema."""
    return StyleChangeEvent(
        id=event.id,
        character_id=event.character_id,
        created_at=event.created_at,
        trigger=event.trigger,  # type: ignore[arg-type]
        reason=event.reason,
        message_id=event.message_id,
        parameter=event.parameter,
        old_value=event.old_value,  # type: ignore[arg-type]
        new_value=event.new_value,  # type: ignore[arg-type]
        applied=event.applied,
    )


@router.get("", response_model=None)
async def get_style_profile(
    character: CharacterByIdDep,
    db: DbSession,
    style_service: StyleServiceDep,
) -> StyleProfileResponse | JSONResponse:
    """Return current style profile (effective values + corridors)."""
    try:
        profile = await style_service.get_or_create_profile(character.id)
        await db.commit()
        await db.refresh(profile)
    except Exception:
        logger.exception("Failed to load style profile")
        return _error_response(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            code="internal_error",
            message="Не удалось загрузить стиль общения.",
        )

    return _to_profile_response(profile)


@router.get("/history", response_model=None)
async def get_style_history(
    character: CharacterByIdDep,
    style_service: StyleServiceDep,
    limit: int = Query(default=_DEFAULT_HISTORY_LIMIT),
    offset: int = Query(default=_HISTORY_OFFSET_MIN),
) -> StyleHistoryResponse | JSONResponse:
    """Return auditable style change history (newest first)."""
    if limit < _HISTORY_LIMIT_MIN or limit > _HISTORY_LIMIT_MAX:
        return _error_response(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="invalid_limit",
            message=(
                f"Параметр limit должен быть от {_HISTORY_LIMIT_MIN} "
                f"до {_HISTORY_LIMIT_MAX}."
            ),
        )
    if offset < _HISTORY_OFFSET_MIN:
        return _error_response(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="invalid_offset",
            message="Параметр offset должен быть не меньше 0.",
        )

    try:
        items, total = await style_service.list_history(
            character_id=character.id,
            limit=limit,
            offset=offset,
        )
    except Exception:
        logger.exception("Failed to load style history")
        return _error_response(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            code="internal_error",
            message="Не удалось загрузить историю изменений стиля.",
        )

    return StyleHistoryResponse(
        items=[_to_history_event(item) for item in items],
        total=total,
    )


@router.post("/feedback", response_model=None)
async def post_style_feedback(
    character: CharacterByIdDep,
    request: StyleFeedbackRequest,
    db: DbSession,
    style_service: StyleServiceDep,
) -> StyleFeedbackResponse | JSONResponse:
    """Record thumbs up/down feedback and apply bounded style adaptation."""
    try:
        result = await style_service.apply_feedback(
            character_id=character.id,
            message_id=request.message_id,
            value=request.value,
        )
        await db.commit()
        await db.refresh(result.profile)
    except StyleMessageNotFoundError, StyleMessageNotCharacterError:
        return _error_response(
            status.HTTP_404_NOT_FOUND,
            code="message_not_found",
            message="Сообщение персонажа для оценки не найдено.",
        )
    except StyleInvalidFeedbackValueError:
        return _error_response(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="invalid_feedback_value",
            message="Недопустимое значение оценки. Используйте 'up' или 'down'.",
        )
    except Exception:
        logger.exception("Failed to apply style feedback")
        return _error_response(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            code="internal_error",
            message="Не удалось сохранить оценку стиля.",
        )

    return StyleFeedbackResponse(
        accepted=True,
        message_id=request.message_id,
        value=request.value,
        applied_changes=[
            _to_applied_change(change) for change in result.applied_changes
        ],
        profile=_to_profile_response(result.profile),
    )


@router.post("/requests", response_model=None)
async def post_style_request(
    character: CharacterByIdDep,
    request: StyleRequestRequest,
    db: DbSession,
    style_service: StyleServiceDep,
) -> StyleRequestResponse | JSONResponse:
    """Apply an explicit user style request within safe corridors."""
    try:
        result = await style_service.apply_explicit_request(
            character_id=character.id,
            text=request.text,
        )

        # Ensure an auditable explicit_request event exists that includes the
        # original request text (contract/T018 expects request_text in reason).
        # The service records per-parameter events; for no-op/unsupported
        # requests it may record none, so we add a transparent summary event.
        summary_applied = len(result.applied_changes) > 0
        first_change = result.applied_changes[0] if summary_applied else None
        db.add(
            StyleChangeEventModel(
                character_id=character.id,
                trigger="explicit_request",
                reason=f"Явный запрос пользователя: {request.text}",
                message_id=None,
                parameter="*" if first_change is None else first_change.parameter,
                old_value=None if first_change is None else first_change.old_value,
                new_value=None if first_change is None else first_change.new_value,
                applied=summary_applied,
                meta={"request_text": request.text, "summary": True},
            )
        )

        await db.commit()
        await db.refresh(result.profile)
    except Exception:
        logger.exception("Failed to apply explicit style request")
        return _error_response(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            code="internal_error",
            message="Не удалось применить запрос на изменение стиля.",
        )

    return StyleRequestResponse(
        accepted=True,
        request_text=request.text,
        applied_changes=[
            _to_applied_change(change) for change in result.applied_changes
        ],
        profile=_to_profile_response(result.profile),
    )


@router.post("/reset", response_model=None)
async def post_style_reset(
    character: CharacterByIdDep,
    db: DbSession,
    style_service: StyleServiceDep,
) -> StyleResetResponse | JSONResponse:
    """Reset adaptation to defaults in one action.

    Effects (contract):
    - style parameters return to defaults;
    - s_i/h_i overrides return to defaults (empty);
    - B_i unchanged;
    - reset is recorded in history.
    """
    try:
        result = await style_service.reset(character_id=character.id)
        await db.commit()
        await db.refresh(result.profile)
    except Exception:
        logger.exception("Failed to reset style profile")
        return _error_response(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            code="internal_error",
            message="Не удалось сбросить стиль общения.",
        )

    return StyleResetResponse(
        reset=True,
        profile=_to_profile_response(result.profile),
        event=StyleResetEvent(
            trigger="reset",
            reason="Сброс адаптации пользователем",
            applied=True,
        ),
    )
