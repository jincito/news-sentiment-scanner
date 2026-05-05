"""Discord slash command handlers."""

from __future__ import annotations

import logging
import math
from dataclasses import replace

from news_sentiment_scanner.bot.embeds import build_neutral_research_embed, build_sentiment_embed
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

try:  # pragma: no cover - depends on discord.py.
    import discord  # type: ignore[import-not-found]
    from discord import app_commands  # type: ignore[import-not-found]
    from discord.ext import commands  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover - lets unit tests import the service.
    discord = None  # type: ignore[assignment]
    app_commands = None  # type: ignore[assignment]
    commands = None  # type: ignore[assignment]

logger = logging.getLogger(__name__)

MARKET_SENTIMENT_COOLDOWN_RATE = 1
MARKET_SENTIMENT_COOLDOWN_SECONDS = 30.0
MISSING_MARKET_SENTIMENT_INPUT_MESSAGE = (
    "Please provide a symbol or query for the sentiment scan. "
    "Try `/market-sentiment symbol:NQ` or `/market-sentiment query:earnings outlook`."
)
MISSING_MARKET_SENTIMENT_INPUT_TITLE = "Market Sentiment: Input Required"
SENTIMENT_SCAN_FAILED_MESSAGE = (
    "I could not complete the sentiment scan. The news service may be temporarily "
    "unavailable — please try again in a moment. If this keeps happening, simplify "
    "your query or check the bot logs."
)


def market_sentiment_cooldown_key(interaction: object) -> int:
    """Bucket cooldowns by Discord user id."""
    user = interaction.user
    return int(user.id)


def format_cooldown_message(retry_after: float) -> str:
    """Return the user-facing cooldown message."""
    retry_seconds = max(1, math.ceil(retry_after))
    return f"Please wait {retry_seconds}s before scanning again."


def format_initial_comparison_message(report: MarketSentimentReport, *, from_cache: bool) -> str:
    """Return the first Discord message for a completed VADER/FinBERT comparison."""
    cache_prefix = "Returned from local cache. " if from_cache else ""
    if report.source_count <= 0:
        return (
            f"{cache_prefix}No recent articles were found for this query, so "
            "VADER/FinBERT scores are unavailable. Confidence is 0%."
        )
    model_bits = [
        f"{summary.requested_model.upper()} {summary.score:+.2f} ({summary.confidence:.0%})"
        for summary in report.model_summaries
    ]
    comparison = "; ".join(model_bits) if model_bits else f"{report.score:+.2f} ({report.confidence:.0%})"
    if report.verdict == "Neutral":
        return (
            f"{cache_prefix}Initial VADER/FinBERT comparison is Neutral for now "
            f"with {report.confidence:.0%} combined confidence. {comparison}."
        )
    return (
        f"{cache_prefix}Initial VADER/FinBERT comparison is {report.verdict} "
        f"with {report.confidence:.0%} combined confidence. {comparison}."
    )


def build_missing_market_sentiment_input_embed() -> object:
    """Return a helpful embed for `/market-sentiment` calls without a target."""
    embed = discord.Embed(title=MISSING_MARKET_SENTIMENT_INPUT_TITLE, color=0xFEE75C)
    embed.add_field(
        name="What to enter",
        value=MISSING_MARKET_SENTIMENT_INPUT_MESSAGE,
        inline=False,
    )
    embed.add_field(
        name="Examples",
        value=(
            "`/market-sentiment symbol:NQ`\n"
            "`/market-sentiment query:earnings outlook`\n"
            "`/market-sentiment symbol:XAUUSD detail:true`"
        ),
        inline=False,
    )
    embed.set_footer(text="Sentiment scans provide market context only. Not financial advice.")
    return embed


