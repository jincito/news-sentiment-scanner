import ast
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
README = ROOT / "README.md"
COMMANDS = ROOT / "news_sentiment_scanner" / "bot" / "commands.py"


def read_section(name: str) -> str:
    text = README.read_text(encoding="utf-8")
    return text.split(f"## {name}", 1)[1].split("\n## ", 1)[0]


def literal_keyword(call: ast.Call, name: str) -> str | None:
    for keyword in call.keywords:
        if keyword.arg == name:
            value = ast.literal_eval(keyword.value)
            return value if isinstance(value, str) else None
    return None


def call_attr_name(node: ast.AST) -> str | None:
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
        return node.func.attr
    return None


def find_market_sentiment_function() -> ast.AsyncFunctionDef:
    module = ast.parse(COMMANDS.read_text(encoding="utf-8"))
    for node in ast.walk(module):
        if isinstance(node, ast.AsyncFunctionDef) and node.name == "market_sentiment":
            return node
    raise AssertionError("market_sentiment slash command handler not found")


def implemented_market_sentiment_command() -> dict[str, Any]:
    function = find_market_sentiment_function()
    command: dict[str, Any] = {"parameters": set()}

    for decorator in function.decorator_list:
        attr_name = call_attr_name(decorator)
        if attr_name == "command" and isinstance(decorator, ast.Call):
            command["name"] = literal_keyword(decorator, "name")
            command["description"] = literal_keyword(decorator, "description")

    args_with_defaults = zip(
        function.args.args[-len(function.args.defaults) :],
        function.args.defaults,
        strict=True,
    )
    for arg, default in args_with_defaults:
        if arg.arg == "interaction":
            continue
        command["parameters"].add(arg.arg)
        if arg.arg == "detail":
            command["detail_default"] = ast.literal_eval(default)

    return command


def test_readme_command_reference_matches_implemented_slash_command():
    run_section = read_section("Run")
    command = implemented_market_sentiment_command()

    assert f"`/{command['name']}`" in run_section
    assert command["description"] in run_section
    assert command["parameters"] == {"symbol", "query", "detail"}

    lower = run_section.lower()
    assert "provide at least `symbol` or `query`" in lower
    assert "`detail` (optional boolean)" in lower
    assert f"defaults to `{str(command['detail_default']).lower()}`" in lower

    for name in command["parameters"]:
        assert f"`{name}`" in run_section


def test_readme_example_slash_commands_use_only_implemented_options():
    run_section = read_section("Run")
    command = implemented_market_sentiment_command()
    examples = [
        line.strip()
        for line in run_section.splitlines()
        if line.strip().startswith("/market-sentiment")
    ]

    assert examples, "README must include /market-sentiment examples"
    for example in examples:
        documented_command, *_ = example.split(maxsplit=1)
        documented_options = set(re.findall(r"\b([A-Za-z][\w-]*):", example))
        assert documented_command == f"/{command['name']}"
        assert documented_options <= command["parameters"]

    covered_options = set().union(
        *(set(re.findall(r"\b([A-Za-z][\w-]*):", example)) for example in examples)
    )
    assert covered_options == command["parameters"]
