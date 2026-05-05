"""Discord embed construction."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

from news_sentiment_scanner.research.neutral_research import NeutralResearchResult
from news_sentiment_scanner.signals.aggregator import MarketSentimentReport, ScoredArticle

DISCORD_FIELD_NAME_LIMIT = 256
DISCORD_FIELD_VALUE_LIMIT = 1024
ARTICLE_SUMMARY_LIMIT = 500
ARTICLE_SOURCE_LIMIT = 120
ARTICLE_LINK_LIMIT = 200
MARKET_TIMEZONE = ZoneInfo("America/New_York")

try:  # pragma: no cover - covered in environments with discord.py installed.
    import discord  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover - used by local tests without discord.py.
    discord = None  # type: ignore[assignment]


@dataclass
class _Field:
    name: str
    value: str
    inline: bool


@dataclass
class _Footer:
    text: str = ""


@dataclass
class SimpleEmbed:
    """Tiny test fallback with the subset of discord.Embed used here."""

    title: str
    color: int | None = None
    fields: list[_Field] = field(default_factory=list)
    footer: _Footer = field(default_factory=_Footer)

    def add_field(self, *, name: str, value: str, inline: bool = True) -> None:
        self.fields.append(_Field(name=name, value=value, inline=inline))

    def set_footer(self, *, text: str) -> None:
        self.footer.text = text


def _truncate(value: str, max_length: int) -> str:
    if max_length <= 0:
        return ""
    if len(value) <= max_length:
        return value
    if max_length <= 3:
        return "." * max_length
    return f"{value[: max_length - 3].rstrip()}..."


def _color_for_label(label: str) -> int:
    if label == "bullish":
        return 0x2E8B57
    if label == "bearish":
        return 0xB23B3B
    return 0x5865F2


def _format_generated_at(report: MarketSentimentReport) -> str:
    return report.generated_at.astimezone(MARKET_TIMEZONE).strftime("%Y-%m-%d %H:%M %Z")


def _format_article_timestamp(article_time: datetime) -> str:
    return article_time.astimezone(UTC).strftime("%Y-%m-%d %H:%M UTC")


def _format_score(report: MarketSentimentReport) -> str:
    if report.source_count <= 0:
        return "N/A (no sources)"
    return f"{report.score:+.2f} (-1.0 to 1.0)"


def _format_article_field_name(index: int, title: str) -> str:
    prefix = f"{index}. "
    truncated_title = _truncate(
        title.strip() or "Untitled article",
        DISCORD_FIELD_NAME_LIMIT - len(prefix),
    )
    return f"{prefix}{truncated_title}"


def _format_article_field_value(article: ScoredArticle) -> str:
    source = _truncate(article.source.strip() or "Unknown source", ARTICLE_SOURCE_LIMIT)
    label = article.label.title()
    score = article.score
    confidence = article.confidence
    published_at = _format_article_timestamp(article.published_at)
    link = _truncate(article.link.strip(), ARTICLE_LINK_LIMIT)
    metadata = (
        f"Source: {source}\n"
        f"Sentiment: {label} {score:+.2f} ({confidence:.0%} confidence)\n"
        f"Published: {published_at}"
    )
    if link:
        metadata = f"{metadata}\nLink: {link}"

    summary_budget = DISCORD_FIELD_VALUE_LIMIT - len(metadata) - 1
    if summary_budget <= 0:
        return _truncate(metadata, DISCORD_FIELD_VALUE_LIMIT)

    summary = _truncate(
        article.summary.strip() or source,
        min(ARTICLE_SUMMARY_LIMIT, summary_budget),
    )
    return f"{metadata}\n{summary}"


def build_sentiment_embed(report: MarketSentimentReport, detail: bool = False) -> object:
    """Create the `/market-sentiment` response embed."""
    target = report.symbol or report.query
    title = f"Market Sentiment: {target}"
    embed = (
        discord.Embed(title=title, color=_color_for_label(report.overall_label))
        if discord is not None
        else SimpleEmbed(title=title, color=_color_for_label(report.overall_label))
    )

    embed.add_field(name="Overall sentiment", value=report.overall_label.title(), inline=True)
    embed.add_field(name="Verdict", value=report.verdict, inline=True)
    embed.add_field(name="Score", value=_format_score(report), inline=True)
    embed.add_field(name="Confidence", value=f"{report.confidence:.0%}", inline=True)
    embed.add_field(name="Sources scanned", value=str(report.source_count), inline=True)
    embed.add_field(name="Signal", value=report.signal.value.title(), inline=True)
    if report.source_count > 0 and report.model_summaries:
        embed.add_field(
            name="Model comparison",
            value=_truncate(_format_model_comparison(report), 1024),
            inline=False,
        )
    embed.add_field(name="Explanation", value=_truncate(report.explanation, 1024), inline=False)
    embed.add_field(name="Query used", value=_truncate(report.query, 200), inline=False)
    embed.add_field(
        name="Last updated",
        value=_format_generated_at(report),
        inline=True,
    )

    if detail:
        for index, article in enumerate(report.articles[:5], start=1):
            embed.add_field(
                name=_format_article_field_name(index, article.title),
                value=_format_article_field_value(article),
                inline=False,
            )

    embed.set_footer(text="Sentiment is market context only. Not financial advice.")
    return embed


def _format_model_comparison(report: MarketSentimentReport) -> str:
    lines = []
    for summary in report.model_summaries:
        model_name = summary.requested_model.upper()
        if summary.actual_model != summary.requested_model:
            model_name = f"{model_name} ({summary.actual_model} fallback)"
        lines.append(
            f"{model_name}: {summary.label.title()} {summary.score:+.2f} "
            f"({summary.confidence:.0%} confidence)"
        )
    return "\n".join(lines)


def build_neutral_research_embed(result: NeutralResearchResult) -> object:
    """Create the neutral follow-up research embed."""
    embed = (
        discord.Embed(title="Additional Neutral Research", color=0xFEE75C)
        if discord is not None
        else SimpleEmbed(title="Additional Neutral Research", color=0xFEE75C)
    )
    embed.add_field(name="Status", value="Neutral for now", inline=True)
    embed.add_field(
        name="Research source",
        value="Local research agent" if result.agent_used else "Related Google News RSS",
        inline=True,
    )
    embed.add_field(name="Summary", value=_truncate(result.summary, 1024), inline=False)
    embed.add_field(
        name="Related queries",
        value=_truncate("\n".join(result.related_queries), 1024),
        inline=False,
    )
    if result.articles:
        article_lines = [
            f"{index}. {_truncate(article.title, 160)}"
            for index, article in enumerate(result.articles[:5], start=1)
        ]
        embed.add_field(
            name="Additional sources",
            value=_truncate("\n".join(article_lines), 1024),
            inline=False,
        )
    embed.set_footer(text="Additional research is context only. Not financial advice.")
    return embed
