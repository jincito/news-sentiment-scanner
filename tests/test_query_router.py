from __future__ import annotations

import pytest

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
    assert route_query("es", None) == "S&P 500 futures market news sentiment"
    assert route_query(" Es ", None) == "S&P 500 futures market news sentiment"
    assert route_query("spy", None) == "SPY ETF S&P 500 market news sentiment"
    assert route_query(" Spy ", None) == "SPY ETF S&P 500 market news sentiment"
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


def test_every_known_symbol_routes_case_insensitively() -> None:
    for symbol, expected in SYMBOL_QUERIES.items():
        assert route_query(symbol, None) == expected
        assert route_query(symbol.lower(), None) == expected
        assert route_query(f"  {symbol.lower()}  ", None) == expected


def test_known_symbol_routing_ignores_empty_query() -> None:
    assert route_query("NQ", "") == "Nasdaq 100 futures market news sentiment"
    assert route_query("NQ", "   ") == "Nasdaq 100 futures market news sentiment"
    assert route_query("NQ", "\x00\x01") == "Nasdaq 100 futures market news sentiment"


def test_unknown_symbol_fallback() -> None:
    assert route_query("ABC", None) == "ABC market news sentiment"
    assert route_query("abc", None) == "ABC market news sentiment"
    assert route_query(" tsla ", None) == "TSLA market news sentiment"
    assert "ABC" not in SYMBOL_QUERIES


def test_unknown_symbol_fallback_combines_with_query() -> None:
    assert route_query("TSLA", "earnings") == "TSLA market news sentiment earnings"


def test_unknown_symbol_fallback_ignores_blank_and_sanitized_queries() -> None:
    assert route_query("TSLA", "") == "TSLA market news sentiment"
    assert route_query("TSLA", "   ") == "TSLA market news sentiment"
    assert route_query("TSLA", "\x00\x1f\x7f") == "TSLA market news sentiment"
    assert route_query("TSLA", "<@123> @everyone") == "TSLA market news sentiment"


def test_unknown_symbol_fallback_normalizes_whitespace_in_symbol() -> None:
    assert route_query("ts la", None) == "TSLA market news sentiment"
    assert route_query("\tnvda\n", None) == "NVDA market news sentiment"


def test_unknown_symbol_fallback_strips_mentions_in_combined_query() -> None:
    assert route_query("TSLA", "<@1> earnings beat") == (
        "TSLA market news sentiment earnings beat"
    )


def test_unknown_symbol_fallback_respects_query_cap() -> None:
    long_query = "x" * 500
    result = route_query("TSLA", long_query)
    assert result == "TSLA market news sentiment " + "x" * 200


def test_query_only_routing_sanitizes_mentions_and_controls() -> None:
    assert sanitize_query("Fed <@123> rates\x00 @everyone") == "Fed rates"
    assert route_query(None, "Fed rates") == "Fed rates"


def test_query_only_routing_returns_plain_text() -> None:
    assert route_query(None, "ECB rate decision") == "ECB rate decision"
    assert route_query("", "ECB rate decision") == "ECB rate decision"


def test_query_only_routing_collapses_whitespace() -> None:
    assert route_query(None, "  Fed\tminutes\nrelease  ") == "Fed minutes release"


def test_query_only_routing_strips_all_mention_kinds() -> None:
    assert route_query(None, "<@1> <@!2> <#3> <@&4> </c:5> <:e:6> <a:e:7> tariffs @everyone @here") == "tariffs"


def test_query_only_routing_caps_length() -> None:
    assert route_query(None, "y" * 500) == "y" * 200


def test_query_only_routing_blank_raises_value_error() -> None:
    for query in ("", None, "<@123> @everyone", "\x00\x1f\x7f"):
        with pytest.raises(ValueError):
            route_query(None, query)


def test_query_only_routing_does_not_prepend_symbol_text() -> None:
    result = route_query(None, "oil supply shock")
    assert result == "oil supply shock"
    for symbol_query in SYMBOL_QUERIES.values():
        assert symbol_query not in result


def test_symbol_plus_query_combines_inputs() -> None:
    assert route_query("GER40", "ECB inflation").endswith("ECB inflation")


def test_symbol_plus_query_appends_query_to_known_base() -> None:
    assert route_query("NQ", "FOMC minutes") == (
        "Nasdaq 100 futures market news sentiment FOMC minutes"
    )
    assert route_query("ES", "earnings beat") == (
        "S&P 500 futures market news sentiment earnings beat"
    )
    assert route_query("BTC", "ETF flows") == (
        "Bitcoin crypto market news sentiment ETF flows"
    )


def test_symbol_plus_query_normalizes_symbol_case_and_whitespace() -> None:
    assert route_query(" nq ", "rate cut") == (
        "Nasdaq 100 futures market news sentiment rate cut"
    )
    assert route_query("\txauUsd\n", "central bank buying") == (
        "gold XAUUSD market news sentiment central bank buying"
    )


def test_symbol_plus_query_collapses_query_whitespace() -> None:
    assert route_query("CL", "  OPEC\tcuts\nsupply  ") == (
        "crude oil futures market news sentiment OPEC cuts supply"
    )


def test_symbol_plus_query_caps_combined_query_length() -> None:
    long_query = "x" * 500
    result = route_query("ES", long_query)
    assert result == "S&P 500 futures market news sentiment " + "x" * 200


def test_symbol_plus_query_for_every_known_symbol() -> None:
    for symbol, base in SYMBOL_QUERIES.items():
        assert route_query(symbol, "headline") == f"{base} headline"


