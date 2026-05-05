# PRD-06 — Mobile Source Breakdown UI

## Objective

Display News / Chart / Combined context clearly in the iPhone result card, including a warning when chart data is mock/development data.

## Mobile File Targets

- `mobile/src/components/ContextSourceBreakdown.tsx`
- `mobile/src/components/SentimentResultCard.tsx`
- `mobile/src/components/Disclaimer.tsx` if present

## Tasks

- [ ] Create `ContextSourceBreakdown.tsx`
- [ ] Render a `News` row with label, score, and confidence
- [ ] Render a `Chart` row with label, score, and confidence when chart context exists
- [ ] Render a `Combined` row with verdict, score, and confidence when combined context exists
- [ ] Add compact confidence bar or text percentage for each row
- [ ] Add small provider text for chart context
- [ ] Add visible mock-data warning when `chart_context.is_mock === true`
- [ ] Use copy: `Chart context is using mock development candles. Connect a real market data provider before relying on this reading.`
- [ ] Update `SentimentResultCard` to render `ContextSourceBreakdown` above existing metrics
- [ ] Update result card title/verdict to use combined verdict when available
- [ ] Keep existing score, confidence, source count, signal, and generated time visible
- [ ] Add disclaimer line: `Chart context reflects technical price action. News sentiment reflects recent headlines. This is market context only, not financial advice.`
- [ ] Do not make the UI look like a trading dashboard
- [ ] Ensure layout remains readable on small iPhones
- [ ] Ensure article source list still renders below the breakdown
- [ ] Ensure old news-only responses render without errors
