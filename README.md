# News Sentiment Scanner

Local Discord MVP for scanning recent Google News RSS headlines and summaries, comparing VADER and FinBERT sentiment, and returning a market-context sentiment embed.

## MVP Scope

- Single Discord slash command: `/market-sentiment` with optional `symbol`, `query`, and `detail` arguments
- Google News RSS title and summary analysis only (article body scraping disabled by default)
- VADER and FinBERT sentiment comparison, with automatic VADER fallback when local FinBERT is unavailable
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

After you create the Discord bot token in the Developer Portal, open `.env` and paste
the token after `DISCORD_BOT_TOKEN=`:

```dotenv
DISCORD_BOT_TOKEN=your-copied-discord-bot-token
```

Do not wrap the token in quotes, add spaces around `=`, or commit `.env`.

See the [Environment Variables](#environment-variables) section below for the meaning, default, and effect of each setting.

## Environment Variables

Each variable in `.env.example` controls a specific part of the bot. Copy the file to `.env` and fill in the required values before running.

- `DISCORD_BOT_TOKEN` (required): Bot token issued by the Discord Developer Portal. The bot fails to start if this is missing or empty. Never commit this value.
- `DISCORD_GUILD_ID` (optional): Numeric Discord server (guild) ID used for guild-specific command sync so slash commands register instantly to a single test server. Leave blank to register globally, which can take up to an hour to propagate.
- `SENTIMENT_CACHE_TTL_SECONDS` (default `300`): How long, in seconds, a `/market-sentiment` result is cached in SQLite by normalized symbol, query, and detail flag. Repeat requests within the TTL skip RSS fetching and re-scoring.
- `CACHE_DB_PATH` (default `data/cache.sqlite`): Filesystem path to the SQLite file holding the cache and append-only event store. The parent directory is created on startup if it does not exist.
- `SENTIMENT_MODEL` (default `vader`): Legacy model selector retained for compatibility. The Discord command now compares VADER and FinBERT on each scan; if FinBERT dependencies or local model weights are unavailable, the FinBERT side falls back to VADER and is marked as a fallback in the model comparison.
- `ENABLE_ARTICLE_SCRAPING` (default `false`): When `true`, the scanner fetches each article body in addition to the RSS title and summary. Off by default to keep responses fast and avoid hitting upstream sites.
- `NEUTRAL_RESEARCH_ENABLED` (default `true`): When the VADER/FinBERT comparison is neutral, the bot immediately reports that neutral state, then runs additional related-query research.
- `NEUTRAL_RESEARCH_AGENT_URL` (default blank): Optional local/free web-search agent endpoint. When set, the bot sends the neutral report, model scores, related queries, and source snippets to this endpoint for a research summary. When blank or unavailable, the bot falls back to related Google News RSS checks.
- `NEUTRAL_RESEARCH_TIMEOUT_SECONDS` (default `10`): Timeout for the optional neutral research agent request.
- `LOG_LEVEL` (default `INFO`): Standard Python logging level used by the bot. Accepts `DEBUG`, `INFO`, `WARNING`, or `ERROR`.
- `APP_ENV` (default `production`): Runtime environment returned by `/healthz` for the hosted API.
- `API_CORS_ORIGINS` (default blank): Comma-separated browser/debug origins allowed by the FastAPI CORS middleware. Native iOS requests do not rely on CORS.
- `API_ALLOWED_CLIENT` (default `ios`): Required `X-App-Client` header value for mobile API scan requests.
- `API_APP_KEY` (default blank): Optional public app key checked by the API as a light abuse barrier only. Do not treat it as a secret once shipped in a mobile app bundle.
- `API_RATE_LIMIT_REQUESTS` (default `30`): Number of `/v1/sentiment/scan` requests allowed per client/IP window.
- `API_RATE_LIMIT_WINDOW_SECONDS` (default `300`): Rate-limit window size in seconds for the mobile API.
- `API_SCAN_TIMEOUT_SECONDS` (default `20`): Maximum time the API waits for a market sentiment scan before returning a timeout error.

## Sentiment Models

The Discord command compares VADER and FinBERT for every scan and shows both scores in the response. VADER is installed with `requirements.txt`.

FinBERT is optional. To use real FinBERT scoring, install `requirements-finbert.txt` and make sure the FinBERT model weights are available locally. If those optional dependencies or local weights are missing, the FinBERT comparison falls back to VADER automatically and labels that fallback in the response.

## Neutral Research

If VADER and FinBERT compare as neutral, the bot first sends the current neutral score and confidence, then starts additional research. By default that research uses related Google News RSS searches. If `NEUTRAL_RESEARCH_AGENT_URL` points to a local/free web-search-enabled agent, the bot posts the neutral report and related source snippets to that endpoint and displays the returned summary.

## Article Scraping

Article body scraping is off by default. With `ENABLE_ARTICLE_SCRAPING=false`, the bot only scores the Google News RSS title and summary for each result, which keeps the local MVP fast and avoids extra requests to publisher websites.

Set `ENABLE_ARTICLE_SCRAPING=true` only when you explicitly want the bot to fetch article pages and append extracted body text to each RSS summary before scoring. If scraping fails for an article, the scanner falls back to that article's RSS title and summary.

## Discord Developer Portal Setup

Follow these steps to create the Discord application, add a bot user, invite it to a test server, and connect the local MVP.

1. Open the Discord Developer Portal at https://discord.com/developers/applications and sign in with your Discord account.
2. Click **New Application**, give it a name such as `news-sentiment-scanner-dev`, accept the developer terms, and click **Create**. The application is the container for the bot user, install settings, OAuth2 credentials, and slash commands.
3. In the left sidebar, open **Bot**. Click **Add Bot** if Discord prompts you to create one, then confirm. This creates the bot account that `discord.py` logs in as.
4. On the **Bot** page, leave **Presence Intent**, **Server Members Intent**, and **Message Content Intent** disabled under **Privileged Gateway Intents**. The MVP only handles slash command interactions and does not need privileged intents.
5. Still on the **Bot** page, click **Reset Token**, confirm, and copy the generated token. Paste it into `.env` as `DISCORD_BOT_TOKEN`. Treat this token like a password; never commit it, paste it into chat, or expose it in logs.
6. Open **Installation** in the left sidebar. Under **Install Link**, use **Discord Provided Link**. Under **Default Install Settings** for **Guild Install**, add the `bot` and `applications.commands` scopes. The `bot` scope installs the bot user in your server so it can send the embed response. The `applications.commands` scope installs the slash commands; without it, `/market-sentiment` may not appear even when the bot is online.
7. In the **Permissions** selector for the `bot` scope, choose only the permissions the MVP needs: `Send Messages` and `Embed Links`. If Discord shows `Use Application Commands` in this list, include it too.
8. Copy the Discord Provided Link from the **Installation** page, open it in a browser, choose your test server, and click **Authorize**. You must have **Manage Server** permission in that server to install the app.
9. In Discord, enable **Developer Mode** under **User Settings -> Advanced**. Right-click your test server icon, choose **Copy Server ID**, and paste the value into `.env` as `DISCORD_GUILD_ID`. This makes slash commands sync instantly to that test server. Leave it blank only when you want global command sync, which can take up to an hour to propagate.
10. Start the bot with the run command below and confirm `/market-sentiment` appears in your test server's slash command list.

## Run

Run the FastAPI backend locally:

```bash
uvicorn news_sentiment_scanner.app.api:app --reload
```

API smoke checks:

```bash
curl http://localhost:8000/healthz

curl -X POST http://localhost:8000/v1/sentiment/scan \
  -H "Content-Type: application/json" \
  -H "X-App-Client: ios" \
  -H "X-App-Version: 0.1.0" \
  -d '{"symbol":null,"query":"US stock market news sentiment today","detail":true}'
```

Run the Discord bot:

```bash
python -m news_sentiment_scanner.main discord
```

Command reference:

- `/market-sentiment`: Scan recent news sentiment for a market symbol or query.
- `symbol` (optional text): Market symbol such as `NQ`, `ES`, `SPY`, `QQQ`, `XAUUSD`, or `BTC`.
- `query` (optional text): Market news query, capped at 200 characters after mention and control-character cleanup.
- `detail` (optional boolean): Show top related articles. Defaults to `false`.

Provide at least `symbol` or `query`. When both are provided, the explicit sanitized query is used as the news search text and the symbol is retained for labeling and cache normalization.

Example slash commands:

```text
/market-sentiment symbol:NQ
/market-sentiment symbol:XAUUSD detail:true
/market-sentiment query:"Trump tariffs China stocks"
/market-sentiment symbol:GER40 query:"ECB inflation"
```

## Cache and Repeated Requests

`SENTIMENT_CACHE_TTL_SECONDS` controls how long a completed `/market-sentiment` scan stays fresh in the local SQLite cache. The default TTL is 300 seconds.

The cache key uses the normalized symbol, the final routed query, and the `detail` flag. For example, repeating `/market-sentiment symbol:NQ` within the TTL returns the same cached embed and the bot adds `Returned from local cache.` instead of fetching RSS data and scoring articles again. `detail:false` and `detail:true` are cached separately because the response payload is different.

After the TTL expires, the next matching command refreshes Google News RSS, re-scores the articles, stores a new cache entry, and returns the fresh result. This cache behavior is separate from the 30-second per-user slash command cooldown: if the same user runs commands too quickly, Discord receives a wait message and no scan or cache lookup runs.

## Test

Run these before considering the local MVP complete:

```bash
python -m compileall news_sentiment_scanner
pytest -v
```

Run linting when Ruff is installed:

```bash
ruff check .
```

## iPhone App

The Expo iPhone MVP lives in `mobile/`. It is intentionally simple: title, short subtitle, one large scan button, secondary market chips, result card, and a persistent informational disclaimer.

```bash
cd mobile
npm install
npx expo start
```

Set the backend URL with Expo's public environment variable support:

```bash
EXPO_PUBLIC_API_BASE_URL=https://your-api.example.com
```

The app sends non-sensitive client metadata headers (`X-App-Client: ios` and `X-App-Version: 0.1.0`). Any optional `X-App-Key` is only a public abuse barrier and must not be treated as real secret material.

## FastAPI Deployment

The backend includes a Dockerfile and `fly.toml` for a simple Fly.io deployment. For production, keep `ENABLE_ARTICLE_SCRAPING=false` and use a persistent `/data` volume for SQLite:

```bash
fly launch
fly volumes create sentiment_data --size 1
fly secrets set APP_ENV=production CACHE_DB_PATH=/data/cache.sqlite ENABLE_ARTICLE_SCRAPING=false
fly deploy
fly status
```

After deployment, verify:

```bash
curl https://your-fly-app.fly.dev/healthz
curl -X POST https://your-fly-app.fly.dev/v1/sentiment/scan \
  -H "Content-Type: application/json" \
  -H "X-App-Client: ios" \
  -H "X-App-Version: 0.1.0" \
  -d '{"symbol":"NQ","query":null,"detail":true}'
```

## App Store Notes

The iPhone app is free, requires no account, does not connect to brokers, does not execute trades, does not provide buy/sell recommendations, and does not sell signals. Use informational wording such as "market context", "news sentiment", "not financial advice", and "not a buy/sell signal".

Before TestFlight or App Store submission, provide a privacy policy URL and accurately disclose backend diagnostics, hosting logs, Google News RSS usage, and any third-party infrastructure. Keep custom-query logging privacy-light: full user-entered custom queries should not be stored long term.

## Troubleshooting

- Missing token: copy `.env.example` to `.env` with `cp .env.example .env`, then set `DISCORD_BOT_TOKEN` to the bot token from the Discord Developer Portal. The bot will not start with a blank token. Do not add quotes, spaces around `=`, or commit `.env`.
- Slash commands not appearing: confirm the app was invited with the `applications.commands` scope, then restart the bot so it can sync commands. For local testing, set `DISCORD_GUILD_ID` to your test server ID so guild-specific command sync happens immediately. If `DISCORD_GUILD_ID` is blank, global command sync can take up to an hour to appear in Discord.
- Dependency issues: confirm you are using Python 3.11+ and that the virtual environment is active with `source venv/bin/activate`, then reinstall MVP dependencies with `pip install -r requirements.txt`. Optional FinBERT dependencies live in `requirements-finbert.txt`; if FinBERT install or model loading fails, keep `SENTIMENT_MODEL=vader`.
