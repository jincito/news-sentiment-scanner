from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

from news_sentiment_scanner.bot import commands as command_module
from news_sentiment_scanner.bot.commands import (
    MARKET_SENTIMENT_COOLDOWN_RATE,
    MARKET_SENTIMENT_COOLDOWN_SECONDS,
    MISSING_MARKET_SENTIMENT_INPUT_MESSAGE,
    MISSING_MARKET_SENTIMENT_INPUT_TITLE,
    SENTIMENT_SCAN_FAILED_MESSAGE,
    MarketSentimentCog,
    MarketSentimentService,
    build_missing_market_sentiment_input_embed,
    format_cooldown_message,
    market_sentiment_cooldown_key,
)
from news_sentiment_scanner.bot.embeds import build_sentiment_embed
from news_sentiment_scanner.config.settings import Settings
from news_sentiment_scanner.ingestion.google_news import NewsArticle
from news_sentiment_scanner.research.neutral_research import NeutralResearchResult
from news_sentiment_scanner.signals.aggregator import MarketSentimentReport
from news_sentiment_scanner.signals.market_signal import MarketSignal


def settings_for(tmp_path: Path) -> Settings:
    return Settings(
        cache_db_path=tmp_path / "cache.sqlite",
        sentiment_cache_ttl_seconds=300,
        article_limit=2,
        top_articles_in_embed=3,
    )


def report_for_command() -> MarketSentimentReport:
    return MarketSentimentReport(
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
    )


class FakeInteractionResponse:
    def __init__(self) -> None:
        self.deferred = False
        self.thinking: bool | None = None
        self.messages: list[dict[str, object]] = []

    async def defer(self, *, thinking: bool) -> None:
        self.deferred = True
        self.thinking = thinking

    async def send_message(self, content: str, *, ephemeral: bool) -> None:
        self.messages.append({"content": content, "ephemeral": ephemeral})

    def is_done(self) -> bool:
        return self.deferred or bool(self.messages)


class FakeFollowup:
    def __init__(self) -> None:
        self.messages: list[dict[str, object]] = []

    async def send(
        self,
        content: str | None = None,
        *,
        embed: object | None = None,
        ephemeral: bool = False,
    ) -> None:
        self.messages.append({"content": content, "embed": embed, "ephemeral": ephemeral})


class FakeInteraction:
    def __init__(
        self,
        *,
        user_id: int = 1001,
        created_at: datetime | None = None,
    ) -> None:
        self.user = SimpleNamespace(id=user_id)
        self.created_at = created_at if created_at is not None else datetime.now(UTC)
        self.response = FakeInteractionResponse()
        self.followup = FakeFollowup()


class StubMarketSentimentService:
    def __init__(
        self,
        report: MarketSentimentReport | None = None,
        *,
        from_cache: bool = False,
        error: Exception | None = None,
    ) -> None:
        self.report = report if report is not None else report_for_command()
        self.from_cache = from_cache
        self.error = error
        self.calls: list[dict[str, object]] = []

    def scan(
        self,
        *,
        symbol: str | None,
        query: str | None,
        detail: bool,
    ) -> tuple[MarketSentimentReport, bool]:
        self.calls.append({"symbol": symbol, "query": query, "detail": detail})
        if self.error is not None:
            raise self.error
        return self.report, self.from_cache


class StubResearch:
    def __init__(self) -> None:
        self.calls: list[MarketSentimentReport] = []

    def research(self, report: MarketSentimentReport) -> NeutralResearchResult:
        self.calls.append(report)
        return NeutralResearchResult(
            query=report.query,
            summary="Additional research is still neutral.",
            related_queries=("NQ earnings market reaction",),
            articles=(),
            agent_used=False,
        )


class NeutralResearchStubService(StubMarketSentimentService):
    def __init__(self) -> None:
        super().__init__(
            report=MarketSentimentReport(
                symbol="NQ",
                query="NASDAQ Top companies recent earnings reports May 4th 2026",
                overall_score=0.0,
                overall_label="neutral",
                confidence=0.2,
                source_count=10,
                signal=MarketSignal.LOW_CONFIDENCE,
                dispersion=0.05,
                model_name="vader + finbert",
                explanation="neutral context",
                articles=(),
                generated_at=datetime(2026, 5, 4, tzinfo=UTC),
            )
        )
        self.research = StubResearch()

    def should_research(self, report: MarketSentimentReport) -> bool:
        return report.verdict == "Neutral"


