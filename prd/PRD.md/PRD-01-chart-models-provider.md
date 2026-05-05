# PRD-01 — Chart Models and Mock Provider

## Objective

Create the chart package foundation with candle models, technical-context response models, provider interface, and deterministic mock candles.

## Backend File Targets

- `news_sentiment_scanner/chart/__init__.py`
- `news_sentiment_scanner/chart/models.py`
- `news_sentiment_scanner/chart/market_data_provider.py`
- `news_sentiment_scanner/config/settings.py`
- `tests/test_chart_market_data_provider.py`

## Tasks

- [ ] Create `news_sentiment_scanner/chart/` package with `__init__.py`
- [ ] Add `Candle` dataclass with `time`, `open`, `high`, `low`, `close`, and optional `volume`
- [ ] Add `TechnicalSignalBreakdown` dataclass for EMA, slope, momentum, HH/HL, and confidence components
- [ ] Add `ChartContextResult` dataclass with score, label, confidence, timeframe, candle_count, provider, is_mock, data_note, and signal breakdown
- [ ] Define `MarketDataProvider` protocol with `get_recent_candles(symbol: str, timeframe: str, limit: int) -> list[Candle]`
- [ ] Implement `MockMarketDataProvider`
- [ ] Add deterministic bullish candle generator
- [ ] Add deterministic bearish candle generator
- [ ] Add deterministic sideways/neutral candle generator
- [ ] Add deterministic insufficient-data candle generator
- [ ] Map MVP symbols `NQ`, `ES`, `SPY`, and `QQQ` to mock regimes
- [ ] Add fallback mock regime for unknown symbols
- [ ] Ensure mock candles are deterministic and do not use random values unless seeded internally
- [ ] Add `CHART_DATA_PROVIDER=mock` setting
- [ ] Add `CHART_CONTEXT_DEFAULT_TIMEFRAME=1h` setting
- [ ] Add `CHART_CONTEXT_DEFAULT_LIMIT=100` setting
- [ ] Add `CHART_NEWS_WEIGHT=0.40` setting
- [ ] Add `CHART_CHART_WEIGHT=0.60` setting
- [ ] Add `CHART_LOW_CONFIDENCE_THRESHOLD=0.4` setting
- [ ] Add tests verifying mock provider returns requested candle count for bullish, bearish, sideways, and fallback symbols
- [ ] Add tests verifying mock provider can return insufficient candle data for the insufficient scenario
- [ ] Add tests verifying `provider == "mock"`, `is_mock is True`, and `data_note` is present
