from __future__ import annotations

import sqlite3
from datetime import UTC, datetime
from pathlib import Path

from fastapi.testclient import TestClient

from news_sentiment_scanner.app.api import create_app
from news_sentiment_scanner.config.settings import Settings
from news_sentiment_scanner.ingestion.google_news import NewsArticle
from news_sentiment_scanner.services.market_sentiment import MarketSentimentService
from news_sentiment_scanner.signals.aggregator import MarketSentimentReport, ScoredArticle
from news_sentiment_scanner.signals.market_signal import MarketSignal

HEADERS = {
    "X-App-Client": "ios",
    "X-App-Version": "0.1.0",
}


def settings_for(tmp_path: Path, **overrides: object) -> Settings:
    values = {
        "cache_db_path": tmp_path / "cache.sqlite",
        "sentiment_cache_ttl_seconds": 300,
        "article_limit": 2,
        "top_articles_in_embed": 3,
        "api_rate_limit_requests": 30,
        "api_rate_limit_window_seconds": 300,
        "api_scan_timeout_seconds": 5,
    }
    values.update(overrides)
    return Settings(_env_file=None, **values)


def report_for_api() -> MarketSentimentReport:
    return MarketSentimentReport(
        symbol="NQ",
        query="Nasdaq 100 futures market news sentiment",
        overall_score=0.12,
        overall_label="neutral",
        confidence=0.54,
        source_count=1,
        signal=MarketSignal.NEUTRAL_SENTIMENT,
        dispersion=0.08,
        model_name="vader",
        explanation="Scored recent articles with VADER.",
        articles=(
            ScoredArticle(
                title="Nasdaq futures steady before earnings",
                link="https://example.com/nq",
                source="Example Markets",
                published_at=datetime(2026, 5, 5, tzinfo=UTC),
                summary="",
                score=0.03,
                label="neutral",
                confidence=0.6,
            ),
        ),
        generated_at=datetime(2026, 5, 5, tzinfo=UTC),
    )


class StubService:
    def __init__(self, *, from_cache: bool = False) -> None:
        self.calls: list[dict[str, object]] = []
        self.from_cache = from_cache

    def scan(
        self,
        *,
        symbol: str | None,
        query: str | None,
        detail: bool,
    ) -> tuple[MarketSentimentReport, bool]:
        self.calls.append({"symbol": symbol, "query": query, "detail": detail})
        return report_for_api(), self.from_cache


def test_healthz_returns_ok_version_and_app_env(tmp_path: Path) -> None:
    app = create_app(settings_for(tmp_path, app_env="production"))
    client = TestClient(app)

    response = client.get("/healthz")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "version": "0.1.0",
        "app_env": "production",
    }


def test_valid_scan_returns_mobile_report_contract(tmp_path: Path) -> None:
    app = create_app(settings_for(tmp_path))
    service = StubService()
    app.state.service = service
    client = TestClient(app)

    response = client.post(
        "/v1/sentiment/scan",
        headers=HEADERS,
        json={"symbol": "NQ", "query": None, "detail": True},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["from_cache"] is False
    assert payload["verdict"] == "Neutral"
    assert payload["report"]["symbol"] == "NQ"
    assert payload["report"]["signal"] == "neutral sentiment"
    assert payload["report"]["articles"][0]["url"] == "https://example.com/nq"
    assert payload["report"]["articles"][0]["sentiment_label"] == "neutral"
    assert service.calls == [{"symbol": "NQ", "query": None, "detail": True}]


def test_scan_requires_mobile_client_headers(tmp_path: Path) -> None:
    app = create_app(settings_for(tmp_path))
    client = TestClient(app)

    response = client.post(
        "/v1/sentiment/scan",
        json={"symbol": "NQ", "query": None, "detail": True},
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "invalid_client"


def test_scan_request_validation_returns_structured_error(tmp_path: Path) -> None:
    app = create_app(settings_for(tmp_path))
    client = TestClient(app)

    response = client.post(
        "/v1/sentiment/scan",
        headers=HEADERS,
        json={"symbol": None, "query": None, "detail": True},
    )

    assert response.status_code == 422
    assert response.json() == {
        "error": {
            "code": "validation_error",
            "message": "Invalid request.",
        }
    }


def test_empty_upstream_news_returns_safe_low_confidence_response(tmp_path: Path) -> None:
    app = create_app(settings_for(tmp_path))
    app.state.service = MarketSentimentService(
        settings_for(tmp_path),
        fetch_news=lambda _query, limit: [],
    )
    client = TestClient(app)

    response = client.post(
        "/v1/sentiment/scan",
        headers=HEADERS,
        json={"symbol": "UNKNOWN123", "query": None, "detail": True},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["verdict"] == "Low Confidence"
    assert payload["report"]["source_count"] == 0
    assert payload["report"]["signal"] == "low confidence"


def test_scan_cache_miss_then_hit(tmp_path: Path) -> None:
    calls = {"count": 0}

    def fake_fetch(_query: str, limit: int) -> list[NewsArticle]:
        calls["count"] += 1
        return [
            NewsArticle(
                title="Nasdaq rises on tech optimism",
                link="https://example.com/nq-cache",
                source="Example Markets",
                published_at=datetime(2026, 5, 5, tzinfo=UTC),
                summary="Investors watch earnings.",
            )
        ]

    app_settings = settings_for(tmp_path)
    app = create_app(app_settings)
    app.state.service = MarketSentimentService(app_settings, fetch_news=fake_fetch)
    client = TestClient(app)
    body = {"symbol": "NQ", "query": None, "detail": True}

    first = client.post("/v1/sentiment/scan", headers=HEADERS, json=body)
    second = client.post("/v1/sentiment/scan", headers=HEADERS, json=body)

    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json()["from_cache"] is False
    assert second.json()["from_cache"] is True
    assert calls["count"] == 1


def test_scan_rate_limit_returns_429(tmp_path: Path) -> None:
    app = create_app(settings_for(tmp_path, api_rate_limit_requests=1))
    app.state.service = StubService()
    client = TestClient(app)
    body = {"symbol": "NQ", "query": None, "detail": True}

    first = client.post("/v1/sentiment/scan", headers=HEADERS, json=body)
    second = client.post("/v1/sentiment/scan", headers=HEADERS, json=body)

    assert first.status_code == 200
    assert second.status_code == 429
    assert second.json()["error"]["code"] == "rate_limited"
    assert "Retry-After" in second.headers


def test_optional_app_key_is_checked_when_configured(tmp_path: Path) -> None:
    app = create_app(settings_for(tmp_path, api_app_key="public-preview-key"))
    client = TestClient(app)

    response = client.post(
        "/v1/sentiment/scan",
        headers=HEADERS,
        json={"symbol": "NQ", "query": None, "detail": True},
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "invalid_app_key"


def test_event_store_hashes_custom_queries(tmp_path: Path) -> None:
    settings = settings_for(tmp_path)
    service = MarketSentimentService(
        settings,
        fetch_news=lambda _query, limit: [
            NewsArticle(
                title="Markets wait for Fed decision",
                link="https://example.com/fed",
                source="Example Wire",
                published_at=datetime(2026, 5, 5, tzinfo=UTC),
                summary="Stocks are little changed.",
            )
        ],
    )

    service.scan(symbol=None, query="very specific custom earnings surprise query", detail=True)

    with sqlite3.connect(settings.cache_db_path) as conn:
        row = conn.execute("SELECT query FROM sentiment_events").fetchone()

    assert row is not None
    stored_query = str(row[0])
    assert stored_query.startswith("custom-query:")
    assert "very specific" not in stored_query
    assert "earnings surprise" not in stored_query
