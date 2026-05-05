# CLAUDE.md

## Project

This project is the **News Sentiment Scanner / Market Sentiment App**.

It currently includes:

- A Python backend for market/news sentiment analysis
- A Discord `/market-sentiment` bot MVP
- A FastAPI API for mobile access
- An Expo React Native iPhone app
- A new Chart Context MVP being added as a second source of market context

The product is **market context only**.

It is not a trading bot, not a broker integration, and not financial advice.

---

## Current Development Goal

Add **Chart Context** as a second source for the Market Sentiment app.

The app/backend should distinguish:

- News Sentiment
- Chart Context
- Combined Market Context

The first implementation uses a **mock chart data provider only** behind a clean provider interface.

Mock chart data must be clearly labeled as mock/development data in both:

- API response
- Mobile UI

---

## Hard Non-Goals

Do not implement any of the following unless explicitly requested later:

- Broker execution
- Buy/sell recommendations
- TradingView integration
- Real market-data providers
- Paid signals
- Subscriptions
- Accounts/login
- Push notifications
- Portfolio tracking
- Historical backtesting
- Threshold tuning to force one specific day to appear bullish or bearish

---

## Product Rules

- Never describe output as a buy/sell signal.
- Never imply profitability.
- Never present sentiment as financial advice.
- Use wording like:
  - market context
  - news sentiment
  - chart context
  - combined market context
  - not financial advice
  - not a buy/sell signal
- Avoid wording like:
  - trade signal
  - buy now
  - sell now
  - guaranteed prediction
  - profitable setup

---

## Chart Context MVP Rules

Use these locked decisions:

- Use `MockMarketDataProvider` only for this milestone.
- Define a `MarketDataProvider` interface so real providers can be added later.
- Default timeframe: `1h`
- Default candle limit: `100`
- Default blend weights:
  - chart: `0.60`
  - news: `0.40`
- Verdict vocabulary:
  - Bullish
  - Bearish
  - Neutral
  - Cautiously Bullish
  - Cautiously Bearish
  - Mixed Bullish
  - Mixed Bearish
  - Mixed / Conflict
  - Low Confidence

### Mock Data Guardrail

Mock chart context must never be presented as live market data.

When using `MockMarketDataProvider`, include metadata such as:

```json
{
  "provider": "mock",
  "is_mock": true,
  "timeframe": "1h",
  "candle_count": 100,
  "data_note": "Mock chart context for development/testing only. Not live market data."
}
````

The mobile UI must display a visible warning when `chart_context.is_mock=true`.

Example text:

> Chart context is using mock development candles. Connect a real market data provider before relying on this reading.

Combined explanations must also mention when chart context is mock/dev data.

---

## Expected Architecture

Add or update these backend areas:

```text
news_sentiment_scanner/
  chart/
    __init__.py
    models.py
    market_data_provider.py
    technical_context.py

  services/
    market_context_service.py

  app/
    api.py
    schemas.py

  config/
    settings.py
```

Add or update these mobile areas:

```text
mobile/src/types/sentiment.ts
mobile/src/api/sentimentClient.ts
mobile/src/screens/HomeScreen.tsx
mobile/src/components/SentimentResultCard.tsx
mobile/src/components/ContextSourceBreakdown.tsx
```

---

## Backend Implementation Expectations

### Chart Models

Create chart data models such as:

- `Candle`
- `TechnicalSignalBreakdown`
- `ChartContextResult`

`ChartContextResult` should include:

- `score`
- `label`
- `confidence`
- `provider`
- `is_mock`
- `timeframe`
- `candle_count`
- `data_note`
- technical signal breakdown fields

### Market Data Provider

Create a provider interface:

```python
class MarketDataProvider(Protocol):
    def get_recent_candles(
        self,
        symbol: str,
        timeframe: str = "1h",
        limit: int = 100,
    ) -> list[Candle]:
        ...
