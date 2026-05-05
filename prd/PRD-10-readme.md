# PRD-10 — README Setup Walkthrough

## Objective

Write a clear README that explains local setup, Discord bot creation, environment configuration, running the bot, and example commands.

## Acceptance Criteria

- README explains what the MVP does and does not do.
- README includes local Python setup.
- README includes Discord application/bot setup.
- README includes OAuth invite instructions.
- README includes `.env` configuration.
- README includes run commands and sample slash commands.
- README explains cache behavior and optional FinBERT/article scraping.

## Files

- `README.md`

## Tasks

- [x] Add project title and short description
- [x] Add MVP scope section
- [x] Add non-goals section stating no live trading or broker execution
- [x] Add prerequisites section for Python 3.11+
- [x] Add virtual environment setup commands
- [x] Add `pip install -r requirements.txt` command
- [x] Add optional `pip install -r requirements-finbert.txt` command
- [x] Add `.env.example` copy instructions
- [x] Explain each `.env` variable
- [x] Add Discord Developer Portal setup steps
- [x] Explain creating Discord application and bot
- [x] Explain copying bot token into `.env`
- [x] Explain inviting bot with `bot` and `applications.commands` scopes
- [x] Mention guild-specific command sync via `DISCORD_GUILD_ID`
- [x] Add run command `python -m news_sentiment_scanner.main discord`
- [x] Add example slash commands
- [x] Explain cache TTL and repeated command behavior
- [x] Explain article scraping is off by default
- [x] Explain FinBERT is optional and VADER is default
- [x] Add testing commands
- [x] Add troubleshooting section for missing token, slash commands not appearing, and dependency issues