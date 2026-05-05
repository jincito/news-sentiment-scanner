from __future__ import annotations

import pytest

from news_sentiment_scanner.signals.market_signal import MarketSignal, classify_signal


def test_market_signal_is_strenum():
    assert isinstance(MarketSignal.BULLISH_SENTIMENT, str)
    assert MarketSignal.BULLISH_SENTIMENT == "bullish sentiment"


def test_market_signal_members():
    assert {m.value for m in MarketSignal} == {
        "bullish sentiment",
        "bearish sentiment",
        "neutral sentiment",
        "mixed sentiment",
        "low confidence",
    }


def test_market_signal_values_are_non_trading_labels():
    for member in MarketSignal:
        assert "buy" not in member.value
        assert "sell" not in member.value
        assert "order" not in member.value


@pytest.mark.parametrize(
    ("score", "confidence", "dispersion", "expected"),
    [
        (0.5, 0.8, 0.2, MarketSignal.BULLISH_SENTIMENT),
        (-0.5, 0.8, 0.2, MarketSignal.BEARISH_SENTIMENT),
        (0.0, 0.8, 0.2, MarketSignal.NEUTRAL_SENTIMENT),
        (0.35, 0.8, 0.2, MarketSignal.BULLISH_SENTIMENT),
        (-0.35, 0.8, 0.2, MarketSignal.BEARISH_SENTIMENT),
        (0.9, 0.8, 0.7, MarketSignal.MIXED_SENTIMENT),
        (0.9, 0.3, 0.2, MarketSignal.LOW_CONFIDENCE),
        (0.9, 0.4, 0.2, MarketSignal.BULLISH_SENTIMENT),
        (0.9, 0.39, 0.7, MarketSignal.LOW_CONFIDENCE),
    ],
)
def test_classify_signal(score, confidence, dispersion, expected):
    assert classify_signal(score, confidence, dispersion) is expected


def test_neutral_sentiment_member_exists():
    assert MarketSignal.NEUTRAL_SENTIMENT.value == "neutral sentiment"
    assert MarketSignal("neutral sentiment") is MarketSignal.NEUTRAL_SENTIMENT


@pytest.mark.parametrize("score", [-0.3499, -0.1, 0.0, 0.1, 0.3499])
def test_classify_signal_returns_neutral_in_band(score):
    assert (
        classify_signal(score, confidence=0.8, dispersion=0.2)
        is MarketSignal.NEUTRAL_SENTIMENT
    )


def test_low_confidence_member_exists():
    assert MarketSignal.LOW_CONFIDENCE.value == "low confidence"
    assert MarketSignal("low confidence") is MarketSignal.LOW_CONFIDENCE


def test_mixed_sentiment_member_exists():
    assert MarketSignal.MIXED_SENTIMENT.value == "mixed sentiment"
    assert MarketSignal("mixed sentiment") is MarketSignal.MIXED_SENTIMENT


def test_classify_signal_returns_mixed_for_high_dispersion_confident_result() -> None:
    assert (
        classify_signal(score=0.1, confidence=0.8, dispersion=0.61)
        is MarketSignal.MIXED_SENTIMENT
    )


@pytest.mark.parametrize("dispersion", [0.61, 0.75, 1.0])
def test_classify_signal_returns_mixed_when_dispersion_above_threshold(dispersion):
    assert (
        classify_signal(score=0.5, confidence=0.8, dispersion=dispersion)
        is MarketSignal.MIXED_SENTIMENT
    )


@pytest.mark.parametrize("dispersion", [0.6, 0.59, 0.0])
def test_classify_signal_does_not_return_mixed_at_or_below_threshold(dispersion):
    assert (
        classify_signal(score=0.5, confidence=0.8, dispersion=dispersion)
        is not MarketSignal.MIXED_SENTIMENT
    )


@pytest.mark.parametrize("confidence", [0.0, 0.1, 0.39, 0.3999])
def test_classify_signal_returns_low_confidence_below_threshold(confidence):
    assert (
        classify_signal(score=0.5, confidence=confidence, dispersion=0.2)
        is MarketSignal.LOW_CONFIDENCE
    )


@pytest.mark.parametrize("confidence", [0.4, 0.5, 1.0])
def test_classify_signal_does_not_return_low_confidence_at_or_above_threshold(
    confidence,
):
    assert (
        classify_signal(score=0.5, confidence=confidence, dispersion=0.2)
        is not MarketSignal.LOW_CONFIDENCE
    )


@pytest.mark.parametrize("score", [-0.9, -0.35, 0.0, 0.35, 0.9])
def test_classify_signal_mixed_overrides_score_when_dispersion_above_threshold(score):
    assert (
        classify_signal(score=score, confidence=0.8, dispersion=0.61)
        is MarketSignal.MIXED_SENTIMENT
    )


def test_bullish_sentiment_member_exists():
    assert MarketSignal.BULLISH_SENTIMENT.value == "bullish sentiment"
    assert MarketSignal("bullish sentiment") is MarketSignal.BULLISH_SENTIMENT


@pytest.mark.parametrize("score", [0.35, 0.3501, 0.5, 0.9, 1.0])
def test_classify_signal_returns_bullish_at_or_above_threshold(score):
    assert (
        classify_signal(score=score, confidence=0.8, dispersion=0.2)
        is MarketSignal.BULLISH_SENTIMENT
    )


@pytest.mark.parametrize("score", [0.3499, 0.34, 0.0, -0.34])
def test_classify_signal_does_not_return_bullish_below_threshold(score):
    assert (
        classify_signal(score=score, confidence=0.8, dispersion=0.2)
        is not MarketSignal.BULLISH_SENTIMENT
    )


def test_bearish_sentiment_member_exists():
    assert MarketSignal.BEARISH_SENTIMENT.value == "bearish sentiment"
    assert MarketSignal("bearish sentiment") is MarketSignal.BEARISH_SENTIMENT


@pytest.mark.parametrize("score", [-0.35, -0.3501, -0.5, -0.9, -1.0])
def test_classify_signal_returns_bearish_at_or_below_threshold(score):
    assert (
        classify_signal(score=score, confidence=0.8, dispersion=0.2)
        is MarketSignal.BEARISH_SENTIMENT
    )


@pytest.mark.parametrize("score", [-0.3499, -0.34, 0.0, 0.34])
def test_classify_signal_does_not_return_bearish_above_threshold(score):
    assert (
        classify_signal(score=score, confidence=0.8, dispersion=0.2)
        is not MarketSignal.BEARISH_SENTIMENT
    )


@pytest.mark.parametrize("score", [-0.3499, -0.2, 0.0, 0.2, 0.3499])
@pytest.mark.parametrize(
    ("confidence", "dispersion"),
    [(0.4, 0.0), (0.8, 0.6), (1.0, 0.2)],
)
def test_classify_signal_maps_neutral_scores_to_neutral_sentiment(
    score, confidence, dispersion
):
    assert (
        classify_signal(score=score, confidence=confidence, dispersion=dispersion)
        is MarketSignal.NEUTRAL_SENTIMENT
    )


def test_classify_signal_low_confidence_takes_precedence_over_dispersion():
    assert (
        classify_signal(score=0.9, confidence=0.39, dispersion=0.9)
        is MarketSignal.LOW_CONFIDENCE
    )
