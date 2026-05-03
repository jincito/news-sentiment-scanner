from __future__ import annotations

import json
import sqlite3
from datetime import UTC, datetime
from pathlib import Path

from news_sentiment_scanner.signals.aggregator import (
    MarketSentimentReport,
    ScoredArticle,
    report_from_dict,
    report_to_dict,
)
from news_sentiment_scanner.signals.market_signal import MarketSignal
from news_sentiment_scanner.storage import cache as cache_module
from news_sentiment_scanner.storage.cache import SqliteCache, make_key


def test_make_key_normalizes_case_and_whitespace() -> None:
    assert make_key(" nq ", "  Fed   RATES ", False) == make_key("NQ", "fed rates", False)


def test_make_key_collapses_all_query_whitespace() -> None:
    assert make_key("NQ", "Fed\t\tRATE\noutlook", False) == make_key(
        "nq",
        " fed rate outlook ",
        False,
    )


def test_make_key_normalizes_symbol_internal_whitespace() -> None:
    assert make_key("ger 40", "ECB inflation", False) == make_key(
        "GER40",
        "ecb inflation",
        False,
    )


def test_make_key_treats_none_empty_and_whitespace_symbol_equivalently() -> None:
    base = make_key(None, "fed rates", False)

    assert make_key("", "fed rates", False) == base
    assert make_key("   ", "fed rates", False) == base
    assert make_key("\t\n", "fed rates", False) == base


def test_make_key_keeps_detail_flags_separate() -> None:
    assert make_key("NQ", "Fed rates", False) != make_key("NQ", "Fed rates", True)


def test_make_key_handles_delimiter_like_query_text() -> None:
    assert make_key("NQ", "Fed | detail=1", False) != make_key(
        "NQ|query=fed",
        "detail=1",
        False,
    )


def test_cache_round_trip(tmp_path: Path) -> None:
    cache = SqliteCache(tmp_path / "cache.sqlite")
    cache.set("key", {"value": "ok"}, ttl_seconds=300)

    assert cache.get("key") == {"value": "ok"}


def test_cache_creates_missing_parent_directory(tmp_path: Path) -> None:
    db_path = tmp_path / "data" / "cache.sqlite"

    SqliteCache(db_path)

    assert db_path.parent.is_dir()
    assert not db_path.exists()


def test_cache_lazily_creates_table_on_get(tmp_path: Path) -> None:
    db_path = tmp_path / "cache.sqlite"
    cache = SqliteCache(db_path)

    assert not db_path.exists()
    assert cache.get("missing") is None

    with sqlite3.connect(db_path) as conn:
        table = conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name = 'cache'"
        ).fetchone()

    assert table == ("cache",)


def test_cache_schema_has_key_value_and_expires_at(tmp_path: Path) -> None:
    db_path = tmp_path / "cache.sqlite"
    cache = SqliteCache(db_path)

    cache.set("key", {"value": "ok"}, ttl_seconds=300)

    with sqlite3.connect(db_path) as conn:
        columns = conn.execute("PRAGMA table_info(cache)").fetchall()

    assert [(column[1], column[2]) for column in columns] == [
        ("key", "TEXT"),
        ("value", "TEXT"),
        ("expires_at", "REAL"),
    ]
    assert columns[0][5] == 1
    assert columns[1][3] == 1
    assert columns[2][3] == 1


def test_cache_accepts_database_path_as_string(tmp_path: Path) -> None:
    db_path = tmp_path / "cache.sqlite"

    cache = SqliteCache(str(db_path))
    cache.set("key", {"value": "ok"}, ttl_seconds=300)

    assert db_path.is_file()
    assert cache.get("key") == {"value": "ok"}


def test_cache_set_overwrites_existing_key(tmp_path: Path) -> None:
    cache = SqliteCache(tmp_path / "cache.sqlite")
    cache.set("key", {"value": "first"}, ttl_seconds=300)
    cache.set("key", {"value": "second"}, ttl_seconds=300)

    assert cache.get("key") == {"value": "second"}

    with sqlite3.connect(tmp_path / "cache.sqlite") as conn:
        rows = conn.execute("SELECT COUNT(*) FROM cache WHERE key = ?", ("key",)).fetchone()

    assert rows == (1,)


