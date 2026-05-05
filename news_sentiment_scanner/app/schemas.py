"""Pydantic schemas for the mobile HTTP API."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator


class ErrorBody(BaseModel):
    """Stable API error payload."""

    code: str
    message: str


class ErrorResponse(BaseModel):
    """Stable API error envelope."""

    error: ErrorBody


class HealthResponse(BaseModel):
    """Health endpoint response."""

    status: Literal["ok"]
    version: str
    app_env: str


class SentimentScanRequest(BaseModel):
    """Mobile sentiment scan request."""

    symbol: str | None = Field(default=None, max_length=24)
    query: str | None = Field(default=None, max_length=200)
    detail: bool = True

    @field_validator("symbol", "query", mode="before")
    @classmethod
    def _blank_to_none(cls, value: object) -> object:
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @model_validator(mode="after")
    def _requires_symbol_or_query(self) -> SentimentScanRequest:
        if self.symbol is None and self.query is None:
            raise ValueError("Provide a symbol or query for the sentiment scan.")
        return self


class ArticleResponse(BaseModel):
    """Scored article shape for the iPhone app."""

    title: str
    source: str
    url: str
    published_at: datetime
    sentiment_label: str
    score: float


class MarketReportResponse(BaseModel):
    """Mobile-safe market sentiment report."""

    symbol: str | None
    query: str
    overall_score: float
    overall_label: str
    confidence: float
    source_count: int
    signal: str
    dispersion: float
    model_name: str
    explanation: str
    articles: list[ArticleResponse]
    generated_at: datetime


class SentimentScanResponse(BaseModel):
    """Sentiment scan response envelope."""

    report: MarketReportResponse
    verdict: str
    from_cache: bool
