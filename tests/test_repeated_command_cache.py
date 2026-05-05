from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

from news_sentiment_scanner.bot import commands as command_module
from news_sentiment_scanner.bot.commands import MarketSentimentService
from news_sentiment_scanner.config.settings import Settings
from news_sentiment_scanner.ingestion.google_news import NewsArticle
from news_sentiment_scanner.storage import cache as cache_module


def test_repeated_market_sentiment_command_reuses_sqlite_cache(
    tmp_path: Path,
    monkeypatch,
) -> None:  # type: ignore[no-untyped-def]
    settings = Settings(
        cache_db_path=tmp_path / "cache.sqlite",
        sentiment_cache_ttl_seconds=300,
        article_limit=2,
        top_articles_in_embed=3,
    )

    def fake_fetch(_query: str, limit: int) -> list[NewsArticle]:
        assert limit == 2
        return [
            NewsArticle(
                title="Nasdaq futures climb as megacap tech gains",
                link="https://example.com/nq-cache",
                source="Example Markets",
                published_at=datetime(2026, 4, 30, tzinfo=UTC),
                summary="Investors track firm risk appetite in index futures.",
            )
        ]

    monkeypatch.setattr(command_module, "fetch_google_news", fake_fetch)
    first_service = MarketSentimentService(settings)
    first, first_cached = first_service.scan(symbol="NQ", query=None, detail=False)

    def fail_fetch(_query: str, limit: int) -> list[NewsArticle]:
        raise AssertionError("repeated command should use cached sentiment report")

    monkeypatch.setattr(command_module, "fetch_google_news", fail_fetch)
    repeated_service = MarketSentimentService(settings)
    repeated, repeated_cached = repeated_service.scan(symbol=" nq ", query=None, detail=False)

    assert first_cached is False
    assert repeated_cached is True
    assert repeated.generated_at == first.generated_at
    assert repeated.query == first.query
    assert repeated.source_count == first.source_count


def test_market_sentiment_command_stores_fresh_report_in_cache(
    tmp_path: Path,
    monkeypatch,
) -> None:  # type: ignore[no-untyped-def]
    settings = Settings(
        cache_db_path=tmp_path / "cache.sqlite",
        sentiment_cache_ttl_seconds=300,
        article_limit=2,
        top_articles_in_embed=3,
    )

    def fake_fetch(_query: str, limit: int) -> list[NewsArticle]:
        assert limit == 2
        return [
            NewsArticle(
                title="Nasdaq futures climb as megacap tech gains",
                link="https://example.com/nq-cache",
                source="Example Markets",
                published_at=datetime(2026, 4, 30, tzinfo=UTC),
                summary="Investors track firm risk appetite in index futures.",
            )
        ]

    monkeypatch.setattr(command_module, "fetch_google_news", fake_fetch)
    service = MarketSentimentService(settings)

    report, from_cache = service.scan(symbol=" nq ", query=None, detail=False)
    key = command_module.make_key(
        "NQ",
        "Nasdaq 100 futures market news sentiment",
        False,
    )
    cached_payload = service.cache.get(key)

    assert from_cache is False
    assert cached_payload is not None
    assert command_module.report_from_dict(cached_payload) == report


def test_market_sentiment_command_refreshes_expired_cache(
    tmp_path: Path,
    monkeypatch,
) -> None:  # type: ignore[no-untyped-def]
    settings = Settings(
        cache_db_path=tmp_path / "cache.sqlite",
        sentiment_cache_ttl_seconds=1,
        article_limit=2,
        top_articles_in_embed=3,
    )
    now = 1000.0
    calls = {"count": 0}

    def fake_fetch(_query: str, limit: int) -> list[NewsArticle]:
        calls["count"] += 1
        assert limit == 2
        return [
            NewsArticle(
                title=f"Nasdaq futures update {calls['count']}",
                link=f"https://example.com/nq-cache-{calls['count']}",
                source="Example Markets",
                published_at=datetime(2026, 4, 30, tzinfo=UTC),
                summary="Investors track risk appetite in index futures.",
            )
        ]

    monkeypatch.setattr(command_module, "fetch_google_news", fake_fetch)
    monkeypatch.setattr(cache_module.time, "time", lambda: now)

    service = MarketSentimentService(settings)
    first, first_cached = service.scan(symbol="NQ", query=None, detail=False)

    monkeypatch.setattr(cache_module.time, "time", lambda: now + 2)
    second, second_cached = service.scan(symbol="NQ", query=None, detail=False)

    assert first_cached is False
    assert second_cached is False
    assert calls["count"] == 2
    assert second.generated_at > first.generated_at
