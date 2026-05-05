from __future__ import annotations

from datetime import UTC, datetime

from news_sentiment_scanner.bot.embeds import build_sentiment_embed
from news_sentiment_scanner.signals.aggregator import MarketSentimentReport
from news_sentiment_scanner.signals.market_signal import MarketSignal


def test_build_sentiment_embed_includes_last_updated_in_new_york_time() -> None:
    report = MarketSentimentReport(
        symbol="NQ",
        query="Nasdaq 100 futures market news sentiment",
        overall_score=0.25,
        overall_label="neutral",
        confidence=0.55,
        source_count=3,
        signal=MarketSignal.NEUTRAL_SENTIMENT,
        dispersion=0.1,
        model_name="vader",
        explanation="context only",
        articles=[],
        generated_at=datetime(2026, 5, 4, 3, 54, tzinfo=UTC),
    )

    embed = build_sentiment_embed(report, detail=False)
    last_updated_field = next(field for field in embed.fields if field.name == "Last updated")

    assert last_updated_field.value == "2026-05-03 23:54 EDT"
    assert last_updated_field.inline is True


def test_build_sentiment_embed_uses_est_after_daylight_saving_time() -> None:
    report = MarketSentimentReport(
        symbol="ES",
        query="S&P 500 futures market news sentiment",
        overall_score=0.25,
        overall_label="neutral",
        confidence=0.55,
        source_count=3,
        signal=MarketSignal.NEUTRAL_SENTIMENT,
        dispersion=0.1,
        model_name="vader",
        explanation="context only",
        articles=[],
        generated_at=datetime(2026, 12, 15, 3, 54, tzinfo=UTC),
    )

    embed = build_sentiment_embed(report, detail=False)
    last_updated_field = next(field for field in embed.fields if field.name == "Last updated")

    assert last_updated_field.value == "2026-12-14 22:54 EST"
