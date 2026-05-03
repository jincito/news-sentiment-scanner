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


def test_readme_has_non_goals_section():
    text = README.read_text(encoding="utf-8")
    assert "## Non-Goals" in text, "README must include a Non-Goals section"
    non_goals = text.split("## Non-Goals", 1)[1].split("\n## ", 1)[0].lower()
    assert "trade" in non_goals or "trading" in non_goals, (
        "Non-Goals section must state no live trading"
    )
    assert "broker" in non_goals, "Non-Goals section must state no broker execution"