def test_market_sentiment_cooldown_is_per_user() -> None:
    first = SimpleNamespace(user=SimpleNamespace(id=1001))
    repeated = SimpleNamespace(user=SimpleNamespace(id=1001))
    other_user = SimpleNamespace(user=SimpleNamespace(id=2002))

    assert MARKET_SENTIMENT_COOLDOWN_RATE == 1
    assert MARKET_SENTIMENT_COOLDOWN_SECONDS == 30.0
    assert market_sentiment_cooldown_key(first) == market_sentiment_cooldown_key(repeated)
    assert market_sentiment_cooldown_key(first) != market_sentiment_cooldown_key(other_user)


def test_market_sentiment_cooldown_check_blocks_repeated_user(tmp_path: Path) -> None:
    service = StubMarketSentimentService()
    cog = MarketSentimentCog(SimpleNamespace(), settings_for(tmp_path), service)
    check = cog.market_sentiment.checks[0]
    get_bucket = check.__closure__[0].cell_contents
    get_bucket.__kwdefaults__["mapping"].clear()
    started_at = datetime(2026, 4, 30, tzinfo=UTC)

    async def run_checks() -> None:
        first = SimpleNamespace(user=SimpleNamespace(id=1001), created_at=started_at)
        repeated = SimpleNamespace(user=SimpleNamespace(id=1001), created_at=started_at)
        other_user = SimpleNamespace(user=SimpleNamespace(id=2002), created_at=started_at)
        after_window = SimpleNamespace(
            user=SimpleNamespace(id=1001),
            created_at=started_at + timedelta(seconds=31),
        )

        assert await check(first) is True
        with pytest.raises(command_module.app_commands.CommandOnCooldown) as exc_info:
            await check(repeated)

        assert exc_info.value.retry_after == 30.0
        assert await check(other_user) is True
        assert await check(after_window) is True

    asyncio.run(run_checks())


def test_repeated_market_sentiment_command_sends_cooldown_message(tmp_path: Path) -> None:
    service = StubMarketSentimentService()
    cog = MarketSentimentCog(SimpleNamespace(), settings_for(tmp_path), service)
    check = cog.market_sentiment.checks[0]
    get_bucket = check.__closure__[0].cell_contents
    get_bucket.__kwdefaults__["mapping"].clear()
    started_at = datetime(2026, 4, 30, tzinfo=UTC)
    first = FakeInteraction(created_at=started_at)
    repeated = FakeInteraction(created_at=started_at)

    async def dispatch(interaction: FakeInteraction) -> None:
        try:
            for command_check in cog.market_sentiment.checks:
                await command_check(interaction)
        except command_module.app_commands.AppCommandError as exc:
            await cog.cog_app_command_error(interaction, exc)
            return

        await cog.market_sentiment.callback(
            cog,
            interaction,
            symbol="NQ",
            query=None,
            detail=False,
        )

    asyncio.run(dispatch(first))
    asyncio.run(dispatch(repeated))

    assert service.calls == [{"symbol": "NQ", "query": None, "detail": False}]
    assert first.response.deferred is True
    assert len(first.followup.messages) == 1
    assert repeated.response.deferred is False
    assert repeated.followup.messages == []
    assert repeated.response.messages == [
        {"content": "Please wait 30s before scanning again.", "ephemeral": True}
    ]


def test_market_sentiment_cooldown_message_shows_retry_seconds() -> None:
    assert format_cooldown_message(29.6) == "Please wait 30s before scanning again."
    assert format_cooldown_message(29.1) == "Please wait 30s before scanning again."
    assert format_cooldown_message(0.2) == "Please wait 1s before scanning again."


def test_market_sentiment_cog_registers_slash_command_metadata(tmp_path: Path) -> None:
    service = StubMarketSentimentService()
    cog = MarketSentimentCog(SimpleNamespace(), settings_for(tmp_path), service)
    app_command = cog.market_sentiment

    assert app_command.name == "market-sentiment"
    assert "sentiment" in app_command.description.lower()


