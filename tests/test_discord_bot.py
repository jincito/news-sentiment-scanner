from __future__ import annotations

import asyncio
import logging
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace

from news_sentiment_scanner.app import discord_bot
from news_sentiment_scanner.config.settings import Settings, get_settings


def settings_for(tmp_path: Path, *, guild_id: int | None = None) -> Settings:
    return Settings(
        DISCORD_BOT_TOKEN="test-token",
        DISCORD_GUILD_ID=guild_id,
        CACHE_DB_PATH=tmp_path / "cache.sqlite",
    )


def test_register_market_sentiment_command_adds_cog(
    tmp_path: Path,
    monkeypatch,
) -> None:  # type: ignore[no-untyped-def]
    created: dict[str, object] = {}

    class FakeMarketSentimentCog:
        def __init__(self, bot: object, settings: Settings) -> None:
            created["bot"] = bot
            created["settings"] = settings

    fake_command_module = ModuleType("news_sentiment_scanner.bot.commands")
    fake_command_module.MarketSentimentCog = FakeMarketSentimentCog
    monkeypatch.setitem(sys.modules, "news_sentiment_scanner.bot.commands", fake_command_module)

    class FakeBot:
        def __init__(self) -> None:
            self.cogs: list[object] = []

        async def add_cog(self, cog: object) -> None:
            self.cogs.append(cog)

    bot = FakeBot()
    settings = settings_for(tmp_path)

    asyncio.run(discord_bot.register_market_sentiment_command(bot, settings))

    assert len(bot.cogs) == 1
    assert isinstance(bot.cogs[0], FakeMarketSentimentCog)
    assert created == {"bot": bot, "settings": settings}


def test_sync_application_commands_uses_configured_guild(tmp_path: Path, caplog) -> None:  # type: ignore[no-untyped-def]
    class FakeTree:
        def __init__(self) -> None:
            self.copied_guilds: list[object] = []
            self.synced_guilds: list[object | None] = []

        def copy_global_to(self, *, guild: object) -> None:
            self.copied_guilds.append(guild)

        async def sync(self, *, guild: object | None = None) -> list[str]:
            self.synced_guilds.append(guild)
            return ["market-sentiment"]

    bot = SimpleNamespace(tree=FakeTree())
    fake_discord = SimpleNamespace(Object=lambda *, id: SimpleNamespace(id=id))
    settings = settings_for(tmp_path, guild_id=12345)

    with caplog.at_level(logging.INFO, logger=discord_bot.__name__):
        asyncio.run(discord_bot.sync_application_commands(bot, settings, fake_discord))

    assert bot.tree.copied_guilds[0].id == 12345
    assert bot.tree.synced_guilds[0].id == 12345
    assert "Synced 1 slash command(s) to guild 12345: ['market-sentiment']" in caplog.messages


def test_sync_application_commands_logs_command_names_from_app_command_objects(
    tmp_path: Path,
    caplog,
) -> None:  # type: ignore[no-untyped-def]
    class FakeAppCommand:
        def __init__(self, name: str) -> None:
            self.name = name

    class FakeTree:
        def copy_global_to(self, *, guild: object) -> None:
            pass

        async def sync(self, *, guild: object | None = None) -> list[FakeAppCommand]:
            return [FakeAppCommand("market-sentiment")]

    bot = SimpleNamespace(tree=FakeTree())
    fake_discord = SimpleNamespace(Object=lambda *, id: SimpleNamespace(id=id))
    settings = settings_for(tmp_path, guild_id=99999)

    with caplog.at_level(logging.INFO, logger=discord_bot.__name__):
        asyncio.run(discord_bot.sync_application_commands(bot, settings, fake_discord))

    assert (
        "Synced 1 slash command(s) to guild 99999: ['market-sentiment']" in caplog.messages
    )


