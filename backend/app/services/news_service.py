"""Service for RSS news source management, refresh, and cached news access.

This is a minimal Phase 2 stub so dependency wiring can import the service.
T013 extends this with RSS fetch/cache/trigger behavior.
"""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession


class NewsService:
    """News operations bound to a request-scoped database session."""

    def __init__(self, *, session: AsyncSession) -> None:
        self._session = session


__all__ = ["NewsService"]
