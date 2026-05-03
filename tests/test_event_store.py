from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from news_sentiment_scanner.storage.event_store import EventStore


@dataclass(frozen=True)
class Signal:
    value: str


@dataclass(frozen=True)
class Report:
    generated_at: datetime
    symbol: str | None
    query: str
    overall_score: float
    overall_label: str
    confidence: float
    signal: Signal
    source_count: int
    explanation: str
    model_name: str


def report(source_count: int = 3) -> Report:
    return Report(
        generated_at=datetime(2026, 4, 30, tzinfo=UTC),
        symbol="NQ",
        query="Nasdaq 100 futures market news sentiment",
        overall_score=0.25,
        overall_label="neutral",
        confidence=0.55,
        signal=Signal("neutral sentiment"),
        source_count=source_count,
        explanation="context only",
        model_name="vader",
    )


def test_event_store_appends_source_count_and_explanation(tmp_path: Path) -> None:
    db_path = tmp_path / "events.sqlite"
    store = EventStore(db_path)

    store.append_report(report(source_count=4))

    with sqlite3.connect(db_path) as conn:
        row = conn.execute(
            "SELECT source_count, explanation FROM sentiment_events"
        ).fetchone()

    assert row == (4, "context only")


def test_event_store_creates_missing_parent_directory(tmp_path: Path) -> None:
    db_path = tmp_path / "data" / "events.sqlite"

    EventStore(db_path)

    assert db_path.parent.is_dir()
    assert db_path.is_file()


def test_event_store_append_is_append_only(tmp_path: Path) -> None:
    db_path = tmp_path / "events.sqlite"
    store = EventStore(db_path)

    store.append_report(report(source_count=1))
    store.append_report(report(source_count=2))
    store.append_report(report(source_count=3))

    with sqlite3.connect(db_path) as conn:
        rows = conn.execute(
            "SELECT source_count FROM sentiment_events ORDER BY id"
        ).fetchall()

    assert rows == [(1,), (2,), (3,)]


def test_event_store_persists_all_report_fields(tmp_path: Path) -> None:
    db_path = tmp_path / "events.sqlite"
    store = EventStore(db_path)

    store.append_report(report(source_count=7))

    with sqlite3.connect(db_path) as conn:
        row = conn.execute(
            """
            SELECT generated_at, symbol, query, score, label, confidence,
                   signal, source_count, model
            FROM sentiment_events
            """
        ).fetchone()

    assert row == (
        "2026-04-30T00:00:00+00:00",
        "NQ",
        "Nasdaq 100 futures market news sentiment",
        0.25,
        "neutral",
        0.55,
        "neutral sentiment",
        7,
        "vader",
    )


def test_event_store_adds_source_count_to_existing_table(tmp_path: Path) -> None:
    db_path = tmp_path / "events.sqlite"
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE sentiment_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                generated_at TEXT NOT NULL,
                symbol TEXT,
                query TEXT NOT NULL,
                score REAL NOT NULL,
                label TEXT NOT NULL,
                confidence REAL NOT NULL,
                signal TEXT NOT NULL,
                model TEXT NOT NULL
            )
            """
        )

    store = EventStore(db_path)
    store.append_report(report(source_count=5))

    with sqlite3.connect(db_path) as conn:
        columns = {row[1] for row in conn.execute("PRAGMA table_info(sentiment_events)")}
        row = conn.execute("SELECT source_count FROM sentiment_events").fetchone()

    assert {"source_count", "explanation"} <= columns
    assert row == (5,)
