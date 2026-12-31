from pathlib import Path

import pytest

from waterology.runtime.assets import AssetCatalog
from waterology.runtime.install import (
    InstallMode,
    InstallScope,
    Runtime,
    build_install_plan,
)


def test_project_codex_plan_leaves_skills_to_the_plugin(tmp_path: Path) -> None:
    plan = build_install_plan(
        runtime=Runtime.CODEX,
        scope=InstallScope.PROJECT,
        target=tmp_path,
        mode=InstallMode.COPY,
        catalog=AssetCatalog.discover(),
    )

    destinations = {action.destination.relative_to(tmp_path).as_posix() for action in plan.actions}
    assert not any(destination.startswith(".agents/") for destination in destinations)
    assert ".codex/agents/researcher.toml" in destinations
    assert ".codex/config.toml" in destinations
    assert all(action.operation == "copy" for action in plan.actions)
    assert plan.trusted_root == tmp_path.absolute()


def test_project_claude_plan_keeps_command_shims(tmp_path: Path) -> None:
    plan = build_install_plan(
        runtime=Runtime.CLAUDE,
        scope=InstallScope.PROJECT,
        target=tmp_path,
        mode=InstallMode.LINK,
        catalog=AssetCatalog.discover(),
    )

    destinations = {action.destination.relative_to(tmp_path).as_posix() for action in plan.actions}
    assert ".claude/skills/literature-review" in destinations
    assert ".claude/agents/researcher.md" in destinations
    assert ".claude/commands/lit.md" in destinations
    assert ".mcp.json" in destinations
    assert next(
        action for action in plan.actions if action.destination.name == ".mcp.json"
    ).operation == ("copy")


def test_project_pi_plan_installs_prefixed_skills_prompts_and_subagents(tmp_path: Path) -> None:
    plan = build_install_plan(
        runtime=Runtime.PI,
        scope=InstallScope.PROJECT,
        target=tmp_path,
        mode=InstallMode.COPY,
        catalog=AssetCatalog.discover(),
    )

    destinations = {action.destination.relative_to(tmp_path).as_posix() for action in plan.actions}
    assert ".pi/skills/waterology-project-conventions" in destinations
    assert ".pi/prompts/waterology-lit.md" in destinations
    assert ".pi/agents/researcher.md" in destinations
    assert not any(destination.endswith(".json") for destination in destinations)


def test_project_antigravity_plan_installs_skills_and_agents(tmp_path: Path) -> None:
    plan = build_install_plan(
        runtime=Runtime.ANTIGRAVITY,
        scope=InstallScope.PROJECT,
        target=tmp_path,
        mode=InstallMode.COPY,
        catalog=AssetCatalog.discover(),
    )

    destinations = {action.destination.relative_to(tmp_path).as_posix() for action in plan.actions}
    assert ".agent/skills/project-conventions" in destinations
    assert ".agent/agents/researcher.md" in destinations
    assert not any(destination.endswith(".json") for destination in destinations)


def test_project_hermes_plan_installs_skills_only(tmp_path: Path) -> None:
    plan = build_install_plan(
        runtime=Runtime.HERMES,
        scope=InstallScope.PROJECT,
        target=tmp_path,
        mode=InstallMode.COPY,
        catalog=AssetCatalog.discover(),
    )

    destinations = {action.destination.relative_to(tmp_path).as_posix() for action in plan.actions}
    assert ".hermes/skills/project-conventions" in destinations
    assert all(destination.startswith(".hermes/skills/") for destination in destinations)
    assert plan.trusted_root == tmp_path.absolute()


def test_project_opencode_plan_uses_v2_paths(tmp_path: Path) -> None:
    plan = build_install_plan(
        runtime=Runtime.OPENCODE,
        scope=InstallScope.PROJECT,
        target=tmp_path,
        mode=InstallMode.COPY,
        catalog=AssetCatalog.discover(),
    )

    destinations = {action.destination.relative_to(tmp_path).as_posix() for action in plan.actions}
    assert ".opencode/skills/project-conventions" in destinations
    assert ".opencode/agents/researcher.md" in destinations
    assert "opencode.json" in destinations


@pytest.mark.parametrize(
    ("runtime", "expected_manifests"),
    [
        (Runtime.ANTIGRAVITY, {".agent/.waterology-install.json"}),
        (
            Runtime.CLAUDE,
            {".claude/.waterology-install.json", ".waterology-claude-install.json"},
        ),
        (Runtime.CODEX, {".codex/.waterology-install.json"}),
        (Runtime.HERMES, {".hermes/.waterology-install.json"}),
        (
            Runtime.OPENCODE,
            {".opencode/.waterology-install.json", ".waterology-opencode-install.json"},
        ),
        (Runtime.PI, {".pi/.waterology-install.json"}),
    ],
)
def test_project_plans_put_manifests_at_runtime_roots(
    tmp_path: Path, runtime: Runtime, expected_manifests: set[str]
) -> None:
    plan = build_install_plan(
        runtime=runtime,
        scope=InstallScope.PROJECT,
        target=tmp_path,
        mode=InstallMode.COPY,
        catalog=AssetCatalog.discover(),
    )

    manifests = {action.manifest.relative_to(tmp_path).as_posix() for action in plan.actions}

    assert manifests == expected_manifests


