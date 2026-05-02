from __future__ import annotations

import pytest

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


def test_finbert_does_not_load_pipeline_at_init() -> None:
    calls: list[int] = []

    def factory() -> object:
        calls.append(1)
        return lambda texts: [{"label": "positive", "score": 0.9} for _ in texts]

    FinBertSentimentModel(pipeline_factory=factory)

    assert calls == []


def test_finbert_loads_pipeline_on_first_score_and_caches() -> None:
    calls: list[int] = []

    def factory() -> object:
        calls.append(1)
        return lambda texts: [{"label": "positive", "score": 0.8} for _ in texts]

    model = FinBertSentimentModel(pipeline_factory=factory)

    model.score_texts(["one"])
    model.score_texts(["two"])

    assert calls == [1]


def test_finbert_skip_factory_when_no_usable_texts() -> None:
    calls: list[int] = []

    def factory() -> object:
        calls.append(1)
        return lambda texts: []

    model = FinBertSentimentModel(pipeline_factory=factory)
    result = model.score_texts(["", "   "])

    assert calls == []
    assert result.source_count == 0
    assert result.label == "neutral"


def test_finbert_init_raises_when_transformers_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    import builtins

    real_import = builtins.__import__

    def fake_import(name: str, *args: object, **kwargs: object) -> object:
        if name == "transformers":
            raise ImportError("no transformers")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", fake_import)

    with pytest.raises(RuntimeError, match="FinBERT dependencies"):
        FinBertSentimentModel()
