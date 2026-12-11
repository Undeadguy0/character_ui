"""Service for RSS news source management, refresh, and cached news access.

This module provides:
- source CRUD helpers;
- RSS fetch (httpx) + parse (feedparser) + normalization;
- dedupe/upsert into cached news items;
- per-source refresh status/error updates;
- safe per-source refresh behavior (one source failure does not fail others).

No secrets are logged (feed URLs may contain tokens; errors are sanitized).
"""

from __future__ import annotations

import asyncio
import hashlib
import html
import logging
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urlsplit, urlunsplit

import feedparser  # type: ignore[import-untyped]
import httpx
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.news import NewsItem, NewsSource

logger = logging.getLogger(__name__)


class NewsSourceNotFoundError(LookupError):
    """Raised when a news source does not exist for the given character."""


NEWS_FETCH_TIMEOUT_SECONDS = 10.0
DEFAULT_NEWS_LIST_LIMIT = 20
MAX_NEWS_LIST_LIMIT = 100
DEFAULT_REFRESH_LIMIT_PER_SOURCE = 50

_HTML_TAG_RE = re.compile(r"<[^>]+>")
_WHITESPACE_RE = re.compile(r"\s+")

_ALLOWED_URL_SCHEMES = {"http", "https"}


@dataclass(slots=True, frozen=True)
class NormalizedNewsItem:
    """Normalized RSS item candidate ready for dedupe/upsert."""

    source_id: str
    character_id: str
    title: str
    summary: str | None
    original_url: str
    published_at: datetime | None
    fetched_at: datetime
    content_hash: str
    external_id: str | None = None
    source_name: str = ""


def _ensure_utc(value: datetime) -> datetime:
    """Return a UTC-aware datetime, assuming UTC for naive values."""
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def _coerce_text(value: Any) -> str:
    """Normalize arbitrary input to a trimmed string."""
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    return str(value).strip()


def _strip_html(value: str) -> str:
    """Convert HTML-ish text to compact plain text."""
    if not value:
        return ""
    unescaped = html.unescape(value)
    without_tags = _HTML_TAG_RE.sub(" ", unescaped)
    return _WHITESPACE_RE.sub(" ", without_tags).strip()


def _normalize_url(value: Any) -> str | None:
    """Validate and normalize an HTTP(S) URL.

    Returns None for missing/invalid/unsafe URLs.
    """
    raw = _coerce_text(value)
    if not raw:
        return None
    try:
        parts = urlsplit(raw)
    except ValueError:
        return None
    scheme = (parts.scheme or "").lower()
    if scheme not in _ALLOWED_URL_SCHEMES:
        return None
    if not parts.netloc:
        return None
    # Normalize scheme/host casing; keep path/query/fragment as-is except strip.
    normalized = urlunsplit(
        (
            scheme,
            parts.netloc,
            parts.path or "",
            parts.query,
            parts.fragment,
        )
    )
    return normalized


def _url_dedupe_key(url: str) -> str:
    """Build a stable dedupe key for an already-normalized URL."""
    try:
        parts = urlsplit(url)
    except ValueError:
        return url.rstrip("/")
    path = parts.path or "/"
    if path != "/":
        path = path.rstrip("/")
    # Ignore fragment for dedupe; keep query (may identify the resource).
    return urlunsplit(
        (parts.scheme.lower(), parts.netloc.lower(), path, parts.query, "")
    )


def _parse_published_at(entry: Mapping[str, Any]) -> datetime | None:
    """Parse a feed entry publication datetime into UTC.

    Supports feedparser's ``published_parsed``/``updated_parsed`` structs and
    ISO-like string fields as a fallback. Invalid values return None.
    """
    for key in ("published_parsed", "updated_parsed", "created_parsed"):
        value = entry.get(key)
        dt = _datetime_from_struct_time(value)
        if dt is not None:
            return dt

    for key in ("published", "updated", "created", "pubDate"):
        raw = _coerce_text(entry.get(key))
        if not raw:
            continue
        dt = _parse_datetime_string(raw)
        if dt is not None:
            return dt
    return None


