# PRD-02 — Configuration and Logging

## Objective

Add environment-driven settings and centralized logging for the Discord MVP.

## Acceptance Criteria

- Settings load from `.env` and environment variables.
- Missing required Discord token causes a clear startup error only when running the bot.
- Defaults are safe for local MVP.
- Logging is configured once and used across modules.

## Files

- `news_sentiment_scanner/config/settings.py`
- `news_sentiment_scanner/utils/logging_config.py`

## Tasks

- [x] Create `Settings` class using `pydantic-settings`
- [x] Add `discord_bot_token` setting from `DISCORD_BOT_TOKEN`
- [x] Add optional `discord_guild_id` setting from `DISCORD_GUILD_ID`
- [x] Add `sentiment_cache_ttl_seconds` setting with default `300`
- [x] Add `sentiment_model` setting with default `vader`
- [x] Add `enable_article_scraping` setting with default `false`
- [x] Add `log_level` setting with default `INFO`
- [x] Add `cache_db_path` setting with default `data/cache.sqlite`
- [x] Add validation for allowed sentiment models: `vader` and `finbert`
- [x] Create a reusable `get_settings()` function with caching
- [x] Create `configure_logging(level: str) -> None`
- [x] Ensure log output includes timestamp, level, logger name, and message
- [x] Add minimal tests or import checks for settings and logging if practical
