# PRD-07 — Tests and Validation

## Objective

Run backend and mobile validation after adding chart context.

## Backend Tasks

- [ ] Run `python -m compileall news_sentiment_scanner`
- [ ] Run `pytest -v`
- [ ] Fix any failing chart provider tests
- [ ] Fix any failing chart analyzer tests
- [ ] Fix any failing market context service tests
- [ ] Fix any failing API tests
- [ ] Start API locally with `uvicorn news_sentiment_scanner.app.api:app --reload`
- [ ] Smoke test scan with chart context off
- [ ] Smoke test scan with chart context on
- [ ] Verify chart context on response contains `chart_context`
- [ ] Verify chart context on response contains `combined_context`
- [ ] Verify response includes `provider: mock`
- [ ] Verify response includes `is_mock: true`
- [ ] Verify response includes a clear `data_note`
- [ ] Verify combined explanation includes mock-data caveat
- [ ] Verify existing Discord `/market-sentiment` command still works if Discord is configured

## API Smoke Commands

```bash
curl -X POST http://localhost:8000/v1/sentiment/scan \
  -H "Content-Type: application/json" \
  -H "X-App-Client: ios" \
  -H "X-App-Version: 0.1.0" \
  -d '{"symbol":"NQ","detail":true}'
```

```bash
curl -X POST http://localhost:8000/v1/sentiment/scan \
  -H "Content-Type: application/json" \
  -H "X-App-Client: ios" \
  -H "X-App-Version: 0.1.0" \
  -d '{"symbol":"NQ","detail":true,"include_chart_context":true}'
```

## Mobile Tasks

- [ ] Run `cd mobile && npm install`
- [ ] Run `npm run typecheck` if available
- [ ] Run `npx expo start -c`
- [ ] Run `npx expo-doctor`
- [ ] Launch app on iPhone simulator or device
- [ ] Tap `Scan Market`
- [ ] Verify News / Chart / Combined rows render
- [ ] Verify combined verdict is shown when present
- [ ] Verify mock-data warning is visible
- [ ] Verify disclaimer is visible
- [ ] Verify article links still open externally
- [ ] Verify old news-only response shape does not crash the UI

## Acceptance Criteria

- [ ] All backend tests pass
- [ ] Mobile typecheck passes if configured
- [ ] API response is backward compatible when chart context is off
- [ ] API response includes chart/combined context when chart context is on
- [ ] Mock chart context is never presented as real live chart data
- [ ] Combined market context appears in the app without implying trading advice
