# PRD-03 — Combined Market Context Service

## Objective

Create a service that composes existing news sentiment with new chart context and returns a combined market-context result.

## Backend File Targets

- `news_sentiment_scanner/services/market_context_service.py`
- `news_sentiment_scanner/services/__init__.py`
- `tests/test_market_context_service.py`

## Tasks

- [ ] Create `MarketContextService`
- [ ] Inject or instantiate existing `MarketSentimentService`
- [ ] Inject or instantiate `ChartContextAnalyzer`
- [ ] Inject or instantiate `MockMarketDataProvider` based on `CHART_DATA_PROVIDER=mock`
- [ ] Add scan method accepting symbol, query, detail, include_chart_context, timeframe, and limit
- [ ] Reuse existing `MarketSentimentService` for news leg
- [ ] Fetch chart candles through `MarketDataProvider`
- [ ] Analyze chart candles with `ChartContextAnalyzer`
- [ ] Add combined-context dataclass or response object if needed
- [ ] Implement blend formula with default news weight 0.40 and chart weight 0.60
- [ ] Reduce news weight when news confidence is below low-confidence threshold
- [ ] Reduce chart weight when chart confidence is below low-confidence threshold
- [ ] Detect strong disagreement between news and chart scores
- [ ] Return `Low Confidence` when both sources are low confidence
- [ ] Return `Mixed / Conflict` when news and chart strongly disagree
- [ ] Return `Bullish` when both sources materially support bullish context
- [ ] Return `Bearish` when both sources materially support bearish context
- [ ] Return `Cautiously Bullish` when combined score is bullish but source agreement is not strong
- [ ] Return `Cautiously Bearish` when combined score is bearish but source agreement is not strong
- [ ] Return `Mixed Bullish` when chart is mildly bullish and news is weak/slightly negative
- [ ] Return `Mixed Bearish` when chart is mildly bearish and news is weak/slightly positive
- [ ] Return `Neutral` for non-directional combined context
- [ ] Include mock-data caveat in explanation when chart provider is mock
- [ ] Extend cache key to include include_chart_context and timeframe
- [ ] Reuse existing SQLite cache rather than creating a separate cache
- [ ] Ensure news-only scan path remains available for backward compatibility
- [ ] Export new service from `services/__init__.py`
- [ ] Test chart bullish + news low-confidence bearish returns Cautiously Bullish or Mixed Bullish per implemented thresholds
- [ ] Test chart bullish + news strongly bearish returns Mixed / Conflict
- [ ] Test both bullish returns Bullish
- [ ] Test both bearish returns Bearish
- [ ] Test both low-confidence returns Low Confidence
- [ ] Test mock-data caveat appears in explanation when provider is mock
