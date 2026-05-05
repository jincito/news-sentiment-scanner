from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

from news_sentiment_scanner.bot.commands import MarketSentimentCog
from news_sentiment_scanner.config.settings import Settings
from news_sentiment_scanner.signals.aggregator import MarketSentimentReport
from news_sentiment_scanner.signals.market_signal import MarketSignal


class RecordingResponse:
    def __init__(self, events: list[str]) -> None:
        self.events = events

    async def defer(self, *, thinking: bool) -> None:
        self.events.append("defer")


class RecordingFollowup:
    async def send(
        self,
        content: str | None = None,
        *,
        embed: object | None = None,
        ephemeral: bool = False,
    ) -> None:
        return None


class RecordingInteraction:
    def __init__(self, events: list[str]) -> None:
        self.user = SimpleNamespace(id=1001)
        self.response = RecordingResponse(events)
        self.followup = RecordingFollowup()


class RecordingService:
    def __init__(self, events: list[str]) -> None:
        self.events = events

    def scan(
        self,
        *,
        symbol: str | None,
        query: str | None,
        detail: bool,
    ) -> tuple[MarketSentimentReport, bool]:
        self.events.append("scan")
        return (
            MarketSentimentReport(
                symbol="NQ",
                query="Nasdaq 100 futures market news sentiment",
                overall_score=0.25,
                overall_label="neutral",
                confidence=0.55,
                source_count=2,
                signal=MarketSignal.NEUTRAL_SENTIMENT,
                dispersion=0.1,
                model_name="vader",
                explanation="context only",
                articles=(),
                generated_at=datetime(2026, 4, 30, tzinfo=UTC),
            ),
            False,
        )


def test_market_sentiment_command_defers_before_scanning(tmp_path: Path) -> None:
    events: list[str] = []
    settings = Settings(cache_db_path=tmp_path / "cache.sqlite")
    cog = MarketSentimentCog(SimpleNamespace(), settings, RecordingService(events))
    interaction = RecordingInteraction(events)

    async def run_command() -> None:
        await cog.market_sentiment.callback(
            cog,
            interaction,
            symbol="nq",
            query=None,
            detail=False,
        )

    asyncio.run(run_command())

    assert events[:2] == ["defer", "scan"]
