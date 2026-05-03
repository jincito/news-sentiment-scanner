"""Discord bot runner."""

from __future__ import annotations

import logging
from typing import Any

from news_sentiment_scanner.config.settings import Settings, get_settings
from news_sentiment_scanner.utils.logging_config import configure_logging

logger = logging.getLogger(__name__)


def describe_startup_error(exc: Exception) -> str:
    """Return a clear, token-safe startup error for common discord.py failures."""
    error_name = exc.__class__.__name__
    if error_name == "LoginFailure":
        return (
            "Discord rejected DISCORD_BOT_TOKEN. Reset the bot token in the Discord "
            "Developer Portal and update your .env file."
        )
    if error_name == "PrivilegedIntentsRequired":
        return (
            "Discord rejected startup because privileged intents are required. Keep "
            "privileged intents disabled for this MVP and confirm the bot application settings."
        )
    if error_name in {"ConnectionClosed", "GatewayNotFound", "HTTPException"} or isinstance(exc, OSError):
        return f"Discord bot could not connect to Discord during startup: {exc}"
    return f"Discord bot failed during startup: {exc}"


def validate_discord_bot_token(token: str) -> str:
    """Return a sanitized Discord bot token or raise before connecting."""
    sanitized = token.strip()
    if not sanitized:
        raise RuntimeError("DISCORD_BOT_TOKEN is required to run the Discord bot.")
    if any(character.isspace() for character in sanitized):
        raise RuntimeError("DISCORD_BOT_TOKEN must not contain whitespace.")
    return sanitized


async def register_market_sentiment_command(bot: Any, settings: Settings) -> None:
    """Register the market sentiment slash command cog."""
    from news_sentiment_scanner.bot.commands import MarketSentimentCog

    await bot.add_cog(MarketSentimentCog(bot, settings))


def _command_names(synced: Any) -> list[str]:
    names: list[str] = []
    for command in synced:
        name = getattr(command, "name", None)
        names.append(name if isinstance(name, str) else str(command))
    return names


async def sync_application_commands(bot: Any, settings: Settings, discord_module: Any) -> None:
    """Sync slash commands to a configured guild or globally."""
    if settings.discord_guild_id is not None:
        guild = discord_module.Object(id=settings.discord_guild_id)
        bot.tree.copy_global_to(guild=guild)
        synced = await bot.tree.sync(guild=guild)
        logger.info(
            "Synced %s slash command(s) to guild %s: %s",
            len(synced),
            settings.discord_guild_id,
            _command_names(synced),
        )
        return

    synced = await bot.tree.sync()
    logger.info("Synced %s global slash command(s): %s", len(synced), _command_names(synced))


def create_bot(settings: Settings | None = None) -> Any:
    """Create a Discord bot with the MVP slash commands registered during setup."""
    settings = settings or get_settings()

    try:
        import discord
        from discord.ext import commands
    except ImportError as exc:
        raise RuntimeError("discord.py is not installed. Run `pip install -r requirements.txt`.") from exc

    intents = discord.Intents.default()
    bot = commands.Bot(command_prefix="!", intents=intents)

    @bot.event
    async def on_ready() -> None:
        user = str(bot.user) if bot.user is not None else "unknown"
        user_id = getattr(bot.user, "id", None)
        if user_id is None:
            logger.info("Discord bot ready as %s", user)
        else:
            logger.info("Discord bot ready as %s (id=%s)", user, user_id)

    async def setup_hook() -> None:
        await register_market_sentiment_command(bot, settings)
        logger.info("Registered /market-sentiment command")
        await sync_application_commands(bot, settings, discord)

    bot.setup_hook = setup_hook
    return bot


def run() -> None:
    """Start the local Discord bot."""
    settings = get_settings()
    configure_logging(settings.log_level)

    try:
        token = validate_discord_bot_token(settings.discord_bot_token)
    except RuntimeError as exc:
        logger.error("Discord bot startup failed: %s", exc)
        raise

    try:
        bot = create_bot(settings)
    except RuntimeError as exc:
        logger.error("Discord bot startup failed: %s", exc)
        raise

    logger.info("Starting Discord bot")
    try:
        bot.run(token)
    except Exception as exc:
        message = describe_startup_error(exc)
        logger.error("%s", message)
        raise RuntimeError(message) from exc
