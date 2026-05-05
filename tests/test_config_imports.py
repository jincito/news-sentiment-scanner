from __future__ import annotations

import importlib
import os
import subprocess
import sys


def test_settings_module_imports_without_side_effects() -> None:
    module = importlib.import_module("news_sentiment_scanner.config.settings")

    assert module.Settings.__name__ == "Settings"
    assert callable(module.get_settings)


def test_logging_config_module_imports_without_side_effects() -> None:
    module = importlib.import_module("news_sentiment_scanner.utils.logging_config")

    assert callable(module.configure_logging)


def test_discord_modules_import_without_discord_token() -> None:
    script = "\n".join(
        [
            "import os",
            "os.environ.pop('DISCORD_BOT_TOKEN', None)",
            "import news_sentiment_scanner.app.discord_bot",
            "import news_sentiment_scanner.bot.commands",
        ]
    )
    env = os.environ.copy()
    env.pop("DISCORD_BOT_TOKEN", None)

    result = subprocess.run(
        [sys.executable, "-c", script],
        capture_output=True,
        text=True,
        check=False,
        env=env,
    )

    assert result.returncode == 0, result.stderr