class MarketSentimentService:
    """Coordinates cache, ingestion, scoring, and event storage."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.cache = SqliteCache(settings.cache_db_path)
        self.events = EventStore(settings.cache_db_path)
        self.research = NeutralResearchService(
            agent_url=settings.neutral_research_agent_url,
            timeout_seconds=settings.neutral_research_timeout_seconds,
        )

    def scan(
        self,
        *,
        symbol: str | None,
        query: str | None,
        detail: bool,
    ) -> tuple[MarketSentimentReport, bool]:
        normalized_symbol = normalize_symbol(symbol)
        sanitized_query = sanitize_query(query, self.settings.max_query_length)
        final_query = route_query(normalized_symbol, sanitized_query)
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

        report = aggregate_model_comparison_sentiment(
            articles,
            query=query_used,
            symbol=normalized_symbol,
            top_limit=self.settings.top_articles_in_embed,
        )
        self.cache.set(key, report_to_dict(report), self.settings.sentiment_cache_ttl_seconds)
        self.events.append_report(report)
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
            body = scrape_article_text(article.link)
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
        articles = fetch_google_news(final_query, limit=self.settings.article_limit)[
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
            fallback_articles = fetch_google_news(
                fallback_query,
                limit=self.settings.article_limit,
            )[: self.settings.article_limit]
            if fallback_articles:
                return fallback_query, fallback_articles

        return final_query, articles


if commands is not None and app_commands is not None:

    class MarketSentimentCog(commands.Cog):
        """Slash command cog for market sentiment."""

        def __init__(
            self,
            bot: commands.Bot,
            settings: Settings,
            service: MarketSentimentService | None = None,
        ) -> None:
            self.bot = bot
            self.settings = settings
            self.service = service if service is not None else MarketSentimentService(settings)

        @app_commands.command(
            name="market-sentiment",
            description="Scan recent news sentiment for a market symbol or query.",
        )
        @app_commands.describe(
            symbol="Optional symbol, for example NQ, ES, SPY, QQQ, XAUUSD, BTC.",
            query="Optional market news query.",
            detail="Show top related articles.",
        )
        @app_commands.checks.cooldown(
            MARKET_SENTIMENT_COOLDOWN_RATE,
            MARKET_SENTIMENT_COOLDOWN_SECONDS,
            key=market_sentiment_cooldown_key,
        )
        async def market_sentiment(
            self,
            interaction: discord.Interaction,
            symbol: str | None = None,
            query: str | None = None,
            detail: bool = False,
        ) -> None:
            await interaction.response.defer(thinking=True)
            try:
                report, from_cache = self.service.scan(symbol=symbol, query=query, detail=detail)
            except ValueError as exc:
                if "symbol or query" in str(exc):
                    await interaction.followup.send(
                        embed=build_missing_market_sentiment_input_embed(),
                        ephemeral=True,
                    )
                    return
                logger.exception("market sentiment command failed with invalid input")
                await interaction.followup.send(
                    SENTIMENT_SCAN_FAILED_MESSAGE,
                    ephemeral=True,
                )
                return
            except Exception:
                logger.exception("market sentiment command failed")
                await interaction.followup.send(
                    SENTIMENT_SCAN_FAILED_MESSAGE,
                    ephemeral=True,
                )
                return

            embed = build_sentiment_embed(report, detail=detail)
            suffix = format_initial_comparison_message(report, from_cache=from_cache)
            await interaction.followup.send(content=suffix, embed=embed)

            should_research = getattr(self.service, "should_research", lambda _report: False)
            if should_research(report):
                await interaction.followup.send(
                    "Neutral for now. Conducting additional research with related searches.",
                    ephemeral=False,
                )
                research_result = self.service.research.research(report)
                await interaction.followup.send(
                    embed=build_neutral_research_embed(research_result),
                    ephemeral=False,
                )

        async def cog_app_command_error(
            self,
            interaction: discord.Interaction,
            error: app_commands.AppCommandError,
        ) -> None:
            if isinstance(error, app_commands.CommandOnCooldown):
                message = format_cooldown_message(error.retry_after)
            else:
                logger.exception("slash command error", exc_info=error)
                message = "I could not process that command."

            if interaction.response.is_done():
                await interaction.followup.send(message, ephemeral=True)
            else:
                await interaction.response.send_message(message, ephemeral=True)

else:

    class MarketSentimentCog:  # type: ignore[no-redef]
        """Placeholder that reports the missing runtime dependency clearly."""

        def __init__(self, *_args: object, **_kwargs: object) -> None:
            raise RuntimeError("discord.py is required to run the Discord bot")
