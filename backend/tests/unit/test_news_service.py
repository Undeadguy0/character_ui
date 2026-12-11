"""Unit tests for RSS news normalization, dedupe, and invalid-item handling."""

from __future__ import annotations

from datetime import UTC, datetime

from app.services.news_service import NewsService


def make_service() -> NewsService:
    """Create a NewsService with a dummy session for pure normalization tests."""
    return NewsService(session=object())  # type: ignore[arg-type]


def make_raw_entry(**overrides: object) -> dict[str, object]:
    """Build a feedparser-like RSS entry with sensible defaults."""
    entry: dict[str, object] = {
        "id": "guid-1",
        "title": "  Заголовок новости  ",
        "summary": "  Короткое описание события.  ",
        "link": "https://example.com/news/1",
        "published_parsed": (2026, 12, 10, 10, 30, 0, 0, 0, 0),
    }
    entry.update(overrides)
    return entry


class TestNormalizeFeedEntries:
    """Tests for RSS entry normalization and invalid-item filtering."""

    def test_normalizes_title_summary_link_and_published_at(self) -> None:
        service = make_service()
        fetched_at = datetime(2026, 12, 10, 11, 0, tzinfo=UTC)

        candidates = service.normalize_feed_entries(
            [
                make_raw_entry(
                    title="  В Калининграде открыли парк  ",
                    summary="  <p>Новое место для прогулок.</p>  ",
                    link=" https://example.com/news/park ",
                    published_parsed=(2026, 12, 10, 8, 15, 30, 0, 0, 0),
                )
            ],
            source_id="source-1",
            character_id="default",
            source_name="Клопс",
            fetched_at=fetched_at,
        )

        assert len(candidates) == 1
        item = candidates[0]
        assert item.source_id == "source-1"
        assert item.character_id == "default"
        assert item.title == "В Калининграде открыли парк"
        assert item.summary == "Новое место для прогулок."
        assert item.original_url == "https://example.com/news/park"
        assert item.published_at == datetime(2026, 12, 10, 8, 15, 30, tzinfo=UTC)
        assert item.fetched_at == fetched_at
        assert item.content_hash

    def test_skips_entry_without_valid_original_link(self) -> None:
        service = make_service()
        fetched_at = datetime(2026, 12, 10, 11, 0, tzinfo=UTC)

        candidates = service.normalize_feed_entries(
            [
                make_raw_entry(link=""),
                make_raw_entry(link="   "),
                make_raw_entry(link="javascript:alert(1)"),
                make_raw_entry(link="ftp://example.com/news"),
                {"title": "No link field", "summary": "Missing link"},
                make_raw_entry(link="https://example.com/valid", title="Valid"),
            ],
            source_id="source-1",
            character_id="default",
            source_name="Клопс",
            fetched_at=fetched_at,
        )

        assert [item.original_url for item in candidates] == [
            "https://example.com/valid"
        ]

    def test_skips_entry_without_title(self) -> None:
        service = make_service()

        candidates = service.normalize_feed_entries(
            [
                make_raw_entry(title=""),
                make_raw_entry(title="   "),
                {"link": "https://example.com/no-title", "summary": "No title"},
                make_raw_entry(title="Есть заголовок", link="https://example.com/ok"),
            ],
            source_id="source-1",
            character_id="default",
            source_name="Клопс",
            fetched_at=datetime(2026, 12, 10, 11, 0, tzinfo=UTC),
        )

        assert len(candidates) == 1
        assert candidates[0].title == "Есть заголовок"

    def test_invalid_published_at_is_normalized_to_none(self) -> None:
        service = make_service()

        candidates = service.normalize_feed_entries(
            [
                make_raw_entry(
                    link="https://example.com/no-date",
                    published="not-a-date",
                    published_parsed=None,
                )
            ],
            source_id="source-1",
            character_id="default",
            source_name="Клопс",
            fetched_at=datetime(2026, 12, 10, 11, 0, tzinfo=UTC),
        )

        assert len(candidates) == 1
        assert candidates[0].published_at is None

    def test_summary_falls_back_to_description_and_is_plain_text(self) -> None:
        service = make_service()

        candidates = service.normalize_feed_entries(
            [
                {
                    "title": "Новость",
                    "description": "<p>Описание <b>с HTML</b></p>",
                    "link": "https://example.com/desc",
                }
            ],
            source_id="source-1",
            character_id="default",
            source_name="Клопс",
            fetched_at=datetime(2026, 12, 10, 11, 0, tzinfo=UTC),
        )

        assert len(candidates) == 1
        summary = candidates[0].summary
        assert summary is not None
        assert "Описание" in summary
        assert "<p>" not in summary
        assert "<b>" not in summary


class TestDedupeFeedEntries:
    """Tests for RSS item dedupe by source identity."""

    def test_dedupes_by_source_and_original_url(self) -> None:
        service = make_service()
        fetched_at = datetime(2026, 12, 10, 11, 0, tzinfo=UTC)

        candidates = service.normalize_feed_entries(
            [
                make_raw_entry(
                    id="guid-1",
                    title="Первый вариант",
                    summary="Один",
                    link="https://example.com/news/same",
                ),
                make_raw_entry(
                    id="guid-2",
                    title="Второй вариант",
                    summary="Два",
                    link="https://example.com/news/same/",
                ),
            ],
            source_id="source-1",
            character_id="default",
            source_name="Клопс",
            fetched_at=fetched_at,
        )

        assert len(candidates) == 1
        assert candidates[0].original_url.startswith("https://example.com/news/same")

    def test_dedupes_by_source_and_content_hash_when_links_differ(self) -> None:
        service = make_service()
        fetched_at = datetime(2026, 12, 10, 11, 0, tzinfo=UTC)

        candidates = service.normalize_feed_entries(
            [
                make_raw_entry(
                    title="Одинаковая новость",
                    summary="Тот же текст",
                    link="https://example.com/news/a",
                    published_parsed=(2026, 12, 10, 8, 0, 0, 0, 0, 0),
                ),
                make_raw_entry(
                    title="Одинаковая новость",
                    summary="Тот же текст",
                    link="https://example.com/news/b",
                    published_parsed=(2026, 12, 10, 8, 0, 0, 0, 0, 0),
                ),
            ],
            source_id="source-1",
            character_id="default",
            source_name="Клопс",
            fetched_at=fetched_at,
        )

        assert len(candidates) == 1
        assert candidates[0].title == "Одинаковая новость"

    def test_same_link_in_different_sources_is_not_deduped(self) -> None:
        service = make_service()
        fetched_at = datetime(2026, 12, 10, 11, 0, tzinfo=UTC)
        raw = [make_raw_entry(link="https://example.com/shared", title="Shared")]

        source_a = service.normalize_feed_entries(
            raw,
            source_id="source-a",
            character_id="default",
            source_name="A",
            fetched_at=fetched_at,
        )
        source_b = service.normalize_feed_entries(
            raw,
            source_id="source-b",
            character_id="default",
            source_name="B",
            fetched_at=fetched_at,
        )

        assert len(source_a) == 1
        assert len(source_b) == 1
        assert source_a[0].source_id == "source-a"
        assert source_b[0].source_id == "source-b"
        assert source_a[0].original_url == source_b[0].original_url
