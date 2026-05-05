from pathlib import Path

README = Path(__file__).resolve().parent.parent / "README.md"


def test_readme_exists():
    assert README.is_file()


def test_readme_has_title():
    first_line = README.read_text(encoding="utf-8").splitlines()[0].strip()
    assert first_line == "# News Sentiment Scanner"


def test_readme_has_short_description():
    lines = [line.strip() for line in README.read_text(encoding="utf-8").splitlines()]
    description_lines = [line for line in lines[1:5] if line]
    assert description_lines, "README must include a short description after the title"
    description = description_lines[0]
    assert "sentiment" in description.lower()
    assert len(description) <= 300


def test_readme_has_mvp_scope_section():
    text = README.read_text(encoding="utf-8")
    assert "## MVP Scope" in text, "README must include an MVP Scope section"
    scope = text.split("## MVP Scope", 1)[1].split("\n## ", 1)[0].lower()
    for keyword in ("/market-sentiment", "google news", "vader", "sqlite", "cooldown"):
        assert keyword in scope, f"MVP Scope section must mention {keyword!r}"


def test_readme_has_prerequisites_section():
    text = README.read_text(encoding="utf-8")
    assert "## Prerequisites" in text, "README must include a Prerequisites section"
    prereqs = text.split("## Prerequisites", 1)[1].split("\n## ", 1)[0].lower()
    assert "python 3.11" in prereqs, "Prerequisites section must require Python 3.11+"


def test_readme_has_virtualenv_setup_commands():
    text = README.read_text(encoding="utf-8")
    assert "## Local Setup" in text, "README must include a Local Setup section"
    setup = text.split("## Local Setup", 1)[1].split("\n## ", 1)[0]
    assert "python -m venv venv" in setup, (
        "Local Setup must show how to create a virtual environment"
    )
    assert "source venv/bin/activate" in setup, (
        "Local Setup must show how to activate the virtual environment"
    )
    assert "pip install -r requirements.txt" in setup, (
        "Local Setup must show how to install dependencies"
    )


def test_requirements_file_exists_for_documented_install_command():
    requirements = README.parent / "requirements.txt"
    assert requirements.is_file(), (
        "README documents `pip install -r requirements.txt`; "
        "requirements.txt must exist at the repo root"
    )


def test_readme_documents_optional_finbert_install_command():
    text = README.read_text(encoding="utf-8")
    assert "## Local Setup" in text, "README must include a Local Setup section"
    setup = text.split("## Local Setup", 1)[1].split("\n## ", 1)[0]
    assert "pip install -r requirements-finbert.txt" in setup, (
        "Local Setup must document the optional FinBERT install command"
    )


def test_finbert_requirements_file_exists_for_documented_install_command():
    requirements = README.parent / "requirements-finbert.txt"
    assert requirements.is_file(), (
        "README documents `pip install -r requirements-finbert.txt`; "
        "requirements-finbert.txt must exist at the repo root"
    )


def test_readme_documents_env_example_copy_command():
    text = README.read_text(encoding="utf-8")
    assert "cp .env.example .env" in text, (
        "README must document copying .env.example to .env for local configuration"
    )


def test_readme_explains_copying_discord_bot_token_into_env():
    text = README.read_text(encoding="utf-8")
    setup = text.split("## Local Setup", 1)[1].split("\n## ", 1)[0].lower()

    assert "discord bot token" in setup
    assert "paste" in setup
    assert "after `discord_bot_token=`" in setup
    assert "discord_bot_token=your-copied-discord-bot-token" in setup
    assert "do not wrap the token in quotes" in setup
    assert "commit `.env`" in setup


def test_env_example_file_exists_for_documented_copy_command():
    env_example = README.parent / ".env.example"
    assert env_example.is_file(), (
        "README documents `cp .env.example .env`; .env.example must exist at the repo root"
    )


def test_readme_explains_each_env_example_variable():
    text = README.read_text(encoding="utf-8")
    assert "## Environment Variables" in text, (
        "README must include an Environment Variables section"
    )
    section = text.split("## Environment Variables", 1)[1].split("\n## ", 1)[0]

    env_example = README.parent / ".env.example"
    variable_names = []
    for line in env_example.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        variable_names.append(stripped.split("=", 1)[0])

    assert variable_names, ".env.example must declare at least one variable"
    for name in variable_names:
        assert f"`{name}`" in section, (
            f"Environment Variables section must explain `{name}`"
        )


def test_readme_explains_vader_finbert_comparison_and_fallback():
    text = README.read_text(encoding="utf-8")
    assert "## Sentiment Models" in text, (
        "README must include a Sentiment Models section"
    )
    section = text.split("## Sentiment Models", 1)[1].split("\n## ", 1)[0]
    lower = section.lower()

    for keyword in (
        "compares vader and finbert",
        "every scan",
        "vader is installed with `requirements.txt`",
        "finbert is optional",
        "install `requirements-finbert.txt`",
        "model weights are available locally",
        "falls back to vader automatically",
        "labels that fallback",
    ):
        assert keyword in lower, (
            "Sentiment Models section must explain VADER/FinBERT comparison "
            f"and FinBERT fallback; missing {keyword!r}"
        )


def test_readme_explains_article_scraping_is_off_by_default():
    text = README.read_text(encoding="utf-8")
    assert "## Article Scraping" in text, (
        "README must include an Article Scraping section"
    )
    section = text.split("## Article Scraping", 1)[1].split("\n## ", 1)[0]
    lower = section.lower()

    for keyword in (
        "off by default",
        "`enable_article_scraping=false`",
        "google news rss title and summary",
        "avoids extra requests to publisher websites",
        "`enable_article_scraping=true`",
        "fetch article pages",
        "falls back",
        "rss title and summary",
    ):
        assert keyword in lower, (
            "Article Scraping section must explain the disabled default, "
            f"RSS-only behavior, opt-in scraping, and fallback; missing {keyword!r}"
        )


