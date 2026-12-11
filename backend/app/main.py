"""FastAPI application entrypoint: CORS, lifespan, and router mounting."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import chat, memory, mood, news, stories, style
from app.api import settings as settings_api
from app.config import get_settings
from app.db import init_db
from app.services.character_bootstrap import ensure_default_character


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Initialize database tables and seed the default character on startup."""
    await init_db()
    await ensure_default_character()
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
    application.include_router(chat.router)
    application.include_router(mood.router)
    application.include_router(memory.router)
    application.include_router(stories.router)
    application.include_router(news.router)
    application.include_router(style.router)
    application.include_router(settings_api.router)
    return application


app = create_app()
