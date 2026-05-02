from __future__ import annotations

from news_sentiment_scanner.models.finbert_model import FinBertSentimentModel


def _build_model(pipeline_results: list[dict[str, object]]) -> FinBertSentimentModel:
    model = FinBertSentimentModel.__new__(FinBertSentimentModel)
    model._pipeline = lambda texts: pipeline_results  # type: ignore[attr-defined]
    return model


def test_finbert_clamps_confidence_above_one() -> None:
    model = _build_model([{"label": "positive", "score": 1.5}])

    result = model.score_texts(["Markets rally"])

    assert result.confidence == 1.0
    assert result.score == 1.0


def test_finbert_clamps_confidence_below_zero() -> None:
    model = _build_model([{"label": "negative", "score": -0.2}])

    result = model.score_texts(["Markets slump"])

    assert result.confidence == 0.0
    assert -1.0 <= result.score <= 1.0