def test_market_sentiment_cog_exposes_optional_symbol_argument(tmp_path: Path) -> None:
    service = StubMarketSentimentService()
    cog = MarketSentimentCog(SimpleNamespace(), settings_for(tmp_path), service)
    parameters = {parameter.name: parameter for parameter in cog.market_sentiment.parameters}

    symbol = parameters["symbol"]

    assert symbol.required is False
    assert symbol.default is None
    assert symbol.description.startswith("Optional symbol")


def test_market_sentiment_cog_exposes_optional_query_argument(tmp_path: Path) -> None:
    service = StubMarketSentimentService()
    cog = MarketSentimentCog(SimpleNamespace(), settings_for(tmp_path), service)
    parameters = {parameter.name: parameter for parameter in cog.market_sentiment.parameters}

    query = parameters["query"]

    assert query.required is False
    assert query.default is None
    assert query.description == "Optional market news query."


def test_market_sentiment_cog_exposes_optional_detail_argument(tmp_path: Path) -> None:
    service = StubMarketSentimentService()
    cog = MarketSentimentCog(SimpleNamespace(), settings_for(tmp_path), service)
    parameters = {parameter.name: parameter for parameter in cog.market_sentiment.parameters}

    detail = parameters["detail"]

    assert detail.required is False
    assert detail.default is False
    assert detail.description == "Show top related articles."


def test_market_sentiment_cog_defers_and_sends_embed(tmp_path: Path) -> None:
    service = StubMarketSentimentService()
    cog = MarketSentimentCog(SimpleNamespace(), settings_for(tmp_path), service)
    interaction = FakeInteraction()

    async def run_command() -> None:
        await cog.market_sentiment.callback(
            cog,
            interaction,
            symbol="nq",
            query=None,
            detail=True,
        )

    asyncio.run(run_command())

    assert interaction.response.deferred is True
    assert interaction.response.thinking is True
    assert service.calls == [{"symbol": "nq", "query": None, "detail": True}]
    assert len(interaction.followup.messages) == 1
    message = interaction.followup.messages[0]
    assert "Initial VADER/FinBERT comparison" in message["content"]
    assert message["ephemeral"] is False
    assert message["embed"].title == "Market Sentiment: NQ"


def test_initial_comparison_message_handles_no_sources() -> None:
    report = MarketSentimentReport(
        symbol="UNKNOWN123",
        query="UNKNOWN123 market news sentiment",
        overall_score=0.0,
        overall_label="neutral",
        confidence=0.0,
        source_count=0,
        signal=MarketSignal.LOW_CONFIDENCE,
        dispersion=0.0,
        model_name="vader + finbert",
        explanation="No recent articles were found for this query; context label: low confidence.",
        articles=(),
        generated_at=datetime(2026, 5, 4, tzinfo=UTC),
    )

    message = command_module.format_initial_comparison_message(report, from_cache=False)

    assert message == (
        "No recent articles were found for this query, so VADER/FinBERT scores "
        "are unavailable. Confidence is 0%."
    )
    assert "Neutral for now" not in message


def test_market_sentiment_cog_sends_embed_via_followup_not_response(tmp_path: Path) -> None:
    service = StubMarketSentimentService()
    cog = MarketSentimentCog(SimpleNamespace(), settings_for(tmp_path), service)
    interaction = FakeInteraction()
    expected_embed = build_sentiment_embed(service.report, detail=False)

    async def run_command() -> None:
        await cog.market_sentiment.callback(
            cog,
            interaction,
            symbol="NQ",
            query=None,
            detail=False,
        )

    asyncio.run(run_command())

    assert interaction.response.messages == []
    assert len(interaction.followup.messages) == 1
    sent = interaction.followup.messages[0]
    assert sent["embed"] is not None
    assert sent["embed"].title == expected_embed.title
    assert sent["ephemeral"] is False


def test_market_sentiment_cog_marks_cached_responses(tmp_path: Path) -> None:
    service = StubMarketSentimentService(from_cache=True)
    cog = MarketSentimentCog(SimpleNamespace(), settings_for(tmp_path), service)
    interaction = FakeInteraction()

    async def run_command() -> None:
        await cog.market_sentiment.callback(
            cog,
            interaction,
            symbol=None,
            query="earnings outlook",
            detail=False,
        )

    asyncio.run(run_command())

    assert service.calls == [{"symbol": None, "query": "earnings outlook", "detail": False}]
    assert interaction.followup.messages[0]["content"].startswith("Returned from local cache.")


