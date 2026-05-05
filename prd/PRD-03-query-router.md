# PRD-03 — Symbol Query Router

## Objective

Create a symbol-to-query router that maps common trading symbols and market themes to recent-news sentiment queries.

## Acceptance Criteria

- Known symbols map to strong default market sentiment queries.
- Unknown symbols fall back to a generic market news query.
- User-provided query can be used directly.
- Symbol and query can be combined intelligently.
- Empty symbol and empty query raises `ValueError`.
- Unit tests cover known symbols, unknown symbols, combined inputs, and error handling.

## Files

- `news_sentiment_scanner/signals/query_router.py`
- `tests/test_query_router.py`

## Tasks

- [x] Create `SYMBOL_QUERIES` dictionary
- [x] Add default query for `NQ`
- [x] Add default query for `ES`
- [x] Add default query for `SPY`
- [x] Add default query for `QQQ`
- [x] Add default query for `GER40`
- [x] Add default query for `DAX`
- [x] Add default query for `XAUUSD`
- [x] Add default query for `GC`
- [x] Add default query for `CL`
- [x] Add default query for `BTC`
- [x] Add default query for `ETH`
- [x] Add default query for `TRUMP`
- [x] Implement `normalize_symbol(symbol: str | None) -> str | None`
- [x] Implement `sanitize_query(query: str | None) -> str | None`
- [x] Cap sanitized query text at 200 characters
- [x] Strip control characters from queries
- [x] Strip Discord mentions from queries
- [x] Implement `route_query(symbol: str | None, query: str | None) -> str`
- [x] Add fallback query `"{symbol} market news sentiment"` for unknown symbols
- [x] Add tests for known symbol routing
- [x] Add tests for unknown symbol fallback
- [x] Add tests for query-only routing
- [x] Add tests for symbol-plus-query combination
- [x] Add test that both empty inputs raise `ValueError`
