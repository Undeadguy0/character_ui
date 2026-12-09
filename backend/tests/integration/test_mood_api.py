"""Integration: mood HTTP API — current state and journal (US3 / T042).

GET /api/mood should already pass (US2 / T038–T040).
GET /api/mood/journal is TDD until T044 (newest-first, limit 1..200 default 50,
invalid limit → 400).

Uses the shared ASGI ``client`` fixture from conftest.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from app.models.character import DEFAULT_CHARACTER_ID
from app.models.emotion_log import EmotionAxis, EmotionLog, EmotionSourceType
from app.services.character_bootstrap import ensure_default_character
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

MOOD_AXES = ("joy", "anger", "sadness", "fear", "interest", "trust")

JOURNAL_ENTRY_REQUIRED = (
    "id",
    "character_id",
    "axis",
    "delta_applied",
    "confidence",
    "reason",
    "source_type",
    "created_at",
)


def _aware(dt: datetime) -> datetime:
    """Normalize SQLite-naive / ISO timestamps to UTC-aware for comparisons."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def _parse_created_at(value: str) -> datetime:
    """Parse API date-time (accept trailing Z)."""
    return _aware(datetime.fromisoformat(value.replace("Z", "+00:00")))


async def _seed_journal_entries(
    session: AsyncSession,
    *,
    count: int,
    base_time: datetime | None = None,
) -> list[EmotionLog]:
    """Insert ``count`` journal rows with strictly increasing ``created_at``.

    Returns rows in insertion order (oldest → newest). Newest-first API order
    is the reverse of this list.
    """
    start = (
        base_time
        if base_time is not None
        else datetime(2026, 6, 1, 12, 0, 0, tzinfo=UTC)
    )
    axes = list(EmotionAxis)
    rows: list[EmotionLog] = []
    for index in range(count):
        created_at = start + timedelta(seconds=index)
        row = EmotionLog(
            character_id=DEFAULT_CHARACTER_ID,
            message_id=None,
            source_type=EmotionSourceType.USER_MESSAGE,
            axis=axes[index % len(axes)],
            delta_applied=0.1 + (index % 10) * 0.01,
            confidence=0.9,
            reason=f"test journal entry {index}",
            evaluator_provider="fake",
            created_at=created_at,
        )
        session.add(row)
        rows.append(row)
    await session.commit()
    for row in rows:
        await session.refresh(row)
    return rows


async def test_get_mood_returns_six_bounded_values(
    client: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """GET /api/mood returns character mood with six axes each in [0, 1]."""
    async with session_factory() as session:
        await ensure_default_character(session)

    response = await client.get("/api/mood")
    assert response.status_code == 200
    payload = response.json()

    assert "mood" in payload
    mood = payload["mood"]
    assert mood["character_id"] == DEFAULT_CHARACTER_ID
    assert "updated_at" in mood
    assert mood["updated_at"]

    values = mood["values"]
    assert set(values) == set(MOOD_AXES)
    for axis in MOOD_AXES:
        value = values[axis]
        assert isinstance(value, (int, float))
        assert 0.0 <= float(value) <= 1.0, f"{axis}={value} out of [0, 1]"


async def test_get_mood_journal_newest_first_and_required_fields(
    client: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """GET /api/mood/journal returns entries newest-first with contract fields."""
    async with session_factory() as session:
        await ensure_default_character(session)
        seeded = await _seed_journal_entries(session, count=3)

    response = await client.get("/api/mood/journal")
    assert response.status_code == 200
    payload = response.json()
    assert "items" in payload
    items = payload["items"]
    assert len(items) == 3

    for entry in items:
        for field in JOURNAL_ENTRY_REQUIRED:
            assert field in entry, f"missing field {field}"
        assert entry["character_id"] == DEFAULT_CHARACTER_ID
        assert entry["axis"] in MOOD_AXES
        assert entry["source_type"] == EmotionSourceType.USER_MESSAGE.value
        assert 0.0 <= float(entry["confidence"]) <= 1.0

    created_ats = [_parse_created_at(item["created_at"]) for item in items]
    assert created_ats == sorted(created_ats, reverse=True)

    newest_seed = seeded[-1]
    assert items[0]["id"] == newest_seed.id
    assert items[0]["reason"] == newest_seed.reason


async def test_get_mood_journal_honours_limit_default_and_bounds(
    client: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """Journal ``limit`` defaults to 50, accepts 1..200, and truncates results."""
    async with session_factory() as session:
        await ensure_default_character(session)
        seeded = await _seed_journal_entries(session, count=55)

    default_response = await client.get("/api/mood/journal")
    assert default_response.status_code == 200
    default_items = default_response.json()["items"]
    assert len(default_items) == 50
    assert default_items[0]["id"] == seeded[-1].id

    limited = await client.get("/api/mood/journal", params={"limit": 1})
    assert limited.status_code == 200
    limited_items = limited.json()["items"]
    assert len(limited_items) == 1
    assert limited_items[0]["id"] == seeded[-1].id

    capped = await client.get("/api/mood/journal", params={"limit": 200})
    assert capped.status_code == 200
    capped_items = capped.json()["items"]
    assert len(capped_items) == 55
    assert capped_items[0]["id"] == seeded[-1].id
    assert capped_items[-1]["id"] == seeded[0].id


async def test_get_mood_journal_rejects_invalid_limit(
    client: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """Invalid ``limit`` query values are rejected with HTTP 400."""
    async with session_factory() as session:
        await ensure_default_character(session)

    for bad_limit in (0, -1, 201):
        response = await client.get("/api/mood/journal", params={"limit": bad_limit})
        assert response.status_code == 400, (
            f"limit={bad_limit} → {response.status_code}"
        )
