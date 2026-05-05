from __future__ import annotations

import dataclasses
import time
from datetime import UTC, datetime
from types import SimpleNamespace
from urllib.error import URLError

import pytest

from news_sentiment_scanner.ingestion import google_news
from news_sentiment_scanner.ingestion.google_news import NewsArticle


def test_news_article_is_frozen_with_expected_fields() -> None:
    article = NewsArticle(
        title="t",
        link="https://example.com",
        source="Example",
        published_at=datetime(2026, 1, 1, tzinfo=UTC),
    )

    assert article.summary == ""
    assert {f.name for f in dataclasses.fields(NewsArticle)} == {
        "title",
        "link",
        "source",
        "published_at",
        "summary",
    }
    with pytest.raises(dataclasses.FrozenInstanceError):
        article.title = "other"  # type: ignore[misc]


def test_build_google_news_url_encodes_query() -> None:
    url = google_news.build_google_news_url("AAPL earnings & guidance")

    assert url == (
        "https://news.google.com/rss/search?"
        "q=AAPL+earnings+%26+guidance&hl=en-US&gl=US&ceid=US:en"
    )


def test_build_google_news_url_strips_and_encodes_unicode() -> None:
    url = google_news.build_google_news_url("  café/股票  ")

    assert "q=caf%C3%A9%2F%E8%82%A1%E7%A5%A8&" in url
    assert " " not in url


