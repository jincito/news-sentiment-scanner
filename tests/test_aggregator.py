from __future__ import annotations

from datetime import UTC, datetime

import pytest

from news_sentiment_scanner.ingestion.google_news import NewsArticle
from news_sentiment_scanner.models.types import SentimentResult
from news_sentiment_scanner.signals.aggregator import (
    MarketSentimentReport,
    ScoredArticle,
    aggregate_sentiment,
    build_explanation,
    deduplicate_articles,
    normalize_title,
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


class RecordingSentimentEngine:
    model_name = "recording-model"

    def __init__(self) -> None:
        self.calls: list[list[str]] = []

    def score_texts(self, texts: list[str]) -> SentimentResult:
        self.calls.append(texts)
        return SentimentResult(
            score=0.0,
            label="neutral",
            confidence=0.5,
            model_name=self.model_name,
            source_count=len(texts),
            explanation="Recorded score input.",
        )


def test_empty_articles_return_low_confidence() -> None:
    report = aggregate_sentiment([], query="NQ", symbol="NQ")

    assert report.signal == MarketSignal.LOW_CONFIDENCE
    assert report.confidence == 0.0
    assert report.source_count == 0


def test_empty_articles_report_engine_model_name() -> None:
    engine = CountingSentimentEngine()

    report = aggregate_sentiment([], query="stocks", symbol=None, engine=engine)

    assert report.model_name == "test-model"
    assert engine.calls == 0


def test_exact_normalized_duplicate_titles_removed() -> None:
    articles = [
        article("Nasdaq rallies on AI optimism"),
        article("Nasdaq rallies on AI optimism!"),
        article("Gold falls on stronger dollar"),
    ]

    assert len(deduplicate_articles(articles)) == 2


def test_near_duplicate_titles_are_removed() -> None:
    articles = [
        article("Nasdaq rallies as AI optimism lifts megacap tech"),
        article("Nasdaq rallies on AI optimism lifting megacap technology"),
        article("Gold falls on stronger dollar"),
    ]

    unique = deduplicate_articles(articles)

    assert [item.title for item in unique] == [
        "Nasdaq rallies as AI optimism lifts megacap tech",
        "Gold falls on stronger dollar",
    ]


def test_aggregate_removes_near_duplicate_titles_before_scoring() -> None:
    engine = CountingSentimentEngine()

    report = aggregate_sentiment(
        [
            article("Nasdaq rallies as AI optimism lifts megacap tech"),
            article("Nasdaq rallies on AI optimism lifting megacap technology"),
            article("Gold falls on stronger dollar"),
        ],
        query="NQ",
        symbol="NQ",
        engine=engine,
    )

    assert engine.calls == 2
    assert report.source_count == 2


def test_titles_below_near_duplicate_threshold_are_kept() -> None:
    articles = [
        article("Nasdaq rallies on AI optimism"),
        article("Nasdaq rallies on artificial intelligence optimism"),
    ]

    assert deduplicate_articles(articles) == articles


@pytest.mark.parametrize(
    ("title", "expected"),
    [
        ("  Nasdaq rallies on AI optimism!  ", "nasdaq rallies on ai optimism"),
        ("Nasdaq rallies on AI optimism - Reuters", "nasdaq rallies on ai optimism"),
        ("Nasdaq rallies on AI optimism | Yahoo Finance", "nasdaq rallies on ai optimism"),
        ("Nasdaq rallies on AI optimism &amp; chip strength", "nasdaq rallies on ai optimism chip strength"),
    ],
)
def test_normalize_title_removes_feed_noise(title: str, expected: str) -> None:
    assert normalize_title(title) == expected


def test_duplicate_titles_ignore_google_news_source_suffix() -> None:
    articles = [
        article("Nasdaq rallies on AI optimism - Reuters"),
        article("Nasdaq rallies on AI optimism - Yahoo Finance"),
        article("Gold falls on stronger dollar - MarketWatch"),
    ]

    unique = deduplicate_articles(articles)

    assert [item.title for item in unique] == [
        "Nasdaq rallies on AI optimism - Reuters",
        "Gold falls on stronger dollar - MarketWatch",
    ]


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


def test_report_scores_title_plus_summary_when_summary_exists() -> None:
    engine = RecordingSentimentEngine()

    aggregate_sentiment(
        [
            article("Stocks rally", "Investors cheer earnings."),
            article("Bonds steady", "   "),
        ],
        query="markets",
        symbol=None,
        engine=engine,
    )

    assert engine.calls == [
        ["Stocks rally. Investors cheer earnings."],
        ["Bonds steady"],
    ]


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


def test_report_from_dict_returns_none_when_required_key_missing() -> None:
    report = aggregate_sentiment(
        [article("Stocks surge higher", "growth optimism rally")],
        query="stocks",
        symbol=None,
    )
    data = report_to_dict(report)
    data.pop("query")

    assert report_from_dict(data) is None


def test_report_from_dict_returns_none_when_required_article_key_missing() -> None:
    report = aggregate_sentiment(
        [article("Stocks surge higher", "growth optimism rally")],
        query="stocks",
        symbol=None,
    )
    data = report_to_dict(report)
    articles = data["articles"]
    assert isinstance(articles, list)
    articles[0].pop("title")

    assert report_from_dict(data) is None


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("generated_at", "not-a-date"),
        ("signal", "buy now"),
        ("confidence", "not-a-number"),
        ("articles", None),
    ],
)
def test_report_from_dict_returns_none_for_malformed_cached_payload(
    key: str,
    value: object,
) -> None:
    report = aggregate_sentiment(
        [article("Stocks surge higher", "growth optimism rally")],
        query="stocks",
        symbol=None,
    )
    data = report_to_dict(report)
    data[key] = value

    assert report_from_dict(data) is None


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


