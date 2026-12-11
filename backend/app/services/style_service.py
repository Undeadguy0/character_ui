"""Service for bounded style adaptation, feedback, history, and reset.

This is a minimal Phase 2 stub so dependency wiring can import the service.
T020 extends this with style profile application, feedback, and history.
"""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession


class StyleService:
    """Style operations bound to a request-scoped database session."""

    def __init__(self, *, session: AsyncSession) -> None:
        self._session = session


__all__ = ["StyleService"]
