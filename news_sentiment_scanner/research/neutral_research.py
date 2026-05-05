"""Neutral-result follow-up research."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

import requests

from news_sentiment_scanner.ingestion.google_news import NewsArticle, fetch_google_news
from news_sentiment_scanner.signals.aggregator import MarketSentimentReport

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class NeutralResearchResult:
    """Summary of deeper neutral-result research."""

    query: str
    summary: str
    related_queries: tuple[str, ...]
    articles: tuple[NewsArticle, ...]
    agent_used: bool


def build_related_queries(query: str, symbol: str | None) -> tuple[str, ...]:
    """Build focused follow-up searches for neutral sentiment."""
    cleaned = " ".join(query.split())
    queries = [
        cleaned,
        f"{cleaned} market reaction",
        f"{cleaned} analyst outlook",
    ]
    if symbol:
        queries.append(f"{symbol} {cleaned} stock market impact")

    deduped: list[str] = []
    seen: set[str] = set()
    for related_query in queries:
        normalized = related_query.casefold()
        if normalized not in seen:
            deduped.append(related_query)
            seen.add(normalized)
    return tuple(deduped)


class NeutralResearchService:
    """Runs optional local-agent research plus free Google News RSS follow-ups."""

    def __init__(
        self,
        *,
        agent_url: str = "",
        timeout_seconds: float = 10.0,
        article_limit: int = 3,
    ) -> None:
        self.agent_url = agent_url.strip()
        self.timeout_seconds = timeout_seconds
        self.article_limit = article_limit

    def research(self, report: MarketSentimentReport) -> NeutralResearchResult:
        related_queries = build_related_queries(report.query, report.symbol)
        articles = self._fetch_related_articles(related_queries)
        agent_summary = self._ask_agent(report, related_queries, articles)
        if agent_summary:
            return NeutralResearchResult(
                query=report.query,
                summary=agent_summary,
                related_queries=related_queries,
                articles=tuple(articles),
                agent_used=True,
            )

        return NeutralResearchResult(
            query=report.query,
            summary=self._fallback_summary(articles),
            related_queries=related_queries,
            articles=tuple(articles),
            agent_used=False,
        )

    def _fetch_related_articles(self, related_queries: tuple[str, ...]) -> list[NewsArticle]:
        articles: list[NewsArticle] = []
        seen_links: set[str] = set()
        for related_query in related_queries:
            for article in fetch_google_news(related_query, limit=self.article_limit):
                identity = article.link or article.title
                if identity in seen_links:
                    continue
                seen_links.add(identity)
                articles.append(article)
        return articles

    def _ask_agent(
        self,
        report: MarketSentimentReport,
        related_queries: tuple[str, ...],
        articles: list[NewsArticle],
    ) -> str | None:
        if not self.agent_url:
            return None

        payload = {
            "task": "research_neutral_market_sentiment",
            "query": report.query,
            "symbol": report.symbol,
            "verdict": report.verdict,
            "score": report.score,
            "confidence": report.confidence,
            "model_summaries": [
                {
                    "requested_model": summary.requested_model,
                    "actual_model": summary.actual_model,
                    "score": summary.score,
                    "confidence": summary.confidence,
                    "label": summary.label,
                }
                for summary in report.model_summaries
            ],
            "related_queries": list(related_queries),
            "articles": [
                {
                    "title": article.title,
                    "source": article.source,
                    "summary": article.summary,
                    "link": article.link,
                    "published_at": article.published_at.isoformat(),
                }
                for article in articles[:10]
            ],
        }
        try:
            response = requests.post(
                self.agent_url,
                json=payload,
                timeout=self.timeout_seconds,
            )
            response.raise_for_status()
        except Exception:
            logger.warning("neutral research agent request failed", exc_info=True)
            return None

        return self._summary_from_response(response)

    def _summary_from_response(self, response: requests.Response) -> str | None:
        try:
            data: Any = response.json()
        except ValueError:
            text = response.text.strip()
            return text or None

        if isinstance(data, dict):
            for key in ("summary", "response", "text", "message"):
                value = data.get(key)
                if isinstance(value, str) and value.strip():
                    return value.strip()
        return None

    def _fallback_summary(self, articles: list[NewsArticle]) -> str:
        if not articles:
            return (
                "The VADER and FinBERT comparison is neutral for now, and related "
                "news searches did not return enough additional context."
            )

        sources = ", ".join(article.source for article in articles[:3])
        return (
            "The VADER and FinBERT comparison is neutral for now. Related news "
            f"checks found {len(articles)} additional item(s), led by: {sources}."
        )
