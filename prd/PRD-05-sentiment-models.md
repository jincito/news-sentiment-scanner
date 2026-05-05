# PRD-05 — Sentiment Models and Engine Facade

## Objective

Implement a lightweight model-agnostic sentiment engine with VADER as default and optional lazy FinBERT fallback.

## Acceptance Criteria

- VADER works out of the box from base requirements.
- FinBERT is optional and imported lazily only when configured.
- FinBERT load/import failure logs a warning and falls back to VADER.
- Sentiment results use a consistent dataclass contract.
- Unit tests cover VADER and FinBERT fallback behavior.

## Files

- `news_sentiment_scanner/models/sentiment_engine.py`
- `news_sentiment_scanner/models/vader_model.py`
- `news_sentiment_scanner/models/finbert_model.py`
- `tests/test_sentiment_engine.py`

## Tasks

- [x] Create frozen `SentimentResult` dataclass
- [x] Add score field from `-1.0` to `1.0`
- [x] Add label field: `bullish`, `bearish`, or `neutral`
- [x] Add confidence field from `0.0` to `1.0`
- [x] Add `model_name` field
- [x] Add `source_count` field
- [x] Add `explanation` field
- [x] Implement VADER model wrapper in `vader_model.py`
- [x] Use VADER `compound` as base score
- [x] Label score `>= 0.35` as bullish
- [x] Label score `<= -0.35` as bearish
- [x] Label all other scores as neutral
- [x] Clamp confidence between `0.0` and `1.0`
- [x] Implement lazy FinBERT model wrapper in `finbert_model.py`
- [x] Avoid importing `transformers` or `torch` at module import time
- [x] Implement FinBERT placeholder or real scoring only when optional dependencies exist
- [x] Implement `SentimentEngine` facade
- [x] Pick configured model from settings
- [x] Fall back to VADER if FinBERT fails to load
- [x] Add test that VADER returns a valid `SentimentResult`
- [x] Add test that FinBERT missing dependency path falls back to VADER without raising
- [x] Add test for threshold label behavior
