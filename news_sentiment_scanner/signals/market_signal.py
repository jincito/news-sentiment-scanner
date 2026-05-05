"""Non-trading sentiment signal classification."""

from __future__ import annotations

from enum import StrEnum


class MarketSignal(StrEnum):
    """Safe market-context labels; never order instructions."""

    BULLISH_SENTIMENT = "bullish sentiment"
    BEARISH_SENTIMENT = "bearish sentiment"
    NEUTRAL_SENTIMENT = "neutral sentiment"
    MIXED_SENTIMENT = "mixed sentiment"
    LOW_CONFIDENCE = "low confidence"


def classify_signal(score: float, confidence: float, dispersion: float) -> MarketSignal:
    """Classify aggregate sentiment into context-only labels."""
    if confidence < 0.4:
        return MarketSignal.LOW_CONFIDENCE
    if dispersion > 0.6:
        return MarketSignal.MIXED_SENTIMENT
    if score >= 0.35:
        return MarketSignal.BULLISH_SENTIMENT
    if score <= -0.35:
        return MarketSignal.BEARISH_SENTIMENT
    return MarketSignal.NEUTRAL_SENTIMENT
