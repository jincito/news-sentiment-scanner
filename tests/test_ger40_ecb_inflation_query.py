"""Simulate `/market-sentiment symbol:GER40 query:"ECB inflation"` end to end."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

import pytest

from news_sentiment_scanner.bot.commands import MarketSentimentCog, MarketSentimentService
from news_sentiment_scanner.config.settings import Settings
from news_sentiment_scanner.ingestion.google_news import NewsArticle

SYMBOL = "GER40"
QUERY = "ECB inflation"
EXPECTED_QUERY = "ECB inflation"

ARTICLES = [
    NewsArticle(
        title="ECB warns inflation pressures persist as DAX wobbles",
        link="https://example.com/a",
        source="Example Wire",
        published_at=datetime(2026, 5, 3, 12, tzinfo=UTC),
        summary="European stocks slipped after ECB officials flagged sticky core inflation.",
    ),
    NewsArticle(
        title="DAX edges lower amid hawkish ECB inflation outlook",
        link="https://example.com/b",
        source="Example Times",
        published_at=datetime(2026, 5, 3, 13, tzinfo=UTC),
        summary="Germany 40 index pared gains as traders weighed ECB rate path.",
    ),
    NewsArticle(
        title="Some German exporters resilient despite ECB inflation concerns",
        link="https://example.com/c",
        source="Example Daily",
        published_at=datetime(2026, 5, 3, 14, tzinfo=UTC),
        summary="Defensive DAX names held firm even as inflation worries lingered.",
    ),
]


class FakeResponse:
    def __init__(self) -> None:
        self.deferred = False

    async def defer(self, *, thinking: bool) -> None:
        self.deferred = True

    def is_done(self) -> bool:
        return self.deferred


class FakeFollowup:
    def __init__(self) -> None:
        self.calls: list[dict[str, object]] = []

    async def send(
        self,
        content: str | None = None,
        *,
        embed: object | None = None,
        ephemeral: bool = False,
    ) -> None:
        self.calls.append({"content": content, "embed": embed, "ephemeral": ephemeral})


class FakeInteraction:
    def __init__(self) -> None:
        self.user = SimpleNamespace(id=7373)
        self.response = FakeResponse()
        self.followup = FakeFollowup()


def test_market_sentiment_runs_ger40_ecb_inflation_query(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    captured: dict[str, object] = {}

    def fake_fetch(query: str, *, limit: int) -> list[NewsArticle]:
        captured["query"] = query
        captured["limit"] = limit
        return list(ARTICLES)

    monkeypatch.setattr(
        "news_sentiment_scanner.bot.commands.fetch_google_news", fake_fetch
    )

    settings = Settings(
        cache_db_path=tmp_path / "cache.sqlite",
        neutral_research_enabled=False,
    )
    service = MarketSentimentService(settings)
    cog = MarketSentimentCog(SimpleNamespace(), settings, service)
    interaction = FakeInteraction()

    async def run_command() -> None:
        await cog.market_sentiment.callback(
            cog,
            interaction,
            symbol=SYMBOL,
            query=QUERY,
            detail=False,
        )

    asyncio.run(run_command())

    assert captured["query"] == EXPECTED_QUERY
    assert interaction.response.deferred is True
    assert len(interaction.followup.calls) == 1
    call = interaction.followup.calls[0]
    assert call["embed"] is not None
    assert call["ephemeral"] is False

    # Second invocation with identical inputs should hit the local cache.
    interaction2 = FakeInteraction()
    captured.pop("query", None)

    async def run_again() -> None:
        await cog.market_sentiment.callback(
            cog,
            interaction2,
            symbol=SYMBOL,
            query=QUERY,
            detail=False,
        )

    asyncio.run(run_again())

    assert "query" not in captured, "cache hit should bypass fetch_google_news"
    assert interaction2.followup.calls[0]["content"].startswith("Returned from local cache.")
