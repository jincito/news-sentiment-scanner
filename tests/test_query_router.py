from __future__ import annotations

from news_sentiment_scanner.signals.query_router import (
    SYMBOL_QUERIES,
    normalize_symbol,
    route_query,
    sanitize_query,
)


def test_symbol_queries_include_mvp_markets() -> None:
    assert SYMBOL_QUERIES["NQ"] == "Nasdaq 100 futures market news sentiment"
    assert SYMBOL_QUERIES["ES"] == "S&P 500 futures market news sentiment"
    assert SYMBOL_QUERIES["SPY"] == "SPY ETF S&P 500 market news sentiment"
    assert SYMBOL_QUERIES["QQQ"] == "QQQ Nasdaq 100 ETF market news sentiment"
    assert SYMBOL_QUERIES["GER40"] == "DAX Germany 40 market news sentiment"
    assert SYMBOL_QUERIES["DAX"] == "DAX German stock market news sentiment"
    assert SYMBOL_QUERIES["XAUUSD"] == "gold XAUUSD market news sentiment"
    assert SYMBOL_QUERIES["GC"] == "gold futures market news sentiment"
    assert SYMBOL_QUERIES["CL"] == "crude oil futures market news sentiment"
    assert SYMBOL_QUERIES["BTC"] == "Bitcoin crypto market news sentiment"
    assert SYMBOL_QUERIES["ETH"] == "Ethereum crypto market news sentiment"
    assert SYMBOL_QUERIES["TRUMP"] == "Trump policy tariffs markets news sentiment"


def test_symbol_query_keys_are_normalized() -> None:
    assert all(symbol == symbol.strip().upper() for symbol in SYMBOL_QUERIES)
    assert all(query.strip() for query in SYMBOL_QUERIES.values())


def test_known_symbol_routing() -> None:
    assert route_query("nq", None) == "Nasdaq 100 futures market news sentiment"
    assert route_query("qqq", None) == "QQQ Nasdaq 100 ETF market news sentiment"
    assert route_query("ger40", None) == "DAX Germany 40 market news sentiment"
    assert route_query("dax", None) == "DAX German stock market news sentiment"
    assert route_query("xauusd", None) == "gold XAUUSD market news sentiment"
    assert route_query(" XauUsd ", None) == "gold XAUUSD market news sentiment"
    assert route_query("gc", None) == "gold futures market news sentiment"
    assert route_query(" Gc ", None) == "gold futures market news sentiment"
    assert route_query("cl", None) == "crude oil futures market news sentiment"
    assert route_query(" Cl ", None) == "crude oil futures market news sentiment"
    assert route_query("btc", None) == "Bitcoin crypto market news sentiment"
    assert route_query(" Btc ", None) == "Bitcoin crypto market news sentiment"
    assert route_query("eth", None) == "Ethereum crypto market news sentiment"
    assert route_query(" Eth ", None) == "Ethereum crypto market news sentiment"
    assert route_query("trump", None) == "Trump policy tariffs markets news sentiment"
    assert route_query(" Trump ", None) == "Trump policy tariffs markets news sentiment"


def test_unknown_symbol_fallback() -> None:
    assert route_query("ABC", None) == "ABC market news sentiment"


def test_query_only_routing_sanitizes_mentions_and_controls() -> None:
    assert sanitize_query("Fed <@123> rates\x00 @everyone") == "Fed rates"
    assert route_query(None, "Fed rates") == "Fed rates"


def test_symbol_plus_query_combines_inputs() -> None:
    assert route_query("GER40", "ECB inflation").endswith("ECB inflation")


def test_empty_inputs_default_to_spy() -> None:
    assert route_query(None, "   ") == "SPY ETF S&P 500 market news sentiment"


def test_normalize_symbol() -> None:
    assert normalize_symbol(" xauusd ") == "XAUUSD"
    assert normalize_symbol("nq") == "NQ"
    assert normalize_symbol("GER40") == "GER40"
    assert normalize_symbol("ger 40") == "GER40"
    assert normalize_symbol("\tBtc\n") == "BTC"
    assert normalize_symbol(None) is None
    assert normalize_symbol("") is None
    assert normalize_symbol("   ") is None
