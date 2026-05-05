"""SQLite TTL cache for command reports."""

from __future__ import annotations

import json
import sqlite3
import time
from os import PathLike
from pathlib import Path


def _normalize_symbol(value: str | None) -> str:
    return "".join((value or "").upper().split())


def _normalize_query(value: str) -> str:
    return " ".join((value or "").casefold().split())


def make_key(symbol: str | None, query: str, detail: bool) -> str:
    """Normalize symbol, query, and detail flag into a stable cache key."""
    payload = {
        "detail": bool(detail),
        "query": _normalize_query(query),
        "symbol": _normalize_symbol(symbol),
    }
    return json.dumps(payload, separators=(",", ":"), sort_keys=True)


class SqliteCache:
    """Small SQLite-backed JSON cache."""

    def __init__(self, db_path: str | PathLike[str]) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._schema_ready = False

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def _ensure_schema(self) -> None:
        if self._schema_ready:
            return
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS cache (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL,
                    expires_at REAL NOT NULL
                )
                """
            )
        self._schema_ready = True

    def get(self, key: str) -> dict[str, object] | None:
        self._ensure_schema()
        with self._connect() as conn:
            row = conn.execute(
                "SELECT value, expires_at FROM cache WHERE key = ?",
                (key,),
            ).fetchone()
            if row is None:
                return None
            value, expires_at = row
            if float(expires_at) <= time.time():
                conn.execute("DELETE FROM cache WHERE key = ?", (key,))
                return None
            return json.loads(str(value))

    def set(self, key: str, value: dict[str, object], ttl_seconds: int) -> None:
        self._ensure_schema()
        expires_at = time.time() + max(ttl_seconds, 0)
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO cache (key, value, expires_at)
                VALUES (?, ?, ?)
                ON CONFLICT(key) DO UPDATE SET
                    value = excluded.value,
                    expires_at = excluded.expires_at
                """,
                (key, json.dumps(value), expires_at),
            )
