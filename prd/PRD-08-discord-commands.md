# PRD-08 — Discord Embeds and Slash Command Cog

## Objective

Build the Discord embed response and `/market-sentiment` slash command handler.

## Acceptance Criteria

- Slash command accepts optional `symbol`, `query`, and `detail` arguments.
- Command defers immediately before doing work.
- Command validates inputs and returns helpful errors.
- Command uses cache before running a fresh scan.
- Command returns a concise Discord embed.
- `detail=true` includes only top 3–5 articles.
- Per-user cooldown is enforced.

## Files

- `news_sentiment_scanner/bot/embeds.py`
- `news_sentiment_scanner/bot/commands.py`
- `tests/test_commands.py` optional/best-effort

## Tasks

- [x] Implement `build_sentiment_embed(report, detail: bool)`
- [x] Add embed title `Market Sentiment: {symbol or query}`
- [x] Add overall sentiment field
- [x] Add score field with signed decimal formatting
- [x] Add confidence field as percentage
- [x] Add sources scanned field
- [x] Add signal field
- [x] Add query used field
- [x] Add last updated field
- [x] Add safe footer that sentiment is not financial advice
- [x] When `detail=true`, add top 3–5 article fields
- [x] Truncate long article titles and summaries to fit Discord limits
- [x] Implement `MarketSentimentCog`
- [x] Register `/market-sentiment` slash command
- [x] Add optional `symbol` argument
- [x] Add optional `query` argument
- [x] Add optional `detail` boolean argument defaulting to `false`
- [x] Add per-user cooldown of 1 use per 30 seconds
- [x] Call `interaction.response.defer()` immediately
- [x] Validate that symbol or query is provided
- [x] Sanitize user query text
- [x] Build cache key
- [x] Return cached report if fresh
- [x] Route symbol/query to final search query
- [x] Fetch Google News RSS articles
- [x] Aggregate sentiment report
- [x] Store report in cache
- [x] Append report to event store
- [x] Send embed using `interaction.followup.send()`
- [x] Handle errors gracefully with a helpful follow-up message
- [x] Add best-effort command handler test with mocked interaction