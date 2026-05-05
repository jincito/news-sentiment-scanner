"""Sentiment engine facade."""

from __future__ import annotations

import logging

from news_sentiment_scanner.config.settings import get_settings
from news_sentiment_scanner.models.types import SentimentResult
from news_sentiment_scanner.models.vader_model import VaderSentimentModel

logger = logging.getLogger(__name__)

ALLOWED_SENTIMENT_MODELS = frozenset({"vader", "finbert"})


class SentimentEngine:
    """Small facade that selects VADER or optional FinBERT."""

    def __init__(self, model_name: str | None = None) -> None:
        if model_name is None:
            model_name = get_settings().sentiment_model
        self._model = self._load_model(validate_sentiment_model(model_name))

    def _load_model(self, model_name: str) -> object:
        if model_name == "finbert":
            try:
                from news_sentiment_scanner.models.finbert_model import FinBertSentimentModel

                return FinBertSentimentModel()
            except Exception:
                logger.warning("FinBERT unavailable; falling back to VADER", exc_info=True)
        return VaderSentimentModel()

    def score_texts(self, texts: list[str]) -> SentimentResult:
        try:
            return self._model.score_texts(texts)
        except BaseException as exc:
            if isinstance(exc, (KeyboardInterrupt, SystemExit)):
                raise
            if isinstance(self._model, VaderSentimentModel):
                raise
            logger.info(
                "FinBERT scoring failed; falling back to VADER", exc_info=True
            )
            self._model = VaderSentimentModel()
            return self._model.score_texts(texts)

    @property
    def model_name(self) -> str:
        return str(getattr(self._model, "model_name", "unknown"))


def validate_sentiment_model(model_name: str) -> str:
    """Normalize and validate the configured sentiment model."""
    normalized = model_name.strip().lower()
    if normalized not in ALLOWED_SENTIMENT_MODELS:
        allowed = ", ".join(sorted(ALLOWED_SENTIMENT_MODELS))
        raise ValueError(f"Unsupported sentiment model '{model_name}'. Allowed values: {allowed}.")
    return normalized
