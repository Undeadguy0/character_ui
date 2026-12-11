"""Character management HTTP routes."""

from __future__ import annotations

from fastapi import APIRouter, status
from fastapi.responses import JSONResponse, Response

from app.dependencies import CharacterServiceDep
from app.models.character import CharacterProfile
from app.schemas.character import (
    Character,
    CharacterCreateRequest,
    CharacterFriend,
    CharacterListResponse,
    CharacterResponse,
    CharacterUpdateRequest,
)
from app.schemas.chat import ErrorObject, ErrorResponse
from app.services.character_service import CharacterNotFoundError, CharacterService

router = APIRouter(prefix="/api/characters", tags=["characters"])


def _error_response(status_code: int, *, code: str, message: str) -> JSONResponse:
    """Build a contract-shaped error envelope."""
    payload = ErrorResponse(error=ErrorObject(code=code, message=message))
    return JSONResponse(status_code=status_code, content=payload.model_dump())


def _validation_message(exc: ValueError) -> str:
    """Map known service validation errors to user-safe Russian messages."""
    raw = str(exc).strip()
    messages = {
        "Character name must not be empty": "Имя персонажа не должно быть пустым.",
        "Friend name must not be empty": "Имя друга не должно быть пустым.",
    }
    return messages.get(raw, "Некорректные данные персонажа.")


async def _build_character(
    service: CharacterService, profile: CharacterProfile
) -> Character:
    """Build API character schema with friends."""
    friends = await service.list_friends(profile.id)
    return Character(
        id=profile.id,
        name=profile.name,
        system_prompt=profile.system_prompt,
        backstory=profile.backstory,
        lore=profile.lore,
        city=profile.city,
        country=profile.country,
        friends=[
            CharacterFriend(
                id=friend.id,
                name=friend.name,
                relationship=friend.relationship,
                notes=friend.notes,
            )
            for friend in friends
        ],
        created_at=profile.created_at,
        updated_at=profile.updated_at,
    )


@router.get("", response_model=None)
async def list_characters(
    character_service: CharacterServiceDep,
) -> CharacterListResponse:
    """Return all characters."""
    profiles = await character_service.list_characters()
    items = [await _build_character(character_service, profile) for profile in profiles]
    return CharacterListResponse(items=items)


@router.post("", response_model=None, status_code=status.HTTP_201_CREATED)
async def create_character(
    body: CharacterCreateRequest,
    character_service: CharacterServiceDep,
) -> CharacterResponse | JSONResponse:
    """Create a new character."""
    try:
        profile = await character_service.create_character(
            name=body.name,
            system_prompt=body.system_prompt,
            backstory=body.backstory,
            lore=body.lore,
            city=body.city,
            country=body.country,
            friends=[friend.model_dump() for friend in body.friends],
        )
    except ValueError as exc:
        return _error_response(
            status.HTTP_400_BAD_REQUEST,
            code="validation_error",
            message=_validation_message(exc),
        )
    return CharacterResponse(
        character=await _build_character(character_service, profile)
    )


@router.get("/{character_id}", response_model=None)
async def get_character(
    character_id: str,
    character_service: CharacterServiceDep,
) -> CharacterResponse | JSONResponse:
    """Return a character by id."""
    try:
        profile = await character_service.get_character(character_id)
    except CharacterNotFoundError:
        return _error_response(
            status.HTTP_404_NOT_FOUND,
            code="character_not_found",
            message="Персонаж не найден.",
        )
    return CharacterResponse(
        character=await _build_character(character_service, profile)
    )


@router.patch("/{character_id}", response_model=None)
async def patch_character(
    character_id: str,
    body: CharacterUpdateRequest,
    character_service: CharacterServiceDep,
) -> CharacterResponse | JSONResponse:
    """Partially update a character."""
    updates = body.model_dump(exclude_unset=True)
    friends = updates.pop("friends", None)
    try:
        profile = await character_service.update_character(
            character_id,
            name=updates.get("name"),
            system_prompt=updates.get("system_prompt"),
            backstory=updates.get("backstory"),
            lore=updates.get("lore"),
            city=updates.get("city"),
            country=updates.get("country"),
            friends=friends,
        )
    except CharacterNotFoundError:
        return _error_response(
            status.HTTP_404_NOT_FOUND,
            code="character_not_found",
            message="Персонаж не найден.",
        )
    except ValueError as exc:
        return _error_response(
            status.HTTP_400_BAD_REQUEST,
            code="validation_error",
            message=_validation_message(exc),
        )
    return CharacterResponse(
        character=await _build_character(character_service, profile)
    )


@router.delete("/{character_id}", response_model=None)
async def delete_character(
    character_id: str,
    character_service: CharacterServiceDep,
) -> Response | JSONResponse:
    """Delete a character and all related data."""
    try:
        await character_service.delete_character(character_id)
    except CharacterNotFoundError:
        return _error_response(
            status.HTTP_404_NOT_FOUND,
            code="character_not_found",
            message="Персонаж не найден.",
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
