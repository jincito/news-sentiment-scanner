# PRD-06 — Aggregation and Market Signal Classification

## Objective

Aggregate article-level sentiment into one market sentiment report and classify the result into safe non-trading market signal labels.

## Acceptance Criteria

- Duplicate and near-duplicate titles are removed.
- Empty article lists produce a safe low-confidence report.
- Mixed/dispersion-heavy results classify as mixed sentiment.
- Output never says buy or sell.
- Unit tests cover aggregation, deduplication, empty inputs, and signal classification.

## Files

- `news_sentiment_scanner/signals/aggregator.py`
- `news_sentiment_scanner/signals/market_signal.py`
- `tests/test_aggregator.py`
- `tests/test_market_signal.py`

## Tasks

- [x] Create `MarketSignal` enum or `StrEnum`
- [x] Add `BULLISH_SENTIMENT`
- [x] Add `BEARISH_SENTIMENT`
- [x] Add `NEUTRAL_SENTIMENT`
- [x] Add `MIXED_SENTIMENT`
- [x] Add `LOW_CONFIDENCE`
- [x] Implement `classify_signal(score: float, confidence: float, dispersion: float) -> MarketSignal`
- [x] Return `LOW_CONFIDENCE` when confidence is below `0.4`
- [x] Return `MIXED_SENTIMENT` when dispersion is above `0.6`
- [x] Map bullish scores to `BULLISH_SENTIMENT`
- [x] Map bearish scores to `BEARISH_SENTIMENT`
- [x] Map neutral scores to `NEUTRAL_SENTIMENT`
- [x] Create frozen `ScoredArticle` dataclass
- [x] Create frozen `MarketSentimentReport` dataclass
- [x] Normalize titles for deduplication
- [x] Deduplicate exact normalized titles
- [x] Deduplicate near-duplicates with `difflib.SequenceMatcher >= 0.85`
- [x] Score title plus summary text when summary exists
- [x] Compute mean overall sentiment score
- [x] Compute score dispersion
- [x] Compute aggregate confidence with dispersion penalty
- [x] Select top articles for detail output
- [x] Generate a clear explanation string without trading advice
- [x] Add test for empty article list returning low confidence
- [x] Add test for near-duplicate title removal
- [x] Add test for mixed sentiment classification
- [x] Add test for bullish, bearish, and neutral threshold behavior
