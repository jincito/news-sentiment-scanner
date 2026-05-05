from __future__ import annotations

from pathlib import Path

README = Path(__file__).resolve().parent.parent / "README.md"


def test_readme_documents_testing_and_linting_commands() -> None:
    text = README.read_text(encoding="utf-8")
    assert "## Test" in text, "README must include a Test section"
    section = text.split("## Test", 1)[1].split("\n## ", 1)[0]
    lower = section.lower()

    assert "before considering the local mvp complete" in lower
    assert "python -m compileall news_sentiment_scanner" in section
    assert "pytest -v" in section
    assert "run linting" in lower
    assert "ruff check ." in section
