"""HTTP routes for style profile, feedback, explicit requests, and reset."""

from __future__ import annotations

from fastapi import APIRouter

router = APIRouter(prefix="/api/style", tags=["style"])

__all__ = ["router"]
