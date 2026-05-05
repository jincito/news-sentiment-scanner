from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError

from news_sentiment_scanner.config.settings import PROJECT_ROOT, Settings, get_settings

SETTINGS_ENV_VARS = [
    "DISCORD_BOT_TOKEN",
    "DISCORD_GUILD_ID",
    "SENTIMENT_CACHE_TTL_SECONDS",
    "SENTIMENT_MODEL",
    "ENABLE_ARTICLE_SCRAPING",
    "LOG_LEVEL",
    "CACHE_DB_PATH",
    "USER_COOLDOWN_SECONDS",
    "MAX_QUERY_LENGTH",
    "ARTICLE_LIMIT",
    "TOP_ARTICLES_IN_EMBED",
    "NEUTRAL_RESEARCH_ENABLED",
    "NEUTRAL_RESEARCH_AGENT_URL",
    "NEUTRAL_RESEARCH_TIMEOUT_SECONDS",
]


@pytest.fixture(autouse=True)
def clear_settings_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in SETTINGS_ENV_VARS:
        monkeypatch.delenv(name, raising=False)
    get_settings.cache_clear()


def test_settings_defaults_disable_article_scraping() -> None:
    settings = Settings(_env_file=None)

    assert settings.discord_bot_token == ""
    assert settings.discord_guild_id is None
    assert settings.sentiment_cache_ttl_seconds == 300
    assert settings.sentiment_model == "vader"
    assert settings.enable_article_scraping is False
    assert settings.log_level == "INFO"
    assert settings.cache_db_path == PROJECT_ROOT / "data" / "cache.sqlite"
    assert settings.user_cooldown_seconds == 30
    assert settings.max_query_length == 200
    assert settings.article_limit == 10
    assert settings.top_articles_in_embed == 5
    assert settings.neutral_research_enabled is True
    assert settings.neutral_research_agent_url == ""
    assert settings.neutral_research_timeout_seconds == 10.0


def test_settings_loads_env_file(tmp_path: Path) -> None:
    env_file = tmp_path / ".env"
    cache_path = tmp_path / "sentiment.sqlite"
    env_file.write_text(
        "\n".join(
            [
                "DISCORD_BOT_TOKEN=token-from-env-file",
                "DISCORD_GUILD_ID=123456789",
                "SENTIMENT_CACHE_TTL_SECONDS=120",
                "SENTIMENT_MODEL=FINBERT",
                "ENABLE_ARTICLE_SCRAPING=true",
                "LOG_LEVEL=debug",
                f"CACHE_DB_PATH={cache_path}",
                "USER_COOLDOWN_SECONDS=45",
                "MAX_QUERY_LENGTH=150",
                "ARTICLE_LIMIT=7",
                "TOP_ARTICLES_IN_EMBED=4",
                "NEUTRAL_RESEARCH_ENABLED=false",
                "NEUTRAL_RESEARCH_AGENT_URL=http://localhost:8000/research",
                "NEUTRAL_RESEARCH_TIMEOUT_SECONDS=3.5",
            ]
        ),
        encoding="utf-8",
    )

    settings = Settings(_env_file=env_file)

    assert settings.discord_bot_token == "token-from-env-file"
    assert settings.discord_guild_id == 123456789
    assert settings.sentiment_cache_ttl_seconds == 120
    assert settings.sentiment_model == "finbert"
    assert settings.enable_article_scraping is True
    assert settings.log_level == "DEBUG"
    assert settings.cache_db_path == cache_path
    assert settings.user_cooldown_seconds == 45
    assert settings.max_query_length == 150
    assert settings.article_limit == 7
    assert settings.top_articles_in_embed == 4
    assert settings.neutral_research_enabled is False
    assert settings.neutral_research_agent_url == "http://localhost:8000/research"
    assert settings.neutral_research_timeout_seconds == 3.5


def test_settings_loads_environment_variables(monkeypatch: pytest.MonkeyPatch) -> None:
    cache_path = Path("custom-cache.sqlite")
    monkeypatch.setenv("DISCORD_BOT_TOKEN", "token-from-env")
    monkeypatch.setenv("DISCORD_GUILD_ID", "987654321")
    monkeypatch.setenv("SENTIMENT_CACHE_TTL_SECONDS", "600")
    monkeypatch.setenv("SENTIMENT_MODEL", "FINBERT")
    monkeypatch.setenv("ENABLE_ARTICLE_SCRAPING", "1")
    monkeypatch.setenv("LOG_LEVEL", "warning")
    monkeypatch.setenv("CACHE_DB_PATH", str(cache_path))
    monkeypatch.setenv("NEUTRAL_RESEARCH_ENABLED", "0")
    monkeypatch.setenv("NEUTRAL_RESEARCH_AGENT_URL", "http://localhost:9000/agent")
    monkeypatch.setenv("NEUTRAL_RESEARCH_TIMEOUT_SECONDS", "2")

    settings = Settings(_env_file=None)

    assert settings.discord_bot_token == "token-from-env"
    assert settings.discord_guild_id == 987654321
    assert settings.sentiment_cache_ttl_seconds == 600
    assert settings.sentiment_model == "finbert"
    assert settings.enable_article_scraping is True
    assert settings.log_level == "WARNING"
    assert settings.cache_db_path == cache_path
    assert settings.neutral_research_enabled is False
    assert settings.neutral_research_agent_url == "http://localhost:9000/agent"
    assert settings.neutral_research_timeout_seconds == 2


def test_discord_bot_token_loads_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DISCORD_BOT_TOKEN", "discord-token")

    settings = Settings(_env_file=None)

    assert settings.discord_bot_token == "discord-token"


def test_settings_treats_empty_discord_guild_id_as_none(tmp_path: Path) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text("DISCORD_GUILD_ID=\n", encoding="utf-8")

    settings = Settings(_env_file=env_file)

    assert settings.discord_guild_id is None


def test_settings_rejects_invalid_sentiment_model() -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, sentiment_model="textblob")


def test_settings_rejects_invalid_sentiment_model_from_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("SENTIMENT_MODEL", "textblob")

    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_settings_rejects_invalid_log_level() -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, log_level="verbose")


def test_get_settings_returns_cached_instance(monkeypatch: pytest.MonkeyPatch) -> None:
    get_settings.cache_clear()
    monkeypatch.setenv("DISCORD_BOT_TOKEN", "cached-token")

    first = get_settings()
    monkeypatch.setenv("DISCORD_BOT_TOKEN", "updated-token")
    second = get_settings()

    assert first is second
    assert first.discord_bot_token == "cached-token"

    get_settings.cache_clear()
    assert get_settings().discord_bot_token == "updated-token"