def test_sync_application_commands_uses_global_sync_without_guild(
    tmp_path: Path,
    caplog,
) -> None:  # type: ignore[no-untyped-def]
    class FakeTree:
        def __init__(self) -> None:
            self.copied_guilds: list[object] = []
            self.sync_call_count = 0

        def copy_global_to(self, *, guild: object) -> None:
            self.copied_guilds.append(guild)

        async def sync(self) -> list[str]:
            self.sync_call_count += 1
            return ["market-sentiment", "health"]

    def fail_if_guild_object_is_created(*, id: int) -> object:
        raise AssertionError(f"guild object should not be created for global sync: {id}")

    bot = SimpleNamespace(tree=FakeTree())
    fake_discord = SimpleNamespace(Object=fail_if_guild_object_is_created)
    settings = settings_for(tmp_path)

    with caplog.at_level(logging.INFO, logger=discord_bot.__name__):
        asyncio.run(discord_bot.sync_application_commands(bot, settings, fake_discord))

    assert bot.tree.copied_guilds == []
    assert bot.tree.sync_call_count == 1
    assert "Synced 2 global slash command(s): ['market-sentiment', 'health']" in caplog.messages


def test_create_bot_registers_market_sentiment_during_setup(
    tmp_path: Path,
    monkeypatch,
    caplog,
) -> None:  # type: ignore[no-untyped-def]
    registered: list[tuple[object, Settings]] = []

    async def fake_register(bot: object, settings: Settings) -> None:
        registered.append((bot, settings))

    class FakeUser:
        id = 98765

        def __str__(self) -> str:
            return "test-bot#0001"

    monkeypatch.setattr(discord_bot, "register_market_sentiment_command", fake_register)

    class FakeTree:
        def __init__(self) -> None:
            self.copied_guilds: list[object] = []
            self.synced_guilds: list[object | None] = []

        def copy_global_to(self, *, guild: object) -> None:
            self.copied_guilds.append(guild)

        async def sync(self, *, guild: object | None = None) -> list[str]:
            self.synced_guilds.append(guild)
            return ["market-sentiment"]

    class FakeBot:
        def __init__(self, *, command_prefix: str, intents: object) -> None:
            self.command_prefix = command_prefix
            self.intents = intents
            self.tree = FakeTree()
            self.user = FakeUser()
            self.events: dict[str, object] = {}
            self.ran_with: str | None = None

        def event(self, callback: object) -> object:
            self.events[callback.__name__] = callback
            return callback

        def run(self, token: str) -> None:
            self.ran_with = token

    default_intent_calls: list[bool] = []

    def fake_default_intents() -> str:
        default_intent_calls.append(True)
        return "default-intents"

    fake_discord = ModuleType("discord")
    fake_discord.Intents = SimpleNamespace(default=fake_default_intents)
    fake_discord.Object = lambda *, id: SimpleNamespace(id=id)
    fake_ext = ModuleType("discord.ext")
    fake_commands = ModuleType("discord.ext.commands")
    fake_commands.Bot = FakeBot
    fake_ext.commands = fake_commands

    monkeypatch.setitem(sys.modules, "discord", fake_discord)
    monkeypatch.setitem(sys.modules, "discord.ext", fake_ext)
    monkeypatch.setitem(sys.modules, "discord.ext.commands", fake_commands)

    settings = settings_for(tmp_path, guild_id=12345)
    bot = discord_bot.create_bot(settings)

    with caplog.at_level(logging.INFO, logger=discord_bot.__name__):
        asyncio.run(bot.setup_hook())
        asyncio.run(bot.events["on_ready"]())

    assert bot.command_prefix == "!"
    assert default_intent_calls == [True]
    assert bot.intents == "default-intents"
    assert registered == [(bot, settings)]
    assert bot.tree.copied_guilds[0].id == 12345
    assert bot.tree.synced_guilds[0].id == 12345
    assert "Discord bot ready as test-bot#0001 (id=98765)" in caplog.messages
    assert "Synced 1 slash command(s) to guild 12345: ['market-sentiment']" in caplog.messages


