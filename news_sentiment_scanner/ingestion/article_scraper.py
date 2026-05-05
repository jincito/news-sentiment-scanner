"""Optional article body scraper, disabled by default in settings."""

from __future__ import annotations

import logging
from collections.abc import Iterable, Mapping
from html.parser import HTMLParser
from urllib.parse import urlparse

logger = logging.getLogger(__name__)

DEFAULT_TIMEOUT_SECONDS = 5.0
MAX_ARTICLE_CHARS = 8000
MAX_RESPONSE_BYTES = 1_000_000
USER_AGENT = "news-sentiment-scanner/0.1"


def scrape_article_text(url: str) -> str | None:
    """Best-effort paragraph extraction for an article URL."""
    clean_url = ""
    response: object | None = None
    try:
        clean_url = url.strip()
        if not _is_safe_http_url(clean_url):
            return None

        import requests

        response = requests.get(
            clean_url,
            headers={"User-Agent": USER_AGENT},
            stream=True,
            timeout=DEFAULT_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        if not _is_html_response(response.headers):
            return None
        if _content_length_too_large(response.headers):
            return None

        html = _read_response_text(response)
        if html is None:
            return None

        text = _extract_paragraph_text(html)
        return text[:MAX_ARTICLE_CHARS] or None
    except Exception:
        logger.debug("article scraping failed for %s", clean_url, exc_info=True)
        return None
    finally:
        if response is not None:
            close = getattr(response, "close", None)
            if callable(close):
                try:
                    close()
                except Exception:
                    logger.debug("article response close failed for %s", clean_url, exc_info=True)


def _is_safe_http_url(url: str) -> bool:
    try:
        parsed = urlparse(url)
    except ValueError:
        return False
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def _is_html_response(headers: object) -> bool:
    content_type = str(_header(headers, "content-type") or "").lower()
    return not content_type or "text/html" in content_type or "application/xhtml+xml" in content_type


def _content_length_too_large(headers: object) -> bool:
    content_length = _header(headers, "content-length")
    if content_length is None:
        return False
    try:
        return int(content_length) > MAX_RESPONSE_BYTES
    except (TypeError, ValueError):
        return False


def _header(headers: object, name: str) -> object:
    if isinstance(headers, Mapping):
        lowered_name = name.lower()
        for key, value in headers.items():
            if str(key).lower() == lowered_name:
                return value
        return None
    if hasattr(headers, "get"):
        return headers.get(name)  # type: ignore[attr-defined]
    return None


def _read_response_text(response: object) -> str | None:
    chunks: list[bytes] = []
    total_bytes = 0
    for chunk in _iter_content(response):
        if not chunk:
            continue
        chunk_bytes = chunk.encode() if isinstance(chunk, str) else chunk
        total_bytes += len(chunk_bytes)
        if total_bytes > MAX_RESPONSE_BYTES:
            return None
        chunks.append(chunk_bytes)

    encoding = getattr(response, "encoding", None) or getattr(response, "apparent_encoding", None) or "utf-8"
    return b"".join(chunks).decode(str(encoding), errors="replace")


def _iter_content(response: object) -> Iterable[bytes | str]:
    if hasattr(response, "iter_content"):
        return response.iter_content(chunk_size=65536)
    text = getattr(response, "text", "")
    return [text]


def _normalize_text(text: str) -> str:
    return " ".join(text.split())


def _extract_paragraph_text(html: str) -> str:
    try:
        from bs4 import BeautifulSoup
    except Exception:
        return _fallback_extract_paragraph_text(html)

    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript", "template", "nav", "footer", "header"]):
        tag.decompose()

    containers = soup.find_all("article") or [soup]
    paragraphs = [
        _normalize_text(paragraph.get_text(" ", strip=True))
        for container in containers
        for paragraph in container.find_all("p")
    ]
    return " ".join(paragraph for paragraph in paragraphs if paragraph)


class _ParagraphExtractor(HTMLParser):
    ignored_tags = frozenset({"script", "style", "noscript", "template", "nav", "footer", "header"})

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.all_paragraphs: list[str] = []
        self.article_paragraphs: list[str] = []
        self._current: list[str] | None = None
        self._in_article = 0
        self._ignored = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        del attrs
        if tag in self.ignored_tags:
            self._ignored += 1
            return
        if tag == "article":
            self._in_article += 1
        elif tag == "p" and self._ignored == 0:
            self._current = []

    def handle_endtag(self, tag: str) -> None:
        if tag in self.ignored_tags and self._ignored > 0:
            self._ignored -= 1
            return
        if tag == "p" and self._current is not None:
            text = _normalize_text(" ".join(self._current))
            if text:
                self.all_paragraphs.append(text)
                if self._in_article:
                    self.article_paragraphs.append(text)
            self._current = None
        elif tag == "article" and self._in_article > 0:
            self._in_article -= 1

    def handle_data(self, data: str) -> None:
        if self._current is not None and self._ignored == 0:
            self._current.append(data)


def _fallback_extract_paragraph_text(html: str) -> str:
    parser = _ParagraphExtractor()
    parser.feed(html)
    paragraphs = parser.article_paragraphs or parser.all_paragraphs
    return " ".join(paragraphs)