class SequenceScoreEngine:
    """Engine that returns one configured score per article."""

    model_name = "sequence-engine"

    def __init__(self, scores: list[float], confidences: list[float] | None = None) -> None:
        self._scores = scores
        self._confidences = confidences or [0.8] * len(scores)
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


def test_aggregate_overall_score_is_mean_article_score() -> None:
    engine = SequenceScoreEngine([0.9, -0.3, 0.0])

    report = aggregate_sentiment(
        [
            article("Stocks rally"),
            article("Stocks pull back"),
            article("Markets stay flat"),
        ],
        query="stocks",
        symbol=None,
        engine=engine,
    )

    assert report.overall_score == pytest.approx(0.2)
    assert report.score == pytest.approx(0.2)
    assert report.overall_label == "neutral"
    assert engine.calls == 3


def test_aggregate_dispersion_is_population_standard_deviation() -> None:
    engine = SequenceScoreEngine([0.8, -0.4, 0.2])

    report = aggregate_sentiment(
        [
            article("Stocks rally on earnings"),
            article("Bonds fall after inflation data"),
            article("Dollar steady before Fed"),
        ],
        query="markets",
        symbol=None,
        engine=engine,
    )

    assert report.dispersion == pytest.approx(0.4898979486)


def test_aggregate_dispersion_is_zero_for_single_article() -> None:
    engine = SequenceScoreEngine([0.8])

    report = aggregate_sentiment(
        [article("Stocks rally on earnings")],
        query="markets",
        symbol=None,
        engine=engine,
    )

    assert report.dispersion == 0.0


def test_aggregate_confidence_applies_dispersion_penalty() -> None:
    engine = SequenceScoreEngine(
        scores=[0.8, -0.4, 0.2],
        confidences=[0.9, 0.6, 0.3],
    )

    report = aggregate_sentiment(
        [
            article("Stocks rally on earnings"),
            article("Bonds fall after inflation data"),
            article("Dollar steady before Fed"),
        ],
        query="markets",
        symbol=None,
        engine=engine,
    )

    raw_confidence = 0.6
    expected_confidence = raw_confidence * (1.0 - report.dispersion)
    assert report.confidence == pytest.approx(expected_confidence)
    assert report.confidence < raw_confidence


def test_aggregate_confidence_penalty_can_reduce_to_zero() -> None:
    engine = SequenceScoreEngine([1.0, -1.0], confidences=[0.9, 0.9])

    report = aggregate_sentiment(
        [
            article("Stocks surge"),
            article("Stocks crash"),
        ],
        query="stocks",
        symbol=None,
        engine=engine,
    )

    assert report.dispersion == 1.0
    assert report.confidence == 0.0


def test_report_explanation_is_clear_market_context_without_trading_advice() -> None:
    engine = SequenceScoreEngine([0.7, 0.5], confidences=[0.9, 0.7])

    report = aggregate_sentiment(
        [
            article("Stocks rally on earnings"),
            article("Markets rise after data"),
        ],
        query="stocks",
        symbol=None,
        engine=engine,
    )

    assert report.explanation == (
        "Scored 2 recent articles with sequence-engine. "
        "Aggregate tone is bullish (score +0.60, confidence 72%, dispersion 0.10); "
        "context label: bullish sentiment."
    )
    assert_no_trading_advice(report.explanation)