```

Implement only:

- `MockMarketDataProvider`

Do not add Yahoo, yfinance, Polygon, Alpaca, TwelveData, or any other live/external provider yet.

### Technical Analyzer

Implement deterministic chart scoring using simple technical context:

- EMA20
- EMA50
- price above/below EMA20 and EMA50
- EMA20 vs EMA50
- EMA slope
- recent higher highs / higher lows or lower highs / lower lows
- recent momentum
- ATR for normalization if useful

Rules:

- Score range: `-1.0` to `+1.0`
- Confidence range: `0.0` to `1.0`
- Less than 50 candles should return low confidence.
- Keep implementation pure Python unless the repo already uses a numerical dependency.
- Do not overfit thresholds to one chart/day.

### Combined Market Context

Create `MarketContextService`.

It should compose:

- Existing `MarketSentimentService` for news
- New `ChartContextAnalyzer` for chart context

Combined logic:

```python
combined_score = news_weight * news_score + chart_weight * chart_score
```

Defaults:

```python
news_weight = 0.40
chart_weight = 0.60
```

Adjust weights downward when source confidence is low.

If news and chart strongly disagree, use:

```text
Mixed / Conflict
```

If chart is bullish but news is low-confidence/slightly bearish, use:

```text
Cautiously Bullish
```

If chart is bearish but news is low-confidence/slightly bullish, use:

```text
Cautiously Bearish
```

---

## API Expectations

Update:

```text
POST /v1/sentiment/scan
```

Add request field:

```json
{
  "include_chart_context": true
}
```

When `include_chart_context=true`, response should include:

```json
{
  "chart_context": {
    "score": 0.65,
    "label": "bullish",
    "confidence": 0.76,
    "provider": "mock",
    "is_mock": true,
    "timeframe": "1h",
    "candle_count": 100,
    "data_note": "Mock chart context for development/testing only. Not live market data."
  },
  "combined_context": {
    "score": 0.38,
    "label": "bullish",
    "confidence": 0.62,
    "verdict": "Cautiously Bullish",
    "explanation": "News sentiment is low-confidence/slightly bearish. Mock chart context is bullish, so the combined development result is cautiously bullish. Connect live market data before using this as real market context."
  }
}
```

Backward compatibility:

- If `include_chart_context=false`, existing news-only behavior must continue to work.
- Existing Discord behavior must remain intact.

---

## Mobile Expectations

The mobile app should remain simple.

Home screen hierarchy:

1. Title
2. Subtitle
3. Large `Scan Market` button
4. Secondary market chips
5. Result card
6. Disclaimer

When chart context exists, show a source breakdown:

```text
News Sentiment
Chart Context
Combined Market Context
```

If `chart_context.is_mock=true`, show:

```text
Chart context is using mock development candles. Connect a real market data provider before relying on this reading.
```

Always show disclaimer:

```text
Market context only. Not financial advice. Not a buy/sell signal.
```

Do not make the app look like an execution/trading dashboard.

---

## Testing Requirements

Add or update tests for:

- Mock provider returns deterministic candles
- Bullish chart scenario
- Bearish chart scenario
- Neutral/mixed chart scenario
- Insufficient candle data
- Combined logic:

  - chart bullish + news low-confidence bearish = cautiously bullish
  - chart bullish + news strong bearish = mixed/conflict
  - both bullish = bullish
  - both bearish = bearish
  - both low-confidence = low confidence
- API response includes `chart_context` and `combined_context` when enabled
- API response preserves old shape when chart context is disabled
- Mock metadata appears in API response
- Eventual mobile typecheck passes

---

## Validation Commands

Run these before marking the work complete:

```bash
python -m compileall news_sentiment_scanner
pytest -v
```

For API smoke testing:

```bash
uvicorn news_sentiment_scanner.app.api:app --reload
```

Chart context off:

```bash
curl -X POST http://localhost:8000/v1/sentiment/scan \
  -H "Content-Type: application/json" \
  -H "X-App-Client: ios" \
  -H "X-App-Version: 0.1.0" \
  -d '{"symbol":"NQ","detail":true,"include_chart_context":false}'
```

Chart context on:

```bash
curl -X POST http://localhost:8000/v1/sentiment/scan \
  -H "Content-Type: application/json" \
  -H "X-App-Client: ios" \
  -H "X-App-Version: 0.1.0" \
  -d '{"symbol":"NQ","detail":true,"include_chart_context":true}'
```

Expected chart-context response:

- contains `chart_context`
- contains `combined_context`
- `chart_context.provider == "mock"`
- `chart_context.is_mock == true`
- `chart_context.data_note` is present
- `combined_context.verdict` is one of the approved soft labels

Mobile validation:

```bash
cd mobile
npm install
npm run typecheck
npx expo-doctor
npx expo start -c
```

If `npm run typecheck` does not exist, inspect `package.json` and either use the existing TypeScript check command or add a minimal one.

---

## Ralphy PRD Rules

Ralphy executes only checklist items that start with:

```md
- [ ]
```

Use unchecked tasks only for real implementation steps.

Do not use unchecked task syntax for:

- non-goals
- locked decisions
- acceptance criteria
- notes
- warnings
- documentation-only context

Bad:

```md
- [ ] Do not add broker execution
- [ ] Use mock provider only
- [ ] Existing Discord behavior still works
```

Good:

```md
- [ ] Create `news_sentiment_scanner/chart/models.py`
- [ ] Add `Candle` dataclass with OHLCV fields
- [ ] Add unit tests for bullish chart context scoring
```

---

## Coding Style

Backend:

- Python 3.11+
- Type hints
- Dataclasses or Pydantic models where appropriate
- Small functions
- Clear logging
- Explicit error handling
- No hardcoded secrets
- No hidden external network calls in tests

Mobile:

- TypeScript
- Keep UI simple and readable
- Do not add unnecessary dependencies
- Keep API types aligned with backend schemas
- Use `EXPO_PUBLIC_API_BASE_URL` for backend URL
- No secrets in the mobile bundle

---

## Completion Checklist

Before reporting done, confirm:

- Backend compiles
- Backend tests pass
- API smoke test works with chart context off
- API smoke test works with chart context on
- Mock provider is clearly labeled in API response
- Mobile typecheck passes or missing script is documented
- Mobile UI shows News / Chart / Combined breakdown
- Mobile UI shows mock-data warning
- Existing Discord flow still works or any regression is documented
