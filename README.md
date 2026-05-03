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

See the [Environment Variables](#environment-variables) section below for the meaning, default, and effect of each setting.

## Environment Variables

Each variable in `.env.example` controls a specific part of the bot. Copy the file to `.env` and fill in the required values before running.

- `DISCORD_BOT_TOKEN` (required): Bot token issued by the Discord Developer Portal. The bot fails to start if this is missing or empty. Never commit this value.
- `DISCORD_GUILD_ID` (optional): Numeric Discord server (guild) ID used to register slash commands instantly to a single test server. Leave blank to register globally, which can take up to an hour to propagate.
- `SENTIMENT_CACHE_TTL_SECONDS` (default `300`): How long, in seconds, a `/market-sentiment` result is cached in SQLite by normalized symbol, query, and detail flag. Repeat requests within the TTL skip RSS fetching and re-scoring.
- `CACHE_DB_PATH` (default `data/cache.sqlite`): Filesystem path to the SQLite file holding the cache and append-only event store. The parent directory is created on startup if it does not exist.
- `SENTIMENT_MODEL` (default `vader`): Sentiment model selector. `vader` is the lightweight default; `finbert` uses the optional FinBERT model and requires `requirements-finbert.txt` to be installed. FinBERT falls back to VADER automatically if its dependencies or model weights fail to load.
- `ENABLE_ARTICLE_SCRAPING` (default `false`): When `true`, the scanner fetches each article body in addition to the RSS title and summary. Off by default to keep responses fast and avoid hitting upstream sites.
- `LOG_LEVEL` (default `INFO`): Standard Python logging level used by the bot. Accepts `DEBUG`, `INFO`, `WARNING`, or `ERROR`.

## Discord Developer Portal Setup

Follow these steps to register a Discord application, create a bot user, and invite it to your test server.

1. Open the Discord Developer Portal at https://discord.com/developers/applications and sign in with your Discord account.
2. Click **New Application**, give it a name (for example, `news-sentiment-scanner-dev`), accept the developer terms, and click **Create**.
3. In the left sidebar, open the **Bot** tab. Click **Add Bot** if prompted, then **Yes, do it!** to confirm.
4. Under **Privileged Gateway Intents**, leave **Presence Intent**, **Server Members Intent**, and **Message Content Intent** disabled. The MVP only uses slash commands and does not need these intents.
5. Under the bot's username, click **Reset Token**, confirm, and copy the generated token. Paste it into `.env` as `DISCORD_BOT_TOKEN`. Treat the token as a secret and never commit it.
6. In the left sidebar, open **OAuth2 -> URL Generator**. Under **Scopes**, check `bot` and `applications.commands`. Under **Bot Permissions**, check `Send Messages`, `Embed Links`, and `Use Slash Commands`.
7. Copy the generated URL at the bottom of the page, open it in a browser, choose your test server, and click **Authorize**. You must have the **Manage Server** permission on the target server.
8. In Discord, enable **Developer Mode** under **User Settings -> Advanced**, right-click your test server icon, and choose **Copy Server ID**. Paste the value into `.env` as `DISCORD_GUILD_ID` so slash commands register instantly to that one server. Leave it blank to register globally, which can take up to an hour to propagate.
9. Start the bot with the run command below and confirm `/market-sentiment` appears in your test server's slash command list.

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
