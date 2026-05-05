"""Application settings loaded from environment and .env."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import AliasChoices, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    """Runtime configuration for the news sentiment scanner."""

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    discord_bot_token: str = Field(
        default="",
        validation_alias="DISCORD_BOT_TOKEN",
        repr=False,
        description="Discord bot token.",
    )
    discord_guild_id: int | None = Field(
        default=None,
        validation_alias=AliasChoices("discord_guild_id", "DISCORD_GUILD_ID"),
        description="Optional guild for instant slash sync; None = global sync.",
    )
    sentiment_cache_ttl_seconds: int = Field(
        default=300,
        validation_alias=AliasChoices(
            "sentiment_cache_ttl_seconds",
            "SENTIMENT_CACHE_TTL_SECONDS",
        ),
        ge=0,
        description="Cache TTL for /market-sentiment results.",
    )
    sentiment_model: Literal["vader", "finbert"] = Field(
        default="vader",
        validation_alias=AliasChoices("sentiment_model", "SENTIMENT_MODEL"),
        description="Active sentiment model.",
    )
    enable_article_scraping: bool = Field(
        default=False,
        validation_alias=AliasChoices("enable_article_scraping", "ENABLE_ARTICLE_SCRAPING"),
        description="Off by default to keep slash commands fast.",
    )
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = Field(
        default="INFO",
        validation_alias=AliasChoices("log_level", "LOG_LEVEL"),
        description="Root logger level.",
    )
    cache_db_path: Path = Field(
        default=PROJECT_ROOT / "data" / "cache.sqlite",
        validation_alias=AliasChoices("cache_db_path", "CACHE_DB_PATH"),
        description="Path to the SQLite cache database.",
    )
    user_cooldown_seconds: int = Field(
        default=30,
        ge=0,
        description="Per-user cooldown between slash commands.",
    )
    max_query_length: int = Field(
        default=200,
        ge=1,
        description="Hard cap on user-supplied query length.",
    )
    article_limit: int = Field(
        default=10,
        ge=1,
        le=50,
        description="Articles fetched per command.",
    )
    top_articles_in_embed: int = Field(
        default=5,
        ge=1,
        le=10,
        description="Top scored articles surfaced in detail.",
    )
    neutral_research_enabled: bool = Field(
        default=True,
        validation_alias=AliasChoices("neutral_research_enabled", "NEUTRAL_RESEARCH_ENABLED"),
        description="Run follow-up research when VADER and FinBERT compare neutral.",
    )
    neutral_research_agent_url: str = Field(
        default="",
        validation_alias=AliasChoices("neutral_research_agent_url", "NEUTRAL_RESEARCH_AGENT_URL"),
        description="Optional local/free web-search agent endpoint for neutral follow-up research.",
    )
    neutral_research_timeout_seconds: float = Field(
        default=10.0,
        validation_alias=AliasChoices(
            "neutral_research_timeout_seconds",
            "NEUTRAL_RESEARCH_TIMEOUT_SECONDS",
        ),
        ge=0.1,
        description="Timeout for the neutral research agent request.",
    )
    app_env: Literal["development", "staging", "production"] = Field(
        default="production",
        validation_alias=AliasChoices("app_env", "APP_ENV"),
        description="Runtime environment exposed by the HTTP health endpoint.",
    )
    api_cors_origins: list[str] = Field(
        default_factory=list,
        validation_alias=AliasChoices("api_cors_origins", "API_CORS_ORIGINS"),
        description="Comma-separated list of allowed CORS origins for browser/debug clients.",
    )
    api_allowed_client: str = Field(
        default="ios",
        validation_alias=AliasChoices("api_allowed_client", "API_ALLOWED_CLIENT"),
        description="Required X-App-Client header value for mobile API requests.",
    )
    api_app_key: str = Field(
        default="",
        validation_alias=AliasChoices("api_app_key", "API_APP_KEY"),
        repr=False,
        description="Optional public app key used only as a light abuse barrier.",
    )
    api_rate_limit_requests: int = Field(
        default=30,
        ge=1,
        validation_alias=AliasChoices("api_rate_limit_requests", "API_RATE_LIMIT_REQUESTS"),
        description="Requests allowed per client/window for the HTTP API.",
    )
    api_rate_limit_window_seconds: int = Field(
        default=300,
        ge=1,
        validation_alias=AliasChoices(
            "api_rate_limit_window_seconds",
            "API_RATE_LIMIT_WINDOW_SECONDS",
        ),
        description="Rate limit window in seconds for the HTTP API.",
    )
    api_scan_timeout_seconds: float = Field(
        default=20.0,
        ge=1.0,
        validation_alias=AliasChoices("api_scan_timeout_seconds", "API_SCAN_TIMEOUT_SECONDS"),
        description="Maximum time to wait for a mobile API sentiment scan.",
    )

    @field_validator("discord_guild_id", mode="before")
    @classmethod
    def _empty_guild_to_none(cls, value: object) -> object:
        if value in ("", None):
            return None
        return value

    @field_validator("sentiment_model", mode="before")
    @classmethod
    def _normalize_sentiment_model(cls, value: object) -> object:
        if isinstance(value, str):
            return value.lower()
        return value

    @field_validator("log_level", mode="before")
    @classmethod
    def _normalize_log_level(cls, value: object) -> object:
        if isinstance(value, str):
            return value.upper()
        return value

    @field_validator("app_env", mode="before")
    @classmethod
    def _normalize_app_env(cls, value: object) -> object:
        if isinstance(value, str):
            return value.lower()
        return value

    @field_validator("api_cors_origins", mode="before")
    @classmethod
    def _parse_api_cors_origins(cls, value: object) -> object:
        if value in ("", None):
            return []
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @field_validator("api_allowed_client", mode="before")
    @classmethod
    def _normalize_api_allowed_client(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip().lower()
        return value


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the cached application settings instance."""
    return Settings()