def test_cache_set_clamps_negative_ttl_to_immediate_expiry(
    tmp_path: Path, monkeypatch
) -> None:  # type: ignore[no-untyped-def]
    now = 1000.0
    monkeypatch.setattr(cache_module.time, "time", lambda: now)
    cache = SqliteCache(tmp_path / "cache.sqlite")
    cache.set("key", {"value": "ok"}, ttl_seconds=-5)

    assert cache.get("key") is None


def test_cache_set_serializes_value_as_json(tmp_path: Path) -> None:
    db_path = tmp_path / "cache.sqlite"
    cache = SqliteCache(db_path)
    value = {
        "symbol": "NQ",
        "score": 0.42,
        "articles": [{"title": "Fed holds rates", "score": 0.5}],
        "missing": None,
    }

    cache.set("key", value, ttl_seconds=300)

    with sqlite3.connect(db_path) as conn:
        row = conn.execute("SELECT value FROM cache WHERE key = ?", ("key",)).fetchone()

    assert row is not None
    stored = row[0]
    assert isinstance(stored, str)
    assert json.loads(stored) == value


def test_cache_round_trip_preserves_market_sentiment_report(tmp_path: Path) -> None:
    published = datetime(2026, 5, 2, 12, 0, tzinfo=UTC)
    generated = datetime(2026, 5, 2, 13, 0, tzinfo=UTC)
    report = MarketSentimentReport(
        symbol="NQ",
        query="fed rates",
        overall_score=0.42,
        overall_label="bullish",
        confidence=0.75,
        source_count=1,
        signal=MarketSignal.BULLISH_SENTIMENT,
        dispersion=0.1,
        model_name="vader",
        explanation="Test report.",
        articles=(
            ScoredArticle(
                title="Fed holds rates",
                link="https://example.com/a",
                source="Example",
                published_at=published,
                summary="Markets steady.",
                score=0.5,
                label="bullish",
                confidence=0.8,
            ),
        ),
        generated_at=generated,
    )
    cache = SqliteCache(tmp_path / "cache.sqlite")
    key = make_key("NQ", "fed rates", detail=False)

    cache.set(key, report_to_dict(report), ttl_seconds=300)
    restored = report_from_dict(cache.get(key))

    assert restored == report


def test_cache_missing_key(tmp_path: Path) -> None:
    cache = SqliteCache(tmp_path / "cache.sqlite")

    assert cache.get("missing") is None


def test_cache_missing_key_with_other_entries_present(tmp_path: Path) -> None:
    cache = SqliteCache(tmp_path / "cache.sqlite")
    cache.set("present", {"value": "ok"}, ttl_seconds=300)

    assert cache.get("absent") is None
    assert cache.get("") is None
    assert cache.get("present") == {"value": "ok"}


def test_cache_expiry(tmp_path: Path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    now = 1000.0
    monkeypatch.setattr(cache_module.time, "time", lambda: now)
    cache = SqliteCache(tmp_path / "cache.sqlite")
    cache.set("key", {"value": "ok"}, ttl_seconds=1)

    monkeypatch.setattr(cache_module.time, "time", lambda: now + 2)
    assert cache.get("key") is None

    with sqlite3.connect(tmp_path / "cache.sqlite") as conn:
        row = conn.execute("SELECT key FROM cache WHERE key = ?", ("key",)).fetchone()

    assert row is None


def test_cache_returns_value_just_before_ttl_expires(
    tmp_path: Path, monkeypatch
) -> None:  # type: ignore[no-untyped-def]
    now = 1000.0
    monkeypatch.setattr(cache_module.time, "time", lambda: now)
    cache = SqliteCache(tmp_path / "cache.sqlite")
    cache.set("key", {"value": "ok"}, ttl_seconds=300)

    monkeypatch.setattr(cache_module.time, "time", lambda: now + 299.999)
    assert cache.get("key") == {"value": "ok"}


def test_cache_treats_exact_expiry_boundary_as_expired(
    tmp_path: Path, monkeypatch
) -> None:  # type: ignore[no-untyped-def]
    now = 1000.0
    monkeypatch.setattr(cache_module.time, "time", lambda: now)
    cache = SqliteCache(tmp_path / "cache.sqlite")
    cache.set("key", {"value": "ok"}, ttl_seconds=300)

    monkeypatch.setattr(cache_module.time, "time", lambda: now + 300)
    assert cache.get("key") is None

    with sqlite3.connect(tmp_path / "cache.sqlite") as conn:
        row = conn.execute("SELECT key FROM cache WHERE key = ?", ("key",)).fetchone()

    assert row is None
