from __future__ import annotations

import logging
from datetime import UTC, datetime
from pathlib import Path

import pytest

from news_sentiment_scanner.bot import commands as command_module
from news_sentiment_scanner.bot.commands import MarketSentimentService
from news_sentiment_scanner.config.settings import Settings
from news_sentiment_scanner.ingestion.google_news import NewsArticle


def test_market_sentiment_scan_has_no_unexpected_warning_or_error_logs(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    def fake_fetch_google_news(query: str, limit: int) -> list[NewsArticle]:
        assert query == "Nasdaq 100 futures market news sentiment"
        assert limit == 2
        return [
            NewsArticle(
                title="Nasdaq futures steady as chip shares gain",
                link="https://example.com/nasdaq-futures",
                source="Example Markets",
                published_at=datetime(2026, 5, 3, tzinfo=UTC),
                summary="Investors watched earnings and rates before the open.",
            ),
            NewsArticle(
                title="Megacap technology stocks rise before inflation data",
                link="https://example.com/tech-stocks",
                source="Example Wire",
                published_at=datetime(2026, 5, 3, tzinfo=UTC),
                summary="Traders balanced growth optimism against macro risk.",
            ),
        ]

    monkeypatch.setattr(command_module, "fetch_google_news", fake_fetch_google_news)
    settings = Settings(
        cache_db_path=tmp_path / "cache.sqlite",
        article_limit=2,
        top_articles_in_embed=3,
    )
    service = MarketSentimentService(settings)

    with caplog.at_level(logging.WARNING, logger="news_sentiment_scanner"):
        report, from_cache = service.scan(symbol="NQ", query=None, detail=True)

    assert from_cache is False
    assert report.source_count == 2
    assert [
        record
        for record in caplog.records
        if record.name.startswith("news_sentiment_scanner")
        and record.levelno >= logging.WARNING
    ] == []
