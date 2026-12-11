"""Integration: news source CRUD and news feed/refresh contract (US1 / T011, T026).

Covers contract in specs/005-rss-news-style-adaptation/contracts/news-api.md,
updated for character-scoped routes (Feature 008):
- GET/POST/PATCH/DELETE /api/characters/{character_id}/news/sources
- GET /api/characters/{character_id}/news
- POST /api/characters/{character_id}/news/refresh

Validation/error cases (per contract):
- 422 invalid URL/scope on source create
- 404 unknown source for patch/delete

Refresh tests mock RSS HTTP fetch (no real network).
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import respx
from app.models.character import CharacterProfile
from httpx import AsyncClient, Response
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

CHARACTER_ID = "char-news-1"
OTHER_CHARACTER_ID = "char-news-2"

# Contract fields for NewsSource (news-api.md).
NEWS_SOURCE_REQUIRED_FIELDS = {
    "id",
    "character_id",
    "name",
    "feed_url",
    "scope",
    "enabled",
    "last_fetched_at",
    "last_success_at",
    "last_error",
}

# Contract fields for NewsItem (news-api.md).
NEWS_ITEM_REQUIRED_FIELDS = {
    "id",
    "source_id",
    "source_name",
    "title",
    "summary",
    "original_url",
    "published_at",
    "fetched_at",
    "scope",
}

# Fields that belong to fictional stories, not real news items.
STORY_ONLY_FIELDS = {
    "is_fiction",
    "content",
    "happened_at",
    "gap_start_at",
    "gap_end_at",
    "participants",
    "contradiction_note",
    "mood_effect_summary",
}


async def _create_character(
    session_factory: async_sessionmaker[AsyncSession],
    *,
    character_id: str = CHARACTER_ID,
    name: str = "Мира",
) -> str:
    now = datetime.now(UTC)
    async with session_factory() as session:
        session.add(
            CharacterProfile(
                id=character_id,
                name=name,
                system_prompt="",
                created_at=now,
                updated_at=now,
            )
        )
        await session.commit()
    return character_id


def _sources_url(character_id: str = CHARACTER_ID) -> str:
    return f"/api/characters/{character_id}/news/sources"


def _source_url(source_id: str, character_id: str = CHARACTER_ID) -> str:
    return f"/api/characters/{character_id}/news/sources/{source_id}"


def _news_url(character_id: str = CHARACTER_ID) -> str:
    return f"/api/characters/{character_id}/news"


def _refresh_url(character_id: str = CHARACTER_ID) -> str:
    return f"/api/characters/{character_id}/news/refresh"


def _sample_rss_feed(
    *,
    title: str = "Новость дня",
    link: str = "https://example.com/news/1",
    description: str = "Короткое описание новости.",
    pub_date: str = "Tue, 10 Dec 2026 10:00:00 +0000",
    guid: str = "news-1",
) -> str:
    """Build a minimal RSS 2.0 feed containing one item."""
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>Test Feed</title>
    <link>https://example.com/</link>
    <description>Test feed</description>
    <item>
      <title>{title}</title>
      <link>{link}</link>
      <guid>{guid}</guid>
      <pubDate>{pub_date}</pubDate>
      <description>{description}</description>
    </item>
  </channel>
</rss>
"""


def _assert_source_shape(source: dict[str, Any]) -> None:
    """Assert a news source payload matches the contract shape."""
    assert NEWS_SOURCE_REQUIRED_FIELDS.issubset(source.keys())
    assert isinstance(source["id"], str) and source["id"]
    assert isinstance(source["character_id"], str) and source["character_id"]
    assert isinstance(source["name"], str) and source["name"]
    assert isinstance(source["feed_url"], str) and source["feed_url"]
    assert source["scope"] in {"city", "country"}
    assert isinstance(source["enabled"], bool)
    # nullable fields
    for field in ("last_fetched_at", "last_success_at", "last_error"):
        assert field in source


def _assert_news_item_shape(item: dict[str, Any]) -> None:
    """Assert a news item payload matches the contract shape and is not a story."""
    assert NEWS_ITEM_REQUIRED_FIELDS.issubset(item.keys())
    assert STORY_ONLY_FIELDS.isdisjoint(item.keys())
    assert isinstance(item["id"], str) and item["id"]
    assert isinstance(item["source_id"], str) and item["source_id"]
    assert isinstance(item["source_name"], str) and item["source_name"]
    assert isinstance(item["title"], str) and item["title"]
    assert isinstance(item["original_url"], str) and item["original_url"].startswith(
        ("http://", "https://")
    )
    assert item["scope"] in {"city", "country"}
    # summary may be null or string
    assert item["summary"] is None or isinstance(item["summary"], str)
    # timestamps present as strings
    assert isinstance(item["fetched_at"], str) and item["fetched_at"]
    assert item["published_at"] is None or isinstance(item["published_at"], str)


