# PRD-01 — Branch, Scaffolding, and Legacy Move

## Objective

Create the `discord-mvp` feature branch, preserve the original script, and scaffold the package structure for the local Discord MVP.

## Current Status

This step was marked completed in the attached task list. If the work already exists, verify it instead of recreating it.

## Acceptance Criteria

- `discord-mvp` branch exists.
- `sentiment_analysis.py` is preserved under `legacy/sentiment_analysis.py`.
- New package directories exist.
- `requirements.txt` is rewritten as UTF-8 and contains only lightweight base dependencies.
- Optional FinBERT dependencies live in `requirements-finbert.txt`.
- `.env.example` exists.
- `.gitignore` excludes generated/local artifacts.
- `pyproject.toml` exists with minimal package/ruff configuration.

## Tasks

- [x] Create or verify feature branch `discord-mvp`
- [x] Create `legacy/` directory
- [x] Move `sentiment_analysis.py` to `legacy/sentiment_analysis.py` without deleting it
- [x] Create `news_sentiment_scanner/__init__.py`
- [x] Create `news_sentiment_scanner/main.py`
- [x] Create `news_sentiment_scanner/app/__init__.py`
- [x] Create `news_sentiment_scanner/bot/__init__.py`
- [x] Create `news_sentiment_scanner/config/__init__.py`
- [x] Create `news_sentiment_scanner/ingestion/__init__.py`
- [x] Create `news_sentiment_scanner/models/__init__.py`
- [x] Create `news_sentiment_scanner/signals/__init__.py`
- [x] Create `news_sentiment_scanner/storage/__init__.py`
- [x] Create `news_sentiment_scanner/utils/__init__.py`
- [x] Create `tests/__init__.py`
- [x] Create `tests/conftest.py`
- [x] Rewrite `requirements.txt` as UTF-8 with lightweight dependencies only
- [x] Create `requirements-finbert.txt` for optional `transformers`, `torch`, and `numpy`
- [x] Create `.env.example` with Discord, cache, model, scraping, and logging settings
- [x] Update `.gitignore` for `data/`, `__pycache__/`, `*.pyc`, `.pytest_cache/`, and `*.egg-info/`
- [x] Create `pyproject.toml` with minimal metadata and ruff configuration
