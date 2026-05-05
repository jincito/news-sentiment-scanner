"""Package entrypoint."""

from __future__ import annotations

import argparse
import logging
import sys
from types import ModuleType

from news_sentiment_scanner.config.settings import get_settings
from news_sentiment_scanner.utils.logging_config import configure_logging

logger = logging.getLogger(__name__)


class UsageArgumentParser(argparse.ArgumentParser):
    """ArgumentParser that prints full command help for invalid input."""

    def error(self, message: str) -> None:
        self.print_help(sys.stderr)
        self.exit(2, f"\nerror: {message}\n")


def build_parser() -> argparse.ArgumentParser:
    """Build the package command dispatcher."""
    parser = UsageArgumentParser(prog="news-sentiment-scanner")
    subparsers = parser.add_subparsers(dest="command")
    subparsers.add_parser("discord", help="Run the local Discord bot")
    return parser


def _load_discord_bot() -> ModuleType:
    """Import the Discord runner only when the Discord command is used."""
    from news_sentiment_scanner.app import discord_bot

    return discord_bot


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        if isinstance(exc.code, int):
            return exc.code
        return 2

    if args.command == "discord":
        try:
            settings = get_settings()
            configure_logging(settings.log_level)
            discord_bot = _load_discord_bot()
            discord_bot.run()
        except RuntimeError as exc:
            logger.error("%s", exc)
            print(exc)
            return 1
        return 0

    parser.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
