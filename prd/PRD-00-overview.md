# PRD-00 — Discord MVP Overview

## Product Goal

Build a local Discord MVP for the News Sentiment Scanner project. The MVP should let users run `/market-sentiment` slash commands and receive a fast, cached market sentiment summary based on recent Google News RSS title + summary data.

## Scope

This PRD folder is organized as sequential Ralphy task files. Ralphy should execute each unchecked task in order, starting with the earliest PRD file that contains unchecked tasks.

## MVP Principles

- Prioritize a working local Discord bot over large refactors.
- Do not implement live trading, broker execution, TopstepX/ProjectX execution, or buy/sell recommendations.
- Treat sentiment as market context, a risk filter, or an early warning signal only.
- Use VADER as the default lightweight model.
- Keep FinBERT optional in `requirements-finbert.txt`.
- Keep article scraping off by default with `ENABLE_ARTICLE_SCRAPING=false`.
- Use Google News RSS title + summary only by default.
- Use SQLite for local MVP cache and event storage.
- Use `bot/` for Discord command code; do not create a local package named `discord/`.
- Never hardcode secrets; use `.env` and environment variables.
- Mock external I/O in unit tests.

## Target Commands

```text
/market-sentiment symbol:NQ
/market-sentiment symbol:XAUUSD detail:true
/market-sentiment query:"Trump tariffs China stocks"
/market-sentiment symbol:GER40 query:"ECB inflation"
```

## Out of Scope for This MVP

- TradingView webhooks
- Broker execution
- TopstepX/ProjectX execution
- Paid users
- Multi-server production scaling
- Historical backtesting
- Cloud deployment
- Redis cache
- Multi-language news
- Async HTTP rewrite

## Final Verification

- [x] Run `python -m compileall news_sentiment_scanner`
- [x] Run `pytest -v`
- [x] Run the bot locally
- [x] Verify `/market-sentiment symbol:NQ`
- [x] Verify `/market-sentiment symbol:XAUUSD detail:true`
- [x] Verify `/market-sentiment query:"Trump tariffs China stocks"`
- [x] Verify repeated command uses cache
- [x] Verify cooldown behavior
- [x] Verify helpful error when no symbol/query is supplied