def test_create_bot_loads_settings_through_get_settings(
    tmp_path: Path,
    monkeypatch,
) -> None:  # type: ignore[no-untyped-def]
    settings = settings_for(tmp_path, guild_id=67890)
    registered: list[tuple[object, Settings]] = []

    async def fake_register(bot: object, loaded_settings: Settings) -> None:
        registered.append((bot, loaded_settings))

    monkeypatch.setattr(discord_bot, "get_settings", lambda: settings)
    monkeypatch.setattr(discord_bot, "register_market_sentiment_command", fake_register)

    class FakeTree:
        def __init__(self) -> None:
            self.copied_guilds: list[object] = []
            self.synced_guilds: list[object | None] = []

        def copy_global_to(self, *, guild: object) -> None:
            self.copied_guilds.append(guild)

        async def sync(self, *, guild: object | None = None) -> list[str]:
            self.synced_guilds.append(guild)
            return ["market-sentiment"]

    class FakeBot:
        def __init__(self, *, command_prefix: str, intents: object) -> None:
            self.command_prefix = command_prefix
            self.intents = intents
            self.tree = FakeTree()
            self.user = "test-bot"
            self.events: dict[str, object] = {}

        def event(self, callback: object) -> object:
            self.events[callback.__name__] = callback
            return callback

    fake_discord = ModuleType("discord")
    fake_discord.Intents = SimpleNamespace(default=lambda: "default-intents")
    fake_discord.Object = lambda *, id: SimpleNamespace(id=id)
    fake_ext = ModuleType("discord.ext")
    fake_commands = ModuleType("discord.ext.commands")
    fake_commands.Bot = FakeBot
    fake_ext.commands = fake_commands

    monkeypatch.setitem(sys.modules, "discord", fake_discord)
    monkeypatch.setitem(sys.modules, "discord.ext", fake_ext)
    monkeypatch.setitem(sys.modules, "discord.ext.commands", fake_commands)

    bot = discord_bot.create_bot()

    asyncio.run(bot.setup_hook())
    asyncio.run(bot.events["on_ready"]())

    assert registered == [(bot, settings)]
    assert bot.tree.copied_guilds[0].id == 67890
    assert bot.tree.synced_guilds[0].id == 67890


def test_run_loads_environment_settings_through_get_settings(
    tmp_path: Path,
    monkeypatch,
) -> None:  # type: ignore[no-untyped-def]
    cache_path = tmp_path / "cache.sqlite"
    calls: dict[str, object] = {}
    get_settings.cache_clear()
    monkeypatch.setenv("DISCORD_BOT_TOKEN", "env-token")
    monkeypatch.setenv("DISCORD_GUILD_ID", "24680")
    monkeypatch.setenv("CACHE_DB_PATH", str(cache_path))
    monkeypatch.setenv("LOG_LEVEL", "debug")

    class FakeBot:
        def run(self, token: str) -> None:
            calls["token"] = token

    def fake_configure_logging(level: str) -> None:
        calls["log_level"] = level

    def fake_create_bot(created_settings: Settings) -> FakeBot:
        calls["settings"] = created_settings
        return FakeBot()

    monkeypatch.setattr(discord_bot, "configure_logging", fake_configure_logging)
    monkeypatch.setattr(discord_bot, "create_bot", fake_create_bot)

    try:
        discord_bot.run()
    finally:
        get_settings.cache_clear()

    loaded_settings = calls["settings"]
    assert isinstance(loaded_settings, Settings)
    assert loaded_settings.discord_bot_token == "env-token"
    assert loaded_settings.discord_guild_id == 24680
    assert loaded_settings.cache_db_path == cache_path
    assert calls["log_level"] == "DEBUG"
    assert calls["token"] == "env-token"


