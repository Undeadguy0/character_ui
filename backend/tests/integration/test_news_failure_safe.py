"""Integration: RSS refresh failures are non-fatal and keep chat working.

Covers feature 005 / US1 / T012:
- one source fails (timeout/unreachable/invalid feed) while another succeeds
- refresh returns per-source status/error for the failed source
- cached items from successful source remain available
- chat send/reply still works after RSS failures

External RSS HTTP fetches are mocked with respx (no real network).
"""

from __future__ import annotations

import json
from typing import Any

import httpx
import pytest
import respx
from httpx import AsyncClient

from tests.conftest import FakeLLMClient


def _rss_feed_xml(
    *,
    title: str,
    link: str,
    description: str = "Короткое описание новости",
    pub_date: str = "Tue, 10 Dec 2026 10:00:00 +0000",
) -> str:
    """Build a minimal valid RSS 2.0 feed with one item."""
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>Test feed</title>
    <link>https://example.com/</link>
    <description>Test</description>
    <item>
      <title>{title}</title>
      <link>{link}</link>
      <guid>{link}</guid>
      <pubDate>{pub_date}</pubDate>
      <description>{description}</description>
    </item>
  </channel>
</rss>
"""


async def _bootstrap_conversation(client: AsyncClient) -> tuple[str, str]:
    """Create a character and conversation; return (conversation_id, character_id)."""
    char_resp = await client.post(
        "/api/characters",
        json={"name": "Тест", "city": "Калининград", "country": "Россия"},
    )
    assert char_resp.status_code == 201
    character_id = char_resp.json()["character"]["id"]
    conv_resp = await client.post(
        f"/api/characters/{character_id}/conversations",
        json={"title": "Тест"},
    )
    assert conv_resp.status_code == 201
    return conv_resp.json()["conversation"]["id"], character_id


def _parse_sse_events(body: str) -> list[tuple[str, dict[str, Any]]]:
    """Parse named SSE events with JSON data payloads from a response body."""
    events: list[tuple[str, dict[str, Any]]] = []
    for block in body.split("\n\n"):
        block = block.strip()
        if not block:
            continue
        event_name: str | None = None
        data_lines: list[str] = []
        for line in block.splitlines():
            if line.startswith("event:"):
                event_name = line.removeprefix("event:").strip()
            elif line.startswith("data:"):
                data_lines.append(line.removeprefix("data:").strip())
        if event_name is None:
            continue
        payload = json.loads("\n".join(data_lines)) if data_lines else {}
        events.append((event_name, payload))
    return events


async def _read_sse_body(
    client: AsyncClient,
    conversation_id: str,
    message_id: str,
) -> str:
    """Consume the reply SSE stream and return the raw body text."""
    async with client.stream(
        "GET",
        f"/api/conversations/{conversation_id}/messages/{message_id}/reply/stream",
    ) as stream_response:
        assert stream_response.status_code == 200
        content_type = stream_response.headers.get("content-type", "")
        assert "text/event-stream" in content_type
        body = ""
        async for text in stream_response.aiter_text():
            body += text
    return body


async def _create_source(
    client: AsyncClient,
    *,
    character_id: str,
    name: str,
    feed_url: str,
    scope: str = "city",
    enabled: bool = True,
) -> dict[str, Any]:
    """Create a news source through the character-scoped API and return the payload."""
    response = await client.post(
        f"/api/characters/{character_id}/news/sources",
        json={
            "name": name,
            "feed_url": feed_url,
            "scope": scope,
            "enabled": enabled,
        },
    )
    assert response.status_code == 201
    payload = response.json()
    assert payload["name"] == name
    assert payload["feed_url"] == feed_url
    assert payload["id"]
    assert payload["character_id"] == character_id
    return payload


def _source_by_id(refresh_payload: dict[str, Any], source_id: str) -> dict[str, Any]:
    """Find a per-source refresh status entry by source id."""
    for source in refresh_payload.get("sources", []):
        if source.get("id") == source_id:
            return source
    raise AssertionError(
        f"Source {source_id} not found in refresh payload: {refresh_payload}"
    )


async def _assert_chat_still_works(
    client: AsyncClient,
    *,
    fake_llm: FakeLLMClient,
    prompt: str,
) -> None:
    """Send a chat message and verify SSE reply completes after RSS failure."""
    fake_llm.chunks = ["После сбоя RSS ", "чат работает."]
    expected = "".join(fake_llm.chunks)
    conversation_id, _character_id = await _bootstrap_conversation(client)

    create_response = await client.post(
        f"/api/conversations/{conversation_id}/messages",
        json={"content": prompt},
    )
    assert create_response.status_code == 201
    message_id = create_response.json()["message"]["id"]

    body = await _read_sse_body(client, conversation_id, message_id)
    events = _parse_sse_events(body)
    names = [name for name, _ in events]

    assert names[0] == "reply_started"
    assert names[-1] == "reply_completed"
    assert "reply_failed" not in names
    completed = events[-1][1]
    assert completed["content"] == expected
    assert completed["message_id"] == message_id

    history_response = await client.get(
        f"/api/conversations/{conversation_id}/messages"
    )
    assert history_response.status_code == 200
    messages = history_response.json()["messages"]
    completed_replies = [
        item
        for item in messages
        if item["role"] == "character"
        and item["status"] == "completed"
        and item["reply_to_message_id"] == message_id
    ]
    assert len(completed_replies) == 1
    assert completed_replies[0]["content"] == expected


@pytest.mark.asyncio
@respx.mock
async def test_refresh_timeout_keeps_cached_items_and_chat_works(
    client: AsyncClient,
    fake_llm: FakeLLMClient,
) -> None:
    """A timed-out/unreachable source does not break refresh or chat."""
    good_url = "https://news.test.local/good.xml"
    bad_url = "https://news.test.local/bad-timeout.xml"

    # Explicit character creation (character-scoped news contract).
    _conversation_id, character_id = await _bootstrap_conversation(client)

    good_source = await _create_source(
        client,
        character_id=character_id,
        name="Хороший источник",
        feed_url=good_url,
        scope="city",
    )
    bad_source = await _create_source(
        client,
        character_id=character_id,
        name="Сломанный источник",
        feed_url=bad_url,
        scope="city",
    )

    good_route = respx.get(good_url).mock(
        return_value=httpx.Response(
            200,
            text=_rss_feed_xml(
                title="В Калининграде открыли набережную",
                link="https://example.com/news/embankment",
                description="Городская новость для кэша",
            ),
            headers={"Content-Type": "application/rss+xml"},
        )
    )
    bad_route = respx.get(bad_url).mock(side_effect=httpx.ConnectTimeout("timeout"))

    refresh_response = await client.post(
        f"/api/characters/{character_id}/news/refresh", json={}
    )
    assert refresh_response.status_code == 200
    refresh_payload = refresh_response.json()

    assert refresh_payload["refreshed_sources"] >= 2
    assert refresh_payload["new_items"] >= 1
    assert refresh_payload["items_total"] >= 1

    good_status = _source_by_id(refresh_payload, good_source["id"])
    bad_status = _source_by_id(refresh_payload, bad_source["id"])

    assert good_status["status"] == "ok"
    assert good_status["last_error"] is None
    assert good_status["last_success_at"] is not None
    assert bad_status["status"] == "error"
    assert bad_status["last_error"]
    assert "sk-" not in str(bad_status["last_error"]).lower()

    assert good_route.called
    assert bad_route.called

    news_response = await client.get(f"/api/characters/{character_id}/news")
    assert news_response.status_code == 200
    news_payload = news_response.json()
    items = news_payload["items"]
    assert len(items) >= 1
    assert any(
        item["original_url"] == "https://example.com/news/embankment"
        and item["title"] == "В Калининграде открыли набережную"
        and item["source_id"] == good_source["id"]
        for item in items
    )

    # Second refresh: both sources fail now. Cached item must remain.
    respx.get(good_url).mock(side_effect=httpx.ConnectError("connection refused"))
    respx.get(bad_url).mock(side_effect=httpx.ReadTimeout("read timeout"))

    refresh_after_failure = await client.post(
        f"/api/characters/{character_id}/news/refresh", json={}
    )
    assert refresh_after_failure.status_code == 200
    refresh_after_payload = refresh_after_failure.json()

    good_after = _source_by_id(refresh_after_payload, good_source["id"])
    bad_after = _source_by_id(refresh_after_payload, bad_source["id"])
    assert good_after["status"] == "error"
    assert good_after["last_error"]
    assert bad_after["status"] == "error"
    assert bad_after["last_error"]
    assert refresh_after_payload["items_total"] >= 1

    news_after_response = await client.get(f"/api/characters/{character_id}/news")
    assert news_after_response.status_code == 200
    items_after = news_after_response.json()["items"]
    assert any(
        item["original_url"] == "https://example.com/news/embankment"
        for item in items_after
    )

    await _assert_chat_still_works(
        client,
        fake_llm=fake_llm,
        prompt="Что нового в городе?",
    )


@pytest.mark.asyncio
@respx.mock
async def test_refresh_invalid_feed_does_not_break_other_source_or_chat(
    client: AsyncClient,
    fake_llm: FakeLLMClient,
) -> None:
    """Invalid feed content is reported per source without breaking refresh/chat."""
    good_url = "https://news.test.local/valid.xml"
    invalid_url = "https://news.test.local/invalid.xml"

    # Explicit character creation (character-scoped news contract).
    _conversation_id, character_id = await _bootstrap_conversation(client)

    good_source = await _create_source(
        client,
        character_id=character_id,
        name="Валидный источник",
        feed_url=good_url,
        scope="country",
    )
    invalid_source = await _create_source(
        client,
        character_id=character_id,
        name="Невалидный источник",
        feed_url=invalid_url,
        scope="country",
    )

    respx.get(good_url).mock(
        return_value=httpx.Response(
            200,
            text=_rss_feed_xml(
                title="На Куршской косе стартовал сезон",
                link="https://example.com/news/curonian-season",
                description="Новость из валидной ленты",
                pub_date="Wed, 11 Dec 2026 09:00:00 +0000",
            ),
            headers={"Content-Type": "application/rss+xml"},
        )
    )
    # Invalid/non-XML payload: parser/fetch layer should treat source as failed.
    respx.get(invalid_url).mock(
        return_value=httpx.Response(
            200,
            text="this is not rss or atom at all <<<",
            headers={"Content-Type": "text/plain"},
        )
    )

    refresh_response = await client.post(
        f"/api/characters/{character_id}/news/refresh", json={}
    )
    assert refresh_response.status_code == 200
    payload = refresh_response.json()

    good_status = _source_by_id(payload, good_source["id"])
    invalid_status = _source_by_id(payload, invalid_source["id"])

    assert good_status["status"] == "ok"
    assert good_status["last_error"] is None
    assert invalid_status["status"] == "error"
    assert invalid_status["last_error"]

    # Good item must be cached despite invalid sibling feed.
    news_response = await client.get(f"/api/characters/{character_id}/news")
    assert news_response.status_code == 200
    items = news_response.json()["items"]
    assert any(
        item["original_url"] == "https://example.com/news/curonian-season"
        and item["source_id"] == good_source["id"]
        for item in items
    )
    # Invalid source must not produce phantom cached items.
    assert not any(item["source_id"] == invalid_source["id"] for item in items)

    await _assert_chat_still_works(
        client,
        fake_llm=fake_llm,
        prompt="Расскажешь новости?",
    )
