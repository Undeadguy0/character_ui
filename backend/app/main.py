"""FastAPI application entrypoint: CORS, lifespan, and router mounting."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import (
    characters,
    conversations,
    lore_suggestions,
    memory,
    mood,
    news,
    stories,
    style,
)
from app.api import settings as settings_api
from app.config import get_settings
from app.db import init_db


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Initialize database schema on startup.

    Schema is created/migrated in a migration-compatible way (see ``init_db``).
    No default character is auto-created here: deleted defaults must not be
    silently recreated, and a zero-characters state is valid.
    """
    await init_db()
    yield


def create_app() -> FastAPI:
    """Build the FastAPI app with CORS and lifespan hooks."""
    settings = get_settings()
    application = FastAPI(title="Живой собеседник", lifespan=lifespan)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.cors_origins),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    application.include_router(characters.router)
    application.include_router(conversations.router)
    application.include_router(lore_suggestions.router)
    application.include_router(mood.router)
    application.include_router(memory.router)
    application.include_router(stories.router)
    application.include_router(news.router)
    application.include_router(style.router)
    application.include_router(settings_api.router)
    return application


app = create_app()