def test_market_sentiment_cog_sends_neutral_research_followups(tmp_path: Path) -> None:
    service = NeutralResearchStubService()
    cog = MarketSentimentCog(SimpleNamespace(), settings_for(tmp_path), service)
    interaction = FakeInteraction()

    async def run_command() -> None:
        await cog.market_sentiment.callback(
            cog,
            interaction,
            symbol="NQ",
            query="NASDAQ Top companies recent earnings reports May 4th 2026",
            detail=False,
        )

    asyncio.run(run_command())

    assert len(interaction.followup.messages) == 3
    assert "Neutral for now" in interaction.followup.messages[0]["content"]
    assert interaction.followup.messages[0]["embed"].title == "Market Sentiment: NQ"
    assert interaction.followup.messages[1]["content"] == (
        "Neutral for now. Conducting additional research with related searches."
    )
    assert interaction.followup.messages[2]["embed"].title == "Additional Neutral Research"
    assert service.research.calls == [service.report]


def test_market_sentiment_cog_sends_ephemeral_error_after_defer(tmp_path: Path) -> None:
    service = StubMarketSentimentService(error=RuntimeError("boom"))
    cog = MarketSentimentCog(SimpleNamespace(), settings_for(tmp_path), service)
    interaction = FakeInteraction()

    async def run_command() -> None:
        await cog.market_sentiment.callback(
            cog,
            interaction,
            symbol="NQ",
            query=None,
            detail=False,
        )

    asyncio.run(run_command())

    assert interaction.response.deferred is True
    assert interaction.followup.messages == [
        {
            "content": SENTIMENT_SCAN_FAILED_MESSAGE,
            "embed": None,
            "ephemeral": True,
        }
    ]


def test_sentiment_scan_failed_message_suggests_retry() -> None:
    assert "try again" in SENTIMENT_SCAN_FAILED_MESSAGE.lower()


def test_missing_input_message_includes_command_examples() -> None:
    assert "/market-sentiment" in MISSING_MARKET_SENTIMENT_INPUT_MESSAGE
    assert "symbol:NQ" in MISSING_MARKET_SENTIMENT_INPUT_MESSAGE
    assert "query:" in MISSING_MARKET_SENTIMENT_INPUT_MESSAGE


def test_build_missing_market_sentiment_input_embed_is_helpful() -> None:
    embed = build_missing_market_sentiment_input_embed()
    fields = {field.name: field.value for field in embed.fields}

    assert embed.title == MISSING_MARKET_SENTIMENT_INPUT_TITLE
    assert "symbol" in fields["What to enter"].lower()
    assert "query" in fields["What to enter"].lower()
    assert "/market-sentiment symbol:NQ" in fields["Examples"]
    assert "/market-sentiment query:earnings outlook" in fields["Examples"]
    assert "Not financial advice" in embed.footer.text


def test_market_sentiment_cog_handles_unexpected_value_error_gracefully(
    tmp_path: Path,
) -> None:
    service = StubMarketSentimentService(error=ValueError("downstream parsing failed"))
    cog = MarketSentimentCog(SimpleNamespace(), settings_for(tmp_path), service)
    interaction = FakeInteraction()

    async def run_command() -> None:
        await cog.market_sentiment.callback(
            cog,
            interaction,
            symbol="NQ",
            query=None,
            detail=False,
        )

    asyncio.run(run_command())

    assert interaction.response.deferred is True
    assert interaction.followup.messages == [
        {
            "content": SENTIMENT_SCAN_FAILED_MESSAGE,
            "embed": None,
            "ephemeral": True,
        }
    ]


def test_market_sentiment_cog_rejects_missing_symbol_and_query(tmp_path: Path) -> None:
    settings = settings_for(tmp_path)
    cog = MarketSentimentCog(SimpleNamespace(), settings)
    interaction = FakeInteraction()

    async def run_command() -> None:
        await cog.market_sentiment.callback(
            cog,
            interaction,
            symbol="  ",
            query=" @everyone \x00 ",
            detail=False,
        )

    asyncio.run(run_command())

    assert interaction.response.deferred is True
    assert len(interaction.followup.messages) == 1
    message = interaction.followup.messages[0]
    assert message["content"] is None
    assert message["ephemeral"] is True
    assert message["embed"].title == MISSING_MARKET_SENTIMENT_INPUT_TITLE