def test_symbol_plus_query_strips_mentions_and_keeps_remainder() -> None:
    assert route_query("DAX", "<@1> ECB <#2> hike @here") == (
        "DAX German stock market news sentiment ECB hike"
    )


def test_symbol_plus_query_falls_back_to_base_when_query_fully_sanitized() -> None:
    assert route_query("BTC", "<@123> @everyone") == (
        "Bitcoin crypto market news sentiment"
    )
    assert route_query("ETH", "\x00\x1f\x7f") == (
        "Ethereum crypto market news sentiment"
    )


def test_symbol_plus_query_no_extra_whitespace_between_base_and_query() -> None:
    result = route_query("SPY", "tariffs")
    assert "  " not in result
    assert result == "SPY ETF S&P 500 market news sentiment tariffs"


def test_symbol_plus_query_preserves_base_before_query_order() -> None:
    result = route_query("NQ", "FOMC minutes")
    base = SYMBOL_QUERIES["NQ"]
    assert result.startswith(base)
    assert result.endswith("FOMC minutes")
    assert result.index(base) < result.index("FOMC minutes")


def test_symbol_plus_query_strips_slash_command_mentions() -> None:
    assert route_query("SPY", "run </market-sentiment:123> now") == (
        "SPY ETF S&P 500 market news sentiment run now"
    )


def test_symbol_plus_query_strips_custom_emojis() -> None:
    assert route_query("BTC", "Fed <:pepe:123456789> rates") == (
        "Bitcoin crypto market news sentiment Fed rates"
    )
    assert route_query("ETH", "hype <a:dance:987654> incoming") == (
        "Ethereum crypto market news sentiment hype incoming"
    )


def test_symbol_plus_query_strips_unicode_format_chars() -> None:
    assert route_query("GER40", "ECB​rate﻿hike") == (
        "DAX Germany 40 market news sentiment ECB rate hike"
    )


def test_symbol_plus_query_unknown_symbol_with_mentions_in_query() -> None:
    assert route_query("nvda", "<@1> earnings </help:2> beat @here") == (
        "NVDA market news sentiment earnings beat"
    )


def test_empty_inputs_raise_value_error() -> None:
    with pytest.raises(ValueError):
        route_query(None, None)
    with pytest.raises(ValueError):
        route_query("", "")
    with pytest.raises(ValueError):
        route_query("   ", "   ")
    with pytest.raises(ValueError):
        route_query(None, "   ")
    with pytest.raises(ValueError):
        route_query("\t\n", "\x00\x1f\x7f")
    with pytest.raises(ValueError):
        route_query(None, "@everyone")


def test_sanitize_query_handles_none_and_empty() -> None:
    assert sanitize_query(None) is None
    assert sanitize_query("") is None
    assert sanitize_query("   ") is None
    assert sanitize_query("\x00\x01\x7f") is None


def test_sanitize_query_strips_mentions() -> None:
    assert sanitize_query("hello <@123456> world") == "hello world"
    assert sanitize_query("<@!42> ping <#999> <@&7>") == "ping"
    assert sanitize_query("hi @everyone and @here") == "hi and"


def test_sanitize_query_strips_slash_command_mentions() -> None:
    assert sanitize_query("run </market-sentiment:123456> now") == "run now"
    assert sanitize_query("</help:1>") is None


def test_sanitize_query_strips_custom_emojis() -> None:
    assert sanitize_query("Fed <:pepe:123456789> rates") == "Fed rates"
    assert sanitize_query("hype <a:dance:987654> incoming") == "hype incoming"
    assert sanitize_query("<:a:1><a:b:2>") is None


def test_route_query_strips_mentions_in_combined_input() -> None:
    assert route_query("ES", "<@123> hawkish @everyone") == (
        "S&P 500 futures market news sentiment hawkish"
    )


def test_sanitize_query_collapses_whitespace_and_controls() -> None:
    assert sanitize_query("a\tb\nc  d") == "a b c d"
    assert sanitize_query("Fed\x00rates\x1fnow") == "Fed rates now"


def test_sanitize_query_strips_c1_controls() -> None:
    assert sanitize_query("Fed\x85rates\x9fnow") == "Fed rates now"
    assert sanitize_query("\x80\x9f") is None


def test_sanitize_query_strips_unicode_format_chars() -> None:
    # Zero-width space, ZWNJ, ZWJ, BOM, LRM/RLM, BiDi override
    assert sanitize_query("Fed​rates") == "Fed rates"
    assert sanitize_query("﻿Fed rates‮") == "Fed rates"
    assert sanitize_query("a‌b‍c‎d") == "a b c d"
    assert sanitize_query("​‌﻿") is None


def test_sanitize_query_caps_length() -> None:
    long = "x" * 500
    result = sanitize_query(long)
    assert result is not None
    assert len(result) == 200
    assert sanitize_query(long, max_length=10) == "x" * 10


def test_sanitize_query_default_cap_is_200_chars() -> None:
    assert sanitize_query("x" * 200) == "x" * 200
    assert sanitize_query("x" * 201) == "x" * 200
    assert sanitize_query("x" * 1000) == "x" * 200


def test_sanitize_query_custom_max_length_strips_trailing_space() -> None:
    assert sanitize_query("hello world", max_length=6) == "hello"


def test_normalize_symbol() -> None:
    assert normalize_symbol(" xauusd ") == "XAUUSD"
    assert normalize_symbol("nq") == "NQ"
    assert normalize_symbol("GER40") == "GER40"
    assert normalize_symbol("ger 40") == "GER40"
    assert normalize_symbol("\tBtc\n") == "BTC"
    assert normalize_symbol(None) is None
    assert normalize_symbol("") is None
    assert normalize_symbol("   ") is None
