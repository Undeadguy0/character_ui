"""HTTP routes for non-secret application settings.

Secrets are write-only: the API never returns secret values, only configured
booleans. Secret inputs may be accepted on update but must not be echoed back
or logged.
"""

from __future__ import annotations

import logging
from typing import Annotated, Any, Protocol

from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from app.dependencies import DbSession, SettingsDep
from app.schemas.chat import ErrorObject, ErrorResponse
from app.schemas.settings import SettingsResponse, SettingsUpdateRequest

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/settings", tags=["settings"])


class SettingsServiceProtocol(Protocol):
    """Expected interface for the settings service (implemented by T011)."""

    async def get_settings(self) -> SettingsResponse:
        """Return current non-secret settings with configured booleans."""

    async def update_settings(self, payload: SettingsUpdateRequest) -> SettingsResponse:
        """Apply a non-secret update and optional write-only secret replacement."""


def _error_response(status_code: int, *, code: str, message: str) -> JSONResponse:
    """Build a contract-shaped ErrorResponse JSON body."""
    payload = ErrorResponse(error=ErrorObject(code=code, message=message))
    return JSONResponse(status_code=status_code, content=payload.model_dump())


async def get_settings_service(
    session: DbSession,
    settings: SettingsDep,
) -> SettingsServiceProtocol:
    """Build a settings service bound to the request session and app settings.

    Local dependency wiring keeps this router self-contained for feature 006.
    T014 may move registration to ``app.dependencies`` / ``app.main`` later.
    The service import is lazy because T011 may land in parallel.
    """
    from app.services.settings_service import (  # type: ignore[import-not-found]
        SettingsService,
    )

    service: SettingsServiceProtocol = SettingsService(
        session=session, settings=settings
    )
    return service


SettingsServiceDep = Annotated[SettingsServiceProtocol, Depends(get_settings_service)]


def _validation_error(message: str) -> JSONResponse:
    """Return a 422 validation error with an actionable Russian message."""
    return _error_response(
        status.HTTP_422_UNPROCESSABLE_CONTENT,
        code="validation_error",
        message=message,
    )


def _is_secret_field(loc: tuple[object, ...]) -> bool:
    """Return True when a validation location points to a secret field."""
    return any(part == "api_key" for part in loc)


def _validation_message(errors: list[dict[str, Any]]) -> str:
    """Map validation errors to an actionable Russian message without secrets."""
    for err in errors:
        loc = tuple(err.get("loc", ()))
        err_type = str(err.get("type", ""))
        msg = str(err.get("msg", ""))

        if _is_secret_field(loc):
            return "Некорректное значение секретного поля. Проверьте введённый ключ."

        field = loc[-1] if loc else None

        if err_type == "missing":
            if field in {"provider_kind"}:
                return "Укажите тип провайдера."
            if field == "model":
                return "Укажите название модели LLM."
            if field == "display_name":
                return "Укажите название оценщика эмоций."
            if field == "base_url":
                return "Укажите базовый URL LLM или оставьте поле пустым."
            if field in {"llm", "evaluator"}:
                return (
                    "Запрос настроек заполнен некорректно. Проверьте обязательные поля."
                )
            return (
                "Запрос настроек заполнен некорректно. "
                "Проверьте обязательные поля и формат данных."
            )

        if field == "provider_kind" or (
            err_type == "literal_error" and "provider_kind" in loc
        ):
            return (
                "Выбран неподдерживаемый провайдер. "
                "Выберите поддерживаемое значение из списка."
            )

        if field == "base_url":
            if err_type in {"string_type"}:
                return (
                    "Укажите корректный базовый URL LLM: "
                    "он должен начинаться с http:// или https://."
                )
            cleaned = msg.removeprefix("Value error, ").strip()
            if cleaned:
                return cleaned
            return (
                "Укажите корректный базовый URL LLM: "
                "он должен начинаться с http:// или https://."
            )

        if field == "model":
            return "Укажите название модели LLM."

        if field == "display_name":
            return "Укажите название оценщика эмоций."

        if field == "enabled":
            return "Поле «Включён» должно иметь значение true или false."

        if err_type == "extra_forbidden":
            return (
                "Запрос содержит неизвестные поля. "
                "Удалите лишние поля и повторите попытку."
            )

        if err_type in {"missing", "json_invalid", "model_attributes_type"}:
            return (
                "Запрос настроек заполнен некорректно. "
                "Проверьте обязательные поля и формат данных."
            )

        if err_type in {"string_type", "bool_parsing", "bool_type", "int_type"}:
            return "Некорректный тип значения в настройках. Проверьте заполнение полей."

    return "Проверьте корректность настроек: некоторые поля заполнены неверно."


