"""HTTP routes for real RSS news sources and cached news items."""

from __future__ import annotations

from fastapi import APIRouter

router = APIRouter(prefix="/api/news", tags=["news"])

__all__ = ["router"]
