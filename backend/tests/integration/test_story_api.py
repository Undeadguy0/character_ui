"""Integration: stories timeline HTTP API (US5 / T027).

Covers:
- GET /api/stories returns chronological timeline entries with is_fiction=true
  and story-only fields (no news mixing).
- POST /api/stories/generate is idempotent and returns a contract-shaped
  response (created / skipped_reason / items).
"""

from __future__ import annotations

from datetime import UTC, datetime

from app.models.character import DEFAULT_CHARACTER_ID
from app.models.message import (
    DEFAULT_CONVERSATION_ID,
    Message,
    MessageRole,
    MessageStatus,
)
from app.models.story import StoryEvent
from app.services.character_bootstrap import ensure_default_character
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

# Contract fields for StoryEvent (stories-api.yaml / StoryEvent schema).
STORY_EVENT_REQUIRED_FIELDS = {
    "id",
    "character_id",
    "happened_at",
    "title",
    "content",
    "is_fiction",
    "created_at",
}
STORY_EVENT_OPTIONAL_FIELDS = {
    "gap_start_at",
    "gap_end_at",
    "participants",
    "contradiction_note",
    "mood_effect_summary",
}
STORY_EVENT_ALLOWED_FIELDS = STORY_EVENT_REQUIRED_FIELDS | STORY_EVENT_OPTIONAL_FIELDS

# Fields that belong to news items, not story timeline entries.
NEWS_ONLY_FIELDS = {
    "url",
    "source",
    "source_name",
    "published_at",
    "summary",
    "image_url",
    "external_id",
}


def _aware(value: str) -> datetime:
    """Parse an ISO datetime string into a UTC-aware datetime for ordering checks."""
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(UTC)


async def _seed_story_event(
    session: AsyncSession,
    *,
    happened_at: datetime,
    title: str,
    content: str,
    gap_start_at: datetime,
    gap_end_at: datetime,
    created_at: datetime,
    conversation_id: str = DEFAULT_CONVERSATION_ID,
    character_id: str = DEFAULT_CHARACTER_ID,
    is_intimate: bool = False,
    participants: list[str] | None = None,
) -> StoryEvent:
    """Insert a deterministic StoryEvent row for API tests."""
    event = StoryEvent(
        character_id=character_id,
        conversation_id=conversation_id,
        happened_at=happened_at,
        gap_start_at=gap_start_at,
        gap_end_at=gap_end_at,
        title=title,
        content=content,
        is_fiction=True,
        participants=participants if participants is not None else [],
        is_intimate=is_intimate,
        source_kind="generated_gap_event",
        created_at=created_at,
    )
    session.add(event)
    await session.commit()
    await session.refresh(event)
    return event


