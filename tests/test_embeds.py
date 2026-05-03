from __future__ import annotations

from datetime import UTC, datetime

import pytest

from news_sentiment_scanner.bot.embeds import build_sentiment_embed
from news_sentiment_scanner.signals.aggregator import MarketSentimentReport, ScoredArticle
from news_sentiment_scanner.signals.market_signal import MarketSignal


def _make_article(index: int, score: float, label: str) -> ScoredArticle:
    return ScoredArticle(
        title=f"Headline {index}",
        link=f"https://example.com/{index}",
        source=f"Source{index}",
        published_at=datetime.now(tz=UTC),
        summary=f"Summary text {index}",
        score=score,
        label=label,
        confidence=0.7,
    )


def test_build_sentiment_embed_contains_required_fields() -> None:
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

    embed = build_sentiment_embed(report, detail=True)
    names = {field.name for field in embed.fields}

    assert embed.title == "Market Sentiment: NQ"
    assert {
        "Overall sentiment",
        "Score",
        "Confidence",
        "Sources scanned",
        "Signal",
        "Explanation",
        "Query used",
        "Last updated",
    } <= names
    explanation_field = next(field for field in embed.fields if field.name == "Explanation")
    assert explanation_field.value == "context only"
    score_field = next(field for field in embed.fields if field.name == "Score")
    assert score_field.value == "+0.25 (-1.0 to 1.0)"
    assert "Not financial advice" in embed.footer.text


@pytest.mark.parametrize(
    ("score", "expected_value"),
    [
        (0.0, "+0.00 (-1.0 to 1.0)"),
        (0.5, "+0.50 (-1.0 to 1.0)"),
        (-0.5, "-0.50 (-1.0 to 1.0)"),
        (1.0, "+1.00 (-1.0 to 1.0)"),
        (-1.0, "-1.00 (-1.0 to 1.0)"),
    ],
)
def test_build_sentiment_embed_score_field_uses_signed_decimal_formatting(
    score: float, expected_value: str
) -> None:
    report = MarketSentimentReport(
        symbol="NQ",
        query="Nasdaq 100 futures market news sentiment",
        overall_score=score,
        overall_label="neutral",
        confidence=0.5,
        source_count=1,
        signal=MarketSignal.NEUTRAL_SENTIMENT,
        dispersion=0.0,
        model_name="vader",
        explanation="context",
        articles=[],
        generated_at=datetime.now(tz=UTC),
    )

    embed = build_sentiment_embed(report, detail=False)
    score_field = next(field for field in embed.fields if field.name == "Score")

    assert score_field.value == expected_value
    assert score_field.inline is True


@pytest.mark.parametrize(
    ("label", "expected_value"),
    [
        ("bullish", "Bullish"),
        ("bearish", "Bearish"),
        ("neutral", "Neutral"),
    ],
)
def test_build_sentiment_embed_overall_sentiment_field_uses_titled_label(
    label: str, expected_value: str
) -> None:
    report = MarketSentimentReport(
        symbol="NQ",
        query="Nasdaq 100 futures market news sentiment",
        overall_score=0.0,
        overall_label=label,
        confidence=0.5,
        source_count=1,
        signal=MarketSignal.NEUTRAL_SENTIMENT,
        dispersion=0.0,
        model_name="vader",
        explanation="context",
        articles=[],
        generated_at=datetime.now(tz=UTC),
    )

    embed = build_sentiment_embed(report, detail=False)
    overall_field = next(field for field in embed.fields if field.name == "Overall sentiment")

    assert overall_field.value == expected_value
    assert overall_field.inline is True


def test_build_sentiment_embed_detail_includes_top_articles_capped_at_five() -> None:
    articles = [_make_article(i, 0.5, "bullish") for i in range(1, 8)]
    report = MarketSentimentReport(
        symbol=None,
        query="generic market query",
        overall_score=0.5,
        overall_label="bullish",
        confidence=0.8,
        source_count=len(articles),
        signal=MarketSignal.BULLISH_SENTIMENT,
        dispersion=0.05,
        model_name="vader",
        explanation="bullish context",
        articles=articles,
        generated_at=datetime.now(tz=UTC),
    )

    embed = build_sentiment_embed(report, detail=True)

    assert embed.title == "Market Sentiment: generic market query"
    article_fields = [f for f in embed.fields if f.name.startswith(("1.", "2.", "3.", "4.", "5.", "6.", "7."))]
    assert len(article_fields) == 5
    assert article_fields[0].name.startswith("1. Headline 1")
    assert "Source1" in article_fields[0].value


@pytest.mark.parametrize(
    ("symbol", "query", "expected_title"),
    [
        ("NQ", "anything", "Market Sentiment: NQ"),
        (None, "tech earnings outlook", "Market Sentiment: tech earnings outlook"),
        ("XAUUSD", "gold price", "Market Sentiment: XAUUSD"),
    ],
)
def test_build_sentiment_embed_title_uses_symbol_or_query(
    symbol: str | None, query: str, expected_title: str
) -> None:
    report = MarketSentimentReport(
        symbol=symbol,
        query=query,
        overall_score=0.0,
        overall_label="neutral",
        confidence=0.5,
        source_count=1,
        signal=MarketSignal.NEUTRAL_SENTIMENT,
        dispersion=0.0,
        model_name="vader",
        explanation="context",
        articles=[],
        generated_at=datetime.now(tz=UTC),
    )

    embed = build_sentiment_embed(report, detail=False)

    assert embed.title == expected_title


def test_build_sentiment_embed_detail_false_omits_articles() -> None:
    report = MarketSentimentReport(
        symbol="ES",
        query="S&P futures",
        overall_score=-0.5,
        overall_label="bearish",
        confidence=0.7,
        source_count=2,
        signal=MarketSignal.BEARISH_SENTIMENT,
        dispersion=0.1,
        model_name="vader",
        explanation="bearish context",
        articles=[_make_article(1, -0.5, "bearish")],
        generated_at=datetime.now(tz=UTC),
    )

    embed = build_sentiment_embed(report, detail=False)

    assert all(not field.name.startswith("1.") for field in embed.fields)