def test_run_configures_logging_and_starts_bot(
    tmp_path: Path,
    monkeypatch,
) -> None:  # type: ignore[no-untyped-def]
    settings = settings_for(tmp_path)
    calls: dict[str, object] = {}

    class FakeBot:
        def run(self, token: str) -> None:
            calls["token"] = token

    def fake_configure_logging(level: str) -> None:
        calls["log_level"] = level

    def fake_create_bot(created_settings: Settings) -> FakeBot:
        calls["settings"] = created_settings
        return FakeBot()

    monkeypatch.setattr(discord_bot, "get_settings", lambda: settings)
    monkeypatch.setattr(discord_bot, "configure_logging", fake_configure_logging)
    monkeypatch.setattr(discord_bot, "create_bot", fake_create_bot)

    discord_bot.run()

    assert calls == {
        "log_level": "INFO",
        "settings": settings,
        "token": "test-token",
    }


def test_run_logs_successful_startup_before_bot_runs(
    tmp_path: Path,
    monkeypatch,
    caplog,
) -> None:  # type: ignore[no-untyped-def]
    settings = settings_for(tmp_path)
    log_messages_at_run_time: list[str] = []

    class FakeBot:
        def run(self, token: str) -> None:
            log_messages_at_run_time.extend(record.getMessage() for record in caplog.records)

    monkeypatch.setattr(discord_bot, "get_settings", lambda: settings)
    monkeypatch.setattr(discord_bot, "configure_logging", lambda _level: None)
    monkeypatch.setattr(discord_bot, "create_bot", lambda _settings: FakeBot())

    with caplog.at_level(logging.INFO, logger=discord_bot.__name__):
        discord_bot.run()

    assert "Starting Discord bot" in log_messages_at_run_time
    assert "Starting Discord bot" in caplog.messages


def test_run_trims_discord_bot_token_before_starting_bot(
    tmp_path: Path,
    monkeypatch,
) -> None:  # type: ignore[no-untyped-def]
    settings = Settings(
        DISCORD_BOT_TOKEN="  test-token\n",
        CACHE_DB_PATH=tmp_path / "cache.sqlite",
    )
    calls: dict[str, object] = {}

    class FakeBot:
        def run(self, token: str) -> None:
            calls["token"] = token

    def fake_create_bot(created_settings: Settings) -> FakeBot:
        calls["settings"] = created_settings
        return FakeBot()

    monkeypatch.setattr(discord_bot, "get_settings", lambda: settings)
    monkeypatch.setattr(discord_bot, "configure_logging", lambda _level: None)
    monkeypatch.setattr(discord_bot, "create_bot", fake_create_bot)

    discord_bot.run()

    assert calls == {
        "settings": settings,
        "token": "test-token",
    }


def test_run_requires_discord_bot_token(
    tmp_path: Path,
    monkeypatch,
    caplog,
) -> None:  # type: ignore[no-untyped-def]
    settings = Settings(DISCORD_BOT_TOKEN="", CACHE_DB_PATH=tmp_path / "cache.sqlite")
    calls: dict[str, object] = {}

    def fake_configure_logging(level: str) -> None:
        calls["log_level"] = level

    def fake_create_bot(_settings: Settings) -> object:
        calls["created_bot"] = True
        return object()

    monkeypatch.setattr(discord_bot, "get_settings", lambda: settings)
    monkeypatch.setattr(discord_bot, "configure_logging", fake_configure_logging)
    monkeypatch.setattr(discord_bot, "create_bot", fake_create_bot)

    with caplog.at_level(logging.ERROR, logger=discord_bot.__name__):
        try:
            discord_bot.run()
        except RuntimeError as exc:
            assert str(exc) == "DISCORD_BOT_TOKEN is required to run the Discord bot."
        else:
            raise AssertionError("discord_bot.run() should require DISCORD_BOT_TOKEN")

    assert "Discord bot startup failed: DISCORD_BOT_TOKEN is required to run the Discord bot." in caplog.messages
    assert calls == {"log_level": "INFO"}