async def test_get_stories_returns_chronological_story_only_timeline(
    client: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """GET /api/stories returns chronological fictional entries with no news fields."""
    gap_start = datetime(2026, 12, 10, 8, 0, 0, tzinfo=UTC)
    gap_end = datetime(2026, 12, 10, 10, 0, 0, tzinfo=UTC)

    async with session_factory() as session:
        await ensure_default_character(session)
        # Insert out of happened_at order to prove the API sorts chronologically.
        later = await _seed_story_event(
            session,
            happened_at=datetime(2026, 12, 10, 9, 45, 0, tzinfo=UTC),
            title="Вечерний чай",
            content="Сделала чай и посмотрела в окно.",
            gap_start_at=gap_start,
            gap_end_at=gap_end,
            created_at=datetime(2026, 12, 10, 10, 5, 0, tzinfo=UTC),
            participants=["соседка"],
        )
        earlier = await _seed_story_event(
            session,
            happened_at=datetime(2026, 12, 10, 8, 30, 0, tzinfo=UTC),
            title="Утренняя прогулка",
            content="Прогулялась у моря перед работой.",
            gap_start_at=gap_start,
            gap_end_at=gap_end,
            created_at=datetime(2026, 12, 10, 10, 6, 0, tzinfo=UTC),
            participants=[],
        )

    response = await client.get("/api/stories")

    assert response.status_code == 200
    # Stories endpoint is timeline-only; no news route/shape is mixed in.
    assert response.request.url.path == "/api/stories"

    payload = response.json()
    assert set(payload.keys()) == {"items"}
    items = payload["items"]
    assert isinstance(items, list)
    assert len(items) == 2

    # Chronological order by happened_at ascending.
    assert [item["id"] for item in items] == [earlier.id, later.id]
    happened_ats = [_aware(item["happened_at"]) for item in items]
    assert happened_ats == sorted(happened_ats)
    assert happened_ats[0] < happened_ats[1]

    for item in items:
        # Contract shape: only story fields, all required fields present.
        assert STORY_EVENT_REQUIRED_FIELDS.issubset(item.keys())
        assert set(item.keys()).issubset(STORY_EVENT_ALLOWED_FIELDS)

        # Fiction marker is explicit and true.
        assert item["is_fiction"] is True

        # No news-specific fields mixed into story timeline entries.
        assert NEWS_ONLY_FIELDS.isdisjoint(item.keys())

        # Basic story identity/values.
        assert item["character_id"] == DEFAULT_CHARACTER_ID
        assert isinstance(item["title"], str) and item["title"]
        assert isinstance(item["content"], str) and item["content"]
        assert isinstance(item["participants"], list)


async def test_post_stories_generate_is_idempotent_no_previous_interaction(
    client: AsyncClient,
) -> None:
    """POST /api/stories/generate is a no-op without an interaction anchor."""
    first = await client.post("/api/stories/generate")
    second = await client.post("/api/stories/generate")

    assert first.status_code == 200
    assert second.status_code == 200

    first_payload = first.json()
    second_payload = second.json()

    # Idempotent no-op: same contract-shaped result on repeated calls.
    assert first_payload == second_payload
    for payload in (first_payload, second_payload):
        assert set(payload.keys()) == {"created", "skipped_reason", "items"}
        assert payload["created"] == 0
        assert payload["skipped_reason"] == "no_previous_interaction"
        assert payload["items"] == []
        assert isinstance(payload["created"], int)
        assert isinstance(payload["skipped_reason"], str)


async def test_post_stories_generate_is_idempotent_when_gap_already_processed(
    client: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """POST /api/stories/generate reports already_processed for an existing gap."""
    anchor = datetime(2026, 12, 10, 8, 0, 0, tzinfo=UTC)
    now = datetime(2026, 12, 10, 10, 0, 0, tzinfo=UTC)

    async with session_factory() as session:
        await ensure_default_character(session)
        session.add(
            Message(
                role=MessageRole.USER,
                content="Привет, я был в отъезде.",
                status=MessageStatus.COMPLETED,
                conversation_id=DEFAULT_CONVERSATION_ID,
                created_at=anchor,
            )
        )
        await session.commit()
        # Pre-seed a story for the exact gap window so generation is a no-op.
        await _seed_story_event(
            session,
            happened_at=datetime(2026, 12, 10, 9, 0, 0, tzinfo=UTC),
            title="Существующая история",
            content="Уже сохранённое событие за этот промежуток.",
            gap_start_at=anchor,
            gap_end_at=now,
            created_at=datetime(2026, 12, 10, 10, 1, 0, tzinfo=UTC),
        )

    request_body = {"now": now.isoformat()}

    first = await client.post("/api/stories/generate", json=request_body)
    second = await client.post("/api/stories/generate", json=request_body)

    assert first.status_code == 200
    assert second.status_code == 200

    first_payload = first.json()
    second_payload = second.json()

    # Idempotent: repeated call does not create new entries.
    assert first_payload == second_payload
    for payload in (first_payload, second_payload):
        assert set(payload.keys()) == {"created", "skipped_reason", "items"}
        assert payload["created"] == 0
        assert payload["skipped_reason"] == "already_processed"
        assert payload["items"] == []

    # Timeline remains the single pre-seeded story (no duplicates / no news mixing).
    timeline = await client.get("/api/stories")
    assert timeline.status_code == 200
    timeline_payload = timeline.json()
    assert len(timeline_payload["items"]) == 1
    only_item = timeline_payload["items"][0]
    assert only_item["is_fiction"] is True
    assert only_item["title"] == "Существующая история"
    assert NEWS_ONLY_FIELDS.isdisjoint(only_item.keys())