async def _create_source(
    client: AsyncClient,
    *,
    character_id: str = CHARACTER_ID,
    name: str = "Клопс",
    feed_url: str = "https://example.com/rss.xml",
    scope: str = "city",
    enabled: bool = True,
) -> dict[str, Any]:
    """Create a news source through the API and return its payload."""
    response = await client.post(
        _sources_url(character_id),
        json={
            "name": name,
            "feed_url": feed_url,
            "scope": scope,
            "enabled": enabled,
        },
    )
    assert response.status_code == 201
    payload = response.json()
    _assert_source_shape(payload)
    return payload


async def test_get_news_sources_returns_empty_list_initially(
    client: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """GET sources returns an empty items list when none configured."""
    await _create_character(session_factory)

    response = await client.get(_sources_url())

    assert response.status_code == 200
    payload = response.json()
    assert set(payload.keys()) == {"items"}
    assert payload["items"] == []


async def test_post_news_source_creates_source_and_get_lists_it(
    client: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """POST creates a source; GET lists it for the same character."""
    await _create_character(session_factory)

    created = await _create_source(
        client,
        name="Клопс",
        feed_url="https://example.com/rss.xml",
        scope="city",
        enabled=True,
    )

    assert created["name"] == "Клопс"
    assert created["feed_url"] == "https://example.com/rss.xml"
    assert created["scope"] == "city"
    assert created["enabled"] is True
    assert created["character_id"] == CHARACTER_ID

    list_response = await client.get(_sources_url())
    assert list_response.status_code == 200
    payload = list_response.json()
    assert set(payload.keys()) == {"items"}
    assert len(payload["items"]) == 1

    listed = payload["items"][0]
    _assert_source_shape(listed)
    assert listed["id"] == created["id"]
    assert listed["name"] == "Клопс"
    assert listed["feed_url"] == "https://example.com/rss.xml"
    assert listed["scope"] == "city"


async def test_post_news_source_rejects_invalid_url_and_scope(
    client: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """POST source returns 422 for invalid URL or invalid scope."""
    await _create_character(session_factory)

    invalid_url_response = await client.post(
        _sources_url(),
        json={
            "name": "Bad URL",
            "feed_url": "not-a-url",
            "scope": "city",
            "enabled": True,
        },
    )
    assert invalid_url_response.status_code == 422

    missing_scheme_response = await client.post(
        _sources_url(),
        json={
            "name": "FTP source",
            "feed_url": "ftp://example.com/rss.xml",
            "scope": "city",
            "enabled": True,
        },
    )
    assert missing_scheme_response.status_code == 422

    invalid_scope_response = await client.post(
        _sources_url(),
        json={
            "name": "Bad scope",
            "feed_url": "https://example.com/rss.xml",
            "scope": "planet",
            "enabled": True,
        },
    )
    assert invalid_scope_response.status_code == 422


async def test_patch_news_source_updates_fields(
    client: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """PATCH updates source fields and returns updated source."""
    await _create_character(session_factory)
    created = await _create_source(
        client,
        name="Клопс",
        feed_url="https://example.com/rss.xml",
        scope="city",
        enabled=True,
    )

    patch_response = await client.patch(
        _source_url(created["id"]),
        json={
            "name": "Калининград.Ru",
            "feed_url": "https://kaliningrad.example.com/feed.xml",
            "scope": "country",
            "enabled": False,
        },
    )

    assert patch_response.status_code == 200
    updated = patch_response.json()
    _assert_source_shape(updated)
    assert updated["id"] == created["id"]
    assert updated["name"] == "Калининград.Ru"
    assert updated["feed_url"] == "https://kaliningrad.example.com/feed.xml"
    assert updated["scope"] == "country"
    assert updated["enabled"] is False

    # Persisted view matches update.
    list_response = await client.get(_sources_url())
    assert list_response.status_code == 200
    items = list_response.json()["items"]
    assert len(items) == 1
    assert items[0]["name"] == "Калининград.Ru"
    assert items[0]["enabled"] is False


async def test_patch_news_source_unknown_returns_404(
    client: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """PATCH returns 404 for unknown source."""
    await _create_character(session_factory)

    response = await client.patch(
        _source_url("nonexistent-source-id"),
        json={"name": "Nope"},
    )

    assert response.status_code == 404


async def test_delete_news_source_removes_it_and_unknown_returns_404(
    client: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """DELETE removes source; unknown id returns 404."""
    await _create_character(session_factory)
    created = await _create_source(client)

    delete_response = await client.delete(_source_url(created["id"]))
    assert delete_response.status_code == 204

    list_response = await client.get(_sources_url())
    assert list_response.status_code == 200
    assert list_response.json()["items"] == []

    missing_delete = await client.delete(_source_url(created["id"]))
    assert missing_delete.status_code == 404


async def test_get_news_returns_empty_items_initially(
    client: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """GET /news returns an empty cached-news list initially."""
    await _create_character(session_factory)

    response = await client.get(_news_url())

    assert response.status_code == 200
    payload = response.json()
    assert set(payload.keys()) == {"items"}
    assert payload["items"] == []


async def test_refresh_fetches_rss_and_get_news_returns_cached_items(
    client: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """POST refresh fetches RSS (mocked) and GET /news returns items."""
    await _create_character(session_factory)
    feed_url = "https://example.com/rss.xml"
    created = await _create_source(
        client,
        name="Клопс",
        feed_url=feed_url,
        scope="city",
        enabled=True,
    )

    rss_body = _sample_rss_feed(
        title="В Калининграде открыли набережную",
        link="https://example.com/news/kaliningrad-embankment",
        description="На набережной завершили ремонт.",
        pub_date="Tue, 10 Dec 2026 10:00:00 +0000",
        guid="kaliningrad-embankment",
    )

    with respx.mock(assert_all_called=False) as router:
        router.get(feed_url).mock(
            return_value=Response(
                200,
                content=rss_body,
                headers={"Content-Type": "application/rss+xml"},
            )
        )

        refresh_response = await client.post(_refresh_url(), json={})

    assert refresh_response.status_code == 200
    refresh_payload = refresh_response.json()
    assert set(refresh_payload.keys()) == {
        "refreshed_sources",
        "new_items",
        "items_total",
        "sources",
    }
    assert refresh_payload["refreshed_sources"] == 1
    assert refresh_payload["new_items"] >= 1
    assert refresh_payload["items_total"] >= 1
    assert isinstance(refresh_payload["sources"], list)
    assert len(refresh_payload["sources"]) == 1

    source_status = refresh_payload["sources"][0]
    assert source_status["id"] == created["id"]
    assert source_status["name"] == "Клопс"
    assert source_status["status"] == "ok"
    assert source_status["last_error"] is None
    assert isinstance(source_status["last_fetched_at"], str)
    assert isinstance(source_status["last_success_at"], str)

    news_response = await client.get(_news_url())
    assert news_response.status_code == 200
    news_payload = news_response.json()
    assert set(news_payload.keys()) == {"items"}
    items = news_payload["items"]
    assert isinstance(items, list)
    assert len(items) >= 1

    item = items[0]
    _assert_news_item_shape(item)
    assert item["source_id"] == created["id"]
    assert item["source_name"] == "Клопс"
    assert item["scope"] == "city"
    assert item["original_url"] == "https://example.com/news/kaliningrad-embankment"
    assert "набереж" in item["title"].lower()

    # No fictional story fields mixed into real news response.
    assert STORY_ONLY_FIELDS.isdisjoint(item.keys())


async def test_refresh_with_source_id_targets_only_that_source(
    client: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """POST refresh with source_id refreshes only the selected source."""
    await _create_character(session_factory)
    feed_url_a = "https://example.com/a.xml"
    feed_url_b = "https://example.com/b.xml"
    source_a = await _create_source(
        client,
        name="Source A",
        feed_url=feed_url_a,
        scope="city",
        enabled=True,
    )
    await _create_source(
        client,
        name="Source B",
        feed_url=feed_url_b,
        scope="country",
        enabled=True,
    )

    rss_body = _sample_rss_feed(
        title="Только источник A",
        link="https://example.com/news/a-1",
        guid="a-1",
    )

    with respx.mock(assert_all_called=False) as router:
        route_a = router.get(feed_url_a).mock(
            return_value=Response(
                200,
                content=rss_body,
                headers={"Content-Type": "application/rss+xml"},
            )
        )
        route_b = router.get(feed_url_b).mock(
            return_value=Response(
                200,
                content=_sample_rss_feed(
                    title="B",
                    link="https://example.com/news/b-1",
                    guid="b-1",
                ),
            )
        )

        refresh_response = await client.post(
            _refresh_url(),
            json={"source_id": source_a["id"]},
        )

    assert refresh_response.status_code == 200
    payload = refresh_response.json()
    assert payload["refreshed_sources"] == 1
    assert [s["id"] for s in payload["sources"]] == [source_a["id"]]
    assert route_a.called
    assert not route_b.called


async def test_get_news_honors_limit_query_param(
    client: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """GET /news respects the limit query parameter."""
    await _create_character(session_factory)
    feed_url = "https://example.com/rss.xml"
    await _create_source(client, feed_url=feed_url)

    rss_body = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>Test Feed</title>
    <link>https://example.com/</link>
    <description>Test feed</description>
    <item>
      <title>News 1</title>
      <link>https://example.com/news/1</link>
      <guid>1</guid>
      <pubDate>Tue, 10 Dec 2026 10:00:00 +0000</pubDate>
      <description>Desc 1</description>
    </item>
    <item>
      <title>News 2</title>
      <link>https://example.com/news/2</link>
      <guid>2</guid>
      <pubDate>Tue, 10 Dec 2026 11:00:00 +0000</pubDate>
      <description>Desc 2</description>
    </item>
  </channel>
</rss>
"""

    with respx.mock(assert_all_called=False) as router:
        router.get(feed_url).mock(
            return_value=Response(
                200,
                content=rss_body,
                headers={"Content-Type": "application/rss+xml"},
            )
        )
        refresh_response = await client.post(_refresh_url(), json={})
    assert refresh_response.status_code == 200

    limited = await client.get(_news_url(), params={"limit": 1})
    assert limited.status_code == 200
    payload = limited.json()
    assert set(payload.keys()) == {"items"}
    assert len(payload["items"]) == 1
    _assert_news_item_shape(payload["items"][0])


async def test_news_sources_and_items_are_isolated_between_characters(
    client: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """Sources/items of character A are not visible under character B."""
    await _create_character(session_factory, character_id="char-news-a", name="Алиса")
    await _create_character(session_factory, character_id="char-news-b", name="Борис")

    feed_url_a = "https://example.com/a.xml"
    feed_url_b = "https://example.com/b.xml"
    await _create_source(
        client,
        character_id="char-news-a",
        name="Source A",
        feed_url=feed_url_a,
        scope="city",
    )
    await _create_source(
        client,
        character_id="char-news-b",
        name="Source B",
        feed_url=feed_url_b,
        scope="country",
    )

    with respx.mock(assert_all_called=False) as router:
        router.get(feed_url_a).mock(
            return_value=Response(
                200,
                content=_sample_rss_feed(
                    title="Новость Алисы",
                    link="https://example.com/news/a-1",
                    guid="a-1",
                ),
                headers={"Content-Type": "application/rss+xml"},
            )
        )
        router.get(feed_url_b).mock(
            return_value=Response(
                200,
                content=_sample_rss_feed(
                    title="Новость Бориса",
                    link="https://example.com/news/b-1",
                    guid="b-1",
                ),
                headers={"Content-Type": "application/rss+xml"},
            )
        )
        assert (
            await client.post(_refresh_url("char-news-a"), json={})
        ).status_code == 200
        assert (
            await client.post(_refresh_url("char-news-b"), json={})
        ).status_code == 200

    sources_a = (await client.get(_sources_url("char-news-a"))).json()["items"]
    sources_b = (await client.get(_sources_url("char-news-b"))).json()["items"]
    news_a = (await client.get(_news_url("char-news-a"))).json()["items"]
    news_b = (await client.get(_news_url("char-news-b"))).json()["items"]

    assert [s["name"] for s in sources_a] == ["Source A"]
    assert [s["name"] for s in sources_b] == ["Source B"]
    assert all(s["character_id"] == "char-news-a" for s in sources_a)
    assert all(s["character_id"] == "char-news-b" for s in sources_b)

    assert [item["title"] for item in news_a] == ["Новость Алисы"]
    assert [item["title"] for item in news_b] == ["Новость Бориса"]
    assert all(item["source_name"] == "Source A" for item in news_a)
    assert all(item["source_name"] == "Source B" for item in news_b)
