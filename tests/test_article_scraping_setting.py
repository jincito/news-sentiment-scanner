from __future__ import annotations

from pathlib import Path

import pytest

from news_sentiment_scanner.config.settings import Settings


@pytest.fixture(autouse=True)
def clear_article_scraping_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ENABLE_ARTICLE_SCRAPING", raising=False)


def test_article_scraping_is_disabled_by_default() -> None:
    settings = Settings(_env_file=None)

    assert settings.enable_article_scraping is False


def test_article_scraping_can_be_enabled_from_env_file(tmp_path: Path) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text("ENABLE_ARTICLE_SCRAPING=true\n", encoding="utf-8")

    settings = Settings(_env_file=env_file)

    assert settings.enable_article_scraping is True
