"""Verify a repeated /market-sentiment symbol:NQ scan is served fast from cache."""

from __future__ import annotations

import time
from datetime import UTC, datetime
from pathlib import Path

from news_sentiment_scanner.bot import commands as command_module
from news_sentiment_scanner.bot.commands import MarketSentimentService
from news_sentiment_scanner.config.settings import Settings
from news_sentiment_scanner.ingestion.google_news import NewsArticle


def test_repeated_nq_scan_returns_from_cache_faster_than_fresh_fetch(
    tmp_path: Path,
    monkeypatch,
) -> None:  # type: ignore[no-untyped-def]
    settings = Settings(
        cache_db_path=tmp_path / "cache.sqlite",
        sentiment_cache_ttl_seconds=300,
        article_limit=2,
        top_articles_in_embed=3,
    )

    fetch_delay = 0.05

    def slow_fetch(_query: str, limit: int) -> list[NewsArticle]:
        time.sleep(fetch_delay)
        return [
            NewsArticle(
                title="Nasdaq futures climb as megacap tech gains",
                link="https://example.com/nq-speed",
                source="Example Markets",
                published_at=datetime(2026, 5, 3, tzinfo=UTC),
                summary="Investors track firm risk appetite in index futures.",
            )
            for _ in range(limit)
        ]

    monkeypatch.setattr(command_module, "fetch_google_news", slow_fetch)
    service = MarketSentimentService(settings)

    fresh_start = time.perf_counter()
    fresh_report, fresh_cached = service.scan(symbol="NQ", query=None, detail=False)
    fresh_elapsed = time.perf_counter() - fresh_start

    def fail_fetch(_query: str, limit: int) -> list[NewsArticle]:
        raise AssertionError("repeated NQ scan must be served from cache")

    monkeypatch.setattr(command_module, "fetch_google_news", fail_fetch)

    cached_start = time.perf_counter()
    cached_report, repeat_cached = service.scan(symbol="NQ", query=None, detail=False)
    cached_elapsed = time.perf_counter() - cached_start

    assert fresh_cached is False
    assert repeat_cached is True
    assert cached_report == fresh_report
    assert cached_elapsed < fetch_delay
    assert cached_elapsed * 2 < fresh_elapsed
