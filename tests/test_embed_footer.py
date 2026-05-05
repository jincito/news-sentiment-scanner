from __future__ import annotations

from datetime import UTC, datetime

from news_sentiment_scanner.bot.embeds import build_sentiment_embed
from news_sentiment_scanner.signals.aggregator import MarketSentimentReport
from news_sentiment_scanner.signals.market_signal import MarketSignal


def test_build_sentiment_embed_footer_marks_sentiment_as_not_financial_advice() -> None:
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
        generated_at=datetime.now(tz=UTC),
    )

    embed = build_sentiment_embed(report, detail=False)

    assert embed.footer.text == "Sentiment is market context only. Not financial advice."
