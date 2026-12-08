"""FastAPI application entrypoint: CORS, lifespan, and router mounting."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import chat
from app.config import get_settings
from app.db import init_db


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Initialize database tables on startup."""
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
    application.include_router(chat.router)
    return application


app = create_app()