def test_run_logs_discord_py_import_failure(
    tmp_path: Path,
    monkeypatch,
    caplog,
) -> None:  # type: ignore[no-untyped-def]
    settings = settings_for(tmp_path)
    calls: dict[str, object] = {}

    def fake_configure_logging(level: str) -> None:
        calls["log_level"] = level

    def fake_create_bot(_settings: Settings) -> object:
        raise RuntimeError("discord.py is not installed. Run `pip install -r requirements.txt`.")

    monkeypatch.setattr(discord_bot, "get_settings", lambda: settings)
    monkeypatch.setattr(discord_bot, "configure_logging", fake_configure_logging)
    monkeypatch.setattr(discord_bot, "create_bot", fake_create_bot)

    with caplog.at_level(logging.ERROR, logger=discord_bot.__name__):
        try:
            discord_bot.run()
        except RuntimeError as exc:
            assert str(exc) == "discord.py is not installed. Run `pip install -r requirements.txt`."
        else:
            raise AssertionError("discord_bot.run() should fail when discord.py is unavailable")

    assert (
        "Discord bot startup failed: discord.py is not installed. "
        "Run `pip install -r requirements.txt`."
    ) in caplog.messages
    assert calls == {"log_level": "INFO"}


def test_run_logs_invalid_discord_token_without_exposing_token(
    tmp_path: Path,
    monkeypatch,
    caplog,
) -> None:  # type: ignore[no-untyped-def]
    raw_token = "super-secret-token"
    settings = Settings(DISCORD_BOT_TOKEN=raw_token, CACHE_DB_PATH=tmp_path / "cache.sqlite")

    class LoginFailure(Exception):
        pass

    class FakeBot:
        def run(self, token: str) -> None:
            assert token == raw_token
            raise LoginFailure(f"Improper token has been passed: {raw_token}")

    monkeypatch.setattr(discord_bot, "get_settings", lambda: settings)
    monkeypatch.setattr(discord_bot, "configure_logging", lambda _level: None)
    monkeypatch.setattr(discord_bot, "create_bot", lambda _settings: FakeBot())

    with caplog.at_level(logging.ERROR, logger=discord_bot.__name__):
        try:
            discord_bot.run()
        except RuntimeError as exc:
            assert str(exc) == (
                "Discord rejected DISCORD_BOT_TOKEN. Reset the bot token in the Discord "
                "Developer Portal and update your .env file."
            )
        else:
            raise AssertionError("discord_bot.run() should translate invalid token startup errors")

    assert caplog.messages == [
        "Discord rejected DISCORD_BOT_TOKEN. Reset the bot token in the Discord "
        "Developer Portal and update your .env file."
    ]
    assert raw_token not in caplog.text


def test_run_logs_connection_startup_failure(
    tmp_path: Path,
    monkeypatch,
    caplog,
) -> None:  # type: ignore[no-untyped-def]
    settings = settings_for(tmp_path)

    class FakeBot:
        def run(self, token: str) -> None:
            raise OSError("network unreachable")

    monkeypatch.setattr(discord_bot, "get_settings", lambda: settings)
    monkeypatch.setattr(discord_bot, "configure_logging", lambda _level: None)
    monkeypatch.setattr(discord_bot, "create_bot", lambda _settings: FakeBot())

    with caplog.at_level(logging.ERROR, logger=discord_bot.__name__):
        try:
            discord_bot.run()
        except RuntimeError as exc:
            assert str(exc) == (
                "Discord bot could not connect to Discord during startup: network unreachable"
            )
        else:
            raise AssertionError("discord_bot.run() should translate connection startup errors")

    assert (
        "Discord bot could not connect to Discord during startup: network unreachable"
        in caplog.messages
    )


