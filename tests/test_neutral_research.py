from __future__ import annotations

from datetime import UTC, datetime
from types import SimpleNamespace

from news_sentiment_scanner.ingestion.google_news import NewsArticle
from news_sentiment_scanner.research import neutral_research
from news_sentiment_scanner.research.neutral_research import (
    NeutralResearchService,
    build_related_queries,
)
from news_sentiment_scanner.signals.aggregator import MarketSentimentReport
from news_sentiment_scanner.signals.market_signal import MarketSignal


def neutral_report() -> MarketSentimentReport:
    return MarketSentimentReport(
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


def test_build_related_queries_includes_symbol_context() -> None:
    queries = build_related_queries("  Nasdaq earnings  ", "NQ")

    assert queries == (
        "Nasdaq earnings",
        "Nasdaq earnings market reaction",
        "Nasdaq earnings analyst outlook",
        "NQ Nasdaq earnings stock market impact",
    )


def test_neutral_research_falls_back_to_related_google_news(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    calls: list[str] = []

    def fake_fetch(query: str, limit: int) -> list[NewsArticle]:
        calls.append(query)
        assert limit == 3
        return [
            NewsArticle(
                title=f"{query} update",
                link=f"https://example.com/{len(calls)}",
                source="Example Wire",
                published_at=datetime(2026, 5, 4, tzinfo=UTC),
                summary="Market participants weighed a neutral setup.",
            )
        ]

    monkeypatch.setattr(neutral_research, "fetch_google_news", fake_fetch)
    result = NeutralResearchService().research(neutral_report())

    assert result.agent_used is False
    assert "neutral for now" in result.summary
    assert len(result.related_queries) == 4
    assert len(result.articles) == 4


def test_neutral_research_uses_agent_summary_when_configured(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    captured: dict[str, object] = {}

    def fake_fetch(_query: str, _limit: int = 3, *, limit: int = 3) -> list[NewsArticle]:
        del _limit, limit
        return []

    def fake_post(url: str, *, json: dict[str, object], timeout: float) -> object:
        captured["url"] = url
        captured["payload"] = json
        captured["timeout"] = timeout
        return SimpleNamespace(
            raise_for_status=lambda: None,
            json=lambda: {"summary": "Agent found no decisive catalyst yet."},
            text="",
        )

    monkeypatch.setattr(neutral_research, "fetch_google_news", fake_fetch)
    monkeypatch.setattr(neutral_research.requests, "post", fake_post)

    result = NeutralResearchService(
        agent_url="http://localhost:8000/research",
        timeout_seconds=2.5,
    ).research(neutral_report())

    assert result.agent_used is True
    assert result.summary == "Agent found no decisive catalyst yet."
    assert captured["url"] == "http://localhost:8000/research"
    assert captured["timeout"] == 2.5
    assert captured["payload"]["task"] == "research_neutral_market_sentiment"
