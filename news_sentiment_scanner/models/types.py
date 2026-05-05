"""Shared sentiment model types."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final, Literal, TypeAlias

SentimentLabel: TypeAlias = Literal["bullish", "bearish", "neutral"]
VALID_SENTIMENT_LABELS: Final = frozenset({"bullish", "bearish", "neutral"})


def label_for_score(score: float) -> SentimentLabel:
    """Return the MVP sentiment label for a normalized score."""
    if score >= 0.35:
        return "bullish"
    if score <= -0.35:
        return "bearish"
    return "neutral"


@dataclass(frozen=True)
class SentimentResult:
    """Normalized sentiment result for any model backend."""

    score: float
    label: SentimentLabel
    confidence: float
    model_name: str
    source_count: int
    explanation: str

    def __post_init__(self) -> None:
        if self.label not in VALID_SENTIMENT_LABELS:
            labels = ", ".join(sorted(VALID_SENTIMENT_LABELS))
            raise ValueError(f"label must be one of: {labels}.")
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError("confidence must be between 0.0 and 1.0.")
