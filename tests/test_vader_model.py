from __future__ import annotations

from collections.abc import Mapping

import pytest

from news_sentiment_scanner.models.types import (
    VALID_SENTIMENT_LABELS,
    SentimentResult,
)
from news_sentiment_scanner.models.vader_model import VaderSentimentModel


class FixedAnalyzer:
    def __init__(self, scores: list[float]) -> None:
        self._scores = scores
        self.calls: list[str] = []

    def polarity_scores(self, text: str) -> Mapping[str, float]:
        self.calls.append(text)
        return {"compound": self._scores[len(self.calls) - 1]}


def test_vader_model_scores_non_blank_texts_with_average_compound() -> None:
    analyzer = FixedAnalyzer([0.8, -0.2])
    model = VaderSentimentModel(analyzer=analyzer)

    result = model.score_texts(["Stocks surge higher", "  ", "Shares pull back"])

    assert analyzer.calls == ["Stocks surge higher", "Shares pull back"]
    assert result.score == pytest.approx(0.3)
    assert result.label == "neutral"
    assert result.confidence == pytest.approx(0.3)
    assert result.model_name == "vader"
    assert result.source_count == 2


def test_vader_model_labels_threshold_scores() -> None:
    assert VaderSentimentModel(analyzer=FixedAnalyzer([0.35])).score_texts(["gain"]).label == "bullish"
    assert VaderSentimentModel(analyzer=FixedAnalyzer([-0.35])).score_texts(["loss"]).label == "bearish"


def test_vader_model_returns_neutral_when_no_text_available() -> None:
    result = VaderSentimentModel(analyzer=FixedAnalyzer([])).score_texts(["", "   "])

    assert result.score == 0.0
    assert result.label == "neutral"
    assert result.confidence == 0.0
    assert result.source_count == 0


def test_vader_model_returns_valid_sentiment_result() -> None:
    model = VaderSentimentModel(analyzer=FixedAnalyzer([0.5]))

    result = model.score_texts(["Stocks surge higher"])

    assert isinstance(result, SentimentResult)
    assert -1.0 <= result.score <= 1.0
    assert 0.0 <= result.confidence <= 1.0
    assert result.label in VALID_SENTIMENT_LABELS
    assert result.model_name == "vader"
    assert result.source_count == 1
    assert isinstance(result.explanation, str) and result.explanation


def test_vader_model_clamps_score_and_confidence() -> None:
    result = VaderSentimentModel(analyzer=FixedAnalyzer([2.0])).score_texts(["extreme"])

    assert result.score == 1.0
    assert result.label == "bullish"
    assert result.confidence == 1.0
