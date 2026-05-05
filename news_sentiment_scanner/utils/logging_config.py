"""Logging setup for the scanner."""

from __future__ import annotations

import logging
import sys

_HANDLER_NAME = "news_sentiment_scanner.stdout"
_LOG_FORMAT = "%(asctime)s %(levelname)-7s %(name)s | %(message)s"
_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


def configure_logging(level: str = "INFO") -> None:
    """Configure root logging for local CLI and Discord bot runs."""
    level_value = _resolve_level(level)
    root = logging.getLogger()
    root.setLevel(level_value)

    handler = _find_stdout_handler(root)
    if handler is None:
        handler = logging.StreamHandler(sys.stdout)
        handler.name = _HANDLER_NAME
        root.addHandler(handler)

    handler.setLevel(level_value)
    handler.setFormatter(logging.Formatter(fmt=_LOG_FORMAT, datefmt=_DATE_FORMAT))

    # discord.py is chatty at INFO, so keep it quieter unless the app is stricter.
    logging.getLogger("discord").setLevel(max(level_value, logging.WARNING))
    logging.getLogger("discord.http").setLevel(max(level_value, logging.WARNING))


def _resolve_level(level: str) -> int:
    if not isinstance(level, str):
        return logging.INFO

    level_value = logging.getLevelName(level.strip().upper())
    if isinstance(level_value, int):
        return level_value
    return logging.INFO


def _find_stdout_handler(root: logging.Logger) -> logging.StreamHandler | None:
    for handler in root.handlers:
        if handler.name == _HANDLER_NAME and isinstance(handler, logging.StreamHandler):
            return handler
    return None
