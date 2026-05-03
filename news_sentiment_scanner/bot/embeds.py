"""Discord embed construction."""

from __future__ import annotations

from dataclasses import dataclass, field

from news_sentiment_scanner.signals.aggregator import MarketSentimentReport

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
    if len(value) <= max_length:
        return value
    return f"{value[: max_length - 1].rstrip()}..."


def _color_for_label(label: str) -> int:
    if label == "bullish":
        return 0x2E8B57
    if label == "bearish":
        return 0xB23B3B
    return 0x5865F2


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
    embed.add_field(name="Score", value=f"{report.score:+.2f} (-1.0 to 1.0)", inline=True)
    embed.add_field(name="Confidence", value=f"{report.confidence:.0%}", inline=True)
    embed.add_field(name="Sources scanned", value=str(report.source_count), inline=True)
    embed.add_field(name="Signal", value=report.signal.value.title(), inline=True)
    embed.add_field(name="Explanation", value=_truncate(report.explanation, 1024), inline=False)
    embed.add_field(name="Query used", value=_truncate(report.query, 200), inline=False)
    embed.add_field(
        name="Last updated",
        value=report.generated_at.strftime("%Y-%m-%d %H:%M UTC"),
        inline=True,
    )

    if detail:
        for index, article in enumerate(report.articles[:5], start=1):
            summary = _truncate(article.summary or article.source, 700)
            value = f"{article.label.title()} {article.score:+.2f} | {article.source}\n{summary}"
            embed.add_field(
                name=_truncate(f"{index}. {article.title}", 256),
                value=_truncate(value, 1024),
                inline=False,
            )

    embed.set_footer(text="Market context only. Not financial advice.")
    return embed
