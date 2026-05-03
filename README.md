# News Sentiment Scanner

Local Discord MVP for scanning recent Google News RSS headlines and summaries, scoring them with VADER by default, and returning a market-context sentiment embed.

## MVP Scope

- Single Discord slash command: `/market-sentiment` with optional `symbol`, `query`, and `detail` arguments
- Google News RSS title and summary analysis only (article body scraping disabled by default)
- VADER sentiment scoring by default, with optional FinBERT fallback when its dependencies are installed
- Local SQLite cache for repeated requests and an append-only local event store in `data/cache.sqlite`
- Per-user slash command cooldown of 1 use per 30 seconds
- Discord embed response with overall sentiment, score, confidence, sources scanned, signal, query used, and last updated

## Non-Goals

This MVP does not place trades, connect to brokers, execute TopstepX orders, or provide buy/sell recommendations. Sentiment output is market context only and is not financial advice.

## Prerequisites

- Python 3.11+
- A Discord application and bot token

## Local Setup

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Optional FinBERT dependencies:

```bash
pip install -r requirements-finbert.txt
```

Create local configuration:

```bash
cp .env.example .env
```

Set these values in `.env`:

- `DISCORD_BOT_TOKEN`: required Discord bot token.
- `DISCORD_GUILD_ID`: optional test server ID for immediate slash command sync.
- `SENTIMENT_CACHE_TTL_SECONDS`: cache TTL for repeated command results, default `300`.
- `SENTIMENT_MODEL`: `vader` or `finbert`; FinBERT falls back to VADER if unavailable.
- `ENABLE_ARTICLE_SCRAPING`: default `false`; RSS title and summary are used unless enabled.
- `LOG_LEVEL`: default `INFO`.

## Discord Setup

1. Open the Discord Developer Portal.
2. Create an application, then create a bot for it.
3. Copy the bot token into `.env` as `DISCORD_BOT_TOKEN`.
4. Invite the bot to your test server with the `bot` and `applications.commands` scopes.
5. For fast local command updates, copy the server ID into `DISCORD_GUILD_ID`.

## Run

```bash
python -m news_sentiment_scanner.main discord
```

Example commands:

```text
/market-sentiment symbol:NQ
/market-sentiment symbol:XAUUSD detail:true
/market-sentiment query:"Trump tariffs China stocks"
/market-sentiment symbol:GER40 query:"ECB inflation"
```

Repeated requests with the same normalized symbol, final query, and detail flag return from the local SQLite cache until the TTL expires.

## Test

```bash
python -m compileall news_sentiment_scanner
pytest -v
```

If installed:

```bash
ruff check .
```

## Troubleshooting

- Missing token: set `DISCORD_BOT_TOKEN` in `.env`.
- Slash command not visible: set `DISCORD_GUILD_ID` for a test server and restart the bot.
- Missing dependencies: activate the virtual environment and run `pip install -r requirements.txt`.
- FinBERT issues: leave `SENTIMENT_MODEL=vader` for the lightweight MVP path.
