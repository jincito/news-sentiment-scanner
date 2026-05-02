from __future__ import annotations

from datetime import UTC, datetime

import pytest

from news_sentiment_scanner.ingestion.google_news import NewsArticle
from news_sentiment_scanner.models.types import SentimentResult
from news_sentiment_scanner.signals.aggregator import (
    ScoredArticle,
    aggregate_sentiment,
    deduplicate_articles,
    report_from_dict,
    report_to_dict,
)
from news_sentiment_scanner.signals.market_signal import MarketSignal


def article(title: str, summary: str = "") -> NewsArticle:
    return NewsArticle(
        title=title,
        link="https://example.com",
        source="Example",
        published_at=datetime.now(tz=UTC),
        summary=summary,
    )


class CountingSentimentEngine:
    model_name = "test-model"

    def __init__(self) -> None:
        self.calls = 0

    def score_texts(self, texts: list[str]) -> SentimentResult:
        self.calls += 1
        return SentimentResult(
            score=0.4,
            label="bullish",
            confidence=0.8,
            model_name=self.model_name,
            source_count=len(texts),
            explanation="Test score.",
        )


def test_empty_articles_return_low_confidence() -> None:
    report = aggregate_sentiment([], query="NQ", symbol="NQ")

    assert report.signal == MarketSignal.LOW_CONFIDENCE
    assert report.confidence == 0.0


def test_empty_articles_report_engine_model_name() -> None:
    engine = CountingSentimentEngine()

    report = aggregate_sentiment([], query="stocks", symbol=None, engine=engine)

    assert report.model_name == "test-model"
    assert engine.calls == 0


def test_near_duplicate_titles_removed() -> None:
    articles = [
        article("Nasdaq rallies on AI optimism"),
        article("Nasdaq rallies on AI optimism!"),
        article("Gold falls on stronger dollar"),
    ]

    assert len(deduplicate_articles(articles)) == 2


def test_bullish_report_classification() -> None:
    report = aggregate_sentiment(
        [article("Stocks surge higher", "growth optimism rally")],
        query="stocks",
        symbol=None,
    )

    assert report.overall_label == "bullish"
    assert report.signal in {MarketSignal.BULLISH_SENTIMENT, MarketSignal.LOW_CONFIDENCE}
    assert -1.0 <= report.score <= 1.0


def test_report_uses_scored_model_name_without_rescoring() -> None:
    engine = CountingSentimentEngine()

    report = aggregate_sentiment(
        [
            article("Stocks surge higher", "growth optimism rally"),
            article("Earnings beat estimates", "shares rise"),
        ],
        query="stocks",
        symbol=None,
        engine=engine,
    )

    assert report.model_name == "test-model"
    assert engine.calls == 2


def test_report_serializes_score_alias() -> None:
    report = aggregate_sentiment(
        [article("Stocks surge higher", "growth optimism rally")],
        query="stocks",
        symbol=None,
    )

    data = report_to_dict(report)
    restored = report_from_dict(data)

    assert data["score"] == report.score
    assert restored.score == report.score


def test_report_from_dict_accepts_score_without_overall_score() -> None:
    report = aggregate_sentiment(
        [article("Stocks surge higher", "growth optimism rally")],
        query="stocks",
        symbol=None,
    )
    data = report_to_dict(report)
    data.pop("overall_score")

    restored = report_from_dict(data)

    assert restored.overall_score == report.score


def test_report_from_dict_accepts_overall_score_without_score() -> None:
    report = aggregate_sentiment(
        [article("Stocks surge higher", "growth optimism rally")],
        query="stocks",
        symbol=None,
    )
    data = report_to_dict(report)
    data.pop("score")

    restored = report_from_dict(data)

    assert restored.score == report.overall_score


def test_report_from_dict_defaults_missing_source_count_to_articles() -> None:
    report = aggregate_sentiment(
        [
            article("Stocks surge higher", "growth optimism rally"),
            article("Earnings beat estimates", "shares rise"),
        ],
        query="stocks",
        symbol=None,
    )
    data = report_to_dict(report)
    data.pop("source_count")

    restored = report_from_dict(data)

    assert restored.source_count == 2


def test_report_from_dict_defaults_missing_explanation() -> None:
    report = aggregate_sentiment(
        [article("Stocks surge higher", "growth optimism rally")],
        query="stocks",
        symbol=None,
    )
    data = report_to_dict(report)
    data.pop("explanation")

    restored = report_from_dict(data)

    assert restored.explanation == "No explanation was stored for this report."


class FixedScoreEngine:
    """Engine that returns a configurable score for every call."""

    model_name = "fixed-engine"

    def __init__(self, score: float) -> None:
        self._score = score

    def score_texts(self, texts: list[str]) -> SentimentResult:
        score = self._score
        label = "bullish" if score >= 0.35 else "bearish" if score <= -0.35 else "neutral"
        return SentimentResult(
            score=score,
            label=label,
            confidence=0.8,
            model_name=self.model_name,
            source_count=len(texts),
            explanation="Fixed score.",
        )


@pytest.mark.parametrize(
    ("score", "expected_label"),
    [
        (0.35, "bullish"),
        (0.36, "bullish"),
        (1.0, "bullish"),
        (0.3499, "neutral"),
        (0.34, "neutral"),
        (0.0, "neutral"),
        (-0.34, "neutral"),
        (-0.3499, "neutral"),
        (-0.35, "bearish"),
        (-0.36, "bearish"),
        (-1.0, "bearish"),
    ],
)
def test_aggregate_overall_label_threshold_boundaries(
    score: float, expected_label: str
) -> None:
    engine = FixedScoreEngine(score)

    report = aggregate_sentiment(
        [article("Headline", "summary text")],
        query="stocks",
        symbol=None,
        engine=engine,
    )

    assert report.overall_label == expected_label


def test_mixed_sentiment_classification() -> None:
    report = aggregate_sentiment(
        [
            article("Stocks surge higher", "growth optimism rally"),
            article("Stocks slump lower", "risk fear decline"),
        ],
        query="stocks",
        symbol=None,
    )

    assert report.signal in {MarketSignal.MIXED_SENTIMENT, MarketSignal.LOW_CONFIDENCE}


def _make_scored_article() -> ScoredArticle:
    return ScoredArticle(
        title="Headline",
        link="https://example.com/a",
        source="Example",
        published_at=datetime(2026, 5, 2, tzinfo=UTC),
        summary="summary",
        score=0.5,
        label="bullish",
        confidence=0.8,
    )


def test_scored_article_is_frozen() -> None:
    scored = _make_scored_article()

    with pytest.raises(AttributeError):
        scored.score = 0.9  # type: ignore[misc]


def test_scored_article_fields() -> None:
    scored = _make_scored_article()

    assert scored.title == "Headline"
    assert scored.link == "https://example.com/a"
    assert scored.source == "Example"
    assert scored.published_at == datetime(2026, 5, 2, tzinfo=UTC)
    assert scored.summary == "summary"
    assert scored.score == 0.5
    assert scored.label == "bullish"
    assert scored.confidence == 0.8


def test_scored_article_equality_by_value() -> None:
    assert _make_scored_article() == _make_scored_article()


def test_scored_article_is_hashable() -> None:
    assert hash(_make_scored_article()) == hash(_make_scored_article())
