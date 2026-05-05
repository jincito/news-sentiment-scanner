from __future__ import annotations

import logging
import re
from collections.abc import Iterator

import pytest

from news_sentiment_scanner.utils.logging_config import configure_logging

_HANDLER_NAME = "news_sentiment_scanner.stdout"


@pytest.fixture
def isolated_root_logger() -> Iterator[logging.Logger]:
    root = logging.getLogger()
    original_handlers = root.handlers[:]
    original_level = root.level
    discord_level = logging.getLogger("discord").level
    discord_http_level = logging.getLogger("discord.http").level

    root.handlers.clear()

    try:
        yield root
    finally:
        root.handlers.clear()
        root.handlers.extend(original_handlers)
        root.setLevel(original_level)
        logging.getLogger("discord").setLevel(discord_level)
        logging.getLogger("discord.http").setLevel(discord_http_level)


def test_configure_logging_adds_stdout_handler(isolated_root_logger: logging.Logger) -> None:
    configure_logging("debug")
    handlers = _scanner_handlers(isolated_root_logger)

    assert isolated_root_logger.level == logging.DEBUG
    assert len(handlers) == 1
    assert handlers[0].level == logging.DEBUG
    assert isinstance(handlers[0], logging.StreamHandler)


def test_configure_logging_outputs_timestamp_level_logger_and_message(
    isolated_root_logger: logging.Logger,
    capsys: pytest.CaptureFixture[str],
) -> None:
    configure_logging("INFO")

    logging.getLogger("news_sentiment_scanner.test").info("scanner ready")

    captured = capsys.readouterr()
    assert re.fullmatch(
        r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} INFO\s+ "
        r"news_sentiment_scanner\.test \| scanner ready\n",
        captured.out,
    )


def test_configure_logging_reuses_handler_on_repeated_calls(
    isolated_root_logger: logging.Logger,
) -> None:
    configure_logging("INFO")
    handler = _scanner_handlers(isolated_root_logger)[0]

    configure_logging("ERROR")

    assert _scanner_handlers(isolated_root_logger) == [handler]
    assert isolated_root_logger.level == logging.ERROR
    assert handler.level == logging.ERROR


def test_configure_logging_defaults_invalid_level_to_info(
    isolated_root_logger: logging.Logger,
) -> None:
    configure_logging("verbose")

    assert isolated_root_logger.level == logging.INFO
    assert _scanner_handlers(isolated_root_logger)[0].level == logging.INFO


def test_configure_logging_keeps_discord_loggers_at_warning_or_stricter(
    isolated_root_logger: logging.Logger,
) -> None:
    configure_logging("INFO")

    assert logging.getLogger("discord").level == logging.WARNING
    assert logging.getLogger("discord.http").level == logging.WARNING

    configure_logging("ERROR")

    assert logging.getLogger("discord").level == logging.ERROR
    assert logging.getLogger("discord.http").level == logging.ERROR


def _scanner_handlers(root: logging.Logger) -> list[logging.Handler]:
    return [handler for handler in root.handlers if handler.name == _HANDLER_NAME]