def _is_non_empty_secret_input(value: str | None) -> bool:
    """Return True when a write-only secret input contains a replacement value."""
    return value is not None and value != ""


def _safe_update_log_context(payload: SettingsUpdateRequest) -> dict[str, object]:
    """Build a log context without secret values.

    Only non-secret fields and secret-presence booleans are included.
    """
    return {
        "llm_provider_kind": payload.llm.provider_kind,
        "llm_base_url_set": bool(payload.llm.base_url),
        "llm_model": payload.llm.model,
        "llm_api_key_replacement_provided": _is_non_empty_secret_input(
            payload.llm.api_key
        ),
        "evaluator_provider_kind": payload.evaluator.provider_kind,
        "evaluator_display_name": payload.evaluator.display_name,
        "evaluator_enabled": payload.evaluator.enabled,
        "evaluator_api_key_replacement_provided": _is_non_empty_secret_input(
            payload.evaluator.api_key
        ),
    }


def _validate_update_payload(payload: SettingsUpdateRequest) -> str | None:
    """Return a Russian validation message for invalid payload, else None.

    Schema-level validators handle URL/provider shape checks; this guard keeps
    endpoint-level messages actionable and secret-safe for obvious bad inputs.
    """
    llm_model = payload.llm.model.strip()
    if not llm_model:
        return "Укажите название модели LLM."

    evaluator_name = payload.evaluator.display_name.strip()
    if not evaluator_name:
        return "Укажите название оценщика эмоций."

    base_url = payload.llm.base_url
    if base_url is not None:
        stripped = base_url.strip()
        if stripped and not (
            stripped.startswith("http://") or stripped.startswith("https://")
        ):
            return "Базовый URL LLM должен начинаться с http:// или https://."

    return None


@router.get("", response_model=None)
async def get_settings_route(
    settings_service: SettingsServiceDep,
) -> SettingsResponse | JSONResponse:
    """Return current non-secret settings and secret configured statuses."""
    try:
        response = await settings_service.get_settings()
    except Exception:
        logger.exception("Failed to load application settings")
        return _error_response(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            code="internal_error",
            message="Не удалось загрузить настройки.",
        )

    if not isinstance(response, SettingsResponse):
        # Defensive: support service implementations that return a dict/model.
        response = SettingsResponse.model_validate(response)
    return response


@router.put("", response_model=None)
async def put_settings_route(
    request: Request,
    settings_service: SettingsServiceDep,
) -> SettingsResponse | JSONResponse:
    """Update non-secret settings and optionally replace write-only secrets.

    Secret values are never returned. Omitted/empty secret inputs keep the
    existing server-side secret unchanged.
    """
    try:
        raw_body = await request.json()
    except Exception:
        return _validation_error(
            "Запрос настроек заполнен некорректно. Проверьте формат JSON."
        )

    if not isinstance(raw_body, dict):
        return _validation_error(
            "Запрос настроек заполнен некорректно. Проверьте формат данных."
        )

    try:
        payload = SettingsUpdateRequest.model_validate(raw_body)
    except ValidationError as exc:
        errors = [dict(e) for e in exc.errors() if isinstance(e, dict)]
        return _validation_error(_validation_message(errors))

    validation_message = _validate_update_payload(payload)
    if validation_message is not None:
        return _validation_error(validation_message)

    try:
        response = await settings_service.update_settings(payload)
    except ValueError as exc:
        # Service-level validation should provide actionable Russian messages.
        message = str(exc).strip() or "Проверьте корректность настроек."
        logger.warning(
            "Settings update rejected: %s",
            message,
            extra={"settings_update": _safe_update_log_context(payload)},
        )
        return _validation_error(message)
    except Exception:
        logger.exception(
            "Failed to update application settings",
            extra={"settings_update": _safe_update_log_context(payload)},
        )
        return _error_response(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            code="internal_error",
            message="Не удалось сохранить настройки.",
        )

    if not isinstance(response, SettingsResponse):
        response = SettingsResponse.model_validate(response)
    return response
