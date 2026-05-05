from __future__ import annotations

import socket
import sys
from types import SimpleNamespace
from typing import Any

import pytest

from news_sentiment_scanner.ingestion import article_scraper, google_news


def test_unmocked_feedparser_network_access_is_blocked(
    monkeypatch: pytest.MonkeyPatch,
    network_access_blocked_error: type[BaseException],
) -> None:
    def fake_parse(_url: str) -> SimpleNamespace:
        socket.create_connection(("news.google.com", 443), timeout=1)
        return SimpleNamespace(entries=[])

    monkeypatch.setattr(google_news, "feedparser", SimpleNamespace(parse=fake_parse))

    with pytest.raises(network_access_blocked_error):
        google_news.fetch_google_news("SPY")


def test_unmocked_article_scraper_network_access_is_blocked(
    monkeypatch: pytest.MonkeyPatch,
    network_access_blocked_error: type[BaseException],
) -> None:
    def fake_get(_url: str, **_kwargs: Any) -> object:
        socket.create_connection(("example.com", 443), timeout=1)
        return object()

    monkeypatch.setitem(sys.modules, "requests", SimpleNamespace(get=fake_get))

    with pytest.raises(network_access_blocked_error):
        article_scraper.scrape_article_text("https://example.com/story")
