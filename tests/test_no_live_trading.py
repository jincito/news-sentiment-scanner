from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "news_sentiment_scanner"

BROKER_IMPORT_ROOTS = {
    "alpaca",
    "alpaca_trade_api",
    "binance",
    "bybit",
    "ccxt",
    "coinbase",
    "ib_insync",
    "kucoin",
    "metatrader5",
    "oandapyv20",
    "projectx",
    "robin_stocks",
    "topstepx",
    "tradovate",
}

BROKER_DEPENDENCY_NAMES = BROKER_IMPORT_ROOTS | {
    "ibapi",
    "ninjatrader",
    "webull",
}

EXECUTION_PATH_PARTS = {
    "broker",
    "brokers",
    "execution",
    "executions",
    "orders",
    "positions",
    "topstepx",
    "trading",
}

EXECUTION_DEFINITION_FRAGMENTS = {
    "broker",
    "buy_order",
    "close_position",
    "execute_order",
    "execute_trade",
    "open_position",
    "place_order",
    "sell_order",
    "submit_order",
}


def _source_files() -> list[Path]:
    return sorted(path for path in PACKAGE.rglob("*.py") if "__pycache__" not in path.parts)


def _import_roots(tree: ast.AST) -> set[str]:
    roots: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            roots.update(alias.name.split(".", 1)[0].lower() for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            roots.add(node.module.split(".", 1)[0].lower())
    return roots


def _definition_names(tree: ast.AST) -> set[str]:
    definitions: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef):
            definitions.add(node.name.lower())
    return definitions


def test_package_does_not_include_live_trading_modules() -> None:
    offending_paths = [
        path.relative_to(ROOT).as_posix()
        for path in _source_files()
        if EXECUTION_PATH_PARTS.intersection(path.relative_to(PACKAGE).with_suffix("").parts)
    ]

    assert offending_paths == []


def test_package_does_not_import_broker_sdks() -> None:
    offenders: dict[str, list[str]] = {}
    for path in _source_files():
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        matches = sorted(_import_roots(tree).intersection(BROKER_IMPORT_ROOTS))
        if matches:
            offenders[path.relative_to(ROOT).as_posix()] = matches

    assert offenders == {}


def test_package_does_not_define_broker_execution_entrypoints() -> None:
    offenders: dict[str, list[str]] = {}
    for path in _source_files():
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        matches = sorted(
            name
            for name in _definition_names(tree)
            if any(fragment in name for fragment in EXECUTION_DEFINITION_FRAGMENTS)
        )
        if matches:
            offenders[path.relative_to(ROOT).as_posix()] = matches

    assert offenders == {}


def test_dependencies_do_not_include_broker_execution_sdks() -> None:
    dependency_files = [
        ROOT / "requirements.txt",
        ROOT / "requirements-finbert.txt",
        ROOT / "pyproject.toml",
    ]
    offenders: dict[str, list[str]] = {}

    for path in dependency_files:
        text = path.read_text(encoding="utf-8").lower()
        matches = sorted(name for name in BROKER_DEPENDENCY_NAMES if name.lower() in text)
        if matches:
            offenders[path.name] = matches

    assert offenders == {}
