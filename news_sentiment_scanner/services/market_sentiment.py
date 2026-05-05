"""Shared market sentiment scan orchestration."""

from __future__ import annotations

import hashlib
import logging
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import replace
from typing import TypeAlias

from news_sentiment_scanner.config.settings import Settings
from news_sentiment_scanner.ingestion.article_scraper import scrape_article_text
from news_sentiment_scanner.ingestion.google_news import NewsArticle, fetch_google_news
from news_sentiment_scanner.research.neutral_research import NeutralResearchService
from news_sentiment_scanner.signals.aggregator import (
    MarketSentimentReport,
    aggregate_model_comparison_sentiment,
    report_from_dict,
    report_to_dict,
)
from news_sentiment_scanner.signals.query_router import (
    normalize_symbol,
    route_query,
    sanitize_query,
    zero_result_fallback_queries,
)
from news_sentiment_scanner.storage.cache import SqliteCache, make_key
from news_sentiment_scanner.storage.event_store import EventStore

FetchNews: TypeAlias = Callable[[str, int], list[NewsArticle]]
ScrapeArticle: TypeAlias = Callable[[str], str]
SENTIMENT_ENGINE_LOGGER = "news_sentiment_scanner.models.sentiment_engine"


class MarketSentimentService:
    """Coordinates cache, ingestion, scoring, and privacy-light event storage."""

    def __init__(
        self,
        settings: Settings,
        *,
        fetch_news: FetchNews = fetch_google_news,
        scrape_article: ScrapeArticle = scrape_article_text,
    ) -> None:
        self.settings = settings
        self.cache = SqliteCache(settings.cache_db_path)
        self.events = EventStore(settings.cache_db_path)
        self.research = NeutralResearchService(
            agent_url=settings.neutral_research_agent_url,
            timeout_seconds=settings.neutral_research_timeout_seconds,
        )
        self._fetch_news = fetch_news
        self._scrape_article = scrape_article

    def scan(
        self,
        *,
        symbol: str | None,
        query: str | None,
        detail: bool,
    ) -> tuple[MarketSentimentReport, bool]:
        normalized_symbol = normalize_symbol(symbol)
        sanitized_query = sanitize_query(query, self.settings.max_query_length)
        final_query = route_query(
            normalized_symbol,
            sanitized_query,
            max_query_length=self.settings.max_query_length,
        )
        key = make_key(normalized_symbol, final_query, detail)
        cached = self.cache.get(key)
        if cached is not None:
            report = report_from_dict(cached)
            if report is not None and report.model_summaries:
                return report, True

        query_used, articles = self._fetch_articles_with_zero_result_fallbacks(
            final_query=final_query,
            symbol=normalized_symbol,
            query=sanitized_query,
        )
        if self.settings.enable_article_scraping:
            articles = self._with_scraped_summaries(articles)

        with _suppress_expected_finbert_fallback_warning():
            report = aggregate_model_comparison_sentiment(
                articles,
                query=query_used,
                symbol=normalized_symbol,
                top_limit=self.settings.top_articles_in_embed,
            )
        self.cache.set(key, report_to_dict(report), self.settings.sentiment_cache_ttl_seconds)
        self.events.append_report(self._privacy_light_report(report, sanitized_query))
        return report, False

    def should_research(self, report: MarketSentimentReport) -> bool:
        return (
            self.settings.neutral_research_enabled
            and report.verdict == "Neutral"
            and report.source_count > 0
        )

    def _with_scraped_summaries(self, articles: list[NewsArticle]) -> list[NewsArticle]:
        enriched: list[NewsArticle] = []
        for article in articles:
            body = self._scrape_article(article.link)
            if body:
                enriched.append(replace(article, summary=f"{article.summary} {body}".strip()))
            else:
                enriched.append(article)
        return enriched

    def _fetch_articles_with_zero_result_fallbacks(
        self,
        *,
        final_query: str,
        symbol: str | None,
        query: str | None,
    ) -> tuple[str, list[NewsArticle]]:
        articles = self._fetch_news(final_query, limit=self.settings.article_limit)[
            : self.settings.article_limit
        ]
        if articles:
            return final_query, articles

        fallback_queries = zero_result_fallback_queries(
            symbol,
            query,
            final_query,
            max_query_length=self.settings.max_query_length,
        )
        for fallback_query in fallback_queries:
            fallback_articles = self._fetch_news(
                fallback_query,
                limit=self.settings.article_limit,
            )[: self.settings.article_limit]
            if fallback_articles:
                return fallback_query, fallback_articles

        return final_query, articles

    def _privacy_light_report(
        self,
        report: MarketSentimentReport,
        sanitized_query: str | None,
    ) -> MarketSentimentReport:
        if not sanitized_query:
            return report

        digest = hashlib.sha256(sanitized_query.casefold().encode("utf-8")).hexdigest()[:16]
        private_query = f"custom-query:{digest}:length={len(sanitized_query)}"
        return replace(report, query=private_query)


class _FinbertFallbackFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        return "FinBERT unavailable; falling back to VADER" not in record.getMessage()


@contextmanager
def _suppress_expected_finbert_fallback_warning() -> Iterator[None]:
    logger = logging.getLogger(SENTIMENT_ENGINE_LOGGER)
    filter_ = _FinbertFallbackFilter()
    logger.addFilter(filter_)
    try:
        yield
    finally:
        logger.removeFilter(filter_)