def test_market_sentiment_cog_rejects_no_inputs_with_helpful_embed(tmp_path: Path) -> None:
    settings = settings_for(tmp_path)
    cog = MarketSentimentCog(SimpleNamespace(), settings)
    interaction = FakeInteraction()

    async def run_command() -> None:
        await cog.market_sentiment.callback(
            cog,
            interaction,
            symbol=None,
            query=None,
            detail=False,
        )

    asyncio.run(run_command())

    assert interaction.response.deferred is True
    assert len(interaction.followup.messages) == 1
    message = interaction.followup.messages[0]
    embed = message["embed"]
    fields = {field.name: field.value for field in embed.fields}
    assert message["content"] is None
    assert message["ephemeral"] is True
    assert embed.title == MISSING_MARKET_SENTIMENT_INPUT_TITLE
    assert "symbol" in fields["What to enter"].lower()
    assert "query" in fields["What to enter"].lower()
    assert "/market-sentiment symbol:NQ" in fields["Examples"]


def test_market_sentiment_service_rejects_missing_symbol_and_query(
    tmp_path: Path,
    monkeypatch,
) -> None:  # type: ignore[no-untyped-def]
    def fake_fetch(query: str, limit: int) -> list[NewsArticle]:
        pytest.fail("missing input should be rejected before fetching news")
        return []

    monkeypatch.setattr(command_module, "fetch_google_news", fake_fetch)
    service = MarketSentimentService(settings_for(tmp_path))

    with pytest.raises(ValueError, match="symbol or query"):
        service.scan(symbol="  ", query=" @everyone \x00 ", detail=False)


