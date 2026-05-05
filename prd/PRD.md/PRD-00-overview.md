# PRD-00 — Chart Context MVP Overview

## Goal

Add chart context as a second source for the Market Sentiment app so the backend and iPhone UI can show:

- News Sentiment
- Chart Context
- Combined Market Context

The first implementation uses a mock chart data provider only. It must be clearly labeled as mock/development chart data in the API response and mobile UI.

## Execution Note for Ralphy

This file is context only.

Do not add executable `- [ ]` tasks in this overview file.

The first executable development tasks begin in:

`PRD-01-chart-models-provider.md`

## Non-Goals

Do not implement any of the following in this milestone:

- Broker execution
- Buy/sell recommendations
- TradingView integration
- Real market-data providers
- Subscriptions
- Accounts/login
- Push notifications
- Portfolio tracking
- Threshold tuning to force one specific day to appear bullish or bearish

## Locked Decisions

- Use `MockMarketDataProvider` only for this milestone.
- Define a `MarketDataProvider` interface so real providers can be added later.
- Use default chart timeframe `1h`.
- Use default candle limit `100`.
- Use default blend weights: chart 60%, news 40%.
- Use soft verdict labels:
  - Bullish
  - Bearish
  - Neutral
  - Cautiously Bullish
  - Cautiously Bearish
  - Mixed Bullish
  - Mixed Bearish
  - Mixed / Conflict
  - Low Confidence
- Clearly label mock chart context as development/test data.

## Acceptance Criteria

The milestone is complete when:

- API can return `chart_context` and `combined_context` when `include_chart_context=true`.
- Existing news-only API behavior still works when `include_chart_context=false`.
- Existing Discord behavior still works.
- Mobile app shows News / Chart / Combined breakdown.
- Mobile app warns when chart data is mock/development data.
- Tests cover bullish, bearish, neutral, insufficient-data, and combined-context cases.
- `python -m compileall news_sentiment_scanner` passes.
- `pytest -v` passes.
- `npm run typecheck` passes in `mobile/` if available.

## Correct PRD Execution Order

Ralphy should execute the PRD files in this order:

1. `PRD-01-chart-models-provider.md`
2. `PRD-02-technical-analyzer.md`
3. `PRD-03-market-context-service.md`
4. `PRD-04-api-schema-endpoint.md`
5. `PRD-05-mobile-types-client.md`
6. `PRD-06-mobile-breakdown-ui.md`
7. `PRD-07-tests-validation.md`

## Important Safety Rule

Mock chart context must never be presented as live market data.

Any API response or mobile UI that uses `MockMarketDataProvider` must show a clear mock/development-data warning.