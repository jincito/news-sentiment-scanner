# PRD-05 — Mobile Types and API Client Update

## Objective

Update the Expo app types and API client to request and receive chart context.

## Mobile File Targets

- `mobile/src/types/sentiment.ts`
- `mobile/src/api/sentimentClient.ts`
- `mobile/src/screens/HomeScreen.tsx`

## Tasks

- [ ] Add `TechnicalSignalBreakdown` TypeScript type
- [ ] Add `ChartContext` TypeScript type
- [ ] Add `CombinedContext` TypeScript type
- [ ] Add optional `chart_context?: ChartContext` to `SentimentScanResponse`
- [ ] Add optional `combined_context?: CombinedContext` to `SentimentScanResponse`
- [ ] Add `include_chart_context?: boolean` to scan request type
- [ ] Add optional `chart_timeframe?: string` to scan request type if backend supports it
- [ ] Add optional `chart_limit?: number` to scan request type if backend supports it
- [ ] Update API client to send `include_chart_context` when provided
- [ ] Keep API timeout behavior unchanged
- [ ] Keep client metadata headers unchanged
- [ ] Update `HomeScreen` to pass `include_chart_context: true` by default
- [ ] Keep default scan request symbol null and query `US stock market news sentiment today`
- [ ] Choose displayed verdict from `combined_context.verdict` when present
- [ ] Fall back to existing `verdict` when `combined_context` is absent
- [ ] Ensure existing app behavior still works if backend returns old response shape