def test_build_google_news_url_passed_to_feedparser(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    captured: dict[str, str] = {}

    def fake_parse(url: str) -> SimpleNamespace:
        captured["url"] = url
        return SimpleNamespace(entries=[])

    monkeypatch.setattr(google_news, "feedparser", SimpleNamespace(parse=fake_parse))
    google_news.fetch_google_news("hello world")

    assert captured["url"] == google_news.build_google_news_url("hello world")
    assert "q=hello+world&" in captured["url"]


def test_fetch_google_news_parses_normal_rss_entries_from_mocked_feedparser(
    monkeypatch,
) -> None:  # type: ignore[no-untyped-def]
    captured: dict[str, str] = {}
    entries = [
        {
            "title": "Apple shares rise after earnings",
            "link": "https://example.com/apple-earnings",
            "source": {"title": "Example Markets"},
            "published_parsed": time.struct_time((2026, 5, 1, 14, 30, 0, 4, 121, 0)),
            "summary": "Revenue beat analyst expectations.",
        },
        {
            "title": "Semiconductor stocks steady",
            "link": "https://example.com/chips",
            "source": {"title": "Example Wire"},
            "published_parsed": time.struct_time((2026, 5, 1, 15, 0, 0, 4, 121, 0)),
            "summary": "Investors await guidance.",
        },
    ]

    def fake_parse(url: str) -> SimpleNamespace:
        captured["url"] = url
        return SimpleNamespace(entries=entries)

    monkeypatch.setattr(google_news.feedparser, "parse", fake_parse)

    articles = google_news.fetch_google_news("AAPL earnings", limit=5)

    assert captured["url"] == google_news.build_google_news_url("AAPL earnings")
    assert articles == [
        NewsArticle(
            title="Apple shares rise after earnings",
            link="https://example.com/apple-earnings",
            source="Example Markets",
            published_at=datetime(2026, 5, 1, 14, 30, tzinfo=UTC),
            summary="Revenue beat analyst expectations.",
        ),
        NewsArticle(
            title="Semiconductor stocks steady",
            link="https://example.com/chips",
            source="Example Wire",
            published_at=datetime(2026, 5, 1, 15, 0, tzinfo=UTC),
            summary="Investors await guidance.",
        ),
    ]


def test_fetch_google_news_parses_entries(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    entry = SimpleNamespace(
        title="Stocks rally",
        link="https://example.com/a",
        source=SimpleNamespace(title="Example"),
        published_parsed=time.gmtime(0),
        summary="Markets rise.",
    )
    monkeypatch.setattr(google_news, "feedparser", SimpleNamespace(parse=lambda _url: SimpleNamespace(entries=[entry])))

    articles = google_news.fetch_google_news("stocks", limit=1)

    assert len(articles) == 1
    assert articles[0].source == "Example"
    assert articles[0].published_at.year == 1970
    assert articles[0].summary == "Markets rise."


def test_fetch_google_news_parses_summary_from_mapping_entry(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    entry = {
        "title": "Stocks rally",
        "link": "https://example.com/a",
        "summary": "  Markets rise on earnings optimism.  ",
    }
    monkeypatch.setattr(
        google_news,
        "feedparser",
        SimpleNamespace(parse=lambda _url: SimpleNamespace(entries=[entry])),
    )

    articles = google_news.fetch_google_news("stocks")

    assert articles[0].summary == "Markets rise on earnings optimism."


def test_fetch_google_news_strips_html_from_summary(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    entry = {
        "title": "Wall Street posts biggest daily drop - Reuters",
        "link": "https://news.google.com/rss/articles/example",
        "summary": (
            '<a href="https://example.com/story" target="_blank">'
            "Wall Street posts biggest daily drop"
            "</a>&nbsp;<font color=\"#6f6f6f\">Reuters</font>"
        ),
    }
    monkeypatch.setattr(
        google_news,
        "feedparser",
        SimpleNamespace(parse=lambda _url: SimpleNamespace(entries=[entry])),
    )

    articles = google_news.fetch_google_news("stocks")

    assert articles[0].summary == "Wall Street posts biggest daily drop Reuters"
    assert "<a" not in articles[0].summary
    assert "href=" not in articles[0].summary


def test_fetch_google_news_parses_summary_detail_when_summary_missing(
    monkeypatch,
) -> None:  # type: ignore[no-untyped-def]
    entry = SimpleNamespace(
        title="Stocks rally",
        link="https://example.com/a",
        summary_detail={"value": "Risk appetite improves."},
    )
    monkeypatch.setattr(
        google_news,
        "feedparser",
        SimpleNamespace(parse=lambda _url: SimpleNamespace(entries=[entry])),
    )

    articles = google_news.fetch_google_news("stocks")

    assert articles[0].summary == "Risk appetite improves."


def test_fetch_google_news_converts_published_parsed_to_utc_datetime(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    entry = SimpleNamespace(
        title="Fed comments move markets",
        link="https://example.com/fed",
        published_parsed=time.struct_time((2026, 5, 1, 13, 45, 30, 4, 121, 0)),
        summary="",
    )
    monkeypatch.setattr(
        google_news,
        "feedparser",
        SimpleNamespace(parse=lambda _url: SimpleNamespace(entries=[entry])),
    )

    articles = google_news.fetch_google_news("fed")

    assert articles[0].published_at == datetime(2026, 5, 1, 13, 45, 30, tzinfo=UTC)


def test_fetch_google_news_falls_back_when_published_parsed_is_invalid(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    entry = SimpleNamespace(
        title="Stocks rally",
        link="https://example.com/a",
        published_parsed=("not", "a", "timestamp"),
        summary="",
    )
    monkeypatch.setattr(
        google_news,
        "feedparser",
        SimpleNamespace(parse=lambda _url: SimpleNamespace(entries=[entry])),
    )

    before = datetime.now(tz=UTC)
    articles = google_news.fetch_google_news("stocks")
    after = datetime.now(tz=UTC)

    assert before <= articles[0].published_at <= after


def test_fetch_google_news_falls_back_to_fetch_time_when_published_parsed_is_missing(
    monkeypatch,
) -> None:  # type: ignore[no-untyped-def]
    entries = [
        SimpleNamespace(title="Stocks rally", link="https://example.com/a", summary=""),
        SimpleNamespace(title="Bonds steady", link="https://example.com/b", summary=""),
    ]
    monkeypatch.setattr(
        google_news,
        "feedparser",
        SimpleNamespace(parse=lambda _url: SimpleNamespace(entries=entries)),
    )

    before = datetime.now(tz=UTC)
    articles = google_news.fetch_google_news("stocks")
    after = datetime.now(tz=UTC)

    assert len(articles) == 2
    assert before <= articles[0].published_at <= after
    assert articles[0].published_at == articles[1].published_at


def test_fetch_google_news_parses_entry_source_title_mapping(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    entry = SimpleNamespace(
        title="Stocks rally",
        link="https://example.com/a",
        source={"title": " Example Wire "},
        summary="",
    )
    monkeypatch.setattr(
        google_news,
        "feedparser",
        SimpleNamespace(parse=lambda _url: SimpleNamespace(entries=[entry])),
    )

    articles = google_news.fetch_google_news("stocks")

    assert articles[0].source == "Example Wire"


def test_fetch_google_news_uses_fetch_time_when_published_date_fields_are_missing(
    monkeypatch,
) -> None:  # type: ignore[no-untyped-def]
    fetched_at = datetime(2026, 5, 1, 16, 5, 30, tzinfo=UTC)
    entry = {
        "title": "Stocks rally",
        "link": "https://example.com/a",
        "summary": "",
    }

    class FrozenDateTime:
        @staticmethod
        def now(tz: UTC) -> datetime:
            return fetched_at

    monkeypatch.setattr(google_news, "datetime", FrozenDateTime)
    monkeypatch.setattr(
        google_news,
        "feedparser",
        SimpleNamespace(parse=lambda _url: SimpleNamespace(entries=[entry])),
    )

    articles = google_news.fetch_google_news("stocks")

    assert articles[0].published_at == fetched_at


def test_fetch_google_news_parses_and_strips_title(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    entry = SimpleNamespace(
        title="  Stocks rally on Fed news  ",
        link="https://example.com/a",
        summary="",
    )
    monkeypatch.setattr(
        google_news,
        "feedparser",
        SimpleNamespace(parse=lambda _url: SimpleNamespace(entries=[entry])),
    )

    articles = google_news.fetch_google_news("query")

    assert articles[0].title == "Stocks rally on Fed news"


def test_fetch_google_news_parses_alternate_link(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    entry = SimpleNamespace(
        title="Stocks rally",
        link="",
        links=[
            {"rel": "self", "href": "https://news.google.com/rss/articles/abc"},
            {"rel": "alternate", "href": " https://example.com/a "},
        ],
        summary="",
    )
    monkeypatch.setattr(
        google_news,
        "feedparser",
        SimpleNamespace(parse=lambda _url: SimpleNamespace(entries=[entry])),
    )

    articles = google_news.fetch_google_news("query")

    assert articles[0].link == "https://example.com/a"


def test_fetch_google_news_falls_back_to_first_link_href(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    entry = SimpleNamespace(
        title="Stocks rally",
        link="",
        links=[{"rel": "related", "href": "https://example.com/related"}],
        summary="",
    )
    monkeypatch.setattr(
        google_news,
        "feedparser",
        SimpleNamespace(parse=lambda _url: SimpleNamespace(entries=[entry])),
    )

    articles = google_news.fetch_google_news("query")

    assert articles[0].link == "https://example.com/related"


def test_fetch_google_news_missing_source_falls_back_to_title_suffix(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    entry = SimpleNamespace(
        title="Stocks rally on rate hopes - Example Wire",
        link="https://news.google.com/rss/articles/abc",
        summary="",
    )
    monkeypatch.setattr(
        google_news,
        "feedparser",
        SimpleNamespace(parse=lambda _url: SimpleNamespace(entries=[entry])),
    )

    assert google_news.fetch_google_news("query")[0].source == "Example Wire"


def test_fetch_google_news_blank_source_title_falls_back_to_title_suffix(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    entry = SimpleNamespace(
        title="Stocks rally on rate hopes - Example Wire",
        link="https://news.google.com/rss/articles/abc",
        source={"title": "  "},
        summary="",
    )
    monkeypatch.setattr(
        google_news,
        "feedparser",
        SimpleNamespace(parse=lambda _url: SimpleNamespace(entries=[entry])),
    )

    assert google_news.fetch_google_news("query")[0].source == "Example Wire"


def test_fetch_google_news_missing_source_falls_back_to_link_host(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    entry = SimpleNamespace(title="No source", link="https://www.example.com/markets", summary="")
    monkeypatch.setattr(
        google_news,
        "feedparser",
        SimpleNamespace(parse=lambda _url: SimpleNamespace(entries=[entry])),
    )

    assert google_news.fetch_google_news("query")[0].source == "example.com"


def test_fetch_google_news_missing_source_uses_google_news_last(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    entry = SimpleNamespace(title="No source", link="https://news.google.com/rss/articles/abc", summary="")
    monkeypatch.setattr(
        google_news,
        "feedparser",
        SimpleNamespace(parse=lambda _url: SimpleNamespace(entries=[entry])),
    )

    assert google_news.fetch_google_news("query")[0].source == "Google News"


def test_fetch_google_news_empty_entries(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.setattr(google_news, "feedparser", SimpleNamespace(parse=lambda _url: SimpleNamespace(entries=[])))

    assert google_news.fetch_google_news("query") == []


def test_fetch_google_news_missing_entries_returns_empty(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.setattr(google_news, "feedparser", SimpleNamespace(parse=lambda _url: SimpleNamespace()))

    assert google_news.fetch_google_news("query") == []


def test_fetch_google_news_returns_empty_when_feedparser_missing(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.setattr(google_news, "feedparser", None)

    assert google_news.fetch_google_news("query") == []


def test_fetch_google_news_returns_empty_on_parse_exception(
    monkeypatch,
    caplog: pytest.LogCaptureFixture,
) -> None:  # type: ignore[no-untyped-def]
    def boom(_url: str) -> SimpleNamespace:
        raise URLError("network down")

    monkeypatch.setattr(google_news, "feedparser", SimpleNamespace(parse=boom))

    caplog.set_level("WARNING", logger=google_news.__name__)

    assert google_news.fetch_google_news("query") == []
    assert "failed to parse Google News feed" in caplog.text
    assert "network down" in caplog.text


def test_fetch_google_news_returns_empty_on_feedparser_bozo_error(
    monkeypatch,
    caplog: pytest.LogCaptureFixture,
) -> None:  # type: ignore[no-untyped-def]
    parsed = SimpleNamespace(entries=[], bozo=True, bozo_exception=URLError("timed out"))
    monkeypatch.setattr(
        google_news,
        "feedparser",
        SimpleNamespace(parse=lambda _url: parsed),
    )

    caplog.set_level("WARNING", logger=google_news.__name__)

    assert google_news.fetch_google_news("query") == []
    assert "failed to parse Google News feed" in caplog.text
    assert "timed out" in caplog.text


def test_fetch_google_news_honors_limit(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    entries = [
        SimpleNamespace(title=f"t{i}", link=f"https://example.com/{i}", summary="")
        for i in range(5)
    ]
    monkeypatch.setattr(
        google_news,
        "feedparser",
        SimpleNamespace(parse=lambda _url: SimpleNamespace(entries=entries)),
    )

    articles = google_news.fetch_google_news("query", limit=2)

    assert [a.title for a in articles] == ["t0", "t1"]


def test_fetch_google_news_counts_valid_articles_toward_limit(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    entries = [
        SimpleNamespace(title="", link="", summary=""),
        SimpleNamespace(title="t0", link="https://example.com/0", summary=""),
        SimpleNamespace(title="", link="", summary=""),
        SimpleNamespace(title="t1", link="https://example.com/1", summary=""),
        SimpleNamespace(title="t2", link="https://example.com/2", summary=""),
    ]
    monkeypatch.setattr(
        google_news,
        "feedparser",
        SimpleNamespace(parse=lambda _url: SimpleNamespace(entries=entries)),
    )

    articles = google_news.fetch_google_news("query", limit=2)

    assert [a.title for a in articles] == ["t0", "t1"]


def test_fetch_google_news_skips_entry_missing_title_and_link(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    skipped = SimpleNamespace(title="", link="", summary="")
    kept = SimpleNamespace(title="keep", link="https://example.com", summary="")
    monkeypatch.setattr(
        google_news,
        "feedparser",
        SimpleNamespace(parse=lambda _url: SimpleNamespace(entries=[skipped, kept])),
    )

    articles = google_news.fetch_google_news("query")

    assert len(articles) == 1
    assert articles[0].title == "keep"


def test_fetch_google_news_uses_untitled_when_only_link_present(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    entry = SimpleNamespace(title="", link="https://example.com", summary="")
    monkeypatch.setattr(
        google_news,
        "feedparser",
        SimpleNamespace(parse=lambda _url: SimpleNamespace(entries=[entry])),
    )

    articles = google_news.fetch_google_news("query")

    assert articles[0].title == "Untitled"
    assert articles[0].link == "https://example.com"