def test_readme_mentions_guild_specific_command_sync_via_discord_guild_id():
    text = README.read_text(encoding="utf-8").lower()

    assert "`discord_guild_id`" in text
    assert "guild-specific command sync" in text


def test_readme_has_discord_developer_portal_setup_section():
    text = README.read_text(encoding="utf-8")
    assert "## Discord Developer Portal Setup" in text, (
        "README must include a Discord Developer Portal Setup section"
    )
    section = text.split("## Discord Developer Portal Setup", 1)[1].split("\n## ", 1)[0]
    lower = section.lower()
    for keyword in (
        "discord.com/developers/applications",
        "new application",
        "bot",
        "reset token",
        "oauth2",
        "applications.commands",
        "discord_bot_token",
        "discord_guild_id",
    ):
        assert keyword in lower, (
            f"Discord Developer Portal Setup section must mention {keyword!r}"
        )


def test_readme_explains_discord_application_and_bot_setup():
    text = README.read_text(encoding="utf-8")
    section = text.split("## Discord Developer Portal Setup", 1)[1].split("\n## ", 1)[0]
    lower = section.lower()

    for keyword in (
        "application is the container",
        "bot account",
        "installation",
        "discord provided link",
        "guild install",
        "bot",
        "applications.commands",
        "send messages",
        "embed links",
        "privileged gateway intents",
        "disabled",
        "developer mode",
        "copy server id",
    ):
        assert keyword in lower, (
            "Discord setup must explain creating the application, bot, "
            f"and invite settings; missing {keyword!r}"
        )


def test_readme_explains_required_invite_scopes():
    text = README.read_text(encoding="utf-8")
    section = text.split("## Discord Developer Portal Setup", 1)[1].split("\n## ", 1)[0]
    lower = section.lower()

    assert "`bot` scope" in lower
    assert "installs the bot user" in lower
    assert "send the embed response" in lower
    assert "`applications.commands` scope" in lower
    assert "installs the slash commands" in lower
    assert "/market-sentiment" in lower
    assert "may not appear" in lower


def test_readme_warns_discord_token_is_secret():
    text = README.read_text(encoding="utf-8")
    section = text.split("## Discord Developer Portal Setup", 1)[1].split("\n## ", 1)[0]
    lower = section.lower()

    assert "reset token" in lower
    assert "discord_bot_token" in lower
    assert "like a password" in lower
    assert "never commit" in lower


def test_readme_has_example_slash_commands():
    text = README.read_text(encoding="utf-8")
    run_section = text.split("## Run", 1)[1].split("\n## ", 1)[0]

    assert "Example slash commands:" in run_section
    for command in (
        "/market-sentiment symbol:NQ",
        "/market-sentiment symbol:XAUUSD detail:true",
        '/market-sentiment query:"Trump tariffs China stocks"',
        '/market-sentiment symbol:GER40 query:"ECB inflation"',
    ):
        assert command in run_section


def test_readme_explains_cache_ttl_and_repeated_command_behavior():
    text = README.read_text(encoding="utf-8")
    assert "## Cache and Repeated Requests" in text, (
        "README must explain cache TTL and repeated command behavior"
    )
    section = text.split("## Cache and Repeated Requests", 1)[1].split("\n## ", 1)[0]
    lower = section.lower()

    for keyword in (
        "sentiment_cache_ttl_seconds",
        "300 seconds",
        "local sqlite cache",
        "normalized symbol",
        "final routed query",
        "`detail` flag",
        "returned from local cache.",
        "ttl expires",
        "fetching rss data",
        "re-scores",
        "30-second per-user slash command cooldown",
        "no scan or cache lookup runs",
    ):
        assert keyword in lower, (
            "Cache section must explain TTL, cache hits, expiry refresh, "
            f"and cooldown behavior; missing {keyword!r}"
        )


def test_readme_troubleshooting_covers_common_discord_mvp_failures():
    text = README.read_text(encoding="utf-8")
    assert "## Troubleshooting" in text, "README must include a Troubleshooting section"
    section = text.split("## Troubleshooting", 1)[1].split("\n## ", 1)[0]
    lower = section.lower()

    for keyword in (
        "missing token",
        "cp .env.example .env",
        "`discord_bot_token`",
        "blank token",
        "slash commands not appearing",
        "`applications.commands` scope",
        "restart the bot",
        "`discord_guild_id`",
        "guild-specific command sync",
        "global command sync can take up to an hour",
        "dependency issues",
        "python 3.11+",
        "source venv/bin/activate",
        "pip install -r requirements.txt",
        "requirements-finbert.txt",
        "`sentiment_model=vader`",
    ):
        assert keyword in lower, (
            "Troubleshooting section must cover missing token, slash command "
            f"visibility, and dependency issues; missing {keyword!r}"
        )


def test_readme_has_non_goals_section():
    text = README.read_text(encoding="utf-8")
    assert "## Non-Goals" in text, "README must include a Non-Goals section"
    non_goals = text.split("## Non-Goals", 1)[1].split("\n## ", 1)[0].lower()
    assert "trade" in non_goals or "trading" in non_goals, (
        "Non-Goals section must state no live trading"
    )
    assert "broker" in non_goals, "Non-Goals section must state no broker execution"
