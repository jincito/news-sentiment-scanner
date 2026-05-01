from __future__ import annotations

import dataclasses
import time
from datetime import UTC, datetime
from types import SimpleNamespace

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


def test_fetch_google_news_missing_source_fallback(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    entry = SimpleNamespace(title="No source", link="https://example.com", summary="")
    monkeypatch.setattr(google_news, "feedparser", SimpleNamespace(parse=lambda _url: SimpleNamespace(entries=[entry])))

    assert google_news.fetch_google_news("query")[0].source == "Google News"


def test_fetch_google_news_empty_entries(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.setattr(google_news, "feedparser", SimpleNamespace(parse=lambda _url: SimpleNamespace(entries=[])))

    assert google_news.fetch_google_news("query") == []


def test_fetch_google_news_returns_empty_when_feedparser_missing(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.setattr(google_news, "feedparser", None)

    assert google_news.fetch_google_news("query") == []


def test_fetch_google_news_returns_empty_on_parse_exception(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    def boom(_url: str) -> SimpleNamespace:
        raise RuntimeError("network down")

    monkeypatch.setattr(google_news, "feedparser", SimpleNamespace(parse=boom))

    assert google_news.fetch_google_news("query") == []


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
