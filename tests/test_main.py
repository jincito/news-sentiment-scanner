from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

from news_sentiment_scanner import main as cli
from news_sentiment_scanner.config.settings import Settings


def test_discord_command_runs_discord_bot(
    tmp_path: Path,
    monkeypatch,
) -> None:  # type: ignore[no-untyped-def]
    settings = Settings(DISCORD_BOT_TOKEN="token", CACHE_DB_PATH=tmp_path / "cache.sqlite")
    called: list[bool] = []

    def fake_run() -> None:
        called.append(True)

    monkeypatch.setattr(cli, "get_settings", lambda: settings)
    monkeypatch.setattr(cli, "configure_logging", lambda _level: None)
    monkeypatch.setattr(cli, "_load_discord_bot", lambda: SimpleNamespace(run=fake_run))

    assert cli.main(["discord"]) == 0
    assert called == [True]


def test_discord_command_configures_logging_before_starting_bot(
    tmp_path: Path,
    monkeypatch,
) -> None:  # type: ignore[no-untyped-def]
    settings = Settings(
        DISCORD_BOT_TOKEN="token",
        LOG_LEVEL="debug",
        CACHE_DB_PATH=tmp_path / "cache.sqlite",
    )
    calls: list[str] = []

    def fake_configure_logging(level: str) -> None:
        calls.append(f"log:{level}")

    def fake_run() -> None:
        calls.append("run")

    monkeypatch.setattr(cli, "get_settings", lambda: settings)
    monkeypatch.setattr(cli, "configure_logging", fake_configure_logging)
    monkeypatch.setattr(cli, "_load_discord_bot", lambda: SimpleNamespace(run=fake_run))

    assert cli.main(["discord"]) == 0
    assert calls == ["log:DEBUG", "run"]


def test_discord_command_returns_error_when_bot_runner_fails(
    tmp_path: Path,
    monkeypatch,
    capsys,
) -> None:  # type: ignore[no-untyped-def]
    settings = Settings(DISCORD_BOT_TOKEN="token", CACHE_DB_PATH=tmp_path / "cache.sqlite")

    def fake_run() -> None:
        raise RuntimeError("DISCORD_BOT_TOKEN is required to run the Discord bot.")

    monkeypatch.setattr(cli, "get_settings", lambda: settings)
    monkeypatch.setattr(cli, "configure_logging", lambda _level: None)
    monkeypatch.setattr(cli, "_load_discord_bot", lambda: SimpleNamespace(run=fake_run))

    assert cli.main(["discord"]) == 1
    assert "DISCORD_BOT_TOKEN is required" in capsys.readouterr().out


def test_unknown_command_returns_usage_error(capsys) -> None:  # type: ignore[no-untyped-def]
    assert cli.main(["bogus"]) == 2

    captured = capsys.readouterr()
    assert "usage:" in captured.err
    assert "invalid choice" in captured.err
    assert "discord" in captured.err
    assert "Run the local Discord bot" in captured.err


def test_missing_command_prints_help(capsys) -> None:  # type: ignore[no-untyped-def]
    assert cli.main([]) == 2

    captured = capsys.readouterr()
    assert "usage:" in captured.out
    assert "discord" in captured.out


def test_importing_main_module_does_not_require_discord_token() -> None:
    script = (
        "import os\n"
        "os.environ.pop('DISCORD_BOT_TOKEN', None)\n"
        "import news_sentiment_scanner.main\n"
    )
    result = subprocess.run(
        [sys.executable, "-c", script],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr


def test_importing_main_module_does_not_import_discord_runner() -> None:
    script = (
        "import os\n"
        "import sys\n"
        "os.environ.pop('DISCORD_BOT_TOKEN', None)\n"
        "import news_sentiment_scanner.main\n"
        "assert 'news_sentiment_scanner.app.discord_bot' not in sys.modules\n"
    )
    result = subprocess.run(
        [sys.executable, "-c", script],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr


def test_main_module_help_lists_discord_command() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "news_sentiment_scanner.main", "--help"],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0
    assert "discord" in result.stdout