def _datetime_from_struct_time(value: Any) -> datetime | None:
    """Convert a struct_time-like value to UTC datetime."""
    if value is None:
        return None
    try:
        # time.struct_time / feedparser struct has tm_year..tm_sec
        year = int(value[0])
        month = int(value[1])
        day = int(value[2])
        hour = int(value[3])
        minute = int(value[4])
        second = int(value[5])
        return datetime(year, month, day, hour, minute, second, tzinfo=UTC)
    except Exception:
        return None


def _parse_datetime_string(value: str) -> datetime | None:
    """Parse an ISO-like datetime string; return None on failure."""
    text = value.strip()
    if not text:
        return None
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    return _ensure_utc(parsed)


def _entry_external_id(entry: Mapping[str, Any]) -> str | None:
    """Extract an external identifier from a feed entry when present."""
    for key in ("id", "guid"):
        value = entry.get(key)
        text = _coerce_text(value)
        if text:
            return text
    return None


def _entry_title(entry: Mapping[str, Any]) -> str:
    """Extract and normalize a feed entry title."""
    return _strip_html(_coerce_text(entry.get("title")))


def _entry_summary(entry: Mapping[str, Any]) -> str | None:
    """Extract and normalize a feed entry summary/description."""
    for key in ("summary", "description", "subtitle"):
        raw = entry.get(key)
        if raw is None:
            continue
        text = _strip_html(_coerce_text(raw))
        if text:
            return text
    # feedparser may expose content as a list of dicts with "value"
    content = entry.get("content")
    if isinstance(content, list):
        for item in content:
            if isinstance(item, Mapping):
                text = _strip_html(_coerce_text(item.get("value")))
                if text:
                    return text
    return None


