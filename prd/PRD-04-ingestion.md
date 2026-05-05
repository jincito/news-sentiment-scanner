# PRD-04 — Google News Ingestion and Optional Article Scraper

## Objective

Build recent-news ingestion using Google News RSS and implement optional full article scraping behind a disabled-by-default feature flag.

## Acceptance Criteria

- `fetch_google_news()` returns `NewsArticle` objects from RSS metadata.
- Unit tests mock `feedparser.parse` and never hit the live network.
- Missing RSS fields are handled gracefully.
- Article scraper exists but is off by default in the MVP.
- Scraper failures never break Discord command responses.

## Files

- `news_sentiment_scanner/ingestion/google_news.py`
- `news_sentiment_scanner/ingestion/article_scraper.py`
- `tests/test_google_news.py`

## Tasks

- [x] Create frozen `NewsArticle` dataclass with `title`, `link`, `source`, `published_at`, and `summary`
- [x] Implement Google News RSS URL construction using URL-encoded query text
- [x] Implement `fetch_google_news(query: str, limit: int = 10) -> list[NewsArticle]`
- [x] Parse RSS entry title
- [x] Parse RSS entry link
- [x] Parse RSS entry source from `entry.source.title` when present
- [x] Use a sane fallback source when source is missing
- [x] Parse `published_parsed` into `datetime`
- [x] Define and document fallback behavior when `published_parsed` is missing
- [x] Parse RSS summary when available
- [x] Limit returned articles to the requested limit
- [x] Catch feedparser/network-style errors and return `[]` with a warning log
- [x] Create `article_scraper.py` with a safe `scrape_article_text(url: str) -> str | None`
- [x] Add timeout to article scraper requests
- [x] Use BeautifulSoup to extract paragraph text when scraping is enabled
- [x] Ensure scraper returns `None` on errors instead of raising
- [x] Add mocked `feedparser.parse` test for normal RSS entries
- [x] Add test for missing source fallback
- [x] Add test for missing published date behavior
- [x] Add test for empty entries returning `[]`
- [x] Ensure ingestion tests never hit live network services
