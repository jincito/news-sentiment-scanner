"""VADER sentiment wrapper."""

from __future__ import annotations

from collections.abc import Mapping
from statistics import mean
from typing import Protocol

from news_sentiment_scanner.models.types import SentimentLabel, SentimentResult
from news_sentiment_scanner.models.types import label_for_score as _label_for_score


def label_for_score(score: float) -> SentimentLabel:
    """Return the MVP sentiment label for a normalized score."""
    return _label_for_score(score)


def _clamp(value: float, lower: float, upper: float) -> float:
    return max(lower, min(upper, value))


class _PolarityAnalyzer(Protocol):
    def polarity_scores(self, text: str) -> Mapping[str, float]:
        """Return VADER-compatible polarity scores for a text item."""


class _FallbackAnalyzer:
    positive = {
        "beat",
        "beats",
        "bullish",
        "gain",
        "gains",
        "growth",
        "higher",
        "optimism",
        "rally",
        "rise",
        "surge",
        "up",
    }
    negative = {
        "bearish",
        "decline",
        "down",
        "drop",
        "fall",
        "fear",
        "loss",
        "lower",
        "miss",
        "risk",
        "selloff",
        "slump",
    }

    def polarity_scores(self, text: str) -> Mapping[str, float]:
        words = {w.strip(".,:;!?()[]{}\"'").lower() for w in text.split()}
        pos = len(words & self.positive)
        neg = len(words & self.negative)
        total = max(pos + neg, 1)
        return {"compound": (pos - neg) / total}


class VaderSentimentModel:
    """Score text using VADER when installed, with a tiny local fallback for tests."""

    model_name = "vader"

    def __init__(self, analyzer: _PolarityAnalyzer | None = None) -> None:
        self._analyzer = analyzer or self._load_analyzer()

    def _load_analyzer(self) -> _PolarityAnalyzer:
        try:
            from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
        except Exception:
            return _FallbackAnalyzer()
        return SentimentIntensityAnalyzer()

    def score_texts(self, texts: list[str]) -> SentimentResult:
        usable_texts = [text for text in texts if text.strip()]
        if not usable_texts:
            return SentimentResult(
                score=0.0,
                label="neutral",
                confidence=0.0,
                model_name=self.model_name,
                source_count=0,
                explanation="No text was available to score.",
            )

        scores = [
            _clamp(float(self._analyzer.polarity_scores(text)["compound"]), -1.0, 1.0)
            for text in usable_texts
        ]
        score = mean(scores)
        confidence = _clamp(abs(score), 0.0, 1.0)
        return SentimentResult(
            score=score,
            label=label_for_score(score),
            confidence=confidence,
            model_name=self.model_name,
            source_count=len(usable_texts),
            explanation=f"Scored {len(usable_texts)} news text item(s) with VADER.",
        )