def test_run_logs_privileged_intents_startup_failure(
    tmp_path: Path,
    monkeypatch,
    caplog,
) -> None:  # type: ignore[no-untyped-def]
    settings = settings_for(tmp_path)

    class PrivilegedIntentsRequired(Exception):
        pass

    class FakeBot:
        def run(self, token: str) -> None:
            raise PrivilegedIntentsRequired("shard ID None requested privileged intents")

    monkeypatch.setattr(discord_bot, "get_settings", lambda: settings)
    monkeypatch.setattr(discord_bot, "configure_logging", lambda _level: None)
    monkeypatch.setattr(discord_bot, "create_bot", lambda _settings: FakeBot())

    with caplog.at_level(logging.ERROR, logger=discord_bot.__name__):
        try:
            discord_bot.run()
        except RuntimeError as exc:
            assert str(exc) == (
                "Discord rejected startup because privileged intents are required. Keep "
                "privileged intents disabled for this MVP and confirm the bot application settings."
            )
        else:
            raise AssertionError("discord_bot.run() should translate privileged intents errors")

    assert caplog.messages == [
        "Discord rejected startup because privileged intents are required. Keep "
        "privileged intents disabled for this MVP and confirm the bot application settings."
    ]


def test_run_logs_unexpected_startup_failure(
    tmp_path: Path,
    monkeypatch,
    caplog,
) -> None:  # type: ignore[no-untyped-def]
    settings = settings_for(tmp_path)

    class FakeBot:
        def run(self, token: str) -> None:
            raise ValueError("bad startup state")

    monkeypatch.setattr(discord_bot, "get_settings", lambda: settings)
    monkeypatch.setattr(discord_bot, "configure_logging", lambda _level: None)
    monkeypatch.setattr(discord_bot, "create_bot", lambda _settings: FakeBot())

    with caplog.at_level(logging.ERROR, logger=discord_bot.__name__):
        try:
            discord_bot.run()
        except RuntimeError as exc:
            assert str(exc) == "Discord bot failed during startup: bad startup state"
        else:
            raise AssertionError("discord_bot.run() should translate unexpected startup errors")

    assert "Discord bot failed during startup: bad startup state" in caplog.messages


def test_run_rejects_whitespace_only_discord_bot_token_before_creating_bot(
    tmp_path: Path,
    monkeypatch,
) -> None:  # type: ignore[no-untyped-def]
    settings = Settings(DISCORD_BOT_TOKEN=" \n\t ", CACHE_DB_PATH=tmp_path / "cache.sqlite")
    calls: dict[str, object] = {}

    def fake_configure_logging(level: str) -> None:
        calls["log_level"] = level

    def fake_create_bot(_settings: Settings) -> object:
        calls["created_bot"] = True
        return object()

    monkeypatch.setattr(discord_bot, "get_settings", lambda: settings)
    monkeypatch.setattr(discord_bot, "configure_logging", fake_configure_logging)
    monkeypatch.setattr(discord_bot, "create_bot", fake_create_bot)

    try:
        discord_bot.run()
    except RuntimeError as exc:
        assert str(exc) == "DISCORD_BOT_TOKEN is required to run the Discord bot."
    else:
        raise AssertionError("discord_bot.run() should reject a whitespace-only token")

    assert calls == {"log_level": "INFO"}


def test_run_rejects_discord_bot_token_with_internal_whitespace_before_creating_bot(
    tmp_path: Path,
    monkeypatch,
) -> None:  # type: ignore[no-untyped-def]
    settings = Settings(DISCORD_BOT_TOKEN="test token", CACHE_DB_PATH=tmp_path / "cache.sqlite")
    calls: dict[str, object] = {}

    def fake_configure_logging(level: str) -> None:
        calls["log_level"] = level

    def fake_create_bot(_settings: Settings) -> object:
        calls["created_bot"] = True
        return object()

    monkeypatch.setattr(discord_bot, "get_settings", lambda: settings)
    monkeypatch.setattr(discord_bot, "configure_logging", fake_configure_logging)
    monkeypatch.setattr(discord_bot, "create_bot", fake_create_bot)

    try:
        discord_bot.run()
    except RuntimeError as exc:
        assert str(exc) == "DISCORD_BOT_TOKEN must not contain whitespace."
    else:
        raise AssertionError("discord_bot.run() should reject token whitespace")

    assert calls == {"log_level": "INFO"}
