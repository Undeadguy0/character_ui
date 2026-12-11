"""Integration: cross-character data isolation (Feature 008 / US3 / T027).

Regression for US3: character-scoped mood journal, stories, news
sources/items, and style profile/history must not leak between characters.

This test creates two characters, seeds data for character A only, then
verifies character B's endpoints return empty/isolated results while A's
endpoints still expose A's data. It uses the new character-scoped API paths
from contracts/character-data-api.md.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from app.models.emotion_log import EmotionAxis, EmotionLog, EmotionSourceType
from app.models.mood import MoodState
from app.models.news import NewsItem, NewsSource
from app.models.story import StoryEvent
from app.models.style import StyleChangeEvent, StyleProfile
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker


def _utcnow() -> datetime:
    return datetime.now(UTC)


async def _create_character(client: AsyncClient, *, name: str) -> str:
    response = await client.post("/api/characters", json={"name": name})
    assert response.status_code == 201, response.text
    payload = response.json()
    character = payload.get("character", payload)
    character_id = character["id"]
    assert isinstance(character_id, str) and character_id
    return character_id


async def _seed_character_a_data(
    session_factory: async_sessionmaker[AsyncSession],
    *,
    character_a_id: str,
) -> dict[str, str]:
    """Seed character-A-only rows across mood/stories/news/style tables.

    Returns identifiers useful for positive (A) / negative (B) assertions.
    """
    now = _utcnow()
    gap_start = now - timedelta(hours=3)
    gap_end = now - timedelta(hours=1)
    ids = {
        "emotion_log_id": "elog-a-1",
        "story_id": "story-a-1",
        "source_id": "news-source-a-1",
        "news_item_id": "news-item-a-1",
        "style_event_id": "style-event-a-1",
    }

    async with session_factory() as session:
        # Mood state (distinct values so a leaked profile is obvious).
        mood = await session.get(MoodState, character_a_id)
        if mood is None:
            mood = MoodState(
                character_id=character_a_id,
                joy=0.91,
                anger=0.12,
                sadness=0.13,
                fear=0.14,
                interest=0.92,
                trust=0.93,
                updated_at=now,
            )
            session.add(mood)
        else:
            mood.joy = 0.91
            mood.anger = 0.12
            mood.sadness = 0.13
            mood.fear = 0.14
            mood.interest = 0.92
            mood.trust = 0.93
            mood.updated_at = now

        session.add(
            EmotionLog(
                id=ids["emotion_log_id"],
                character_id=character_a_id,
                message_id=None,
                source_type=EmotionSourceType.SYSTEM,
                axis=EmotionAxis.JOY,
                delta_applied=0.2,
                confidence=0.9,
                reason="A-only journal entry",
                evaluator_provider="test",
                created_at=now,
            )
        )

        session.add(
            StoryEvent(
                id=ids["story_id"],
                character_id=character_a_id,
                happened_at=gap_start + timedelta(minutes=30),
                gap_start_at=gap_start,
                gap_end_at=gap_end,
                title="Секретная прогулка A",
                content="Только персонаж A был на этой прогулке.",
                is_fiction=True,
                participants=["друг A"],
                mood_effect_summary="спокойствие",
                contradiction_note=None,
                is_intimate=False,
                source_kind="generated_gap_event",
                created_at=now,
            )
        )

        source = NewsSource(
            id=ids["source_id"],
            character_id=character_a_id,
            name="Источник A",
            feed_url="https://a.example.test/rss.xml",
            scope="city",
            enabled=True,
            created_at=now,
            updated_at=now,
        )
        session.add(source)
        await session.flush()
        session.add(
            NewsItem(
                id=ids["news_item_id"],
                source_id=source.id,
                character_id=character_a_id,
                external_id="ext-a-1",
                title="Новость только A",
                summary="Эту новость должен видеть только персонаж A.",
                original_url="https://a.example.test/news/1",
                published_at=now,
                fetched_at=now,
                content_hash="hash-a-1",
            )
        )

        # Style profile: give A a distinctive value that B must not inherit.
        style_result = await session.execute(
            select(StyleProfile).where(StyleProfile.character_id == character_a_id)
        )
        style = style_result.scalar_one_or_none()
        if style is None:
            session.add(
                StyleProfile(
                    character_id=character_a_id,
                    initiative=0.91,
                    initiative_min=0.0,
                    initiative_max=1.0,
                    verbosity=0.92,
                    verbosity_min=0.0,
                    verbosity_max=1.0,
                    formality=0.13,
                    formality_min=0.0,
                    formality_max=1.0,
                    humor=0.84,
                    humor_min=0.0,
                    humor_max=1.0,
                    topic_focus=0.75,
                    topic_focus_min=0.0,
                    topic_focus_max=1.0,
                    created_at=now,
                    updated_at=now,
                )
            )
        else:
            style.initiative_min = 0.0
            style.initiative_max = 1.0
            style.verbosity_min = 0.0
            style.verbosity_max = 1.0
            style.formality_min = 0.0
            style.formality_max = 1.0
            style.humor_min = 0.0
            style.humor_max = 1.0
            style.topic_focus_min = 0.0
            style.topic_focus_max = 1.0
            style.initiative = 0.91
            style.verbosity = 0.92
            style.formality = 0.13
            style.humor = 0.84
            style.topic_focus = 0.75
            style.updated_at = now

        session.add(
            StyleChangeEvent(
                id=ids["style_event_id"],
                character_id=character_a_id,
                trigger="explicit_request",
                reason="A-only style change",
                message_id=None,
                parameter="verbosity",
                old_value=0.5,
                new_value=0.92,
                applied=True,
                meta={"scope": "character-a"},
                created_at=now,
            )
        )

        await session.commit()

    return ids


def _ids(items: list[dict[str, object]]) -> set[str]:
    result: set[str] = set()
    for item in items:
        value = item.get("id")
        if isinstance(value, str):
            result.add(value)
    return result


async def test_character_data_is_isolated_between_characters(
    client: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """A's mood/stories/news/style data is not returned by B endpoints."""
    character_a_id = await _create_character(client, name="Персонаж A")
    character_b_id = await _create_character(client, name="Персонаж B")
    assert character_a_id != character_b_id

    seeded = await _seed_character_a_data(
        session_factory, character_a_id=character_a_id
    )

    # --- Sanity: character A sees its own data.
    mood_a = await client.get(f"/api/characters/{character_a_id}/mood")
    assert mood_a.status_code == 200
    mood_a_values = mood_a.json()["mood"]["values"]
    assert mood_a_values["joy"] == pytest.approx(0.91)
    assert mood_a_values["trust"] == pytest.approx(0.93)

    journal_a = await client.get(f"/api/characters/{character_a_id}/mood/journal")
    assert journal_a.status_code == 200
    journal_a_items = journal_a.json()["items"]
    assert seeded["emotion_log_id"] in _ids(journal_a_items)
    assert all(item.get("character_id") == character_a_id for item in journal_a_items)

    stories_a = await client.get(f"/api/characters/{character_a_id}/stories")
    assert stories_a.status_code == 200
    stories_a_items = stories_a.json()["items"]
    assert seeded["story_id"] in _ids(stories_a_items)
    assert all(item.get("character_id") == character_a_id for item in stories_a_items)

    sources_a = await client.get(f"/api/characters/{character_a_id}/news/sources")
    assert sources_a.status_code == 200
    sources_a_items = sources_a.json()["items"]
    assert seeded["source_id"] in _ids(sources_a_items)
    assert all(item.get("character_id") == character_a_id for item in sources_a_items)

    news_a = await client.get(f"/api/characters/{character_a_id}/news")
    assert news_a.status_code == 200
    news_a_items = news_a.json()["items"]
    assert seeded["news_item_id"] in _ids(news_a_items)
    assert all(item.get("source_id") == seeded["source_id"] for item in news_a_items)

    style_a = await client.get(f"/api/characters/{character_a_id}/style")
    assert style_a.status_code == 200
    style_a_payload = style_a.json()
    style_a_profile = style_a_payload.get("profile", style_a_payload)
    assert style_a_profile["character_id"] == character_a_id
    verbosity_a = style_a_profile["parameters"]["verbosity"]["value"]
    assert verbosity_a == pytest.approx(0.92)

    style_history_a = await client.get(
        f"/api/characters/{character_a_id}/style/history"
    )
    assert style_history_a.status_code == 200
    style_history_a_items = style_history_a.json()["items"]
    assert seeded["style_event_id"] in _ids(style_history_a_items)
    assert all(
        item.get("character_id") == character_a_id for item in style_history_a_items
    )

    # --- Isolation: character B sees no A data.
    journal_b = await client.get(f"/api/characters/{character_b_id}/mood/journal")
    assert journal_b.status_code == 200
    journal_b_items = journal_b.json()["items"]
    assert journal_b_items == []
    assert seeded["emotion_log_id"] not in _ids(journal_b_items)

    stories_b = await client.get(f"/api/characters/{character_b_id}/stories")
    assert stories_b.status_code == 200
    stories_b_items = stories_b.json()["items"]
    assert stories_b_items == []
    assert seeded["story_id"] not in _ids(stories_b_items)

    sources_b = await client.get(f"/api/characters/{character_b_id}/news/sources")
    assert sources_b.status_code == 200
    sources_b_items = sources_b.json()["items"]
    assert sources_b_items == []
    assert seeded["source_id"] not in _ids(sources_b_items)

    news_b = await client.get(f"/api/characters/{character_b_id}/news")
    assert news_b.status_code == 200
    news_b_items = news_b.json()["items"]
    assert news_b_items == []
    assert seeded["news_item_id"] not in _ids(news_b_items)

    style_history_b = await client.get(
        f"/api/characters/{character_b_id}/style/history"
    )
    assert style_history_b.status_code == 200
    style_history_b_items = style_history_b.json()["items"]
    assert style_history_b_items == []
    assert seeded["style_event_id"] not in _ids(style_history_b_items)

    # Mood/style profile for B must exist as B's own state, not A's values.
    mood_b = await client.get(f"/api/characters/{character_b_id}/mood")
    assert mood_b.status_code == 200
    mood_b_payload = mood_b.json()["mood"]
    assert mood_b_payload["character_id"] == character_b_id
    mood_b_values = mood_b_payload["values"]
    assert mood_b_values["joy"] != pytest.approx(0.91)
    assert mood_b_values["trust"] != pytest.approx(0.93)

    style_b = await client.get(f"/api/characters/{character_b_id}/style")
    assert style_b.status_code == 200
    style_b_payload = style_b.json()
    style_b_profile = style_b_payload.get("profile", style_b_payload)
    assert style_b_profile["character_id"] == character_b_id
    verbosity_b = style_b_profile["parameters"]["verbosity"]["value"]
    assert verbosity_b != pytest.approx(0.92)