def _compute_content_hash(
    *,
    source_id: str,
    title: str,
    summary: str | None,
    published_at: datetime | None,
) -> str:
    """Compute a stable hash for dedupe/fallback identity.

    The hash is scoped by source_id so identical content from different sources
    does not collide in per-source uniqueness checks. The original URL is not
    included because URL-dedupe is handled separately and the same story may be
    exposed under different URLs.
    """
    published = published_at.astimezone(UTC).isoformat() if published_at else ""
    payload = "\n".join(
        [
            source_id,
            title.strip().casefold(),
            (summary or "").strip().casefold(),
            published,
        ]
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _sanitize_error(exc: Exception) -> str:
    """Return a user-safe error summary without secrets or noisy internals."""
    name = type(exc).__name__
    message = str(exc).strip()
    if not message:
        return name
    # Avoid leaking URLs with credentials/query tokens in error strings.
    message = re.sub(r"https?://[^\s]+", "<url>", message)
    message = _WHITESPACE_RE.sub(" ", message).strip()
    if len(message) > 200:
        message = message[:197] + "..."
    return f"{name}: {message}"


class NewsService:
    """News operations bound to a request-scoped database session."""

    def __init__(
        self,
        *,
        session: AsyncSession,
        fetch_timeout_seconds: float = NEWS_FETCH_TIMEOUT_SECONDS,
    ) -> None:
        self._session = session
        self._fetch_timeout_seconds = fetch_timeout_seconds

    # ------------------------------------------------------------------
    # Normalization / dedupe (pure helpers used by tests)
    # ------------------------------------------------------------------

    def normalize_feed_entries(
        self,
        entries: Sequence[Mapping[str, Any] | Any],
        *,
        source_id: str,
        character_id: str,
        source_name: str,
        fetched_at: datetime,
    ) -> list[NormalizedNewsItem]:
        """Normalize raw feed entries and dedupe within the batch.

        Invalid items are skipped (missing/invalid link, missing title).
        Dedupe is by source + normalized original URL, then by source + content
        hash.
        """
        fetched = _ensure_utc(fetched_at)
        seen_urls: set[str] = set()
        seen_hashes: set[str] = set()
        result: list[NormalizedNewsItem] = []

        for raw in entries:
            entry = self._coerce_entry_mapping(raw)
            title = _entry_title(entry)
            if not title:
                continue

            original_url = _normalize_url(entry.get("link") or entry.get("url"))
            if original_url is None:
                # Some feeds place links in a "links" list.
                original_url = self._extract_link_from_links(entry.get("links"))
            if original_url is None:
                continue

            url_key = _url_dedupe_key(original_url)
            if not url_key:
                continue

            summary = _entry_summary(entry)
            published_at = _parse_published_at(entry)
            content_hash = _compute_content_hash(
                source_id=source_id,
                title=title,
                summary=summary,
                published_at=published_at,
            )

            if url_key in seen_urls or content_hash in seen_hashes:
                continue

            seen_urls.add(url_key)
            seen_hashes.add(content_hash)
            result.append(
                NormalizedNewsItem(
                    source_id=source_id,
                    character_id=character_id,
                    title=title,
                    summary=summary,
                    original_url=original_url,
                    published_at=published_at,
                    fetched_at=fetched,
                    content_hash=content_hash,
                    external_id=_entry_external_id(entry),
                    source_name=source_name,
                )
            )

        return result

    @staticmethod
    def _coerce_entry_mapping(entry: Any) -> Mapping[str, Any]:
        """Coerce a feedparser entry/object to a mapping."""
        if isinstance(entry, Mapping):
            return entry
        # feedparser.FeedParserDict behaves like mapping but be safe.
        try:
            return dict(entry)
        except Exception:
            return {}

    @staticmethod
    def _extract_link_from_links(value: Any) -> str | None:
        """Extract first valid http(s) link from feedparser links list."""
        if not isinstance(value, list):
            return None
        for item in value:
            if isinstance(item, Mapping):
                href = _normalize_url(item.get("href") or item.get("url"))
                if href is not None:
                    return href
            elif isinstance(item, str):
                href = _normalize_url(item)
                if href is not None:
                    return href
        return None

    # ------------------------------------------------------------------
    # Source CRUD
    # ------------------------------------------------------------------

    async def list_sources(
        self,
        *,
        character_id: str,
        enabled_only: bool = False,
    ) -> list[NewsSource]:
        """List configured news sources for a character."""
        stmt = select(NewsSource).where(NewsSource.character_id == character_id)
        if enabled_only:
            stmt = stmt.where(NewsSource.enabled.is_(True))
        stmt = stmt.order_by(NewsSource.created_at.asc())
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def get_source(
        self,
        source_id: str,
        *,
        character_id: str,
    ) -> NewsSource | None:
        """Load a source by id scoped to a character."""
        stmt = select(NewsSource).where(
            NewsSource.id == source_id,
            NewsSource.character_id == character_id,
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def create_source(
        self,
        *,
        character_id: str,
        name: str,
        feed_url: str,
        scope: str,
        enabled: bool = True,
    ) -> NewsSource:
        """Create and persist a news source."""
        source = NewsSource(
            character_id=character_id,
            name=_coerce_text(name),
            feed_url=_coerce_text(feed_url),
            scope=_coerce_text(scope),
            enabled=bool(enabled),
        )
        self._session.add(source)
        await self._session.flush()
        await self._session.refresh(source)
        return source

    async def update_source(
        self,
        source: NewsSource,
        *,
        name: str | None = None,
        feed_url: str | None = None,
        scope: str | None = None,
        enabled: bool | None = None,
    ) -> NewsSource:
        """Apply partial updates to a source and persist."""
        if name is not None:
            source.name = _coerce_text(name)
        if feed_url is not None:
            source.feed_url = _coerce_text(feed_url)
        if scope is not None:
            source.scope = _coerce_text(scope)
        if enabled is not None:
            source.enabled = bool(enabled)
        source.updated_at = datetime.now(UTC)
        await self._session.flush()
        await self._session.refresh(source)
        return source

    async def delete_source(self, source: NewsSource) -> None:
        """Delete a source and its cached items."""
        # Explicit delete for portability (even if FK cascade is configured).
        await self._session.execute(
            delete(NewsItem).where(NewsItem.source_id == source.id)
        )
        await self._session.delete(source)
        await self._session.flush()

    # ------------------------------------------------------------------
    # News item queries
    # ------------------------------------------------------------------

    async def list_news(
        self,
        *,
        character_id: str,
        limit: int = DEFAULT_NEWS_LIST_LIMIT,
    ) -> list[tuple[NewsItem, NewsSource | None]]:
        """List cached news items for a character, newest first.

        Returns pairs of (item, source) so callers can expose source metadata
        without an extra query.
        """
        safe_limit = max(0, min(int(limit), MAX_NEWS_LIST_LIMIT))
        if safe_limit == 0:
            return []

        stmt = (
            select(NewsItem, NewsSource)
            .join(NewsSource, NewsSource.id == NewsItem.source_id, isouter=True)
            .where(NewsItem.character_id == character_id)
            .order_by(
                NewsItem.published_at.desc().nullslast(),
                NewsItem.fetched_at.desc(),
                NewsItem.id.desc(),
            )
            .limit(safe_limit)
        )
        result = await self._session.execute(stmt)
        rows = result.all()
        return [(row[0], row[1]) for row in rows]

    async def count_news(self, *, character_id: str) -> int:
        """Return total cached news items for a character."""
        stmt = (
            select(func.count())
            .select_from(NewsItem)
            .where(NewsItem.character_id == character_id)
        )
        result = await self._session.execute(stmt)
        return int(result.scalar_one() or 0)

    # ------------------------------------------------------------------
    # Refresh / upsert
    # ------------------------------------------------------------------

    async def refresh_sources(
        self,
        *,
        character_id: str,
        source_id: str | None = None,
    ) -> dict[str, Any]:
        """Refresh enabled sources for a character and return a refresh summary.

        Per-source fetch/parse failures are captured in source status/error
        fields and do not raise. This method raises
        :class:`NewsSourceNotFoundError` when an explicit ``source_id`` does not
        belong to the given character. Unexpected DB-level failures may raise.
        """
        sources = await self._select_sources_for_refresh(
            character_id=character_id,
            source_id=source_id,
        )
        if source_id is not None and not sources:
            raise NewsSourceNotFoundError("News source not found")

        refreshed_sources = 0
        new_items = 0
        statuses: list[dict[str, Any]] = []

        for source in sources:
            refreshed_sources += 1
            outcome = await self._refresh_one_source_safe(source)
            new_items += int(outcome.get("new_items", 0))
            statuses.append(self._source_status_payload(source, outcome=outcome))

        items_total = await self.count_news(character_id=character_id)
        return {
            "refreshed_sources": refreshed_sources,
            "new_items": new_items,
            "items_total": items_total,
            "sources": statuses,
        }

    async def refresh(
        self,
        *,
        character_id: str,
        source_id: str | None = None,
    ) -> dict[str, Any]:
        """Alias for refresh_sources (compatibility with callers)."""
        return await self.refresh_sources(
            character_id=character_id,
            source_id=source_id,
        )

    async def _select_sources_for_refresh(
        self,
        *,
        character_id: str,
        source_id: str | None,
    ) -> list[NewsSource]:
        """Select sources to refresh for a character.

        When ``source_id`` is provided, select only that source (even if
        disabled) and enforce character ownership. When absent, select all
        enabled sources owned by the character.
        """
        if source_id:
            stmt = select(NewsSource).where(
                NewsSource.id == source_id,
                NewsSource.character_id == character_id,
            )
            result = await self._session.execute(stmt)
            source = result.scalar_one_or_none()
            return [source] if source is not None else []

        stmt = (
            select(NewsSource)
            .where(NewsSource.character_id == character_id)
            .where(NewsSource.enabled.is_(True))
            .order_by(NewsSource.created_at.asc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def _refresh_one_source_safe(self, source: NewsSource) -> dict[str, Any]:
        """Refresh one source without raising per-source errors."""
        attempted_at = datetime.now(UTC)
        source.last_fetched_at = attempted_at
        source.updated_at = attempted_at
        try:
            entries = await self._fetch_feed_entries(source.feed_url)
            candidates = self.normalize_feed_entries(
                entries,
                source_id=source.id,
                character_id=source.character_id,
                source_name=source.name,
                fetched_at=attempted_at,
            )
            inserted = await self._upsert_items(source=source, candidates=candidates)
            source.last_success_at = attempted_at
            source.last_error = None
            source.updated_at = datetime.now(UTC)
            await self._session.flush()
            return {"status": "ok", "new_items": inserted}
        except Exception as exc:
            # Never log secrets (feed URL may contain tokens). Log source id only.
            logger.warning(
                "News source refresh failed (source_id=%s, error_type=%s)",
                source.id,
                type(exc).__name__,
            )
            source.last_error = _sanitize_error(exc)
            source.updated_at = datetime.now(UTC)
            try:
                await self._session.flush()
            except Exception:
                # If flush fails (e.g. DB issue), rollback is caller's concern.
                logger.exception(
                    "Failed to persist news source error status (source_id=%s)",
                    source.id,
                )
            return {"status": "error", "new_items": 0, "error": source.last_error}

    async def _fetch_feed_entries(self, feed_url: str) -> list[Mapping[str, Any]]:
        """Fetch and parse RSS/Atom feed entries.

        Network/parse errors are raised to the caller (per-source safe wrapper).
        """
        timeout = httpx.Timeout(self._fetch_timeout_seconds)
        async with httpx.AsyncClient(
            timeout=timeout,
            follow_redirects=True,
            headers={"User-Agent": "live-character-news-bot/0.1"},
        ) as client:
            response = await client.get(feed_url)
            response.raise_for_status()
            content = response.content

        parsed = await asyncio.to_thread(feedparser.parse, content)
        # feedparser sets bozo for malformed feeds; entries may still be usable,
        # but if there are no entries and bozo is set, treat as parse failure.
        entries = list(getattr(parsed, "entries", []) or [])
        bozo = bool(getattr(parsed, "bozo", False))
        bozo_exc = getattr(parsed, "bozo_exception", None)
        if bozo and not entries:
            if isinstance(bozo_exc, Exception):
                raise bozo_exc
            raise ValueError("Invalid RSS/Atom feed")
        # Return only mapping-like entries.
        normalized: list[Mapping[str, Any]] = []
        for entry in entries[:DEFAULT_REFRESH_LIMIT_PER_SOURCE]:
            if isinstance(entry, Mapping):
                normalized.append(entry)
            else:
                try:
                    normalized.append(dict(entry))
                except Exception:
                    continue
        return normalized

    async def _upsert_items(
        self,
        *,
        source: NewsSource,
        candidates: Sequence[NormalizedNewsItem],
    ) -> int:
        """Insert new news items, skipping duplicates.

        Dedupe is enforced by DB unique constraints and also by a pre-insert
        existence check to avoid noisy IntegrityErrors.
        """
        if not candidates:
            return 0

        urls = [c.original_url for c in candidates]
        hashes = [c.content_hash for c in candidates]

        existing_urls: set[str] = set()
        existing_hashes: set[str] = set()

        if urls:
            stmt = select(NewsItem.original_url).where(
                NewsItem.source_id == source.id,
                NewsItem.original_url.in_(urls),
            )
            result = await self._session.execute(stmt)
            existing_urls = {row[0] for row in result.all() if row[0]}

        if hashes:
            stmt = select(NewsItem.content_hash).where(
                NewsItem.source_id == source.id,
                NewsItem.content_hash.in_(hashes),
            )
            result = await self._session.execute(stmt)
            existing_hashes = {row[0] for row in result.all() if row[0]}

        inserted = 0
        seen_urls: set[str] = set(existing_urls)
        seen_hashes: set[str] = set(existing_hashes)

        for candidate in candidates:
            if (
                candidate.original_url in seen_urls
                or candidate.content_hash in seen_hashes
            ):
                continue
            item = NewsItem(
                source_id=candidate.source_id,
                character_id=candidate.character_id,
                external_id=candidate.external_id,
                title=candidate.title,
                summary=candidate.summary,
                original_url=candidate.original_url,
                published_at=candidate.published_at,
                fetched_at=candidate.fetched_at,
                content_hash=candidate.content_hash,
            )
            self._session.add(item)
            seen_urls.add(candidate.original_url)
            seen_hashes.add(candidate.content_hash)
            inserted += 1

        if inserted:
            await self._session.flush()
        return inserted

    @staticmethod
    def _source_status_payload(
        source: NewsSource,
        *,
        outcome: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Build a refresh status payload for a source."""
        status = "never_fetched"
        if outcome is not None:
            status = str(outcome.get("status") or status)
        else:
            if source.last_error:
                status = "error"
            elif source.last_success_at is not None:
                status = "ok"

        # Normalize status to contract values.
        if status not in {"ok", "error", "never_fetched"}:
            status = "error" if source.last_error else "ok"

        return {
            "id": source.id,
            "name": source.name,
            "status": status,
            "last_fetched_at": source.last_fetched_at,
            "last_success_at": source.last_success_at,
            "last_error": source.last_error,
        }


__all__ = ["NewsService", "NormalizedNewsItem"]
