from __future__ import annotations

import dataclasses
from typing import get_args, get_type_hints

import pytest

from news_sentiment_scanner.models.types import SentimentLabel, SentimentResult


def test_sentiment_result_is_frozen_with_expected_fields() -> None:
    result = SentimentResult(
        score=0.25,
        label="bullish",
        confidence=0.8,
        model_name="vader",
        source_count=3,
        explanation="Positive earnings coverage.",
    )

    assert {field.name for field in dataclasses.fields(SentimentResult)} == {
        "score",
        "label",
        "confidence",
        "model_name",
        "source_count",
        "explanation",
    }
    assert result.score == 0.25
    assert result.label == "bullish"
    assert set(get_args(get_type_hints(SentimentResult)["label"])) == {
        "bullish",
        "bearish",
        "neutral",
    }
    assert set(get_args(SentimentLabel)) == {"bullish", "bearish", "neutral"}

    with pytest.raises(dataclasses.FrozenInstanceError):
        result.score = 0.0  # type: ignore[misc]


def test_sentiment_result_rejects_unknown_label() -> None:
    with pytest.raises(ValueError, match="label must be one of"):
        SentimentResult(
            score=0.0,
            label="positive",  # type: ignore[arg-type]
            confidence=0.5,
            model_name="vader",
            source_count=1,
            explanation="Invalid label.",
        )


@pytest.mark.parametrize("confidence", [0.0, 1.0])
def test_sentiment_result_accepts_confidence_boundaries(confidence: float) -> None:
    result = SentimentResult(
        score=0.0,
        label="neutral",
        confidence=confidence,
        model_name="vader",
        source_count=1,
        explanation="Boundary confidence.",
    )

    assert result.confidence == confidence


@pytest.mark.parametrize("confidence", [-0.01, 1.01])
def test_sentiment_result_rejects_confidence_outside_unit_range(confidence: float) -> None:
    with pytest.raises(ValueError, match="confidence must be between 0.0 and 1.0"):
        SentimentResult(
            score=0.0,
            label="neutral",
            confidence=confidence,
            model_name="vader",
            source_count=1,
            explanation="Invalid confidence.",
        )