def test_plan_actions_are_deterministic_catalog_relative_and_dry(tmp_path: Path) -> None:
    catalog = AssetCatalog.discover()

    plan = build_install_plan(
        runtime=Runtime.CLAUDE,
        scope=InstallScope.PROJECT,
        target=tmp_path,
        mode=InstallMode.LINK,
        catalog=catalog,
    )

    source_ids = [action.source_id for action in plan.actions]
    skill_ids = [source_id for source_id in source_ids if source_id.startswith("skills/")]
    agent_ids = [source_id for source_id in source_ids if source_id.startswith("agents/")]
    command_ids = [source_id for source_id in source_ids if source_id.startswith("commands/")]
    config_ids = [source_id for source_id in source_ids if source_id == ".mcp.json"]

    assert source_ids == skill_ids + agent_ids + command_ids + config_ids
    assert skill_ids == sorted(skill_ids)
    assert agent_ids == sorted(agent_ids)
    assert command_ids == sorted(command_ids)
    assert all(
        action.source_id == action.source.relative_to(catalog.root).as_posix()
        for action in plan.actions
    )
    assert all("\\" not in action.source_id for action in plan.actions)
    assert all(action.source.is_dir() for action in plan.actions[: len(skill_ids)])
    assert all(action.source.is_file() for action in plan.actions[len(skill_ids) :])
    assert not any(tmp_path.iterdir())


def test_user_codex_plan_uses_home_directories(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path))

    plan = build_install_plan(
        runtime=Runtime.CODEX,
        scope=InstallScope.USER,
        target=Path("unused"),
        mode=InstallMode.LINK,
        catalog=AssetCatalog.discover(),
    )

    destinations = {action.destination.relative_to(tmp_path).as_posix() for action in plan.actions}
    assert not any(destination.startswith(".agents/") for destination in destinations)
    assert ".codex/agents/researcher.toml" in destinations
    assert plan.trusted_root == tmp_path.absolute()


def test_user_claude_plan_uses_home_directories(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path))

    plan = build_install_plan(
        runtime=Runtime.CLAUDE,
        scope=InstallScope.USER,
        target=Path("unused"),
        mode=InstallMode.COPY,
        catalog=AssetCatalog.discover(),
    )

    destinations = {action.destination.relative_to(tmp_path).as_posix() for action in plan.actions}
    assert ".claude/skills/project-conventions" in destinations
    assert ".claude/agents/researcher.md" in destinations
    assert ".claude/commands/lit.md" in destinations


def test_user_antigravity_plan_uses_gemini_config_directory(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path))

    plan = build_install_plan(
        runtime=Runtime.ANTIGRAVITY,
        scope=InstallScope.USER,
        target=Path("unused"),
        mode=InstallMode.COPY,
        catalog=AssetCatalog.discover(),
    )

    destinations = {action.destination.relative_to(tmp_path).as_posix() for action in plan.actions}
    assert ".gemini/config/skills/project-conventions" in destinations
    assert ".gemini/config/agents/researcher.md" in destinations
    assert plan.trusted_root == tmp_path.absolute()


def test_user_pi_plan_uses_pi_agent_skills(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path))

    plan = build_install_plan(
        runtime=Runtime.PI,
        scope=InstallScope.USER,
        target=Path("unused"),
        mode=InstallMode.COPY,
        catalog=AssetCatalog.discover(),
    )

    destinations = {action.destination.relative_to(tmp_path).as_posix() for action in plan.actions}
    assert ".pi/agent/skills/waterology-project-conventions" in destinations
    assert ".pi/agent/prompts/waterology-lit.md" in destinations
    assert ".pi/agent/agents/researcher.md" in destinations
    assert plan.trusted_root == tmp_path.absolute()


def test_user_opencode_plan_honors_xdg_config_home(tmp_path: Path, monkeypatch) -> None:
    config_home = tmp_path / "config"
    monkeypatch.setenv("XDG_CONFIG_HOME", str(config_home))
    monkeypatch.setattr(
        Path,
        "home",
        classmethod(lambda cls: (_ for _ in ()).throw(AssertionError("Path.home() was called"))),
    )

    plan = build_install_plan(
        runtime=Runtime.OPENCODE,
        scope=InstallScope.USER,
        target=Path("unused"),
        mode=InstallMode.COPY,
        catalog=AssetCatalog.discover(),
    )

    destinations = {
        action.destination.relative_to(config_home).as_posix() for action in plan.actions
    }
    assert "opencode/skills/project-conventions" in destinations
    assert "opencode/agents/researcher.md" in destinations
    assert plan.trusted_root == config_home.absolute()


