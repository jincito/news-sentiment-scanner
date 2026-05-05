"""Google News RSS ingestion."""

from __future__ import annotations

import calendar
import logging
from dataclasses import dataclass
from datetime import UTC, datetime
from html.parser import HTMLParser
from typing import Any
from urllib.parse import quote_plus, urlparse

try:  # pragma: no cover - exercised when dependency is installed.
    import feedparser  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover - local tests monkeypatch this.
    class _MissingFeedparser:
        def parse(self, _url: str) -> Any:
            raise ImportError("feedparser is not installed")

    feedparser = _MissingFeedparser()  # type: ignore[assignment]

logger = logging.getLogger(__name__)

GOOGLE_NEWS_RSS_URL = "https://news.google.com/rss/search?q={query}&hl=en-US&gl=US&ceid=US:en"


@dataclass(frozen=True)
class NewsArticle:
    """Article metadata extracted from a news feed."""

    title: str
    link: str
    source: str
    published_at: datetime
    summary: str = ""


def build_google_news_url(query: str) -> str:
    """Build the Google News RSS search URL for a query."""
    return GOOGLE_NEWS_RSS_URL.format(query=quote_plus(query.strip()))


def _published_at(entry: Any, fetched_at: datetime) -> datetime:
    """Return the RSS timestamp, or UTC feed fetch time when it is missing/invalid."""
    published = _field(entry, "published_parsed")
    if published:
        try:
            return datetime.fromtimestamp(calendar.timegm(published), tz=UTC)
        except (OverflowError, TypeError, ValueError):
            logger.debug("invalid published_parsed value from Google News entry", exc_info=True)
    return fetched_at


def _field(item: Any, name: str) -> Any:
    if isinstance(item, dict):
        return item.get(name)
    return getattr(item, name, None)


class _SummaryTextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
        if data.strip():
            self.parts.append(data)

    def text(self) -> str:
        return " ".join(" ".join(self.parts).split())


def _strip_summary_html(value: str) -> str:
    parser = _SummaryTextExtractor()
    parser.feed(value)
    parser.close()
    return parser.text() or " ".join(value.split())


def _entry_link(entry: Any) -> str:
    direct_link = str(_field(entry, "link") or "").strip()
    if direct_link:
        return direct_link

    fallback = ""
    for item in _field(entry, "links") or []:
        href = str(_field(item, "href") or "").strip()
        if not href:
            continue
        if not fallback:
            fallback = href
        if str(_field(item, "rel") or "").lower() == "alternate":
            return href
    return fallback


def _source_from_link(link: str) -> str:
    parsed = urlparse(link if "://" in link else f"https://{link}")
    host = parsed.netloc.lower().removeprefix("www.")
    if host and host != "news.google.com":
        return host
    return "Google News"


def _source(entry: Any, link: str) -> str:
    source = _field(entry, "source")
    title = str(_field(source, "title") or "").strip()
    if title:
        return title

    _headline, separator, title_suffix = str(_field(entry, "title") or "").strip().rpartition(" - ")
    if separator and title_suffix.strip():
        return title_suffix.strip()

    return _source_from_link(link)


def _summary(entry: Any) -> str:
    summary = _field(entry, "summary") or _field(entry, "description")
    if summary is None:
        summary_detail = _field(entry, "summary_detail")
        summary = _field(summary_detail, "value")
    return _strip_summary_html(str(summary or "").strip())


def _feedparser_error(parsed: Any) -> Any:
    return _field(parsed, "bozo_exception") if _field(parsed, "bozo") else None


def fetch_google_news(query: str, limit: int = 10) -> list[NewsArticle]:
    """Fetch recent Google News RSS results.

    Network/parser failures return an empty list so Discord responses can still complete.
    """
    if feedparser is None:
        logger.warning("feedparser is not installed; returning no news articles")
        return []

    try:
        parsed = feedparser.parse(build_google_news_url(query))
    except Exception:
        logger.warning("failed to parse Google News feed", exc_info=True)
        return []

    entries = _field(parsed, "entries") or []
    feed_error = _feedparser_error(parsed)
    if feed_error and not entries:
        logger.warning("failed to parse Google News feed: %s", feed_error)
        return []

    fetched_at = datetime.now(tz=UTC)
    requested_limit = max(limit, 0)
    articles: list[NewsArticle] = []
    for entry in entries:
        if len(articles) >= requested_limit:
            break
        title = str(_field(entry, "title") or "").strip()
        link = _entry_link(entry)
        if not title and not link:
            continue
        articles.append(
            NewsArticle(
                title=title or "Untitled",
                link=link,
                source=_source(entry, link),
                published_at=_published_at(entry, fetched_at),
                summary=_summary(entry),
            )
        )
    return articles
