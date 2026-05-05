"""Aggregate article sentiment into a market sentiment report."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from difflib import SequenceMatcher
from html import unescape
from statistics import mean, pstdev
from typing import TYPE_CHECKING

from news_sentiment_scanner.ingestion.google_news import NewsArticle
from news_sentiment_scanner.models.types import label_for_score
from news_sentiment_scanner.signals.market_signal import MarketSignal, classify_signal

if TYPE_CHECKING:
    from news_sentiment_scanner.models.sentiment_engine import SentimentEngine

SPACE_RE = re.compile(r"\s+")
PUNCT_RE = re.compile(r"[^a-z0-9 ]+")
TITLE_SOURCE_SUFFIX_RE = re.compile(r"\s+(?:-|–|—|\|)\s+[^-|–—|]+$")
NEAR_DUPLICATE_TITLE_THRESHOLD = 0.85


def _clamp(value: float, lower: float, upper: float) -> float:
    return max(lower, min(upper, value))


def _confidence_with_dispersion_penalty(raw_confidence: float, dispersion: float) -> float:
    penalty = 1.0 - _clamp(dispersion, 0.0, 1.0)
    return _clamp(raw_confidence * penalty, 0.0, 1.0)


@dataclass(frozen=True)
class ScoredArticle:
    """Article plus model score."""

    title: str
    link: str
    source: str
    published_at: datetime
    summary: str
    score: float
    label: str
    confidence: float


@dataclass(frozen=True)
class ModelSentimentSummary:
    """Aggregate sentiment from one requested model."""

    requested_model: str
    actual_model: str
    score: float
    label: str
    confidence: float
    dispersion: float
    signal: MarketSignal
    source_count: int


@dataclass(frozen=True)
class MarketSentimentReport:
    """Discord-ready sentiment report."""

    symbol: str | None
    query: str
    overall_score: float
    overall_label: str
    confidence: float
    source_count: int
    signal: MarketSignal
    dispersion: float
    model_name: str
    explanation: str
    articles: tuple[ScoredArticle, ...]
    generated_at: datetime
    model_summaries: tuple[ModelSentimentSummary, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "articles", tuple(self.articles))
        object.__setattr__(self, "model_summaries", tuple(self.model_summaries))

    @property
    def score(self) -> float:
        """Normalized aggregate sentiment score from -1.0 to 1.0."""
        return self.overall_score

    @property
    def verdict(self) -> str:
        """User-facing good/neutral/bad summary."""
        if self.overall_label == "bullish":
            return "Good"
        if self.overall_label == "bearish":
            return "Bad"
        return "Neutral"


def normalize_title(title: str) -> str:
    headline = TITLE_SOURCE_SUFFIX_RE.sub("", unescape(title).strip())
    cleaned = PUNCT_RE.sub(" ", headline.lower())
    return SPACE_RE.sub(" ", cleaned).strip()


def deduplicate_articles(articles: list[NewsArticle]) -> list[NewsArticle]:
    """Remove articles with duplicate or near-duplicate normalized titles."""
    kept: list[NewsArticle] = []
    seen_titles: list[str] = []
    for article in articles:
        normalized = normalize_title(article.title)
        if not normalized:
            continue
        if any(
            SequenceMatcher(None, normalized, seen_title).ratio()
            >= NEAR_DUPLICATE_TITLE_THRESHOLD
            for seen_title in seen_titles
        ):
            continue
        kept.append(article)
        seen_titles.append(normalized)
    return kept


def _article_text(article: NewsArticle) -> str:
    title = article.title.strip()
    summary = article.summary.strip()
    if not summary:
        return title
    return f"{title}. {summary}"


def _engine_model_name(engine: SentimentEngine) -> str:
    return str(getattr(engine, "model_name", "vader"))


def build_explanation(
    *,
    source_count: int,
    overall_label: str,
    overall_score: float,
    confidence: float,
    dispersion: float,
    signal: MarketSignal,
    model_name: str,
) -> str:
    """Create a concise market-context explanation with no action guidance."""
    if source_count <= 0:
        return "No recent articles were found for this query; context label: low confidence."

    source_word = "article" if source_count == 1 else "articles"
    return (
        f"Scored {source_count} recent {source_word} with {model_name}. "
        f"Aggregate tone is {overall_label} "
        f"(score {overall_score:+.2f}, confidence {confidence:.0%}, dispersion {dispersion:.2f}); "
        f"context label: {signal.value}."
    )


def build_comparison_explanation(
    *,
    source_count: int,
    overall_label: str,
    overall_score: float,
    confidence: float,
    dispersion: float,
    signal: MarketSignal,
    model_summaries: tuple[ModelSentimentSummary, ...],
) -> str:
    """Create a concise explanation for the VADER + FinBERT comparison."""
    if source_count <= 0:
        return "No recent articles were found for this query; context label: low confidence."

    model_bits = []
    for summary in model_summaries:
        model_name = summary.requested_model
        if summary.actual_model != summary.requested_model:
            model_name = f"{summary.requested_model} via {summary.actual_model} fallback"
        model_bits.append(f"{model_name}: {summary.score:+.2f} ({summary.confidence:.0%})")

    source_word = "article" if source_count == 1 else "articles"
    return (
        f"Scored {source_count} recent {source_word} with VADER and FinBERT. "
        f"Model comparison: {'; '.join(model_bits)}. "
        f"Combined tone is {overall_label} "
        f"(score {overall_score:+.2f}, confidence {confidence:.0%}, dispersion {dispersion:.2f}); "
        f"context label: {signal.value}."
    )


def _published_timestamp(article: ScoredArticle) -> float:
    try:
        return article.published_at.timestamp()
    except (OSError, OverflowError, ValueError):
        return 0.0


def _detail_rank(article: ScoredArticle) -> tuple[float, float, float, int, float]:
    score_magnitude = abs(article.score)
    confidence = _clamp(article.confidence, 0.0, 1.0)
    return (
        score_magnitude * confidence,
        score_magnitude,
        confidence,
        int(bool(article.summary.strip())),
        _published_timestamp(article),
    )


def select_top_articles(
    articles: list[ScoredArticle] | tuple[ScoredArticle, ...],
    limit: int,
) -> tuple[ScoredArticle, ...]:
    """Return the strongest detail candidates by impact, quality, and recency."""
    if limit <= 0:
        return ()
    return tuple(sorted(articles, key=_detail_rank, reverse=True)[:limit])


def aggregate_sentiment(
    articles: list[NewsArticle],
    *,
    query: str,
    symbol: str | None,
    engine: SentimentEngine | None = None,
    top_limit: int = 5,
) -> MarketSentimentReport:
    """Build a report from fetched news articles."""
    if engine is None:
        from news_sentiment_scanner.models.sentiment_engine import SentimentEngine

        sentiment_engine = SentimentEngine()
    else:
        sentiment_engine = engine
    model_name = _engine_model_name(sentiment_engine)
    unique_articles = deduplicate_articles(articles)
    if not unique_articles:
        return MarketSentimentReport(
            symbol=symbol,
            query=query,
            overall_score=0.0,
            overall_label="neutral",
            confidence=0.0,
            source_count=0,
            signal=MarketSignal.LOW_CONFIDENCE,
            dispersion=0.0,
            model_name=model_name,
            explanation=build_explanation(
                source_count=0,
                overall_label="neutral",
                overall_score=0.0,
                confidence=0.0,
                dispersion=0.0,
                signal=MarketSignal.LOW_CONFIDENCE,
                model_name=model_name,
            ),
            articles=(),
            generated_at=datetime.now(tz=UTC),
        )

    scored: list[ScoredArticle] = []
    for article in unique_articles:
        result = sentiment_engine.score_texts([_article_text(article)])
        model_name = result.model_name
        scored.append(
            ScoredArticle(
                title=article.title,
                link=article.link,
                source=article.source,
                published_at=article.published_at,
                summary=article.summary,
                score=result.score,
                label=result.label,
                confidence=result.confidence,
            )
        )

    scores = [article.score for article in scored]
    overall_score = mean(scores)
    dispersion = pstdev(scores) if len(scores) > 1 else 0.0
    raw_confidence = mean(article.confidence for article in scored)
    confidence = _confidence_with_dispersion_penalty(raw_confidence, dispersion)
    signal = classify_signal(overall_score, confidence, dispersion)
    label = "bullish" if overall_score >= 0.35 else "bearish" if overall_score <= -0.35 else "neutral"
    top_articles = select_top_articles(scored, top_limit)

    return MarketSentimentReport(
        symbol=symbol,
        query=query,
        overall_score=overall_score,
        overall_label=label,
        confidence=confidence,
        source_count=len(unique_articles),
        signal=signal,
        dispersion=dispersion,
        model_name=model_name,
        explanation=build_explanation(
            source_count=len(unique_articles),
            overall_label=label,
            overall_score=overall_score,
            confidence=confidence,
            dispersion=dispersion,
            signal=signal,
            model_name=model_name,
        ),
        articles=tuple(top_articles),
        generated_at=datetime.now(tz=UTC),
    )


def _summarize_model_scores(
    *,
    requested_model: str,
    actual_model: str,
    scores: list[float],
    confidences: list[float],
) -> ModelSentimentSummary:
    score = mean(scores)
    dispersion = pstdev(scores) if len(scores) > 1 else 0.0
    raw_confidence = mean(confidences)
    confidence = _confidence_with_dispersion_penalty(raw_confidence, dispersion)
    signal = classify_signal(score, confidence, dispersion)
    return ModelSentimentSummary(
        requested_model=requested_model,
        actual_model=actual_model,
        score=score,
        label=label_for_score(score),
        confidence=confidence,
        dispersion=dispersion,
        signal=signal,
        source_count=len(scores),
    )


def aggregate_model_comparison_sentiment(
    articles: list[NewsArticle],
    *,
    query: str,
    symbol: str | None,
    engines: dict[str, SentimentEngine] | None = None,
    top_limit: int = 5,
) -> MarketSentimentReport:
    """Build a report by comparing VADER and FinBERT sentiment outputs."""
    if engines is None:
        from news_sentiment_scanner.models.sentiment_engine import SentimentEngine

        sentiment_engines = {
            "vader": SentimentEngine("vader"),
            "finbert": SentimentEngine("finbert"),
        }
    else:
        sentiment_engines = engines

    unique_articles = deduplicate_articles(articles)
    requested_models = tuple(sentiment_engines)
    model_name = " + ".join(requested_models) if requested_models else "unknown"
    if not unique_articles:
        model_summaries = tuple(
            ModelSentimentSummary(
                requested_model=requested_model,
                actual_model=str(getattr(engine, "model_name", requested_model)),
                score=0.0,
                label="neutral",
                confidence=0.0,
                dispersion=0.0,
                signal=MarketSignal.LOW_CONFIDENCE,
                source_count=0,
            )
            for requested_model, engine in sentiment_engines.items()
        )
        return MarketSentimentReport(
            symbol=symbol,
            query=query,
            overall_score=0.0,
            overall_label="neutral",
            confidence=0.0,
            source_count=0,
            signal=MarketSignal.LOW_CONFIDENCE,
            dispersion=0.0,
            model_name=model_name,
            explanation=build_comparison_explanation(
                source_count=0,
                overall_label="neutral",
                overall_score=0.0,
                confidence=0.0,
                dispersion=0.0,
                signal=MarketSignal.LOW_CONFIDENCE,
                model_summaries=model_summaries,
            ),
            articles=(),
            generated_at=datetime.now(tz=UTC),
            model_summaries=model_summaries,
        )

    model_scores: dict[str, list[float]] = {model: [] for model in requested_models}
    model_confidences: dict[str, list[float]] = {model: [] for model in requested_models}
    article_scores: list[ScoredArticle] = []
    actual_models: dict[str, str] = {}

    for article in unique_articles:
        text = _article_text(article)
        per_article_scores: list[float] = []
        per_article_confidences: list[float] = []
        for requested_model, engine in sentiment_engines.items():
            result = engine.score_texts([text])
            actual_models[requested_model] = result.model_name
            model_scores[requested_model].append(result.score)
            model_confidences[requested_model].append(result.confidence)
            per_article_scores.append(result.score)
            per_article_confidences.append(result.confidence)

        article_score = mean(per_article_scores)
        article_confidence = mean(per_article_confidences)
        article_scores.append(
            ScoredArticle(
                title=article.title,
                link=article.link,
                source=article.source,
                published_at=article.published_at,
                summary=article.summary,
                score=article_score,
                label=label_for_score(article_score),
                confidence=article_confidence,
            )
        )

    model_summaries = tuple(
        _summarize_model_scores(
            requested_model=requested_model,
            actual_model=actual_models.get(requested_model, requested_model),
            scores=model_scores[requested_model],
            confidences=model_confidences[requested_model],
        )
        for requested_model in requested_models
    )
    summary_scores = [summary.score for summary in model_summaries]
    overall_score = mean(summary_scores)
    dispersion = pstdev(summary_scores) if len(summary_scores) > 1 else 0.0
    raw_confidence = mean(summary.confidence for summary in model_summaries)
    confidence = _confidence_with_dispersion_penalty(raw_confidence, dispersion)
    signal = classify_signal(overall_score, confidence, dispersion)
    overall_label = label_for_score(overall_score)
    top_articles = select_top_articles(article_scores, top_limit)

    return MarketSentimentReport(
        symbol=symbol,
        query=query,
        overall_score=overall_score,
        overall_label=overall_label,
        confidence=confidence,
        source_count=len(unique_articles),
        signal=signal,
        dispersion=dispersion,
        model_name=model_name,
        explanation=build_comparison_explanation(
            source_count=len(unique_articles),
            overall_label=overall_label,
            overall_score=overall_score,
            confidence=confidence,
            dispersion=dispersion,
            signal=signal,
            model_summaries=model_summaries,
        ),
        articles=top_articles,
        generated_at=datetime.now(tz=UTC),
        model_summaries=model_summaries,
    )


def report_to_dict(report: MarketSentimentReport) -> dict[str, object]:
    data = asdict(report)
    data["score"] = report.score
    data["signal"] = report.signal.value
    data["generated_at"] = report.generated_at.isoformat()
    data["model_summaries"] = list(data["model_summaries"])
    for summary in data["model_summaries"]:
        summary["signal"] = summary["signal"].value
    data["articles"] = list(data["articles"])
    for article in data["articles"]:
        article["published_at"] = article["published_at"].isoformat()
    return data


def report_from_dict(data: dict[str, object]) -> MarketSentimentReport | None:
    try:
        score_value = data["overall_score"] if "overall_score" in data else data["score"]
        articles = [
            ScoredArticle(
                title=str(item["title"]),
                link=str(item["link"]),
                source=str(item["source"]),
                published_at=datetime.fromisoformat(str(item["published_at"])),
                summary=str(item.get("summary", "")),
                score=float(item["score"]),
                label=str(item["label"]),
                confidence=float(item["confidence"]),
            )
            for item in data.get("articles", [])
        ]
        source_count = int(data.get("source_count", len(articles)))
        model_summaries = [
            ModelSentimentSummary(
                requested_model=str(item["requested_model"]),
                actual_model=str(item["actual_model"]),
                score=float(item["score"]),
                label=str(item["label"]),
                confidence=float(item["confidence"]),
                dispersion=float(item["dispersion"]),
                signal=MarketSignal(str(item["signal"])),
                source_count=int(item["source_count"]),
            )
            for item in data.get("model_summaries", [])
        ]
        return MarketSentimentReport(
            symbol=str(data["symbol"]) if data.get("symbol") else None,
            query=str(data["query"]),
            overall_score=float(score_value),
            overall_label=str(data["overall_label"]),
            confidence=float(data["confidence"]),
            source_count=source_count,
            signal=MarketSignal(str(data["signal"])),
            dispersion=float(data["dispersion"]),
            model_name=str(data["model_name"]),
            explanation=str(data.get("explanation", "No explanation was stored for this report.")),
            articles=tuple(articles),
            generated_at=datetime.fromisoformat(str(data["generated_at"])),
            model_summaries=tuple(model_summaries),
        )
    except (KeyError, TypeError, ValueError):
        return None
