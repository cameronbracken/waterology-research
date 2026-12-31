import json
from pathlib import Path

from typer.testing import CliRunner

from waterology.cli import app
from waterology.runtime.install import Runtime
from waterology.runtime.mcp import registration_command, runtime_mcp_config

ROOT = Path(__file__).resolve().parents[2]
runner = CliRunner()


def test_claude_and_codex_plugins_share_stdio_registration() -> None:
    registration = json.loads((ROOT / ".mcp.json").read_text())
    codex = json.loads((ROOT / ".codex-plugin" / "plugin.json").read_text())
    codex_project = (ROOT / ".codex" / "config.toml").read_text(encoding="utf-8")

    assert registration == {"mcpServers": {"waterology": {"command": "waterology-mcp"}}}
    assert codex["mcpServers"] == "./.mcp.json"
    assert codex_project == '[mcp_servers.waterology]\ncommand = "waterology-mcp"\n'


def test_opencode_project_config_uses_current_v2_shape() -> None:
    config = json.loads((ROOT / "opencode.json").read_text())

    assert config["mcp"]["waterology"] == {
        "type": "local",
        "command": ["waterology-mcp"],
        "cwd": ".",
        "enabled": True,
    }


def test_runtime_config_snippets_contain_no_machine_paths_or_environment() -> None:
    for runtime in (
        Runtime.ANTIGRAVITY,
        Runtime.CLAUDE,
        Runtime.CODEX,
        Runtime.HERMES,
        Runtime.OPENCODE,
        Runtime.PI,
    ):
        config = runtime_mcp_config(runtime)
        serialized = json.dumps(config, sort_keys=True)
        assert "waterology-mcp" in serialized
        assert str(Path.home()) not in serialized
        assert "environment" not in serialized


def test_antigravity_uses_mcp_config_and_cli_registration() -> None:
    assert runtime_mcp_config(Runtime.ANTIGRAVITY) == {
        "mcpServers": {"waterology": {"command": "waterology-mcp"}}
    }

    result = runner.invoke(app, ["mcp", "config", "antigravity", "--json"])

    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert payload["command"] == [
        "agy",
        "mcp",
        "add",
        "waterology",
        "waterology-mcp",
    ]


def test_hermes_uses_mcp_servers_config_and_cli_registration() -> None:
    assert runtime_mcp_config(Runtime.HERMES) == {
        "mcp_servers": {"waterology": {"command": "waterology-mcp"}}
    }

    result = runner.invoke(app, ["mcp", "config", "hermes", "--json"])

    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert payload["runtime"] == "hermes"
    assert payload["config"] == {"mcp_servers": {"waterology": {"command": "waterology-mcp"}}}
    assert payload["command"] == [
        "hermes",
        "mcp",
        "add",
        "waterology",
        "--",
        "waterology-mcp",
    ]


def test_pi_uses_builtin_mcp_registration() -> None:
    assert runtime_mcp_config(Runtime.PI) == {
        "mcpServers": {"waterology": {"command": "waterology-mcp"}}
    }

    result = runner.invoke(app, ["mcp", "config", "pi", "--json"])

    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert payload["command"] == [
        "pi",
        "mcp",
        "add",
        "--local",
        "waterology",
        "--",
        "waterology-mcp",
    ]


def test_pi_package_extension_registers_stdio_server() -> None:
    extension = (ROOT / "pi-extensions" / "waterology-mcp.ts").read_text(encoding="utf-8")

    assert 'pi.registerMcpServer("waterology", {' in extension
    assert 'command: "waterology-mcp",' in extension


def test_registration_commands_use_supported_runtime_interfaces() -> None:
    assert registration_command(Runtime.ANTIGRAVITY) == (
        "agy",
        "mcp",
        "add",
        "waterology",
        "waterology-mcp",
    )
    assert registration_command(Runtime.CLAUDE) == (
        "claude",
        "mcp",
        "add",
        "--transport",
        "stdio",
        "--scope",
        "project",
        "waterology",
        "--",
        "waterology-mcp",
    )
    assert registration_command(Runtime.CODEX) is None
    assert registration_command(Runtime.HERMES) == (
        "hermes",
        "mcp",
        "add",
        "waterology",
        "--",
        "waterology-mcp",
    )
    assert registration_command(Runtime.OPENCODE) is None
    assert registration_command(Runtime.PI) == (
        "pi",
        "mcp",
        "add",
        "--local",
        "waterology",
        "--",
        "waterology-mcp",
    )


def test_mcp_config_cli_prints_machine_neutral_runtime_snippet() -> None:
    result = runner.invoke(app, ["mcp", "config", "opencode", "--json"])

    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert payload["runtime"] == "opencode"
    assert payload["config"]["mcp"]["waterology"]["cwd"] == "."
    assert payload["command"] is None
