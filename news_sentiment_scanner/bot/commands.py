"""Discord slash command handlers."""

from __future__ import annotations

import logging
import math

from news_sentiment_scanner.bot.embeds import build_neutral_research_embed, build_sentiment_embed
from news_sentiment_scanner.config.settings import Settings
from news_sentiment_scanner.ingestion.article_scraper import scrape_article_text
from news_sentiment_scanner.ingestion.google_news import fetch_google_news
from news_sentiment_scanner.services.market_sentiment import (
    MarketSentimentService as SharedMarketSentimentService,
)
from news_sentiment_scanner.signals.aggregator import (
    MarketSentimentReport,
    report_from_dict,
    report_to_dict,
)
from news_sentiment_scanner.storage.cache import make_key

try:  # pragma: no cover - depends on discord.py.
    import discord  # type: ignore[import-not-found]
    from discord import app_commands  # type: ignore[import-not-found]
    from discord.ext import commands  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover - lets unit tests import the service.
    discord = None  # type: ignore[assignment]
    app_commands = None  # type: ignore[assignment]
    commands = None  # type: ignore[assignment]

logger = logging.getLogger(__name__)
__all__ = [
    "MARKET_SENTIMENT_COOLDOWN_RATE",
    "MARKET_SENTIMENT_COOLDOWN_SECONDS",
    "MISSING_MARKET_SENTIMENT_INPUT_MESSAGE",
    "MISSING_MARKET_SENTIMENT_INPUT_TITLE",
    "SENTIMENT_SCAN_FAILED_MESSAGE",
    "MarketSentimentCog",
    "MarketSentimentService",
    "build_missing_market_sentiment_input_embed",
    "fetch_google_news",
    "format_cooldown_message",
    "format_initial_comparison_message",
    "make_key",
    "market_sentiment_cooldown_key",
    "report_from_dict",
    "report_to_dict",
]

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


class MarketSentimentService(SharedMarketSentimentService):
    """Discord-compatible wrapper around the shared market sentiment service."""

    def __init__(self, settings: Settings) -> None:
        super().__init__(
            settings,
            fetch_news=fetch_google_news,
            scrape_article=scrape_article_text,
        )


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
