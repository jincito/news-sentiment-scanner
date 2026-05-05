"""Map symbols and user text to news search queries."""

from __future__ import annotations

import re
import unicodedata

SYMBOL_QUERIES: dict[str, str] = {
    "NQ": "Nasdaq 100 futures market news sentiment",
    "ES": "S&P 500 futures market news sentiment",
    "SPY": "SPY ETF S&P 500 market news sentiment",
    "QQQ": "QQQ Nasdaq 100 ETF market news sentiment",
    "GER40": "DAX Germany 40 market news sentiment",
    "DAX": "DAX German stock market news sentiment",
    "XAUUSD": "gold XAUUSD market news sentiment",
    "GC": "gold futures market news sentiment",
    "CL": "crude oil futures market news sentiment",
    "BTC": "Bitcoin crypto market news sentiment",
    "ETH": "Ethereum crypto market news sentiment",
    "TRUMP": "Trump policy tariffs markets news sentiment",
}
MENTION_RE = re.compile(
    r"<[@#][!&]?\d+>"
    r"|</[\w-]+:\d+>"
    r"|<a?:[\w-]+:\d+>"
    r"|@(everyone|here)"
)
SPACE_RE = re.compile(r"\s+")
MAX_USER_QUERY_LENGTH = 200


def _strip_control_chars(text: str) -> str:
    """Replace Unicode control/format characters with a space."""
    return "".join(
        " " if unicodedata.category(ch) in {"Cc", "Cf"} else ch for ch in text
    )


def normalize_symbol(symbol: str | None) -> str | None:
    """Normalize a Discord symbol option."""
    if symbol is None:
        return None
    cleaned = SPACE_RE.sub("", symbol).upper()
    return cleaned or None


def sanitize_query(query: str | None, max_length: int = 200) -> str | None:
    """Remove Discord mentions/control characters and cap user text."""
    if query is None:
        return None
    cleaned = MENTION_RE.sub("", query)
    cleaned = _strip_control_chars(cleaned)
    cleaned = SPACE_RE.sub(" ", cleaned).strip()
    if not cleaned:
        return None
    effective_length = min(max_length, MAX_USER_QUERY_LENGTH)
    return cleaned[:effective_length].strip()


def route_query(
    symbol: str | None,
    query: str | None,
    *,
    max_query_length: int = MAX_USER_QUERY_LENGTH,
) -> str:
    """Return the final news query for a symbol or explicit free-text query."""
    normalized_symbol = normalize_symbol(symbol)
    sanitized_query = sanitize_query(query, max_query_length)

    if not normalized_symbol and not sanitized_query:
        raise ValueError("route_query requires a non-empty symbol or query")

    if sanitized_query:
        return sanitized_query

    if normalized_symbol:
        base = SYMBOL_QUERIES.get(normalized_symbol, f"{normalized_symbol} market news sentiment")
        return base

    raise ValueError("route_query requires a non-empty symbol or query")


def zero_result_fallback_queries(
    symbol: str | None,
    query: str | None,
    initial_query: str,
    *,
    max_query_length: int = MAX_USER_QUERY_LENGTH,
) -> tuple[str, ...]:
    """Return broader retry queries when the first news search has no articles."""
    normalized_symbol = normalize_symbol(symbol)
    sanitized_query = sanitize_query(query, max_query_length)
    candidates: list[str] = []

    if normalized_symbol:
        candidates.append(
            SYMBOL_QUERIES.get(
                normalized_symbol,
                f"{normalized_symbol} market news sentiment",
            )
        )

    if sanitized_query:
        candidates.append(f"{sanitized_query} market news")

    deduped: list[str] = []
    seen = {SPACE_RE.sub(" ", initial_query).strip().casefold()}
    for candidate in candidates:
        cleaned = SPACE_RE.sub(" ", candidate).strip()
        normalized = cleaned.casefold()
        if cleaned and normalized not in seen:
            deduped.append(cleaned)
            seen.add(normalized)
    return tuple(deduped)