def test_user_opencode_plan_falls_back_when_xdg_config_home_is_empty(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path))
    monkeypatch.setenv("XDG_CONFIG_HOME", "")

    plan = build_install_plan(
        runtime=Runtime.OPENCODE,
        scope=InstallScope.USER,
        target=Path("unused"),
        mode=InstallMode.COPY,
        catalog=AssetCatalog.discover(),
    )

    destinations = {action.destination.relative_to(tmp_path).as_posix() for action in plan.actions}
    assert ".config/opencode/skills/project-conventions" in destinations


def test_user_hermes_plan_uses_categorized_skills_directory(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path))
    monkeypatch.delenv("HERMES_HOME", raising=False)

    plan = build_install_plan(
        runtime=Runtime.HERMES,
        scope=InstallScope.USER,
        target=Path("unused"),
        mode=InstallMode.COPY,
        catalog=AssetCatalog.discover(),
    )

    destinations = {action.destination.relative_to(tmp_path).as_posix() for action in plan.actions}
    manifests = {action.manifest.relative_to(tmp_path).as_posix() for action in plan.actions}
    assert ".hermes/skills/waterology/project-conventions" in destinations
    assert all(destination.startswith(".hermes/skills/waterology/") for destination in destinations)
    assert manifests == {".hermes/skills/.waterology-install.json"}
    assert plan.trusted_root == tmp_path.absolute()


def test_user_hermes_plan_honors_hermes_home(tmp_path: Path, monkeypatch) -> None:
    hermes_home = tmp_path / "hermes-profile"
    monkeypatch.setenv("HERMES_HOME", str(hermes_home))
    monkeypatch.setattr(
        Path,
        "home",
        classmethod(lambda cls: (_ for _ in ()).throw(AssertionError("Path.home() was called"))),
    )

    plan = build_install_plan(
        runtime=Runtime.HERMES,
        scope=InstallScope.USER,
        target=Path("unused"),
        mode=InstallMode.COPY,
        catalog=AssetCatalog.discover(),
    )

    destinations = {
        action.destination.relative_to(hermes_home).as_posix() for action in plan.actions
    }
    manifests = {action.manifest.relative_to(hermes_home).as_posix() for action in plan.actions}
    assert "skills/waterology/project-conventions" in destinations
    assert manifests == {"skills/.waterology-install.json"}
    assert plan.trusted_root == hermes_home.absolute()


def test_user_hermes_plan_falls_back_when_hermes_home_is_empty(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path))
    monkeypatch.setenv("HERMES_HOME", "   ")

    plan = build_install_plan(
        runtime=Runtime.HERMES,
        scope=InstallScope.USER,
        target=Path("unused"),
        mode=InstallMode.COPY,
        catalog=AssetCatalog.discover(),
    )

    destinations = {action.destination.relative_to(tmp_path).as_posix() for action in plan.actions}
    assert ".hermes/skills/waterology/project-conventions" in destinations


def test_project_plan_rejects_active_asset_catalog_root() -> None:
    catalog = AssetCatalog.discover()

    with pytest.raises(ValueError, match="--scope user"):
        build_install_plan(
            runtime=Runtime.PI,
            scope=InstallScope.PROJECT,
            target=catalog.root,
            mode=InstallMode.COPY,
            catalog=catalog,
        )


def test_project_plan_rejects_another_waterology_source_checkout(tmp_path: Path) -> None:
    checkout = tmp_path / "waterology-worktree"
    (checkout / "skills").mkdir(parents=True)
    (checkout / "agent-definitions").mkdir(parents=True)
    (checkout / "pyproject.toml").write_text('[project]\nname = "waterology-research"\n')

    with pytest.raises(ValueError, match="--target"):
        build_install_plan(
            runtime=Runtime.CLAUDE,
            scope=InstallScope.PROJECT,
            target=checkout,
            mode=InstallMode.COPY,
            catalog=AssetCatalog.discover(),
        )


def test_user_plan_allows_default_cwd_inside_source_checkout(
    tmp_path: Path, monkeypatch
) -> None:
    catalog = AssetCatalog.discover()
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path))

    plan = build_install_plan(
        runtime=Runtime.CODEX,
        scope=InstallScope.USER,
        target=catalog.root,
        mode=InstallMode.COPY,
        catalog=catalog,
    )

    assert plan.trusted_root == tmp_path.absolute()