def test_market_sentiment_service_uses_cache(tmp_path: Path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    calls = {"count": 0}

    def fake_fetch(_query: str, limit: int) -> list[NewsArticle]:
        calls["count"] += 1
        return []

    monkeypatch.setattr(command_module, "fetch_google_news", fake_fetch)
    service = MarketSentimentService(settings_for(tmp_path))

    first, first_cached = service.scan(symbol="NQ", query=None, detail=False)
    second, second_cached = service.scan(symbol="nq", query=None, detail=False)

    assert first.query == second.query
    assert first_cached is False
    assert second_cached is True
    assert calls["count"] == 1


def test_market_sentiment_service_treats_cached_report_missing_keys_as_miss(
    tmp_path: Path,
    monkeypatch,
) -> None:  # type: ignore[no-untyped-def]
    calls = {"count": 0}

    def fake_fetch(_query: str, limit: int) -> list[NewsArticle]:
        calls["count"] += 1
        return []

    monkeypatch.setattr(command_module, "fetch_google_news", fake_fetch)
    service = MarketSentimentService(settings_for(tmp_path))
    query = "Nasdaq 100 futures market news sentiment"
    key = command_module.make_key("NQ", query, False)
    service.cache.set(key, {"query": query}, ttl_seconds=300)

    report, from_cache = service.scan(symbol="NQ", query=None, detail=False)

    assert from_cache is False
    assert report.query == query
    assert calls["count"] == 1


def test_market_sentiment_service_treats_cached_single_model_report_as_miss(
    tmp_path: Path,
    monkeypatch,
) -> None:  # type: ignore[no-untyped-def]
    calls = {"count": 0}

    def fake_fetch(_query: str, limit: int) -> list[NewsArticle]:
        calls["count"] += 1
        return []

    monkeypatch.setattr(command_module, "fetch_google_news", fake_fetch)
    service = MarketSentimentService(settings_for(tmp_path))
    query = "Nasdaq 100 futures market news sentiment"
    key = command_module.make_key("NQ", query, False)
    old_report = MarketSentimentReport(
        symbol="NQ",
        query=query,
        overall_score=0.1,
        overall_label="neutral",
        confidence=0.1,
        source_count=1,
        signal=MarketSignal.LOW_CONFIDENCE,
        dispersion=0.0,
        model_name="vader",
        explanation="legacy cached report",
        articles=(),
        generated_at=datetime(2026, 5, 4, tzinfo=UTC),
    )
    service.cache.set(key, command_module.report_to_dict(old_report), ttl_seconds=300)

    report, from_cache = service.scan(symbol="NQ", query=None, detail=False)

    assert from_cache is False
    assert report.model_summaries
    assert calls["count"] == 1


def test_market_sentiment_service_handles_nq_symbol(tmp_path: Path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    captured: dict[str, object] = {}

    def fake_fetch(query: str, limit: int) -> list[NewsArticle]:
        captured["query"] = query
        captured["limit"] = limit
        return [
            NewsArticle(
                title="Nasdaq futures rally as chip stocks gain",
                link="https://example.com/nq-rally",
                source="Example Markets",
                published_at=datetime(2026, 4, 30, tzinfo=UTC),
                summary="Tech optimism lifts futures before the open.",
            ),
            NewsArticle(
                title="Treasury yields add risk for growth shares",
                link="https://example.com/yields-risk",
                source="Example Wire",
                published_at=datetime(2026, 4, 30, tzinfo=UTC),
                summary="Investors watch rate-sensitive Nasdaq names.",
            ),
        ]

    monkeypatch.setattr(command_module, "fetch_google_news", fake_fetch)
    service = MarketSentimentService(settings_for(tmp_path))

    report, from_cache = service.scan(symbol="nq", query=None, detail=True)

    assert from_cache is False
    assert captured == {"query": "Nasdaq 100 futures market news sentiment", "limit": 2}
    assert report.symbol == "NQ"
    assert report.query == "Nasdaq 100 futures market news sentiment"
    assert report.source_count == 2
    assert report.model_name == "vader + finbert"
    assert {summary.requested_model for summary in report.model_summaries} == {"vader", "finbert"}
    assert len(report.articles) == 2


def test_market_sentiment_service_limits_over_returned_articles(
    tmp_path: Path,
    monkeypatch,
) -> None:  # type: ignore[no-untyped-def]
    def fake_fetch(_query: str, limit: int) -> list[NewsArticle]:
        assert limit == 2
        titles = [
            "Nasdaq futures rally on chip stock optimism",
            "Bond yields fall as traders price rate cuts",
            "Oil prices climb after supply disruption",
            "Gold demand rises before inflation data",
            "Dollar weakens while global equities advance",
        ]
        return [
            NewsArticle(
                title=title,
                link=f"https://example.com/{index}",
                source="Example Markets",
                published_at=datetime(2026, 4, 30, tzinfo=UTC),
                summary="Stocks rally on optimism.",
            )
            for index, title in enumerate(titles)
        ]

    monkeypatch.setattr(command_module, "fetch_google_news", fake_fetch)
    service = MarketSentimentService(settings_for(tmp_path))

    report, from_cache = service.scan(symbol="nq", query=None, detail=True)

    assert from_cache is False
    assert report.source_count == 2
    assert len(report.articles) == 2


def test_market_sentiment_service_handles_trump_tariffs_china_stocks_query(
    tmp_path: Path,
    monkeypatch,
) -> None:  # type: ignore[no-untyped-def]
    captured: dict[str, object] = {}

    def fake_fetch(query: str, limit: int) -> list[NewsArticle]:
        captured["query"] = query
        captured["limit"] = limit
        return [
            NewsArticle(
                title="Stocks fall as Trump tariff comments renew China trade concerns",
                link="https://example.com/tariffs-stocks",
                source="Example Markets",
                published_at=datetime(2026, 4, 30, tzinfo=UTC),
                summary="Investors weighed tariff risk for US and China exposed shares.",
            ),
            NewsArticle(
                title="China stocks steady while traders assess tariff headlines",
                link="https://example.com/china-stocks",
                source="Example Wire",
                published_at=datetime(2026, 4, 30, tzinfo=UTC),
                summary="Market participants monitored policy signals and global equity futures.",
            ),
        ]

    monkeypatch.setattr(command_module, "fetch_google_news", fake_fetch)
    service = MarketSentimentService(settings_for(tmp_path))

    report, from_cache = service.scan(
        symbol=None,
        query="Trump tariffs China stocks",
        detail=False,
    )
    embed = build_sentiment_embed(report, detail=False)
    fields = {field.name: field.value for field in embed.fields}

    assert from_cache is False
    assert captured == {"query": "Trump tariffs China stocks", "limit": 2}
    assert report.symbol is None
    assert report.query == "Trump tariffs China stocks"
    assert report.source_count == 2
    assert embed.title == "Market Sentiment: Trump tariffs China stocks"
    assert fields["Query used"] == "Trump tariffs China stocks"


def test_market_sentiment_service_uses_explicit_query_when_symbol_is_present(
    tmp_path: Path,
    monkeypatch,
) -> None:  # type: ignore[no-untyped-def]
    user_query = "NASDAQ Top companies recent earnings reports May 4th 2026"
    captured: dict[str, object] = {}

    def fake_fetch(query: str, limit: int) -> list[NewsArticle]:
        captured["query"] = query
        captured["limit"] = limit
        return [
            NewsArticle(
                title="Nasdaq leaders report mixed earnings",
                link="https://example.com/nasdaq-earnings",
                source="Example Markets",
                published_at=datetime(2026, 5, 4, tzinfo=UTC),
                summary="Investors reviewed recent earnings from major Nasdaq companies.",
            )
        ]

    monkeypatch.setattr(command_module, "fetch_google_news", fake_fetch)
    service = MarketSentimentService(settings_for(tmp_path))

    report, from_cache = service.scan(symbol="NQ", query=user_query, detail=False)

    assert from_cache is False
    assert captured == {"query": user_query, "limit": 2}
    assert report.symbol == "NQ"
    assert report.query == user_query


def test_market_sentiment_service_retries_symbol_fallback_when_query_has_no_articles(
    tmp_path: Path,
    monkeypatch,
) -> None:  # type: ignore[no-untyped-def]
    user_query = "NASDAQ Top companies recent earnings reports May 4th 2026"
    captured: list[str] = []

    def fake_fetch(query: str, limit: int) -> list[NewsArticle]:
        captured.append(query)
        if query == user_query:
            return []
        if query == "Nasdaq 100 futures market news sentiment":
            return [
                NewsArticle(
                    title="Nasdaq futures edge higher as tech shares stabilize",
                    link="https://example.com/nasdaq-fallback",
                    source="Example Markets",
                    published_at=datetime(2026, 5, 4, tzinfo=UTC),
                    summary="Investors watched megacap technology shares and rate expectations.",
                )
            ]
        pytest.fail(f"unexpected query: {query}")

    monkeypatch.setattr(command_module, "fetch_google_news", fake_fetch)
    service = MarketSentimentService(settings_for(tmp_path))

    report, from_cache = service.scan(symbol="NQ", query=user_query, detail=False)

    assert from_cache is False
    assert captured == [
        user_query,
        "Nasdaq 100 futures market news sentiment",
    ]
    assert report.symbol == "NQ"
    assert report.query == "Nasdaq 100 futures market news sentiment"
    assert report.source_count == 1


def test_market_sentiment_service_unknown_symbol_uses_single_fallback_query_when_no_articles(
    tmp_path: Path,
    monkeypatch,
) -> None:  # type: ignore[no-untyped-def]
    captured: list[str] = []

    def fake_fetch(query: str, limit: int) -> list[NewsArticle]:
        captured.append(query)
        return []

    monkeypatch.setattr(command_module, "fetch_google_news", fake_fetch)
    service = MarketSentimentService(settings_for(tmp_path))

    report, from_cache = service.scan(symbol="UNKNOWN123", query=None, detail=False)

    assert from_cache is False
    assert captured == ["UNKNOWN123 market news sentiment"]
    assert report.symbol == "UNKNOWN123"
    assert report.query == "UNKNOWN123 market news sentiment"
    assert report.source_count == 0


def test_cog_app_command_error_uses_followup_when_response_done(tmp_path: Path) -> None:
    service = StubMarketSentimentService()
    cog = MarketSentimentCog(SimpleNamespace(), settings_for(tmp_path), service)
    interaction = FakeInteraction()

    async def run() -> None:
        await interaction.response.defer(thinking=True)
        error = command_module.app_commands.CommandOnCooldown(
            cooldown=SimpleNamespace(rate=1, per=30.0),
            retry_after=12.3,
        )
        await cog.cog_app_command_error(interaction, error)

    asyncio.run(run())

    assert interaction.response.messages == []
    assert interaction.followup.messages == [
        {
            "content": "Please wait 13s before scanning again.",
            "embed": None,
            "ephemeral": True,
        }
    ]


def test_cog_app_command_error_uses_response_when_not_done(tmp_path: Path) -> None:
    service = StubMarketSentimentService()
    cog = MarketSentimentCog(SimpleNamespace(), settings_for(tmp_path), service)
    interaction = FakeInteraction()

    async def run() -> None:
        error = command_module.app_commands.CommandOnCooldown(
            cooldown=SimpleNamespace(rate=1, per=30.0),
            retry_after=4.0,
        )
        await cog.cog_app_command_error(interaction, error)

    asyncio.run(run())

    assert interaction.followup.messages == []
    assert interaction.response.messages == [
        {"content": "Please wait 4s before scanning again.", "ephemeral": True}
    ]


def test_market_sentiment_service_handles_xauusd_detail_embed(
    tmp_path: Path,
    monkeypatch,
) -> None:  # type: ignore[no-untyped-def]
    captured: dict[str, object] = {}

    def fake_fetch(query: str, limit: int) -> list[NewsArticle]:
        captured["query"] = query
        captured["limit"] = limit
        titles = [
            "Gold market rally extends on safe haven demand",
            "XAUUSD gains as dollar retreats before inflation data",
            "Central bank buying keeps bullion outlook supported",
            "Precious metals traders watch Treasury yield decline",
            "Gold futures rise while investors hedge policy risk",
            "Spot gold holds higher as markets price rate cuts",
        ]
        return [
            NewsArticle(
                title=title,
                link=f"https://example.com/gold-{index}",
                source="Example Metals",
                published_at=datetime(2026, 4, 30, tzinfo=UTC),
                summary="Bullish gold sentiment rises as XAUUSD gains.",
            )
            for index, title in enumerate(titles)
        ]

    monkeypatch.setattr(command_module, "fetch_google_news", fake_fetch)
    settings = Settings(
        cache_db_path=tmp_path / "cache.sqlite",
        sentiment_cache_ttl_seconds=300,
        article_limit=6,
        top_articles_in_embed=5,
    )
    service = MarketSentimentService(settings)

    report, from_cache = service.scan(symbol="xauusd", query=None, detail=True)
    embed = build_sentiment_embed(report, detail=True)

    detail_fields = [
        field for field in embed.fields if field.name[:2] in {"1.", "2.", "3.", "4.", "5."}
    ]

    assert from_cache is False
    assert captured == {"query": "gold XAUUSD market news sentiment", "limit": 6}
    assert report.symbol == "XAUUSD"
    assert report.query == "gold XAUUSD market news sentiment"
    assert report.source_count == 6
    assert len(report.articles) == 5
    assert len(detail_fields) == 5
    assert embed.title == "Market Sentiment: XAUUSD"


def test_market_sentiment_cog_runs_xauusd_with_detail_true(tmp_path: Path) -> None:
    report = MarketSentimentReport(
        symbol="XAUUSD",
        query="gold XAUUSD market news sentiment",
        overall_score=0.42,
        overall_label="bullish",
        confidence=0.7,
        source_count=5,
        signal=MarketSignal.BULLISH_SENTIMENT,
        dispersion=0.12,
        model_name="vader",
        explanation="context only",
        articles=(),
        generated_at=datetime(2026, 4, 30, tzinfo=UTC),
    )
    service = StubMarketSentimentService(report=report)
    cog = MarketSentimentCog(SimpleNamespace(), settings_for(tmp_path), service)
    interaction = FakeInteraction()

    async def run_command() -> None:
        await cog.market_sentiment.callback(
            cog,
            interaction,
            symbol="XAUUSD",
            query=None,
            detail=True,
        )

    asyncio.run(run_command())

    assert interaction.response.deferred is True
    assert interaction.response.thinking is True
    assert service.calls == [{"symbol": "XAUUSD", "query": None, "detail": True}]
    assert len(interaction.followup.messages) == 1
    message = interaction.followup.messages[0]
    assert message["embed"].title == "Market Sentiment: XAUUSD"
    assert message["ephemeral"] is False
