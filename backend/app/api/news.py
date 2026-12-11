"""HTTP routes for real RSS news sources and cached news items."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Body, Query, Response, status
from fastapi.responses import JSONResponse

from app.dependencies import CharacterByIdDep, DbSession, NewsServiceDep
from app.models.news import NewsItem as NewsItemModel
from app.models.news import NewsSource as NewsSourceModel
from app.schemas.chat import ErrorObject, ErrorResponse
from app.schemas.news import (
    NewsItem,
    NewsListResponse,
    NewsRefreshRequest,
    NewsRefreshResponse,
    NewsRefreshSourceStatus,
    NewsSource,
    NewsSourceCreateRequest,
    NewsSourceListResponse,
    NewsSourceUpdateRequest,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/characters/{character_id}/news", tags=["news"])

_DEFAULT_LIMIT = 20
_LIMIT_MIN = 0
_LIMIT_MAX = 100
_OPTIONAL_REFRESH_BODY = Body(default=None)


def _error_response(status_code: int, *, code: str, message: str) -> JSONResponse:
    """Build a contract-shaped ErrorResponse JSON body."""
    payload = ErrorResponse(error=ErrorObject(code=code, message=message))
    return JSONResponse(status_code=status_code, content=payload.model_dump())


def _to_source_schema(source: NewsSourceModel) -> NewsSource:
    """Map an ORM news source to the API schema."""
    return NewsSource(
        id=source.id,
        character_id=source.character_id,
        name=source.name,
        feed_url=source.feed_url,
        scope=source.scope,  # type: ignore[arg-type]
        enabled=source.enabled,
        last_fetched_at=source.last_fetched_at,
        last_success_at=source.last_success_at,
        last_error=source.last_error,
    )


def _to_news_item_schema(
    item: NewsItemModel,
    source: NewsSourceModel | None,
) -> NewsItem:
    """Map an ORM news item (and its source) to the API schema."""
    source_name = source.name if source is not None else ""
    scope = source.scope if source is not None else "city"
    return NewsItem(
        id=item.id,
        source_id=item.source_id,
        source_name=source_name,
        title=item.title,
        summary=item.summary,
        original_url=item.original_url,
        published_at=item.published_at,
        fetched_at=item.fetched_at,
        scope=scope,  # type: ignore[arg-type]
    )


@router.get("/sources", response_model=None)
async def list_news_sources(
    character: CharacterByIdDep,
    news_service: NewsServiceDep,
) -> NewsSourceListResponse | JSONResponse:
    """Return configured RSS/Atom sources for the character."""
    try:
        sources = await news_service.list_sources(character_id=character.id)
    except Exception:
        logger.exception("Failed to list news sources")
        return _error_response(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            code="internal_error",
            message="Не удалось загрузить список источников новостей.",
        )

    return NewsSourceListResponse(items=[_to_source_schema(s) for s in sources])


@router.post("/sources", response_model=None, status_code=status.HTTP_201_CREATED)
async def create_news_source(
    character: CharacterByIdDep,
    request: NewsSourceCreateRequest,
    db: DbSession,
    news_service: NewsServiceDep,
) -> NewsSource | JSONResponse:
    """Create a new RSS/Atom news source for the character."""
    try:
        source = await news_service.create_source(
            character_id=character.id,
            name=request.name,
            feed_url=str(request.feed_url),
            scope=request.scope,
            enabled=request.enabled,
        )
        await db.commit()
        await db.refresh(source)
    except Exception:
        logger.exception("Failed to create news source")
        return _error_response(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            code="internal_error",
            message="Не удалось создать источник новостей.",
        )

    return _to_source_schema(source)


@router.patch("/sources/{source_id}", response_model=None)
async def update_news_source(
    character: CharacterByIdDep,
    source_id: str,
    request: NewsSourceUpdateRequest,
    db: DbSession,
    news_service: NewsServiceDep,
) -> NewsSource | JSONResponse:
    """Update an existing RSS/Atom news source owned by the character."""
    try:
        source = await news_service.get_source(
            source_id,
            character_id=character.id,
        )
        if source is None:
            return _error_response(
                status.HTTP_404_NOT_FOUND,
                code="news_source_not_found",
                message="Источник новостей не найден.",
            )

        updated = await news_service.update_source(
            source,
            name=request.name,
            feed_url=str(request.feed_url) if request.feed_url is not None else None,
            scope=request.scope,
            enabled=request.enabled,
        )
        await db.commit()
        await db.refresh(updated)
    except Exception:
        logger.exception("Failed to update news source")
        return _error_response(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            code="internal_error",
            message="Не удалось обновить источник новостей.",
        )

    return _to_source_schema(updated)


@router.delete(
    "/sources/{source_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
)
async def delete_news_source(
    character: CharacterByIdDep,
    source_id: str,
    db: DbSession,
    news_service: NewsServiceDep,
) -> Response | JSONResponse:
    """Delete a configured RSS/Atom news source and its cached items."""
    try:
        source = await news_service.get_source(
            source_id,
            character_id=character.id,
        )
        if source is None:
            return _error_response(
                status.HTTP_404_NOT_FOUND,
                code="news_source_not_found",
                message="Источник новостей не найден.",
            )

        await news_service.delete_source(source)
        await db.commit()
    except Exception:
        logger.exception("Failed to delete news source")
        return _error_response(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            code="internal_error",
            message="Не удалось удалить источник новостей.",
        )

    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("", response_model=None)
async def list_news(
    character: CharacterByIdDep,
    news_service: NewsServiceDep,
    limit: int = Query(default=_DEFAULT_LIMIT),
) -> NewsListResponse | JSONResponse:
    """Return cached real news items for the character (never fictional stories)."""
    if limit < _LIMIT_MIN or limit > _LIMIT_MAX:
        return _error_response(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="invalid_limit",
            message=(f"Параметр limit должен быть от {_LIMIT_MIN} до {_LIMIT_MAX}."),
        )

    try:
        rows = await news_service.list_news(character_id=character.id, limit=limit)
    except Exception:
        logger.exception("Failed to list cached news items")
        return _error_response(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            code="internal_error",
            message="Не удалось загрузить новости.",
        )

    items = [_to_news_item_schema(item, source) for item, source in rows]
    return NewsListResponse(items=items)


@router.post("/refresh", response_model=None)
async def refresh_news(
    character: CharacterByIdDep,
    news_service: NewsServiceDep,
    db: DbSession,
    request: NewsRefreshRequest | None = _OPTIONAL_REFRESH_BODY,
) -> NewsRefreshResponse | JSONResponse:
    """Refresh RSS sources for the character and return per-source statuses.

    Per-source fetch/parse failures are reported in the response; the endpoint
    still returns 200 when the refresh attempt completed.
    """
    payload = request or NewsRefreshRequest()

    try:
        if payload.source_id is not None:
            source = await news_service.get_source(
                payload.source_id,
                character_id=character.id,
            )
            if source is None:
                return _error_response(
                    status.HTTP_404_NOT_FOUND,
                    code="news_source_not_found",
                    message="Источник новостей не найден.",
                )

        result = await news_service.refresh_sources(
            character_id=character.id,
            source_id=payload.source_id,
        )
        await db.commit()
    except Exception:
        logger.exception("Failed to refresh news sources")
        return _error_response(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            code="internal_error",
            message="Не удалось обновить новости.",
        )

    sources = [
        NewsRefreshSourceStatus(
            id=s["id"],
            name=s["name"],
            status=s["status"],
            last_fetched_at=s.get("last_fetched_at"),
            last_success_at=s.get("last_success_at"),
            last_error=s.get("last_error"),
        )
        for s in result.get("sources", [])
    ]

    return NewsRefreshResponse(
        refreshed_sources=int(result.get("refreshed_sources", 0)),
        new_items=int(result.get("new_items", 0)),
        items_total=int(result.get("items_total", 0)),
        sources=sources,
    )


__all__ = ["router"]
