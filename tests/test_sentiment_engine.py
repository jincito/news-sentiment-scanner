from __future__ import annotations

import pytest

from news_sentiment_scanner.models.sentiment_engine import SentimentEngine
from news_sentiment_scanner.models.vader_model import label_for_score


def test_vader_returns_valid_result() -> None:
    engine = SentimentEngine("vader")
    result = engine.score_texts(["Stocks rally higher on growth optimism"])

    assert -1.0 <= result.score <= 1.0
    assert result.label in {"bullish", "bearish", "neutral"}
    assert 0.0 <= result.confidence <= 1.0
    assert engine.model_name == "vader"
    assert result.model_name == "vader"


def test_finbert_uses_real_scoring_when_dependencies_available(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from news_sentiment_scanner.models import finbert_model as finbert_module

    def fake_pipeline() -> object:
        return lambda texts: [{"label": "positive", "score": 0.9} for _ in texts]

    monkeypatch.setattr(
        finbert_module.FinBertSentimentModel,
        "_default_pipeline_factory",
        staticmethod(fake_pipeline),
    )

    engine = SentimentEngine("finbert")
    result = engine.score_texts(["Markets rally on strong earnings"])

    assert engine.model_name == "finbert"
    assert result.model_name == "finbert"
    assert result.score > 0


def test_finbert_falls_back_to_vader_without_optional_dependencies(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import builtins

    real_import = builtins.__import__

    def fake_import(name: str, *args: object, **kwargs: object) -> object:
        if name == "transformers":
            raise ImportError("no transformers")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", fake_import)

    engine = SentimentEngine("finbert")
    result = engine.score_texts(["Markets decline on risk fears"])

    assert engine.model_name == "vader"
    assert result.model_name == "vader"


def test_finbert_missing_dependency_does_not_raise(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    import builtins
    import logging

    real_import = builtins.__import__

    def fake_import(name: str, *args: object, **kwargs: object) -> object:
        if name == "transformers":
            raise ImportError("no transformers")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", fake_import)

    with caplog.at_level(logging.WARNING, logger="news_sentiment_scanner.models.sentiment_engine"):
        engine = SentimentEngine("finbert")
        result = engine.score_texts(["Markets steady ahead of data"])

    assert engine.model_name == "vader"
    assert result.model_name == "vader"
    assert any("FinBERT unavailable" in record.message for record in caplog.records)


def test_finbert_falls_back_to_vader_when_pipeline_load_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from news_sentiment_scanner.models import finbert_model as finbert_module

    def failing_factory() -> object:
        raise RuntimeError("model files missing")

    monkeypatch.setattr(
        finbert_module.FinBertSentimentModel,
        "_default_pipeline_factory",
        staticmethod(failing_factory),
    )

    engine = SentimentEngine("finbert")
    assert engine.model_name == "finbert"

    result = engine.score_texts(["Markets rally on strong earnings"])

    assert engine.model_name == "vader"
    assert result.model_name == "vader"


def test_sentiment_engine_rejects_invalid_model() -> None:
    with pytest.raises(ValueError, match="Unsupported sentiment model"):
        SentimentEngine("textblob")


def test_sentiment_engine_defaults_to_configured_model(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from news_sentiment_scanner.config import settings as settings_module
    from news_sentiment_scanner.models import sentiment_engine as engine_module

    fake_settings = settings_module.Settings(_env_file=None, sentiment_model="vader")
    monkeypatch.setattr(engine_module, "get_settings", lambda: fake_settings)

    engine = SentimentEngine()

    assert engine.model_name == "vader"


def test_threshold_labels() -> None:
    assert label_for_score(0.35) == "bullish"
    assert label_for_score(-0.35) == "bearish"
    assert label_for_score(0.1) == "neutral"


def test_bullish_threshold_boundaries() -> None:
    assert label_for_score(0.35) == "bullish"
    assert label_for_score(0.36) == "bullish"
    assert label_for_score(1.0) == "bullish"
    assert label_for_score(0.3499) != "bullish"


def test_bearish_threshold_boundaries() -> None:
    assert label_for_score(-0.35) == "bearish"
    assert label_for_score(-0.36) == "bearish"
    assert label_for_score(-1.0) == "bearish"
    assert label_for_score(-0.3499) != "bearish"


def test_neutral_label_for_intermediate_scores() -> None:
    assert label_for_score(0.0) == "neutral"
    assert label_for_score(0.3499) == "neutral"
    assert label_for_score(-0.3499) == "neutral"
    assert label_for_score(0.34) == "neutral"
    assert label_for_score(-0.34) == "neutral"
