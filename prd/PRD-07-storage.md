# PRD-07 — SQLite Cache and Event Store

## Objective

Add local SQLite caching and append-only event/report storage for the MVP.

## Acceptance Criteria

- Repeated `/market-sentiment` commands can return from cache.
- Cache uses TTL expiration.
- Cache key normalizes symbol, query, and detail flag.
- Event store can append reports for future audit/backtesting.
- Unit tests cover cache hit, miss, expiry, and key normalization.

## Files

- `news_sentiment_scanner/storage/cache.py`
- `news_sentiment_scanner/storage/event_store.py`
- `tests/test_cache.py`

## Tasks

- [x] Create `data/` directory automatically when needed
- [x] Implement `make_key(symbol: str | None, query: str, detail: bool) -> str`
- [x] Normalize case and whitespace in cache keys
- [x] Implement `SqliteCache` constructor with database path
- [x] Lazily create cache table
- [x] Add cache schema with `key`, `value`, and `expires_at`
- [x] Implement `get(key: str) -> dict | None`
- [x] Return `None` for missing keys
- [x] Return `None` and clean up expired keys
- [x] Implement `set(key: str, value: dict, ttl_seconds: int) -> None`
- [x] Serialize values to JSON
- [x] Implement append-only `event_store.append_report(report)`
- [x] Store report timestamp, symbol, query, score, label, confidence, signal, source count, and model
- [x] Add cache round-trip test
- [x] Add TTL expiry test with monkeypatched time
- [x] Add key normalization test
- [x] Add missing-key test
