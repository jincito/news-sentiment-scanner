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
DEFAULT_SYMBOL = "SPY"

MENTION_RE = re.compile(
    r"<[@#][!&]?\d+>"
    r"|</[\w-]+:\d+>"
    r"|<a?:[\w-]+:\d+>"
    r"|@(everyone|here)"
)
SPACE_RE = re.compile(r"\s+")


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
    return cleaned[:max_length].strip()


def route_query(symbol: str | None, query: str | None) -> str:
    """Return the final news query for a symbol, free-text query, or both."""
    normalized_symbol = normalize_symbol(symbol)
    sanitized_query = sanitize_query(query)

    if not normalized_symbol and not sanitized_query:
        normalized_symbol = DEFAULT_SYMBOL

    if normalized_symbol:
        base = SYMBOL_QUERIES.get(normalized_symbol, f"{normalized_symbol} market news sentiment")
        return f"{base} {sanitized_query}".strip() if sanitized_query else base

    if sanitized_query is None:
        return SYMBOL_QUERIES[DEFAULT_SYMBOL]
    return sanitized_query
