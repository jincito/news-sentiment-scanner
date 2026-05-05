# PRD-02 — Technical Chart Context Analyzer

## Objective

Implement deterministic technical chart scoring from OHLC candles using pure Python.

## Backend File Targets

- `news_sentiment_scanner/chart/technical_context.py`
- `tests/test_chart_technical_context.py`

## Tasks

- [ ] Create `ChartContextAnalyzer` class
- [ ] Add `analyze(candles: list[Candle], symbol: str | None = None, timeframe: str = "1h") -> ChartContextResult`
- [ ] Implement pure-Python EMA calculation helper
- [ ] Implement EMA20 calculation
- [ ] Implement EMA50 calculation
- [ ] Score price above or below EMA20
- [ ] Score price above or below EMA50
- [ ] Score EMA20 above or below EMA50
- [ ] Implement ATR14 helper for internal normalization
- [ ] Implement EMA slope over last 10 candles normalized by ATR
- [ ] Implement momentum score using close[-1] versus close[-10]
- [ ] Implement simple higher-high/higher-low and lower-high/lower-low check over recent candles
- [ ] Add signal contribution weights that produce score from -1.0 to +1.0
- [ ] Clamp chart score to -1.0 through +1.0
- [ ] Convert score to chart label using existing label helper where possible
- [ ] Add soft low-confidence handling for insufficient data
- [ ] If fewer than 50 candles are supplied, return Low Confidence with confidence below 0.4
- [ ] Calculate confidence based on agreement among technical signal contributions
- [ ] Include `TechnicalSignalBreakdown` in `ChartContextResult`
- [ ] Ensure result includes provider metadata passed in or defaulted by caller
- [ ] Add bullish scenario test using mock bullish candles
- [ ] Add bearish scenario test using mock bearish candles
- [ ] Add neutral/mixed scenario test using sideways candles
- [ ] Add insufficient-data test with fewer than 50 candles
- [ ] Add tests proving score remains in -1.0 to +1.0 range
- [ ] Add tests proving confidence remains in 0.0 to 1.0 range
