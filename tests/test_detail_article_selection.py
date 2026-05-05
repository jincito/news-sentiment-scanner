from __future__ import annotations

from datetime import UTC, datetime

from news_sentiment_scanner.ingestion.google_news import NewsArticle
from news_sentiment_scanner.models.types import SentimentResult
from news_sentiment_scanner.signals.aggregator import (
    ScoredArticle,
    aggregate_sentiment,
    select_top_articles,
)


def article(title: str, summary: str = "summary") -> NewsArticle:
    return NewsArticle(
        title=title,
        link="https://example.com",
        source="Example",
        published_at=datetime(2026, 5, 2, tzinfo=UTC),
        summary=summary,
    )


class SequenceScoreEngine:
    model_name = "sequence-engine"

    def __init__(self, scores: list[float], confidences: list[float]) -> None:
        self._scores = scores
        self._confidences = confidences
        self.calls = 0

    def score_texts(self, texts: list[str]) -> SentimentResult:
        score = self._scores[self.calls]
        confidence = self._confidences[self.calls]
        self.calls += 1
        label = "bullish" if score >= 0.35 else "bearish" if score <= -0.35 else "neutral"
        return SentimentResult(
            score=score,
            label=label,
            confidence=confidence,
            model_name=self.model_name,
            source_count=len(texts),
            explanation="Sequence score.",
        )


def scored_article(
    title: str,
    *,
    summary: str = "summary",
    published_at: datetime | None = None,
) -> ScoredArticle:
    return ScoredArticle(
        title=title,
        link="https://example.com/a",
        source="Example",
        published_at=published_at or datetime(2026, 5, 2, tzinfo=UTC),
        summary=summary,
        score=0.5,
        label="bullish",
        confidence=0.8,
    )


def test_aggregate_selects_top_detail_articles_by_confident_impact() -> None:
    engine = SequenceScoreEngine(
        scores=[0.9, 0.7, -0.5, 0.2],
        confidences=[0.2, 0.9, 0.9, 0.9],
    )

    report = aggregate_sentiment(
        [
            article("Low confidence extreme rally"),
            article("Confident rally"),
            article("Confident selloff"),
            article("Mild move"),
        ],
        query="markets",
        symbol=None,
        engine=engine,
        top_limit=2,
    )

    assert report.source_count == 4
    assert [item.title for item in report.articles] == [
        "Confident rally",
        "Confident selloff",
    ]


def test_aggregate_keeps_no_detail_articles_when_top_limit_is_zero() -> None:
    report = aggregate_sentiment(
        [article("Stocks rally")],
        query="stocks",
        symbol=None,
        engine=SequenceScoreEngine([0.8], [0.8]),
        top_limit=0,
    )

    assert report.source_count == 1
    assert report.articles == ()


def test_select_top_articles_uses_summary_then_recency_as_tiebreakers() -> None:
    selected = select_top_articles(
        [
            scored_article("Old with summary", published_at=datetime(2026, 5, 1, tzinfo=UTC)),
            scored_article(
                "Newer without summary",
                summary=" ",
                published_at=datetime(2026, 5, 3, tzinfo=UTC),
            ),
            scored_article("New with summary", published_at=datetime(2026, 5, 2, tzinfo=UTC)),
        ],
        limit=3,
    )

    assert [item.title for item in selected] == [
        "New with summary",
        "Old with summary",
        "Newer without summary",
    ]
