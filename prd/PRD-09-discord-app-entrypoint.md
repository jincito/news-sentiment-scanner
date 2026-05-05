# PRD-09 — Discord App Runner and Main Entrypoint

## Objective

Create the Discord client runner and package entrypoint for local execution.

## Acceptance Criteria

- Bot can be started with `python -m news_sentiment_scanner.main discord`.
- Bot loads settings from `.env`.
- Bot registers the `/market-sentiment` command.
- Guild-specific sync is used when `DISCORD_GUILD_ID` is set.
- Startup logs are clear.

## Files

- `news_sentiment_scanner/app/discord_bot.py`
- `news_sentiment_scanner/main.py`

## Tasks

- [x] Implement `discord_bot.run() -> None`
- [x] Load settings through `get_settings()`
- [x] Configure logging at startup
- [x] Validate `DISCORD_BOT_TOKEN` before connecting
- [x] Create `discord.Intents.default()`
- [x] Create `commands.Bot`
- [x] Add/register `MarketSentimentCog`
- [x] Implement `on_ready` logging
- [x] Sync commands to `DISCORD_GUILD_ID` if provided
- [x] Sync commands globally if guild ID is not provided
- [x] Handle invalid token/startup errors with clear logs
- [x] Implement `main.py` dispatcher
- [x] Support command `discord`
- [x] Print or log helpful usage for unknown commands
- [x] Ensure imports do not require Discord token during unit tests