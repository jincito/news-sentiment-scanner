# PRD-11 — Compile, Test, and Local Smoke Check

## Objective

Verify the local Discord MVP builds, passes tests, imports cleanly, and works in a real Discord test guild.

## Acceptance Criteria

- `python -m compileall news_sentiment_scanner` passes.
- `pytest -v` passes.
- Bot starts locally.
- Slash commands work in Discord test guild.
- Cache hit is observable on repeated command.
- Cooldown and bad input paths behave correctly.

## Tasks

- [x] Run `python -m compileall news_sentiment_scanner`
- [x] Fix any compile/import errors
- [x] Run `pytest -v`
- [x] Fix all failing tests
- [x] Start the bot with `python -m news_sentiment_scanner.main discord`
- [x] Verify bot logs successful startup
- [x] Verify slash command sync in the test guild
- [x] Run `/market-sentiment symbol:NQ`
- [x] Run `/market-sentiment symbol:XAUUSD detail:true`
- [x] Run `/market-sentiment query:"Trump tariffs China stocks"`
- [x] Run `/market-sentiment symbol:GER40 query:"ECB inflation"`
- [x] Repeat `/market-sentiment symbol:NQ` and verify cache response is fast
- [x] Run `/market-sentiment` with no inputs and verify helpful error embed
- [x] Trigger cooldown by running command repeatedly and verify cooldown message
- [x] Test invalid/missing token startup behavior if practical
- [x] Review logs for unexpected warnings/errors
- [x] Confirm no live trading or broker execution was added
- [x] Confirm README instructions match the implemented commands