def test_build_explanation_handles_single_source() -> None:
    explanation = build_explanation(
        source_count=1,
        overall_label="neutral",
        overall_score=0.1,
        confidence=0.65,
        dispersion=0.0,
        signal=MarketSignal.NEUTRAL_SENTIMENT,
        model_name="vader",
    )

    assert explanation == (
        "Scored 1 recent article with vader. "
        "Aggregate tone is neutral (score +0.10, confidence 65%, dispersion 0.00); "
        "context label: neutral sentiment."
    )
    assert_no_trading_advice(explanation)


def test_empty_articles_explanation_is_low_confidence_context() -> None:
    report = aggregate_sentiment([], query="stocks", symbol=None, engine=CountingSentimentEngine())

    assert report.explanation == (
        "No recent articles were found for this query; context label: low confidence."
    )
    assert_no_trading_advice(report.explanation)


def assert_no_trading_advice(explanation: str) -> None:
    banned_terms = {
        "advice",
        "buy",
        "enter",
        "exit",
        "hold",
        "long",
        "recommendation",
        "sell",
        "short",
        "trade",
    }
    words = {word.strip(".,;:()").lower() for word in explanation.split()}

    assert banned_terms.isdisjoint(words)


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


@pytest.mark.parametrize(
    ("score", "expected_label", "expected_signal"),
    [
        (0.35, "bullish", MarketSignal.BULLISH_SENTIMENT),
        (-0.35, "bearish", MarketSignal.BEARISH_SENTIMENT),
        (0.3499, "neutral", MarketSignal.NEUTRAL_SENTIMENT),
        (-0.3499, "neutral", MarketSignal.NEUTRAL_SENTIMENT),
    ],
)
def test_aggregate_threshold_scores_set_label_and_signal(
    score: float,
    expected_label: str,
    expected_signal: MarketSignal,
) -> None:
    report = aggregate_sentiment(
        [article("Market headline", "summary text")],
        query="stocks",
        symbol=None,
        engine=FixedScoreEngine(score),
    )

    assert report.overall_label == expected_label
    assert report.signal is expected_signal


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


def _make_report(**overrides: object) -> MarketSentimentReport:
    defaults: dict[str, object] = {
        "symbol": "SPY",
        "query": "SPY",
        "overall_score": 0.4,
        "overall_label": "bullish",
        "confidence": 0.7,
        "source_count": 2,
        "signal": MarketSignal.BULLISH_SENTIMENT,
        "dispersion": 0.1,
        "model_name": "vader",
        "explanation": "Two recent articles scored.",
        "articles": [_make_scored_article()],
        "generated_at": datetime(2026, 5, 2, 18, 0, tzinfo=UTC),
    }
    defaults.update(overrides)
    return MarketSentimentReport(**defaults)  # type: ignore[arg-type]


def test_market_sentiment_report_is_frozen() -> None:
    report = _make_report()

    with pytest.raises(AttributeError):
        report.overall_score = 0.9  # type: ignore[misc]


def test_market_sentiment_report_fields() -> None:
    report = _make_report()

    assert report.symbol == "SPY"
    assert report.query == "SPY"
    assert report.overall_score == 0.4
    assert report.overall_label == "bullish"
    assert report.confidence == 0.7
    assert report.source_count == 2
    assert report.signal is MarketSignal.BULLISH_SENTIMENT
    assert report.dispersion == 0.1
    assert report.model_name == "vader"
    assert report.explanation == "Two recent articles scored."
    assert report.articles == (_make_scored_article(),)
    assert report.generated_at == datetime(2026, 5, 2, 18, 0, tzinfo=UTC)


def test_market_sentiment_report_score_property_mirrors_overall_score() -> None:
    report = _make_report(overall_score=-0.42)

    assert report.score == -0.42


def test_market_sentiment_report_equality_by_value() -> None:
    assert _make_report() == _make_report()


def test_market_sentiment_report_converts_articles_to_tuple() -> None:
    report = _make_report(articles=[_make_scored_article()])

    assert report.articles == (_make_scored_article(),)


def test_market_sentiment_report_is_hashable() -> None:
    assert hash(_make_report()) == hash(_make_report())
