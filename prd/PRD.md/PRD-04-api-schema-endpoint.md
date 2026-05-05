# PRD-04 — API Schema and Endpoint Wiring

## Objective

Extend the existing FastAPI scan endpoint to optionally include chart context and combined context while preserving backward compatibility.

## Backend File Targets

- `news_sentiment_scanner/app/schemas.py`
- `news_sentiment_scanner/app/api.py`
- `tests/test_api.py`

## Tasks

- [ ] Add `include_chart_context: bool = False` to `SentimentScanRequest`
- [ ] Add optional `chart_timeframe: str | None = None` to request schema if useful
- [ ] Add optional `chart_limit: int | None = None` to request schema if useful
- [ ] Add `TechnicalSignalBreakdownResponse` schema
- [ ] Add `ChartContextResponse` schema with score, label, confidence, provider, is_mock, timeframe, candle_count, data_note, and signals
- [ ] Add `CombinedContextResponse` schema with combined_score, combined_label, combined_confidence, verdict, explanation, news_weight, chart_weight
- [ ] Extend `SentimentScanResponse` with optional `chart_context` and `combined_context`
- [ ] Keep existing `report`, `verdict`, and `from_cache` fields unchanged
- [ ] Update `/v1/sentiment/scan` to call existing `MarketSentimentService` when `include_chart_context=false`
- [ ] Update `/v1/sentiment/scan` to call `MarketContextService` when `include_chart_context=true`
- [ ] Preserve current rate limiting behavior
- [ ] Preserve current mobile client header validation
- [ ] Preserve current structured error handling
- [ ] Ensure response contains mock provider metadata when mock provider is used
- [ ] Ensure combined explanation includes mock-data caveat when applicable
- [ ] Add API test for chart context off backward-compatible response
- [ ] Add API test for chart context on response containing `chart_context`
- [ ] Add API test for chart context on response containing `combined_context`
- [ ] Add API test verifying `chart_context.provider == "mock"`
- [ ] Add API test verifying `chart_context.is_mock is true`
- [ ] Add API test verifying `chart_context.data_note` is present
- [ ] Add API test verifying `combined_context.verdict` is one of approved soft labels
- [ ] Add API test verifying missing/invalid headers still behave as configured
