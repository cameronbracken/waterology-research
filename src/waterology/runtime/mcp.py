from waterology.runtime.install import Runtime


def runtime_mcp_config(runtime: Runtime) -> dict[str, object]:
    if runtime in (Runtime.ANTIGRAVITY, Runtime.CLAUDE, Runtime.PI):
        return {"mcpServers": {"waterology": {"command": "waterology-mcp"}}}
    if runtime in (Runtime.CODEX, Runtime.HERMES):
        return {"mcp_servers": {"waterology": {"command": "waterology-mcp"}}}
    return {
        "$schema": "https://opencode.ai/config.json",
        "mcp": {
            "waterology": {
                "type": "local",
                "command": ["waterology-mcp"],
                "cwd": ".",
                "enabled": True,
            }
        },
    }


def registration_command(runtime: Runtime) -> tuple[str, ...] | None:
    if runtime is Runtime.ANTIGRAVITY:
        return ("agy", "mcp", "add", "waterology", "waterology-mcp")
    if runtime is Runtime.CLAUDE:
        return (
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
    if runtime is Runtime.HERMES:
        return ("hermes", "mcp", "add", "waterology", "--", "waterology-mcp")
    if runtime is Runtime.PI:
        return ("pi", "mcp", "add", "--local", "waterology", "--", "waterology-mcp")
    return None
