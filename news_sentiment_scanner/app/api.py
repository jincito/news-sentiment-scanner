"""FastAPI app for the iPhone market sentiment MVP."""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from typing import Annotated

import anyio
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from news_sentiment_scanner import __version__
from news_sentiment_scanner.app.schemas import (
    ArticleResponse,
    ErrorResponse,
    HealthResponse,
    MarketReportResponse,
    SentimentScanRequest,
    SentimentScanResponse,
)
from news_sentiment_scanner.config.settings import Settings, get_settings
from news_sentiment_scanner.services.market_sentiment import MarketSentimentService
from news_sentiment_scanner.signals.aggregator import MarketSentimentReport
from news_sentiment_scanner.signals.market_signal import MarketSignal

logger = logging.getLogger(__name__)


@dataclass
class _RateLimitBucket:
    count: int
    reset_at: float


class InMemoryRateLimiter:
    """Small fixed-window limiter for single-process v1 deployments."""

    def __init__(self, *, requests: int, window_seconds: int) -> None:
        self.requests = requests
        self.window_seconds = window_seconds
        self._buckets: dict[str, _RateLimitBucket] = {}

    def check(self, key: str) -> int | None:
        now = time.monotonic()
        bucket = self._buckets.get(key)
        if bucket is None or bucket.reset_at <= now:
            self._buckets[key] = _RateLimitBucket(count=1, reset_at=now + self.window_seconds)
            return None
        if bucket.count >= self.requests:
            return max(1, int(bucket.reset_at - now))
        bucket.count += 1
        return None


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create the FastAPI app with environment-driven middleware."""
    resolved_settings = settings if settings is not None else get_settings()
    app = FastAPI(
        title="News Sentiment Scanner API",
        version=__version__,
        docs_url="/docs" if resolved_settings.app_env != "production" else None,
        redoc_url=None,
    )
    app.state.settings = resolved_settings
    app.state.service = MarketSentimentService(resolved_settings)
    app.state.rate_limiter = InMemoryRateLimiter(
        requests=resolved_settings.api_rate_limit_requests,
        window_seconds=resolved_settings.api_rate_limit_window_seconds,
    )

    if resolved_settings.api_cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=resolved_settings.api_cors_origins,
            allow_credentials=False,
            allow_methods=["GET", "POST"],
            allow_headers=["Content-Type", "X-App-Client", "X-App-Version", "X-App-Key"],
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        _request: Request,
        _exc: RequestValidationError,
    ) -> JSONResponse:
        return _error_response(422, "validation_error", "Invalid request.")

    @app.exception_handler(HTTPException)
    async def http_exception_handler(
        _request: Request,
        exc: HTTPException,
    ) -> JSONResponse:
        if isinstance(exc.detail, dict) and "error" in exc.detail:
            return JSONResponse(
                status_code=exc.status_code,
                content=exc.detail,
                headers=exc.headers,
            )
        return _error_response(exc.status_code, "request_error", str(exc.detail))

    @app.get("/healthz", response_model=HealthResponse)
    async def healthz(request: Request) -> HealthResponse:
        current_settings: Settings = request.app.state.settings
        return HealthResponse(
            status="ok",
            version=__version__,
            app_env=current_settings.app_env,
        )

    @app.post("/v1/sentiment/scan", response_model=SentimentScanResponse)
    async def scan_sentiment(
        payload: SentimentScanRequest,
        request: Request,
        x_app_client: Annotated[str | None, Header(alias="X-App-Client")] = None,
        x_app_version: Annotated[str | None, Header(alias="X-App-Version")] = None,
        x_app_key: Annotated[str | None, Header(alias="X-App-Key")] = None,
    ) -> SentimentScanResponse:
        current_settings: Settings = request.app.state.settings
        _validate_client_headers(
            settings=current_settings,
            client=x_app_client,
            version=x_app_version,
            app_key=x_app_key,
        )
        retry_after = request.app.state.rate_limiter.check(
            _rate_limit_key(request, x_app_client, "/v1/sentiment/scan")
        )
        if retry_after is not None:
            raise _api_error(
                429,
                "rate_limited",
                "Too many market scans. Please wait a moment and try again.",
                headers={"Retry-After": str(retry_after)},
            )

        logger.info(
            "mobile sentiment scan requested client=%s version=%s has_symbol=%s has_custom_query=%s",
            (x_app_client or "").lower(),
            x_app_version or "unknown",
            bool(payload.symbol),
            bool(payload.query),
        )
        service: MarketSentimentService = request.app.state.service
        try:
            with anyio.fail_after(current_settings.api_scan_timeout_seconds):
                report, from_cache = await anyio.to_thread.run_sync(
                    lambda: service.scan(
                        symbol=payload.symbol,
                        query=payload.query,
                        detail=payload.detail,
                    )
                )
        except TimeoutError as exc:
            raise _api_error(
                504,
                "scan_timeout",
                "Market scan took too long. Please try again.",
            ) from exc
        except ValueError as exc:
            raise _api_error(400, "invalid_scan_request", str(exc)) from exc
        except Exception as exc:
            logger.exception(
                "mobile sentiment scan failed client=%s version=%s has_symbol=%s has_custom_query=%s",
                (x_app_client or "").lower(),
                x_app_version or "unknown",
                bool(payload.symbol),
                bool(payload.query),
            )
            raise _api_error(
                503,
                "scan_unavailable",
                "Market scan is temporarily unavailable. Please try again.",
            ) from exc

        return SentimentScanResponse(
            report=_report_response(report, include_articles=payload.detail),
            verdict=_mobile_verdict(report),
            from_cache=from_cache,
        )

    return app


def _error_response(status_code: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=ErrorResponse(error={"code": code, "message": message}).model_dump(),
    )


def _api_error(
    status_code: int,
    code: str,
    message: str,
    *,
    headers: dict[str, str] | None = None,
) -> HTTPException:
    return HTTPException(
        status_code=status_code,
        detail=ErrorResponse(error={"code": code, "message": message}).model_dump(),
        headers=headers,
    )


def _validate_client_headers(
    *,
    settings: Settings,
    client: str | None,
    version: str | None,
    app_key: str | None,
) -> None:
    normalized_client = (client or "").strip().lower()
    if normalized_client != settings.api_allowed_client:
        logger.warning("rejected mobile API request with invalid client header")
        raise _api_error(403, "invalid_client", "Invalid app client.")
    if not (version or "").strip():
        logger.warning("rejected mobile API request with missing app version")
        raise _api_error(403, "invalid_client_version", "Missing app version.")
    if settings.api_app_key and app_key != settings.api_app_key:
        logger.warning("rejected mobile API request with invalid app key")
        raise _api_error(403, "invalid_app_key", "Invalid app key.")


def _rate_limit_key(request: Request, client: str | None, route: str) -> str:
    forwarded_for = request.headers.get("x-forwarded-for", "")
    ip = forwarded_for.split(",", 1)[0].strip()
    if not ip and request.client is not None:
        ip = request.client.host
    return f"{route}:{(client or '').strip().lower()}:{ip or 'unknown'}"


def _report_response(
    report: MarketSentimentReport,
    *,
    include_articles: bool,
) -> MarketReportResponse:
    articles = [
        ArticleResponse(
            title=article.title,
            source=article.source,
            url=article.link,
            published_at=article.published_at,
            sentiment_label=article.label,
            score=article.score,
        )
        for article in report.articles
    ] if include_articles else []
    return MarketReportResponse(
        symbol=report.symbol,
        query=report.query,
        overall_score=report.overall_score,
        overall_label=report.overall_label,
        confidence=report.confidence,
        source_count=report.source_count,
        signal=report.signal.value,
        dispersion=report.dispersion,
        model_name=report.model_name,
        explanation=report.explanation,
        articles=articles,
        generated_at=report.generated_at,
    )


def _mobile_verdict(report: MarketSentimentReport) -> str:
    if report.signal == MarketSignal.LOW_CONFIDENCE:
        return "Low Confidence"
    if report.signal == MarketSignal.MIXED_SENTIMENT:
        return "Mixed"
    if report.overall_label == "bullish":
        return "Bullish"
    if report.overall_label == "bearish":
        return "Bearish"
    return "Neutral"


app = create_app()
