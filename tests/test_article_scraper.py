from __future__ import annotations

import sys
from types import SimpleNamespace
from typing import Any

from news_sentiment_scanner.ingestion import article_scraper


class FakeResponse:
    def __init__(
        self,
        body: bytes | str = b"",
        *,
        headers: dict[str, str] | None = None,
        status_error: Exception | None = None,
    ) -> None:
        self.body = body
        self.headers = headers or {"Content-Type": "text/html; charset=utf-8"}
        self.status_error = status_error
        self.encoding = "utf-8"
        self.apparent_encoding = "utf-8"
        self.closed = False

    def raise_for_status(self) -> None:
        if self.status_error is not None:
            raise self.status_error

    def iter_content(self, chunk_size: int) -> list[bytes | str]:
        assert chunk_size > 0
        return [self.body]

    def close(self) -> None:
        self.closed = True


class CloseErrorResponse(FakeResponse):
    def close(self) -> None:
        self.closed = True
        raise RuntimeError("close failed")


def install_fake_requests(
    monkeypatch: Any,
    response: FakeResponse,
    captured: dict[str, object] | None = None,
) -> None:
    def fake_get(url: str, **kwargs: object) -> FakeResponse:
        if captured is not None:
            captured["url"] = url
            captured["kwargs"] = kwargs
        return response

    monkeypatch.setitem(sys.modules, "requests", SimpleNamespace(get=fake_get))


def test_scrape_article_text_extracts_paragraphs(monkeypatch: Any) -> None:
    response = FakeResponse(
        """
        <html>
          <body>
            <header><p>Navigation copy</p></header>
            <article>
              <script>ignored()</script>
              <p> Stocks rally after earnings. </p>
              <p>  Risk appetite     improves. </p>
            </article>
          </body>
        </html>
        """
    )
    captured: dict[str, object] = {}
    install_fake_requests(monkeypatch, response, captured)

    text = article_scraper.scrape_article_text(" https://example.com/story ")

    assert text == "Stocks rally after earnings. Risk appetite improves."
    assert captured["url"] == "https://example.com/story"
    assert captured["kwargs"] == {
        "headers": {"User-Agent": article_scraper.USER_AGENT},
        "stream": True,
        "timeout": article_scraper.DEFAULT_TIMEOUT_SECONDS,
    }
    assert response.closed is True


def test_scrape_article_text_rejects_non_http_url(monkeypatch: Any) -> None:
    def fake_get(_url: str, **_kwargs: object) -> FakeResponse:
        raise AssertionError("requests.get should not be called")

    monkeypatch.setitem(sys.modules, "requests", SimpleNamespace(get=fake_get))

    assert article_scraper.scrape_article_text("file:///tmp/story.html") is None
    assert article_scraper.scrape_article_text("https:///missing-host") is None


def test_scrape_article_text_returns_none_for_malformed_url(monkeypatch: Any) -> None:
    def fake_get(_url: str, **_kwargs: object) -> FakeResponse:
        raise AssertionError("requests.get should not be called")

    monkeypatch.setitem(sys.modules, "requests", SimpleNamespace(get=fake_get))

    assert article_scraper.scrape_article_text("https://[invalid-host") is None


def test_scrape_article_text_returns_none_for_non_string_url(monkeypatch: Any) -> None:
    def fake_get(_url: str, **_kwargs: object) -> FakeResponse:
        raise AssertionError("requests.get should not be called")

    monkeypatch.setitem(sys.modules, "requests", SimpleNamespace(get=fake_get))

    assert article_scraper.scrape_article_text(None) is None  # type: ignore[arg-type]


def test_scrape_article_text_returns_none_for_non_html_response(monkeypatch: Any) -> None:
    response = FakeResponse(
        b'{"title": "not html"}',
        headers={"content-type": "application/json"},
    )
    install_fake_requests(monkeypatch, response)

    assert article_scraper.scrape_article_text("https://example.com/api") is None
    assert response.closed is True


def test_scrape_article_text_returns_none_when_close_fails_after_error(monkeypatch: Any) -> None:
    response = CloseErrorResponse(status_error=RuntimeError("bad status"))
    install_fake_requests(monkeypatch, response)

    assert article_scraper.scrape_article_text("https://example.com/error") is None
    assert response.closed is True


def test_scrape_article_text_returns_none_for_oversized_response(monkeypatch: Any) -> None:
    response = FakeResponse(
        b"<p>too large</p>",
        headers={
            "content-type": "text/html",
            "content-length": str(article_scraper.MAX_RESPONSE_BYTES + 1),
        },
    )
    install_fake_requests(monkeypatch, response)

    assert article_scraper.scrape_article_text("https://example.com/huge") is None
    assert response.closed is True


def test_scrape_article_text_caps_extracted_text(monkeypatch: Any) -> None:
    body = f"<p>{'a' * (article_scraper.MAX_ARTICLE_CHARS + 50)}</p>"
    install_fake_requests(monkeypatch, FakeResponse(body))

    text = article_scraper.scrape_article_text("https://example.com/long")

    assert text == "a" * article_scraper.MAX_ARTICLE_CHARS


def test_scrape_article_text_returns_none_on_request_error(monkeypatch: Any) -> None:
    def fake_get(_url: str, **_kwargs: object) -> FakeResponse:
        raise RuntimeError("network failed")

    monkeypatch.setitem(sys.modules, "requests", SimpleNamespace(get=fake_get))

    assert article_scraper.scrape_article_text("https://example.com/story") is None


def test_scrape_article_text_returns_none_on_request_timeout(monkeypatch: Any) -> None:
    class TimeoutError(Exception):
        pass

    def fake_get(_url: str, **kwargs: object) -> FakeResponse:
        assert kwargs["timeout"] == article_scraper.DEFAULT_TIMEOUT_SECONDS
        raise TimeoutError("request timed out")

    monkeypatch.setitem(sys.modules, "requests", SimpleNamespace(get=fake_get))

    assert article_scraper.scrape_article_text("https://example.com/slow") is None


def test_scrape_article_text_returns_none_when_no_paragraphs(monkeypatch: Any) -> None:
    install_fake_requests(monkeypatch, FakeResponse("<html><body><h1>Headline</h1></body></html>"))

    assert article_scraper.scrape_article_text("https://example.com/story") is None
