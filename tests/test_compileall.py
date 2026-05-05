from __future__ import annotations

import compileall
from pathlib import Path


def test_news_sentiment_scanner_compiles() -> None:
    package_dir = Path(__file__).resolve().parents[1] / "news_sentiment_scanner"

    assert compileall.compile_dir(str(package_dir), quiet=1, force=True)
