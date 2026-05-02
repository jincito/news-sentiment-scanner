"""Optional lazy FinBERT wrapper."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from news_sentiment_scanner.models.types import SentimentResult, label_for_score


def _clamp(value: float, lower: float, upper: float) -> float:
    return max(lower, min(upper, value))


class FinBertSentimentModel:
    """Defer FinBERT pipeline construction until the first scoring call."""

    model_name = "finbert"

    def __init__(self, pipeline_factory: Callable[[], Any] | None = None) -> None:
        self._pipeline_factory = pipeline_factory or self._default_pipeline_factory
        self._pipeline: Any = None
        if pipeline_factory is None:
            try:
                import transformers  # noqa: F401
            except Exception as exc:
                raise RuntimeError("FinBERT dependencies are not installed") from exc

    @staticmethod
    def _default_pipeline_factory() -> Any:
        from transformers import pipeline

        return pipeline(
            "sentiment-analysis",
            model="ProsusAI/finbert",
            tokenizer="ProsusAI/finbert",
            model_kwargs={"local_files_only": True},
        )

    def _get_pipeline(self) -> Any:
        if self._pipeline is None:
            self._pipeline = self._pipeline_factory()
        return self._pipeline

    def score_texts(self, texts: list[str]) -> SentimentResult:
        usable_texts = [text[:512] for text in texts if text.strip()]
        if not usable_texts:
            return SentimentResult(0.0, "neutral", 0.0, self.model_name, 0, "No text available.")

        results = self._get_pipeline()(usable_texts)
        mapped: list[float] = []
        confidences: list[float] = []
        for item in results:
            label = str(item["label"]).lower()
            score = float(item["score"])
            confidences.append(score)
            if "positive" in label:
                mapped.append(score)
            elif "negative" in label:
                mapped.append(-score)
            else:
                mapped.append(0.0)

        aggregate = _clamp(sum(mapped) / len(mapped), -1.0, 1.0)
        confidence = _clamp(sum(confidences) / len(confidences), 0.0, 1.0)
        return SentimentResult(
            score=aggregate,
            label=label_for_score(aggregate),
            confidence=confidence,
            model_name=self.model_name,
            source_count=len(usable_texts),
            explanation=f"Scored {len(usable_texts)} news text item(s) with FinBERT.",
        )
