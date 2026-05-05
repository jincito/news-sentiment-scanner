"""Append-only SQLite report event store."""

from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Protocol


class _Signal(Protocol):
    value: str


class _SentimentReport(Protocol):
    generated_at: datetime
    symbol: str | None
    query: str
    overall_score: float
    overall_label: str
    confidence: float
    signal: _Signal
    source_count: int
    explanation: str
    model_name: str


class EventStore:
    """Persist report summaries for local review."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._ensure_schema()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def _ensure_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS sentiment_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    generated_at TEXT NOT NULL,
                    symbol TEXT,
                    query TEXT NOT NULL,
                    score REAL NOT NULL,
                    label TEXT NOT NULL,
                    confidence REAL NOT NULL,
                    signal TEXT NOT NULL,
                    source_count INTEGER NOT NULL,
                    explanation TEXT NOT NULL,
                    model TEXT NOT NULL
                )
                """
            )
            self._ensure_columns(conn)

    def _ensure_columns(self, conn: sqlite3.Connection) -> None:
        columns = {row[1] for row in conn.execute("PRAGMA table_info(sentiment_events)")}
        if "source_count" not in columns:
            conn.execute(
                "ALTER TABLE sentiment_events "
                "ADD COLUMN source_count INTEGER NOT NULL DEFAULT 0"
            )
        if "explanation" not in columns:
            conn.execute(
                "ALTER TABLE sentiment_events "
                "ADD COLUMN explanation TEXT NOT NULL DEFAULT ''"
            )

    def append_report(self, report: _SentimentReport) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO sentiment_events (
                    generated_at, symbol, query, score, label, confidence,
                    signal, source_count, explanation, model
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    report.generated_at.isoformat(),
                    report.symbol,
                    report.query,
                    report.overall_score,
                    report.overall_label,
                    report.confidence,
                    report.signal.value,
                    report.source_count,
                    report.explanation,
                    report.model_name,
                ),
            )
