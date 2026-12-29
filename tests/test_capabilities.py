"""Tests for capability install / uninstall / list (per COR-017)."""

from __future__ import annotations

import os
import shlex
import shutil
from pathlib import Path
from typing import Any

import click
import pytest
from click.testing import CliRunner

from project_kit import agent_definitions
from project_kit import capabilities as caps
from project_kit import install as install_mod
from project_kit.cli import main
from project_kit.manifest import (
    ORIGIN_EXTERNALLY_SOURCED,
    ORIGIN_INCUBATED_IN_REPO,
    ORIGIN_KIT_SHIPPED,
    ComponentManifest,
    ComponentRegistryEntry,
    read_backbone_manifest,
    read_capability_origin,
    read_component_manifest,
    read_kit_version,
    set_component_manifest_path,
    write_backbone_manifest,
    write_component_manifest,
)
from tests.adopter_repo import GitRepo, MakeAdopterRepo
from tests.agent_definitions_support import stage_picker
from tests.shipped_rule_sets import own

# The version an installed fixture records: the real source kit's.
_PROJECTS_VERSION = read_kit_version(install_mod.find_source_kit())

# --- fixtures --------------------------------------------------------


def _stage_capability_in_source(
    source_kit: Path,
    name: str,
    *,
    version: str = "0.1.0",
    description: str = "Test capability.",
    requires_backbone: str = ">=0.1.0,<99.0.0",
    requires_capabilities: list[dict[str, Any]] | None = None,
    with_skills: tuple[str, ...] = (),
    with_agents: tuple[str, ...] = (),
    with_decisions: tuple[str, ...] = (),
    with_project_files: dict[str, str] | None = None,
) -> Path:
    """Materialise a capability at <source_kit>/capabilities/<name>/.

    `with_project_files` maps a path relative to the capability's
    adopter-owned `project/` subtree to its seed content.

    `requires_capabilities` is a list of ``{name, version}`` dicts written
    into ``requires_capabilities:`` in the package.yaml (COR-030).
    """
    cap_dir = source_kit / "capabilities" / name
    cap_dir.mkdir(parents=True, exist_ok=True)
    req_caps_block = ""
    if requires_capabilities:
        lines = ["requires_capabilities:"]
        for req in requires_capabilities:
            lines.append(f"  - name: {req['name']}")
            lines.append(f'    version: "{req["version"]}"')
            if req.get("optional"):
                lines.append("    optional: true")
        req_caps_block = "\n" + "\n".join(lines) + "\n"
    (cap_dir / "package.yaml").write_text(
        f"""schema_version: 1
component:
  kind: capability
  name: {name}
  version: {version}
description: {description}
requires_backbone: "{requires_backbone}"{req_caps_block}
""",
        encoding="utf-8",
    )
    (cap_dir / "README.md").write_text(f"# {name}\n\nTest capability.\n", encoding="utf-8")

    if with_skills:
        skills_dir = cap_dir / "skills"
        skills_dir.mkdir(exist_ok=True)
        for skill in with_skills:
            (skills_dir / f"{skill}.md").write_text(
                f"---\nname: {skill}\ndescription: t\n---\n# {skill}\n",
                encoding="utf-8",
            )

    if with_agents:
        agents_dir = cap_dir / "agents"
        agents_dir.mkdir(exist_ok=True)
        for agent in with_agents:
            (agents_dir / f"{agent}.md").write_text(
                f"---\nname: {agent}\ndescription: t\n---\n# {agent}\n",
                encoding="utf-8",
            )

    if with_decisions:
        decisions_dir = cap_dir / "decisions"
        decisions_dir.mkdir(exist_ok=True)
        for n, slug in enumerate(with_decisions, 1):
            num = str(n).zfill(3)
            (decisions_dir / f"DEC-{num}-{slug}.md").write_text(
                f"---\nid: DEC-{num}\ntitle: {slug}\nstatus: accepted\ndate: 2026-05-18\n"
                f"author: t\n---\n# {slug}\n",
                encoding="utf-8",
            )

    if with_project_files:
        for rel, content in with_project_files.items():
            path = cap_dir / "project" / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")

    return cap_dir


@pytest.fixture
def kit_target(make_adopter_repo: MakeAdopterRepo, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A minimal adopter project with `.pkit/` initialised."""
    monkeypatch.setenv("PKIT_SOURCE_BIN", "/fake/pkit")
    return make_adopter_repo().root


@pytest.fixture
def kit_source(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A scratch directory that masquerades as the kit source for capability lookups.

    Outside the project, so sync's test never takes the project for the
    methodology's source. A usable kit at the version the project records, its
    `VERSION` and `decisions/`, so sync's guard lets `install` and `upgrade`
    run (ADR-065 point 7).
    """
    source = tmp_path_factory.mktemp("kit-source")
    (source / "decisions").mkdir()
    (source / "VERSION").write_text(f"{_PROJECTS_VERSION}\n", encoding="utf-8")
    # The picker and the records' reader, which a command that changes what is
    # installed loads from the release it brings (ADR-087 point 2).
    stage_picker(source)
    return source


# --- find_capability_in_source --------------------------------------


def test_find_capability_returns_source_when_exists(kit_source: Path) -> None:
    _stage_capability_in_source(kit_source, "evidence")
    result = caps.find_capability_in_source(kit_source, "evidence")
    assert result is not None
    assert result.name == "evidence"
    assert result.package.version == "0.1.0"
    assert result.path == kit_source / "capabilities" / "evidence"


def test_find_capability_returns_none_when_absent(kit_source: Path) -> None:
    assert caps.find_capability_in_source(kit_source, "nope") is None


def test_find_capability_returns_none_on_invalid_name(kit_source: Path) -> None:
    """Capability names must be kebab-case; reject invalid ones up front."""
    _stage_capability_in_source(kit_source, "good")
    assert caps.find_capability_in_source(kit_source, "BadCase") is None
    assert caps.find_capability_in_source(kit_source, "with_underscore") is None


def test_find_capability_returns_none_when_package_yaml_is_not_capability_kind(
    kit_source: Path,
) -> None:
    cap_dir = kit_source / "capabilities" / "wrong-kind"
    cap_dir.mkdir(parents=True)
    (cap_dir / "package.yaml").write_text(
        "schema_version: 1\ncomponent:\n  kind: bundle\n  name: wrong-kind\n  version: 0.1.0\n",
        encoding="utf-8",
    )
    assert caps.find_capability_in_source(kit_source, "wrong-kind") is None


# --- find_capability_in_repo (COR-031) ------------------------------


def _stage_capability_in_repo(target_root: Path, name: str, **kwargs: Any) -> Path:
    """Materialise a capability at <target_root>/.pkit/capabilities/<name>/.

    Reuses ``_stage_capability_in_source`` by pointing it at the adopter's
    ``.pkit`` dir, which is where an incubated (in-repo) capability lives.
    """
    return _stage_capability_in_source(target_root / ".pkit", name, **kwargs)


def test_find_in_repo_returns_source_when_present(kit_target: Path) -> None:
    _stage_capability_in_repo(kit_target, "homegrown")
    result = caps.find_capability_in_repo(kit_target, "homegrown")
    assert result is not None
    assert result.name == "homegrown"
    assert result.package.version == "0.1.0"
    assert result.path == kit_target / ".pkit" / "capabilities" / "homegrown"


def test_find_in_repo_returns_none_when_absent(kit_target: Path) -> None:
    assert caps.find_capability_in_repo(kit_target, "nope") is None


def test_find_in_repo_returns_none_on_invalid_name(kit_target: Path) -> None:
    _stage_capability_in_repo(kit_target, "good")
    assert caps.find_capability_in_repo(kit_target, "BadCase") is None
    assert caps.find_capability_in_repo(kit_target, "with_underscore") is None


def test_find_in_repo_returns_none_when_not_capability_kind(kit_target: Path) -> None:
    cap_dir = kit_target / ".pkit" / "capabilities" / "wrong-kind"
    cap_dir.mkdir(parents=True)
    (cap_dir / "package.yaml").write_text(
        "schema_version: 1\ncomponent:\n  kind: bundle\n  name: wrong-kind\n  version: 0.1.0\n",
        encoding="utf-8",
    )
    assert caps.find_capability_in_repo(kit_target, "wrong-kind") is None


def test_find_in_repo_distinct_from_kit_source(kit_target: Path, kit_source: Path) -> None:
    """A repo capability is invisible to the kit-source resolver and vice versa."""
    _stage_capability_in_repo(kit_target, "homegrown")
    assert caps.find_capability_in_source(kit_source, "homegrown") is None
    assert caps.find_capability_in_repo(kit_target, "homegrown") is not None


# --- resolve_capability_source (both-present contract, COR-031) ------


def test_resolve_prefers_repo_when_only_in_repo(kit_target: Path, kit_source: Path) -> None:
    _stage_capability_in_repo(kit_target, "homegrown")
    resolved = caps.resolve_capability_source(
        "homegrown",
        source_kit=kit_source,
        target_root=kit_target,
        prefer=caps.INCUBATED_IN_REPO,
    )
    assert resolved is not None
    assert resolved.origin == caps.INCUBATED_IN_REPO
    assert resolved.in_repo is True
    assert resolved.in_kit_source is False
    assert resolved.source.path == kit_target / ".pkit" / "capabilities" / "homegrown"


def test_resolve_prefers_kit_when_only_in_kit(kit_target: Path, kit_source: Path) -> None:
    _stage_capability_in_source(kit_source, "evidence")
    resolved = caps.resolve_capability_source(
        "evidence",
        source_kit=kit_source,
        target_root=kit_target,
        prefer=caps.KIT_SHIPPED,
    )
    assert resolved is not None
    assert resolved.origin == caps.KIT_SHIPPED
    assert resolved.in_kit_source is True
    assert resolved.in_repo is False
    assert resolved.source.path == kit_source / "capabilities" / "evidence"


def test_resolve_returns_none_when_absent_everywhere(kit_target: Path, kit_source: Path) -> None:
    assert (
        caps.resolve_capability_source(
            "nope",
            source_kit=kit_source,
            target_root=kit_target,
            prefer=caps.KIT_SHIPPED,
        )
        is None
    )


def test_resolve_both_present_prefer_kit_selects_kit_and_flags_overlap(
    kit_target: Path, kit_source: Path
) -> None:
    """Name in both trees: prefer=kit selects the kit source, but both flags are set."""
    _stage_capability_in_source(kit_source, "overlap", version="1.0.0")
    _stage_capability_in_repo(kit_target, "overlap", version="2.0.0")
    resolved = caps.resolve_capability_source(
        "overlap",
        source_kit=kit_source,
        target_root=kit_target,
        prefer=caps.KIT_SHIPPED,
    )
    assert resolved is not None
    assert resolved.origin == caps.KIT_SHIPPED
    assert resolved.source.package.version == "1.0.0"
    assert resolved.in_kit_source is True
    assert resolved.in_repo is True


def test_resolve_both_present_prefer_repo_selects_repo_and_flags_overlap(
    kit_target: Path, kit_source: Path
) -> None:
    """Same name in both trees: prefer=repo selects the in-repo source; overlap is visible."""
    _stage_capability_in_source(kit_source, "overlap", version="1.0.0")
    _stage_capability_in_repo(kit_target, "overlap", version="2.0.0")
    resolved = caps.resolve_capability_source(
        "overlap",
        source_kit=kit_source,
        target_root=kit_target,
        prefer=caps.INCUBATED_IN_REPO,
    )
    assert resolved is not None
    assert resolved.origin == caps.INCUBATED_IN_REPO
    assert resolved.source.package.version == "2.0.0"
    assert resolved.in_kit_source is True
    assert resolved.in_repo is True


def test_resolve_prefer_falls_back_to_other_source_when_preferred_absent(
    kit_target: Path, kit_source: Path
) -> None:
    """prefer=kit but only the repo has it: fall back rather than fail a resolvable name."""
    _stage_capability_in_repo(kit_target, "homegrown")
    resolved = caps.resolve_capability_source(
        "homegrown",
        source_kit=kit_source,
        target_root=kit_target,
        prefer=caps.KIT_SHIPPED,
    )
    assert resolved is not None
    assert resolved.origin == caps.INCUBATED_IN_REPO
    assert resolved.in_repo is True
    assert resolved.in_kit_source is False


def test_resolve_rejects_invalid_prefer(kit_target: Path, kit_source: Path) -> None:
    with pytest.raises(ValueError):
        caps.resolve_capability_source(
            "evidence",
            source_kit=kit_source,
            target_root=kit_target,
            prefer="bogus",
        )


# --- list_capabilities ----------------------------------------------


def test_list_capabilities_empty_when_no_caps_in_source(kit_target: Path, kit_source: Path) -> None:
    available, installed = caps.list_capabilities(kit_target, kit_source)
    assert available == []
    assert installed == []


def test_list_capabilities_shows_available_in_source(kit_target: Path, kit_source: Path) -> None:
    _stage_capability_in_source(kit_source, "evidence")
    _stage_capability_in_source(kit_source, "audit-log")
    available, installed = caps.list_capabilities(kit_target, kit_source)
    assert available == ["audit-log", "evidence"]
    assert installed == []


# --- is_installed / install / uninstall -----------------------------


def test_install_capability_copies_subtree_and_registers(
    kit_target: Path, kit_source: Path
) -> None:
    _stage_capability_in_source(
        kit_source,
        "evidence",
        with_skills=("add-evidence", "validate-evidence"),
        with_decisions=("citation-discipline",),
    )
    source = caps.find_capability_in_source(kit_source, "evidence")
    assert source is not None

    installed_path = caps.install_capability(kit_target, source)

    expected = kit_target / ".pkit" / "capabilities" / "evidence"
    assert installed_path == expected
    assert expected.is_dir()
    assert (expected / "package.yaml").is_file()
    assert (expected / "skills" / "add-evidence.md").is_file()
    assert (expected / "skills" / "validate-evidence.md").is_file()
    assert (expected / "decisions" / "DEC-001-citation-discipline.md").is_file()
    assert (expected / "project" / "manifest.yaml").is_file()
    assert not (expected / "manifest.yaml").exists()
    assert caps.is_installed(kit_target, "evidence")


def test_install_refuses_when_already_installed(kit_target: Path, kit_source: Path) -> None:
    _stage_capability_in_source(kit_source, "evidence")
    source = caps.find_capability_in_source(kit_source, "evidence")
    assert source is not None
    caps.install_capability(kit_target, source)
    with pytest.raises(click.ClickException, match="already installed"):
        caps.install_capability(kit_target, source)


# --- reserved names (#919, #1269, #1289, #1292) ---------------------
#
# `core` is the namespace of the core decision records and agents and routes
# schemas to the core schemas area, so a capability named `core` could have no
# decision records or agents stamped and would have its schemas silently
# unreachable. `project` is the name the project's own entries carry where a
# capability's carry the capability's (its decision records' and agents'
# namespace, the opening name of its checks in an evidence point), so a
# capability named `project` would be indistinguishable from the project.
# `adr` is the namespace of the project's architecture decision records, so a
# capability named `adr` could have no decision records stamped. `backbone` is
# the name the backbone's changesets, validators, rule sets and documentation
# locations are read under, so a capability named `backbone` would have its own
# read as the backbone's. Every path that brings a capability into a project
# refuses each, naming the reservation and its reason.

RESERVED = [
    ("core", "the namespace of the core decision records and agents, and the core schemas area"),
    ("project", "indistinguishable from the project itself"),
    ("adr", "the namespace of the project's architecture decision records"),
    (
        "backbone",
        "the component of the backbone's changesets, the owner of its validators, the component "
        "its rule sets are cited with, and the component its documentation locations are "
        "recorded under",
    ),
]


@pytest.mark.parametrize(("name", "reason"), RESERVED)
def test_install_refuses_a_reserved_name(
    kit_target: Path, kit_source: Path, name: str, reason: str
) -> None:
    _stage_capability_in_source(kit_source, name)
    source = caps.find_capability_in_source(kit_source, name)
    assert source is not None
    with pytest.raises(click.ClickException, match=f"'{name}' is reserved") as refused:
        caps.install_capability(kit_target, source)
    assert reason in refused.value.message
    assert not caps.is_installed(kit_target, name)
    assert not (kit_target / ".pkit" / "capabilities" / name).exists()


@pytest.mark.parametrize(("name", "reason"), RESERVED)
def test_register_incubated_refuses_a_reserved_name(
    kit_target: Path, name: str, reason: str
) -> None:
    _stage_capability_in_repo(kit_target, name)
    source = caps.find_capability_in_repo(kit_target, name)
    assert source is not None
    with pytest.raises(click.ClickException, match=f"'{name}' is reserved") as refused:
        caps.register_incubated_capability(kit_target, source)
    assert reason in refused.value.message
    assert not caps.is_installed(kit_target, name)


@pytest.mark.parametrize(("name", "reason"), RESERVED)
@pytest.mark.parametrize("verb", ["install", "register"])
def test_cli_refuses_a_reserved_name(
    kit_target: Path, kit_source: Path, monkeypatch, verb: str, name: str, reason: str
) -> None:
    """The CLI names the reservation rather than reporting the capability as missing."""
    _stage_capability_in_source(kit_source, name)
    _stage_capability_in_repo(kit_target, name)
    from project_kit import cli as cli_mod

    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)
    result = CliRunner().invoke(main, ["capabilities", verb, name])
    assert result.exit_code != 0
    output = " ".join(result.output.split())
    assert f"capability name '{name}' is reserved" in output
    assert reason in output
    assert not caps.is_installed(kit_target, name)


# --- a name an adapter holds (#1306) ---------------------------------
#
# An adapter and a capability cannot share a name: the release keys components
# by name, every registered component's validators are owned by its name, and the
# wiring resolver reads the registry by name. The adopter is initialised with the
# `claude-code` adapter registered, so a capability of that name would be the
# second of a pair, and every path that registers a capability refuses it.

_ADAPTER = "claude-code"
_HELD = f"capability name '{_ADAPTER}' is held by the adapter '{_ADAPTER}'"


def _adapter_registered(target_root: Path) -> bool:
    backbone = read_backbone_manifest(target_root)
    assert backbone is not None
    return any(c.kind == "adapter" and c.name == _ADAPTER for c in backbone.components)


def test_install_refuses_a_name_an_adapter_holds(kit_target: Path, kit_source: Path) -> None:
    assert _adapter_registered(kit_target)
    _stage_capability_in_source(kit_source, _ADAPTER)
    source = caps.find_capability_in_source(kit_source, _ADAPTER)
    assert source is not None
    with pytest.raises(click.ClickException, match=_HELD) as refused:
        caps.install_capability(kit_target, source)
    assert "an adapter and a capability cannot share a name" in refused.value.message
    assert not caps.is_installed(kit_target, _ADAPTER)
    assert not (kit_target / ".pkit" / "capabilities" / _ADAPTER).exists()


def test_register_incubated_refuses_a_name_an_adapter_holds(kit_target: Path) -> None:
    _stage_capability_in_repo(kit_target, _ADAPTER)
    source = caps.find_capability_in_repo(kit_target, _ADAPTER)
    assert source is not None
    with pytest.raises(click.ClickException, match=_HELD):
        caps.register_incubated_capability(kit_target, source)
    assert not caps.is_installed(kit_target, _ADAPTER)


@pytest.mark.parametrize("verb", ["install", "register"])
def test_cli_refuses_a_name_an_adapter_holds(
    kit_target: Path, kit_source: Path, monkeypatch: pytest.MonkeyPatch, verb: str
) -> None:
    """The CLI names the adapter that holds the name and why the two cannot share it."""
    assert _adapter_registered(kit_target)
    _stage_capability_in_source(kit_source, _ADAPTER)
    _stage_capability_in_repo(kit_target, _ADAPTER)
    from project_kit import cli as cli_mod

    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)
    result = CliRunner().invoke(main, ["capabilities", verb, _ADAPTER])
    assert result.exit_code != 0
    output = " ".join(result.output.split())
    assert f"{_HELD} registered in `.pkit/manifest.yaml`" in output
    assert "an adapter and a capability cannot share a name" in output
    assert "a release would move only one of the two" in output
    assert not caps.is_installed(kit_target, _ADAPTER)


def _with_commands(cap_dir: Path) -> None:
    """Give a staged capability a `commands:` block, so it surfaces a namespace."""
    (cap_dir / "scripts").mkdir(exist_ok=True)
    (cap_dir / "scripts" / "run.py").write_text("", encoding="utf-8")
    package = cap_dir / "package.yaml"
    package.write_text(
        package.read_text(encoding="utf-8")
        + "commands:\n  run:\n    script: scripts/run.py\n    help: Run it.\n",
        encoding="utf-8",
    )


# A capability named after a backbone command is refused only by `pkit new
# capability`: the backbone's commands grow with its releases, so an upgrade can
# take a name that was free when the capability shipped, and install and register
# take it — `pkit validate` reports the namespace the command shadows (#1300).


def test_install_takes_a_name_a_backbone_command_holds(kit_target: Path, kit_source: Path) -> None:
    _with_commands(_stage_capability_in_source(kit_source, "status"))
    source = caps.find_capability_in_source(kit_source, "status")
    assert source is not None
    caps.install_capability(kit_target, source)
    assert caps.is_installed(kit_target, "status")


def test_register_takes_a_name_a_backbone_command_holds(kit_target: Path) -> None:
    _with_commands(_stage_capability_in_repo(kit_target, "status"))
    source = caps.find_capability_in_repo(kit_target, "status")
    assert source is not None
    caps.register_incubated_capability(kit_target, source)
    assert caps.is_installed(kit_target, "status")


def test_install_dry_run_writes_nothing(kit_target: Path, kit_source: Path) -> None:
    _stage_capability_in_source(kit_source, "evidence")
    source = caps.find_capability_in_source(kit_source, "evidence")
    assert source is not None
    path = caps.install_capability(kit_target, source, dry_run=True)
    # Path is returned but not written.
    assert not path.exists()
    assert not caps.is_installed(kit_target, "evidence")


def test_install_omits_skipped_artifacts(kit_target: Path, kit_source: Path) -> None:
    _stage_capability_in_source(
        kit_source,
        "evidence",
        with_skills=("add-evidence", "validate-evidence"),
    )
    source = caps.find_capability_in_source(kit_source, "evidence")
    assert source is not None
    caps.install_capability(kit_target, source, skipped_artifacts=(("skill", "add-evidence"),))
    expected = kit_target / ".pkit" / "capabilities" / "evidence"
    # The skipped skill is NOT in the installed tree.
    assert not (expected / "skills" / "add-evidence.md").exists()
    # The other skill IS.
    assert (expected / "skills" / "validate-evidence.md").is_file()


# --- register_incubated_capability (no-copy register, COR-031 D2 + D3) -


def test_register_incubated_records_origin_and_does_not_copy(
    kit_target: Path,
) -> None:
    """Registering an in-repo capability records origin incubated-in-repo and copies nothing."""
    _stage_capability_in_repo(kit_target, "homegrown", with_skills=("homegrown-skill",))
    source = caps.find_capability_in_repo(kit_target, "homegrown")
    assert source is not None

    cap_dir = kit_target / ".pkit" / "capabilities" / "homegrown"
    # Capture the tree before registration so we can assert no copy mutates it.
    before = sorted(p.relative_to(cap_dir) for p in cap_dir.rglob("*"))

    registered_path = caps.register_incubated_capability(kit_target, source)

    assert registered_path == cap_dir
    assert caps.is_installed(kit_target, "homegrown")
    # Origin recorded in lifecycle-owned install-state.
    assert read_capability_origin(kit_target, "homegrown") == ORIGIN_INCUBATED_IN_REPO

    # No copy: the in-place tree is byte-for-byte the same set of files, and
    # NO kit-written per-component manifest.yaml was stamped into the
    # adopter-owned subtree (COR-031 D2).
    after = sorted(p.relative_to(cap_dir) for p in cap_dir.rglob("*"))
    assert before == after
    assert not (cap_dir / "manifest.yaml").exists()


def test_register_incubated_origin_lives_in_install_state_not_subtree(
    kit_target: Path,
) -> None:
    """The origin marker lands in the backbone manifest, never inside the capability subtree."""
    _stage_capability_in_repo(kit_target, "homegrown")
    source = caps.find_capability_in_repo(kit_target, "homegrown")
    assert source is not None
    caps.register_incubated_capability(kit_target, source)

    # In install-state.
    backbone = read_backbone_manifest(kit_target)
    assert backbone is not None
    entry = next(c for c in backbone.components if c.kind == "capability" and c.name == "homegrown")
    assert entry.origin == ORIGIN_INCUBATED_IN_REPO

    # NOT in the capability's own package.yaml.
    pkg_text = (kit_target / ".pkit" / "capabilities" / "homegrown" / "package.yaml").read_text(
        encoding="utf-8"
    )
    assert "origin" not in pkg_text


def test_register_incubated_refuses_when_already_installed(
    kit_target: Path,
) -> None:
    _stage_capability_in_repo(kit_target, "homegrown")
    source = caps.find_capability_in_repo(kit_target, "homegrown")
    assert source is not None
    caps.register_incubated_capability(kit_target, source)
    with pytest.raises(click.ClickException, match="already installed"):
        caps.register_incubated_capability(kit_target, source)


def test_register_incubated_dry_run_writes_nothing(kit_target: Path) -> None:
    _stage_capability_in_repo(kit_target, "homegrown")
    source = caps.find_capability_in_repo(kit_target, "homegrown")
    assert source is not None
    path = caps.register_incubated_capability(kit_target, source, dry_run=True)
    assert path == kit_target / ".pkit" / "capabilities" / "homegrown"
    assert not caps.is_installed(kit_target, "homegrown")


def test_register_incubated_guards_source_must_equal_destination(
    kit_target: Path, kit_source: Path
) -> None:
    """Passing a kit-source (copy-needed) capability is rejected: the no-copy guard fires."""
    _stage_capability_in_source(kit_source, "fromkit")
    kit_src = caps.find_capability_in_source(kit_source, "fromkit")
    assert kit_src is not None
    # kit_src.path is under .kit-source/, not the adopter's
    # .pkit/capabilities/ destination — the guard must refuse.
    with pytest.raises(click.ClickException, match="adopter's repo"):
        caps.register_incubated_capability(kit_target, kit_src)
    assert not caps.is_installed(kit_target, "fromkit")


def test_register_incubated_reports_version_for_dependency_gating(
    kit_target: Path,
) -> None:
    """An incubated capability reports its version (from package.yaml) for dependency-gating."""
    _stage_capability_in_repo(kit_target, "homegrown", version="0.4.2")
    source = caps.find_capability_in_repo(kit_target, "homegrown")
    assert source is not None
    caps.register_incubated_capability(kit_target, source)

    # No kit-written manifest.yaml exists, yet the version resolves from
    # the authored package.yaml so a dependent's gate can evaluate it.
    assert caps.get_installed_capability_version(kit_target, "homegrown") == "0.4.2"

    # A dependent declaring a satisfied range against the incubated cap
    # passes the gate; an unsatisfied one conflicts — identical to a
    # kit-shipped dependency (COR-031 D1).
    ok = caps.check_capability_dependencies(
        kit_target,
        (caps.CapabilityDependency(name="homegrown", version=">=0.4.0,<1.0.0"),),
    )
    assert ok == []
    bad = caps.check_capability_dependencies(
        kit_target,
        (caps.CapabilityDependency(name="homegrown", version=">=0.5.0,<1.0.0"),),
    )
    assert len(bad) == 1
    assert bad[0].reason == "out-of-range"


def test_register_incubated_then_kit_shipped_origin_default_distinct(
    kit_target: Path, kit_source: Path
) -> None:
    """A kit-shipped install records (default) kit-shipped; incubated records incubated."""
    _stage_capability_in_source(kit_source, "shipped")
    shipped = caps.find_capability_in_source(kit_source, "shipped")
    assert shipped is not None
    caps.install_capability(kit_target, shipped)

    _stage_capability_in_repo(kit_target, "homegrown")
    incubated = caps.find_capability_in_repo(kit_target, "homegrown")
    assert incubated is not None
    caps.register_incubated_capability(kit_target, incubated)

    assert read_capability_origin(kit_target, "shipped") == ORIGIN_KIT_SHIPPED
    assert read_capability_origin(kit_target, "homegrown") == ORIGIN_INCUBATED_IN_REPO


# --- refresh preserves the adopter-owned project/ subtree (COR-001) ----


def test_refresh_preserves_adopter_project_files(kit_target: Path, kit_source: Path) -> None:
    """A `refresh_capability` (the sync path) must not clobber adopter-owned
    `project/` files with the shipped seed — the no-shared-files invariant."""
    _stage_capability_in_source(
        kit_source,
        "project-management",
        with_project_files={
            "config.yaml": "schema_version: 1\ndefault_branch: main\n",
            "workstreams.yaml": "schema_version: 1\nworkstreams: []\n",
        },
    )
    source = caps.find_capability_in_source(kit_source, "project-management")
    assert source is not None
    caps.install_capability(kit_target, source)

    installed = kit_target / ".pkit" / "capabilities" / "project-management"
    config = installed / "project" / "config.yaml"
    # Adopter customises the seeded config.
    config.write_text(
        "schema_version: 1\ndefault_branch: develop\ngh:\n  host: ghe.example.com\n",
        encoding="utf-8",
    )

    # Refresh from source (the seed still carries default_branch: main).
    caps.refresh_capability(kit_target, source)

    # The adopter's customisation survives — not overwritten by the seed.
    assert "default_branch: develop" in config.read_text(encoding="utf-8")
    assert "ghe.example.com" in config.read_text(encoding="utf-8")


def test_refresh_never_seeds_source_project_file_and_refreshes_core(
    kit_target: Path, kit_source: Path
) -> None:
    """Refresh must NOT seed a source `project/` file the adopter lacks, and
    must still refresh kit-owned files (new appears, removed disappears).

    This assertion is INVERTED from its original form (#812). It previously
    read "Refresh seeds a *new* project/ file the adopter lacks" and asserted
    the seed appeared — which is a verbatim statement of the defect #811
    documents: the source's `project/` tree is that project's own instance
    data, so seeding it handed one project's config, activation switches,
    bootstrap stamp, and per-issue audit journals to every adopter. The
    kit-owned refresh half of this test is unchanged and still passes; only
    the adopter-owned expectation flipped.
    """
    _stage_capability_in_source(
        kit_source,
        "project-management",
        with_skills=("old-skill",),
        with_project_files={"config.yaml": "schema_version: 1\n"},
    )
    source = caps.find_capability_in_source(kit_source, "project-management")
    assert source is not None
    caps.install_capability(kit_target, source)

    installed = kit_target / ".pkit" / "capabilities" / "project-management"
    assert (installed / "skills" / "old-skill.md").is_file()

    # New source version: adds a project/ seed, swaps the skill. The helper
    # appends to the same source dir, so drop the old skill to model a
    # version that no longer ships it.
    (kit_source / "capabilities" / "project-management" / "skills" / "old-skill.md").unlink()
    _stage_capability_in_source(
        kit_source,
        "project-management",
        with_skills=("new-skill",),
        with_project_files={
            "config.yaml": "schema_version: 1\n",
            "workstreams.yaml": "schema_version: 1\nworkstreams: []\n",
        },
    )
    source = caps.find_capability_in_source(kit_source, "project-management")
    assert source is not None
    caps.refresh_capability(kit_target, source)

    # The source's project/ file must NOT appear, even though the adopter
    # lacks it — absence is not an invitation to hand over another project's
    # state. (Seeding a *neutral* starter is a separate question, deliberately
    # unanswered here; it would be new install behaviour needing its own record.)
    assert not (installed / "project" / "workstreams.yaml").exists()
    # Core-owned refresh: new skill appears, removed skill disappears.
    assert (installed / "skills" / "new-skill.md").is_file()
    assert not (installed / "skills" / "old-skill.md").exists()


# --- Python caches stay in the source (#1325) ---------------------------


def _plant_python_caches(cap_dir: Path) -> None:
    """What importing the capability's scripts in place leaves in its source
    tree: a `__pycache__/` of compiled files, and a stray compiled file."""
    scripts = cap_dir / "scripts"
    (scripts / "__pycache__").mkdir(parents=True, exist_ok=True)
    (scripts / "run.py").write_text("VALUE = 1\n", encoding="utf-8")
    (scripts / "__pycache__" / "x.cpython-312.pyc").write_bytes(b"bytecode")
    (scripts / "stray.pyc").write_bytes(b"bytecode")


def _python_caches(tree: Path) -> list[str]:
    return [
        p.relative_to(tree).as_posix()
        for p in tree.rglob("*")
        if "__pycache__" in p.parts or p.suffix == ".pyc"
    ]


def test_install_leaves_out_python_caches(kit_target: Path, kit_source: Path) -> None:
    cap_dir = _stage_capability_in_source(kit_source, "evidence")
    _plant_python_caches(cap_dir)
    source = caps.find_capability_in_source(kit_source, "evidence")
    assert source is not None

    installed = caps.install_capability(kit_target, source)

    assert (installed / "scripts" / "run.py").is_file()
    assert _python_caches(installed) == []


def test_refresh_leaves_out_python_caches(kit_target: Path, kit_source: Path) -> None:
    cap_dir = _stage_capability_in_source(kit_source, "evidence")
    source = caps.find_capability_in_source(kit_source, "evidence")
    assert source is not None
    installed = caps.install_capability(kit_target, source)
    _plant_python_caches(cap_dir)

    caps.refresh_capability(kit_target, source)

    assert (installed / "scripts" / "run.py").is_file()
    assert _python_caches(installed) == []


def test_uninstall_capability_removes_and_deregisters(kit_target: Path, kit_source: Path) -> None:
    _stage_capability_in_source(kit_source, "evidence")
    source = caps.find_capability_in_source(kit_source, "evidence")
    assert source is not None
    caps.install_capability(kit_target, source)
    assert caps.is_installed(kit_target, "evidence")

    caps.uninstall_capability(kit_target, "evidence")

    assert not (kit_target / ".pkit" / "capabilities" / "evidence").exists()
    assert not caps.is_installed(kit_target, "evidence")


def test_uninstall_refuses_when_not_installed(kit_target: Path) -> None:
    with pytest.raises(click.ClickException, match="not installed"):
        caps.uninstall_capability(kit_target, "nope")


# --- collision detection --------------------------------------------


def test_detect_collisions_finds_skill_collision(kit_target: Path, kit_source: Path) -> None:
    # Install a skill in the adopter's project-side area.
    project_skills = kit_target / ".pkit" / "skills" / "project"
    project_skills.mkdir(parents=True, exist_ok=True)
    (project_skills / "add-evidence.md").write_text(
        "---\nname: add-evidence\n---\n# Mine\n", encoding="utf-8"
    )
    _stage_capability_in_source(
        kit_source, "evidence", with_skills=("add-evidence", "no-collision")
    )
    source = caps.find_capability_in_source(kit_source, "evidence")
    assert source is not None

    findings = caps.detect_collisions(kit_target, source)
    collision_names = [f.artifact_name for f in findings]
    assert "add-evidence" in collision_names
    assert "no-collision" not in collision_names


def test_detect_collisions_finds_agent_collision(kit_target: Path, kit_source: Path) -> None:
    project_agents = kit_target / ".pkit" / "agents" / "project"
    project_agents.mkdir(parents=True, exist_ok=True)
    (project_agents / "coordinator.md").write_text(
        "---\nname: coordinator\n---\n# Mine\n", encoding="utf-8"
    )
    _stage_capability_in_source(kit_source, "pm", with_agents=("coordinator",))
    source = caps.find_capability_in_source(kit_source, "pm")
    assert source is not None

    findings = caps.detect_collisions(kit_target, source)
    assert len(findings) == 1
    assert findings[0].artifact_kind == "agent"
    assert findings[0].artifact_name == "coordinator"


def test_detect_no_collisions_when_clean(kit_target: Path, kit_source: Path) -> None:
    _stage_capability_in_source(kit_source, "evidence", with_skills=("unique-skill",))
    source = caps.find_capability_in_source(kit_source, "evidence")
    assert source is not None
    findings = caps.detect_collisions(kit_target, source)
    assert findings == []


def test_detect_collisions_reads_the_folder_form_on_both_sides(
    kit_target: Path, kit_source: Path
) -> None:
    """A skill or an agent is a file `<name>.md` or a folder `<name>/` holding it
    (COR-015): the capability's, the project's and another installed capability's
    (#2470)."""
    cap_dir = _stage_capability_in_source(kit_source, "evidence")
    for area, name in (("skills", "fold"), ("agents", "keeper")):
        (cap_dir / area / name).mkdir(parents=True)
        (cap_dir / area / name / f"{name}.md").write_text(f"# {name}\n", encoding="utf-8")
    project_skill = _project_skill(kit_target, "fold")
    other = kit_target / ".pkit" / "capabilities" / "audit" / "agents" / "keeper"
    other.mkdir(parents=True)
    (other / "keeper.md").write_text("# audit's\n", encoding="utf-8")
    caps._register_in_backbone_manifest(kit_target, "audit")
    source = caps.find_capability_in_source(kit_source, "evidence")
    assert source is not None

    found = caps.detect_collisions(kit_target, source, release=kit_source)

    assert [(c.artifact_kind, c.artifact_name, c.source_path, c.target_path) for c in found] == [
        ("skill", "fold", cap_dir / "skills" / "fold" / "fold.md", project_skill),
        ("agent", "keeper", cap_dir / "agents" / "keeper" / "keeper.md", other / "keeper.md"),
    ]


# --- override and skip on a collision (COR-017, #1528) --------------

_PROJECTS_SKILL = "---\nname: shared\n---\n# The project's\n"


def _project_skill(root: Path, name: str = "shared", content: str = _PROJECTS_SKILL) -> Path:
    """Write the project's own flat skill `name`; returns its path."""
    path = root / ".pkit" / "skills" / "project" / f"{name}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


def _commit_all(root: Path) -> None:
    GitRepo(root).commit("adopter: the project's artefacts")


def _deploy_skills_for_real(monkeypatch) -> None:
    """Run the claude-code adapter's real `deploy-skills.sh` where the lifecycle deploys.

    The adopter-repo fixture stubs every adapter script out. The other scripts
    stay stubbed: only which skill deploys under a name is read here.
    """

    def _run(script: Path, ctx: install_mod.InstallContext, *args: str) -> None:
        if script.name == "deploy-skills.sh":
            _RUN_ADAPTER_PRIMITIVE(script, ctx, *args)

    monkeypatch.setattr(install_mod, "_run_adapter_primitive", _run)


def _deployed_skill(root: Path, name: str) -> str:
    """Where the deployed skill `name` links to, relative to the project root."""
    link = root / ".claude" / "skills" / name / "SKILL.md"
    return (link.parent / link.readlink()).resolve().relative_to(root.resolve()).as_posix()


def _install(kit_source: Path, monkeypatch, name: str, answers: str, *extra: str):
    from project_kit import cli as cli_mod

    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)
    return CliRunner().invoke(main, ["capabilities", "install", name, *extra], input=answers)


@pytest.mark.usefixtures("at_a_terminal")
def test_cli_install_override_replaces_the_projects_skill(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """Override removes the project's skill and the capability's deploys; git keeps it."""
    project_skill = _project_skill(kit_target)
    _commit_all(kit_target)
    _stage_capability_in_source(kit_source, "evidence", with_skills=("shared",))
    _deploy_skills_for_real(monkeypatch)

    result = _install(kit_source, monkeypatch, "evidence", "override\n")

    assert result.exit_code == 0, result.output
    assert "override removes .pkit/skills/project/shared.md, which git keeps" in result.output
    assert "override leaves" not in result.output
    assert "removed      .pkit/skills/project/shared.md (override; git keeps it)" in result.output
    assert not project_skill.exists()
    assert _deployed_skill(kit_target, "shared") == ".pkit/capabilities/evidence/skills/shared.md"
    # Git keeps the project's skill: the last commit still holds it.
    kept = GitRepo(kit_target).git("show", "HEAD:.pkit/skills/project/shared.md").stdout
    assert kept == _PROJECTS_SKILL
    # An override records no skip.
    manifest = read_component_manifest(
        kit_target / ".pkit" / "capabilities" / "evidence" / "project" / "manifest.yaml"
    )
    assert manifest is not None
    assert "skipped" not in manifest.backend_state


# More than any pipe holds before its writer blocks: 64 KiB on Linux and macOS.
_MORE_THAN_A_PIPE_HOLDS = 128 * 1024


def _bash_ignoring_sigpipe(tmp_path: Path, monkeypatch) -> None:
    """Put first on PATH a `bash` that runs the real one with SIGPIPE ignored, as a
    version manager's shim may leave it, so a write to a closed pipe prints an error
    rather than ending the writer in silence (#3804). The real one runs on the PATH
    from before, so where it is itself a shim, it never finds this one."""
    path = os.environ["PATH"]
    real = shutil.which("bash", path=path)
    assert real is not None
    shim = tmp_path / "shim"
    shim.mkdir()
    (shim / "bash").write_text(
        f"#!/bin/sh\ntrap '' PIPE\nPATH={shlex.quote(path)} exec {shlex.quote(real)} \"$@\"\n",
        encoding="utf-8",
    )
    (shim / "bash").chmod(0o755)
    monkeypatch.setenv("PATH", f"{shim}{os.pathsep}{path}")


def _register_capabilities_with_skills(root: Path, count: int) -> None:
    """Register `count` capabilities in the backbone manifest, each with a skills folder."""
    backbone = read_backbone_manifest(root)
    assert backbone is not None
    for n in range(count):
        name = f"installed-before-{n:05d}"
        (root / ".pkit" / "capabilities" / name / "skills").mkdir(parents=True)
        backbone.components.append(
            ComponentRegistryEntry(
                kind="capability", name=name, manifest=f".pkit/capabilities/{name}/manifest.yaml"
            )
        )
    write_backbone_manifest(root, backbone)


@pytest.mark.usefixtures("at_a_terminal")
def test_cli_install_deploys_skills_without_a_broken_pipe_error(
    kit_target: Path, kit_source: Path, tmp_path: Path, monkeypatch, capfd
) -> None:
    """Installing prints no broken-pipe error, however many capabilities are registered
    and whatever SIGPIPE's disposition (#3804). The folders skills ship from name more
    than a pipe holds, and each core skill is found in the second of them."""
    folder = kit_target / ".pkit" / "capabilities" / "installed-before-00000" / "skills"
    _register_capabilities_with_skills(kit_target, _MORE_THAN_A_PIPE_HOLDS // len(str(folder)) + 1)
    _stage_capability_in_source(kit_source, "evidence", with_skills=("gather",))
    _deploy_skills_for_real(monkeypatch)
    _bash_ignoring_sigpipe(tmp_path, monkeypatch)

    result = _install(kit_source, monkeypatch, "evidence", "")

    assert result.exit_code == 0, result.output
    # A list, not `not in` on the text: pytest's diff of a failing `not in` takes
    # minutes over the thousands of lines the fault prints.
    broken = [line for line in capfd.readouterr().err.splitlines() if "Broken pipe" in line]
    assert not broken, broken[:3]
    assert _deployed_skill(kit_target, "gather") == ".pkit/capabilities/evidence/skills/gather.md"


@pytest.mark.usefixtures("at_a_terminal")
def test_cli_install_override_replaces_the_projects_agent_in_both_forms(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """A project agent held as a file and as a folder is removed in both forms."""
    agents = kit_target / ".pkit" / "agents" / "project"
    (agents / "coordinator").mkdir(parents=True)
    (agents / "coordinator" / "coordinator.md").write_text("# Mine\n", encoding="utf-8")
    (agents / "coordinator" / "storyboard.md").write_text("# Mine\n", encoding="utf-8")
    (agents / "coordinator.md").write_text("# Mine too\n", encoding="utf-8")
    _commit_all(kit_target)
    _stage_capability_in_source(kit_source, "pm", with_agents=("coordinator",))

    result = _install(kit_source, monkeypatch, "pm", "override\n")

    assert result.exit_code == 0, result.output
    assert not (agents / "coordinator.md").exists()
    assert not (agents / "coordinator").exists()
    deploys = agent_definitions.answer(kit_target).picks["coordinator"].file
    assert deploys == kit_target / ".pkit" / "capabilities" / "pm" / "agents" / "coordinator.md"


def _two_capabilities_shipping(kit_target: Path, kit_source: Path, monkeypatch) -> None:
    """`audit` installed with agent `keeper`, then `evidence`, which ships it too,
    installed with the collision overridden."""
    _stage_capability_in_source(kit_source, "audit", with_agents=("keeper",))
    assert _install(kit_source, monkeypatch, "audit", "").exit_code == 0
    _stage_capability_in_source(kit_source, "evidence", with_agents=("keeper",))
    result = _install(kit_source, monkeypatch, "evidence", "override\n")
    assert result.exit_code == 0, result.output
    assert (
        "override leaves .pkit/capabilities/audit/agents/keeper.md and records the project's "
        "choice of capability evidence for agent keeper over capability audit's"
    ) in result.output


def _choices(kit_target: Path) -> object:
    from ruamel.yaml import YAML

    text = (kit_target / ".pkit" / "manifest.yaml").read_text(encoding="utf-8")
    return (YAML(typ="safe").load(text) or {}).get("agent_choices")


@pytest.mark.usefixtures("at_a_terminal")
def test_cli_install_override_of_another_capabilitys_agent_records_the_choice(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """The override removes nothing of the other capability's, and records the
    project's choice of the new one for the name, which the picker then takes
    (COR-017)."""
    _two_capabilities_shipping(kit_target, kit_source, monkeypatch)

    assert (kit_target / ".pkit" / "capabilities" / "audit" / "agents" / "keeper.md").is_file()
    assert _choices(kit_target) == {"keeper": "evidence"}
    pick = agent_definitions.answer(kit_target).picks["keeper"]
    assert pick.agent.place == "capability:evidence"


@pytest.mark.parametrize(
    ("answers", "choices", "picked"),
    [
        ("override\nskip\n", None, "capability:audit"),
        ("skip\noverride\n", {"keeper": "evidence"}, "capability:evidence"),
    ],
    ids=["skill-overridden-agent-skipped", "skill-skipped-agent-overridden"],
)
@pytest.mark.usefixtures("at_a_terminal")
def test_cli_install_records_a_choice_from_the_agents_own_answer(
    kit_target: Path,
    kit_source: Path,
    monkeypatch,
    answers: str,
    choices: object,
    picked: str,
) -> None:
    """A skill and an agent of one name collide, and each gets its own answer: the
    choice for the agent's name follows the agent's answer alone, never the
    skill's (COR-017)."""
    _stage_capability_in_source(
        kit_source, "audit", with_skills=("keeper",), with_agents=("keeper",)
    )
    assert _install(kit_source, monkeypatch, "audit", "").exit_code == 0
    _stage_capability_in_source(
        kit_source, "evidence", with_skills=("keeper",), with_agents=("keeper",)
    )

    result = _install(kit_source, monkeypatch, "evidence", answers)

    assert result.exit_code == 0, result.output
    assert "2 naming collision(s) detected" in result.output
    assert _choices(kit_target) == choices
    assert ("the project's choice of capability 'evidence'" in result.output) == bool(choices)
    assert agent_definitions.answer(kit_target).picks["keeper"].agent.place == picked


@pytest.mark.usefixtures("at_a_terminal")
def test_uninstall_drops_the_capabilitys_choices_in_the_same_write(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    _two_capabilities_shipping(kit_target, kit_source, monkeypatch)

    caps.uninstall_capability(kit_target, "evidence", source_kit=kit_source)

    assert _choices(kit_target) is None
    assert agent_definitions.answer(kit_target).picks["keeper"].agent.place == "capability:audit"


@pytest.mark.usefixtures("at_a_terminal")
def test_agents_choose_records_a_choice_between_installed_capabilities(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    _two_capabilities_shipping(kit_target, kit_source, monkeypatch)

    result = CliRunner().invoke(main, ["agents", "choose", "keeper", "audit"])

    assert result.exit_code == 0, result.output
    assert "recorded     capability audit's keeper is the agent" in result.output
    assert _choices(kit_target) == {"keeper": "audit"}
    again = CliRunner().invoke(main, ["agents", "choose", "keeper", "audit"])
    assert "unchanged" in again.output


@pytest.mark.parametrize(
    ("agent", "capability", "refusal"),
    [
        ("keeper", "gone", "capability 'gone' is not installed"),
        ("other", "audit", "capability 'audit' ships no agent named 'other'"),
        ("keeper", "core", "core is no capability"),
        ("keeper", "project", "project is no capability"),
    ],
)
def test_agents_choose_refuses_a_choice_that_decides_nothing(
    kit_target: Path, kit_source: Path, monkeypatch, agent: str, capability: str, refusal: str
) -> None:
    _stage_capability_in_source(kit_source, "audit", with_agents=("keeper",))
    assert _install(kit_source, monkeypatch, "audit", "").exit_code == 0
    before = (kit_target / ".pkit" / "manifest.yaml").read_bytes()

    result = CliRunner().invoke(main, ["agents", "choose", agent, capability])

    assert result.exit_code == 1
    assert refusal in result.output
    assert (kit_target / ".pkit" / "manifest.yaml").read_bytes() == before


def test_agents_choose_refuses_a_skipped_definition(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    _stage_capability_in_source(kit_source, "audit", with_agents=("keeper",))
    assert _install(kit_source, monkeypatch, "audit", "").exit_code == 0
    caps.record_skips(kit_target, "audit", [("agent", "keeper")], version="0.1.0")

    result = CliRunner().invoke(main, ["agents", "choose", "keeper", "audit"])

    assert result.exit_code == 1
    assert "the project skipped capability audit's agent keeper" in result.output


@pytest.mark.parametrize("state", ["untracked", "changed", "staged"])
@pytest.mark.usefixtures("at_a_terminal")
def test_cli_install_override_is_refused_while_git_cannot_give_it_back(
    kit_target: Path, kit_source: Path, monkeypatch, state: str
) -> None:
    """An override of a project skill git does not hold as it stands is refused and
    asked again; the skip chosen then keeps the project's skill."""
    if state == "untracked":
        _commit_all(kit_target)
        project_skill = _project_skill(kit_target)
    else:
        project_skill = _project_skill(kit_target)
        _commit_all(kit_target)
        project_skill.write_text("# Edited since\n", encoding="utf-8")
        if state == "staged":
            GitRepo(kit_target).git("add", "--", str(project_skill))
    before = project_skill.read_text(encoding="utf-8")
    _stage_capability_in_source(kit_source, "evidence", with_skills=("shared",))

    result = _install(kit_source, monkeypatch, "evidence", "override\nskip\n")

    assert result.exit_code == 0, result.output
    assert (
        "override removes .pkit/skills/project/shared.md, which git does not hold as it "
        "stands, so override is refused" in result.output
    )
    assert "which git keeps" not in result.output
    assert (
        "override refused: .pkit/skills/project/shared.md is not committed as it stands"
        in result.output
    )
    assert "removed" not in result.output
    assert project_skill.read_text(encoding="utf-8") == before
    assert not (
        kit_target / ".pkit" / "capabilities" / "evidence" / "skills" / "shared.md"
    ).exists()


def test_cli_install_refuses_a_piped_collision_answer(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """Off a terminal an `override` piped in is no person's choice: the install names
    the collision and is refused before anything is written (#2003)."""
    project_skill = _project_skill(kit_target)
    _commit_all(kit_target)
    _stage_capability_in_source(kit_source, "evidence", with_skills=("shared",))

    result = _install(kit_source, monkeypatch, "evidence", "override\n")

    assert result.exit_code == 1
    assert "skill 'shared' collides with existing .pkit/skills/project/shared.md" in result.output
    assert "refusing to resolve the naming collisions: stdin is not a terminal" in result.output
    assert "`pkit capabilities install evidence` again at a terminal" in result.output
    assert "[override / skip / inspect]" not in result.output
    assert project_skill.read_text(encoding="utf-8") == _PROJECTS_SKILL
    assert not caps.is_installed(kit_target, "evidence")


@pytest.mark.usefixtures("at_a_terminal")
def test_cli_install_skip_keeps_the_projects_skill_and_records_it(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """Skip leaves the capability's skill out, keeps the project's deployed, and is recorded."""
    project_skill = _project_skill(kit_target)
    _commit_all(kit_target)
    _stage_capability_in_source(kit_source, "evidence", with_skills=("shared", "other"))
    _deploy_skills_for_real(monkeypatch)

    result = _install(kit_source, monkeypatch, "evidence", "skip\n")

    assert result.exit_code == 0, result.output
    assert "(1 artifact(s) skipped)" in result.output
    assert project_skill.read_text(encoding="utf-8") == _PROJECTS_SKILL
    installed = kit_target / ".pkit" / "capabilities" / "evidence"
    assert not (installed / "skills" / "shared.md").exists()
    assert (installed / "skills" / "other.md").is_file()
    assert _deployed_skill(kit_target, "shared") == ".pkit/skills/project/shared.md"
    manifest = read_component_manifest(installed / "project" / "manifest.yaml")
    assert manifest is not None
    assert manifest.backend_state["skipped"] == [{"kind": "skill", "name": "shared"}]


def _stage_folder_skill(kit_source: Path, capability: str, name: str = "shared") -> Path:
    """Stage `capability` shipping the skill `name` in the folder form, with a helper."""
    folder = _stage_capability_in_source(kit_source, capability) / "skills" / name
    folder.mkdir(parents=True)
    (folder / f"{name}.md").write_text(
        f"---\nname: {name}\ndescription: t\n---\n# {capability}'s\n", encoding="utf-8"
    )
    (folder / "helper.md").write_text("# helper\n", encoding="utf-8")
    return folder


@pytest.mark.parametrize(
    ("answer", "deployed"),
    [
        ("override", ".pkit/capabilities/evidence/skills/shared/shared.md"),
        ("skip", ".pkit/skills/project/shared.md"),
    ],
)
@pytest.mark.usefixtures("at_a_terminal")
def test_cli_install_asks_about_a_folder_form_skill_the_project_names(
    kit_target: Path, kit_source: Path, monkeypatch, answer: str, deployed: str
) -> None:
    """A capability's skill in the folder form whose name the project's own skill has
    is asked about, as a flat one is (COR-015, COR-017, #2470): the answer, not the
    deploy's name precedence, picks which skill deploys."""
    project_skill = _project_skill(kit_target)
    _commit_all(kit_target)
    _stage_folder_skill(kit_source, "evidence")
    _deploy_skills_for_real(monkeypatch)

    result = _install(kit_source, monkeypatch, "evidence", f"{answer}\n")

    assert result.exit_code == 0, result.output
    assert "1 naming collision(s) detected" in result.output
    assert "skill 'shared' collides with existing .pkit/skills/project/shared.md" in result.output
    assert _deployed_skill(kit_target, "shared") == deployed
    installed = kit_target / ".pkit" / "capabilities" / "evidence"
    manifest = read_component_manifest(installed / "project" / "manifest.yaml")
    assert manifest is not None
    if answer == "override":
        assert not project_skill.exists()
        assert (installed / "skills" / "shared" / "helper.md").is_file()
        assert "skipped" not in manifest.backend_state
    else:
        assert project_skill.read_text(encoding="utf-8") == _PROJECTS_SKILL
        assert not (installed / "skills" / "shared").exists()
        assert manifest.backend_state["skipped"] == [{"kind": "skill", "name": "shared"}]


@pytest.mark.usefixtures("at_a_terminal")
def test_cli_install_override_leaves_a_recorded_skip_of_another_capability(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """A skip recorded when one capability was installed stands on a later install.

    `evidence` was installed skipping `shared`, which the project holds. A later
    install of `audit`, shipping `shared` too, meets the project's skill and
    overrides it: `audit`'s skill deploys, and `evidence`'s skip stays recorded
    with its skill still left out.
    """
    _project_skill(kit_target)
    _commit_all(kit_target)
    _stage_capability_in_source(kit_source, "evidence", with_skills=("shared",))
    _stage_capability_in_source(kit_source, "audit", with_skills=("shared",))
    _deploy_skills_for_real(monkeypatch)
    first = _install(kit_source, monkeypatch, "evidence", "skip\n")
    assert first.exit_code == 0, first.output

    later = _install(kit_source, monkeypatch, "audit", "override\n")

    assert later.exit_code == 0, later.output
    assert "collides with existing .pkit/skills/project/shared.md" in later.output
    assert "removed      .pkit/skills/project/shared.md" in later.output
    assert _deployed_skill(kit_target, "shared") == ".pkit/capabilities/audit/skills/shared.md"
    evidence = kit_target / ".pkit" / "capabilities" / "evidence"
    assert not (evidence / "skills" / "shared.md").exists()
    manifest = read_component_manifest(evidence / "project" / "manifest.yaml")
    assert manifest is not None
    assert manifest.backend_state["skipped"] == [{"kind": "skill", "name": "shared"}]


@pytest.mark.usefixtures("at_a_terminal")
def test_cli_install_override_leaves_an_artefact_that_is_not_the_projects(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """Another capability's skill is not the project's to remove: override says so and leaves it."""
    _stage_capability_in_source(kit_source, "evidence", with_skills=("shared",))
    _stage_capability_in_source(kit_source, "audit", with_skills=("shared",))
    first = _install(kit_source, monkeypatch, "evidence", "")
    assert first.exit_code == 0, first.output

    later = _install(kit_source, monkeypatch, "audit", "override\n")

    assert later.exit_code == 0, later.output
    assert (
        "override leaves .pkit/capabilities/evidence/skills/shared.md: it is not the "
        "project's" in later.output
    )
    assert "override removes" not in later.output
    assert "removed" not in later.output
    assert (kit_target / ".pkit" / "capabilities" / "evidence" / "skills" / "shared.md").is_file()
    assert (kit_target / ".pkit" / "capabilities" / "audit" / "skills" / "shared.md").is_file()


@pytest.mark.usefixtures("at_a_terminal")
def test_cli_install_override_names_each_artefact_that_shares_the_name(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """Before it asks, the prompt names what override removes and each artefact it leaves.

    The project holds `shared`, core ships `shared` and so does the installed
    `audit`. The collision names one of them, so the prompt names the rest. After
    override the project's is gone and core's deploys, by the skills' name
    precedence (project, core, then capabilities).
    """
    _stage_capability_in_source(kit_source, "audit", with_skills=("shared",))
    _stage_capability_in_source(kit_source, "evidence", with_skills=("shared",))
    first = _install(kit_source, monkeypatch, "audit", "")
    assert first.exit_code == 0, first.output
    core_skill = kit_target / ".pkit" / "skills" / "core" / "shared.md"
    core_skill.write_text("---\nname: shared\n---\n# Core's\n", encoding="utf-8")
    _project_skill(kit_target)
    _commit_all(kit_target)
    _deploy_skills_for_real(monkeypatch)

    result = _install(kit_source, monkeypatch, "evidence", "override\n")

    assert result.exit_code == 0, result.output
    assert "collides with existing .pkit/capabilities/audit/skills/shared.md" in result.output
    assert "override removes .pkit/skills/project/shared.md, which git keeps" in result.output
    for left in (".pkit/skills/core/shared.md", ".pkit/capabilities/audit/skills/shared.md"):
        assert f"override leaves {left}: it is not the project's" in result.output
    assert "override leaves .pkit/capabilities/evidence" not in result.output
    assert not (kit_target / ".pkit" / "skills" / "project" / "shared.md").exists()
    assert core_skill.is_file()
    assert _deployed_skill(kit_target, "shared") == ".pkit/skills/core/shared.md"


@pytest.mark.usefixtures("at_a_terminal")
def test_cli_install_override_dry_run_removes_nothing(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    project_skill = _project_skill(kit_target)
    _commit_all(kit_target)
    _stage_capability_in_source(kit_source, "evidence", with_skills=("shared",))

    result = _install(kit_source, monkeypatch, "evidence", "override\n", "--dry-run")

    assert result.exit_code == 0, result.output
    assert "would remove .pkit/skills/project/shared.md" in result.output
    assert project_skill.is_file()
    assert not caps.is_installed(kit_target, "evidence")


@pytest.mark.usefixtures("at_a_terminal")
def test_cli_upgrade_interactive_override_replaces_the_projects_skill(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """The upgrade's collision flow overrides as install's does, and records no skip."""
    _stage_capability_in_source(kit_source, "evidence", with_skills=("add-evidence",))
    source_v1 = caps.find_capability_in_source(kit_source, "evidence")
    assert source_v1 is not None
    caps.install_capability(kit_target, source_v1)
    project_skill = _project_skill(kit_target, "conflict")
    _commit_all(kit_target)
    (kit_source / "capabilities" / "evidence" / "skills" / "conflict.md").write_text(
        "---\nname: conflict\n---\n# From evidence\n", encoding="utf-8"
    )
    from project_kit import cli as cli_mod

    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)
    result = CliRunner().invoke(
        main, ["capabilities", "upgrade", "evidence", "--interactive"], input="override\n"
    )

    assert result.exit_code == 0, result.output
    assert not project_skill.exists()
    installed = kit_target / ".pkit" / "capabilities" / "evidence"
    assert (installed / "skills" / "conflict.md").is_file()
    manifest = read_component_manifest(installed / "project" / "manifest.yaml")
    assert manifest is not None
    assert "skipped" not in manifest.backend_state


def test_cli_upgrade_interactive_refuses_a_piped_collision_answer(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """`--interactive` off a terminal: an `override` piped in is not read, and the
    upgrade is refused before anything is written (#2003)."""
    _stage_capability_in_source(kit_source, "evidence", with_skills=("add-evidence",))
    source_v1 = caps.find_capability_in_source(kit_source, "evidence")
    assert source_v1 is not None
    caps.install_capability(kit_target, source_v1)
    project_skill = _project_skill(kit_target, "conflict")
    _commit_all(kit_target)
    (kit_source / "capabilities" / "evidence" / "skills" / "conflict.md").write_text(
        "---\nname: conflict\n---\n# From evidence\n", encoding="utf-8"
    )
    from project_kit import cli as cli_mod

    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)
    result = CliRunner().invoke(
        main, ["capabilities", "upgrade", "evidence", "--interactive"], input="override\n"
    )

    assert result.exit_code == 1
    assert "refusing to resolve the naming collisions: stdin is not a terminal" in result.output
    assert "`pkit capabilities upgrade evidence --interactive` again" in result.output
    assert project_skill.is_file()
    installed = kit_target / ".pkit" / "capabilities" / "evidence"
    assert not (installed / "skills" / "conflict.md").exists()


@pytest.mark.usefixtures("at_a_terminal")
def test_cli_upgrade_interactive_override_dry_run_removes_nothing(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    _stage_capability_in_source(kit_source, "evidence", with_skills=("add-evidence",))
    source_v1 = caps.find_capability_in_source(kit_source, "evidence")
    assert source_v1 is not None
    caps.install_capability(kit_target, source_v1)
    project_skill = _project_skill(kit_target, "conflict")
    _commit_all(kit_target)
    (kit_source / "capabilities" / "evidence" / "skills" / "conflict.md").write_text(
        "---\nname: conflict\n---\n# From evidence\n", encoding="utf-8"
    )
    from project_kit import cli as cli_mod

    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)
    result = CliRunner().invoke(
        main,
        ["capabilities", "upgrade", "evidence", "--interactive", "--dry-run"],
        input="override\n",
    )

    assert result.exit_code == 0, result.output
    assert "would remove .pkit/skills/project/conflict.md" in result.output
    assert project_skill.is_file()
    assert not (
        kit_target / ".pkit" / "capabilities" / "evidence" / "skills" / "conflict.md"
    ).exists()


def test_shipped_artefact_paths_lists_core_and_other_capabilities(kit_target: Path) -> None:
    """What an override leaves: core's and each other capability's, not the project's or its own."""
    pkit = kit_target / ".pkit"
    core = pkit / "agents" / "core" / "coordinator"
    core.mkdir(parents=True)
    (core / "coordinator.md").write_text("# core\n", encoding="utf-8")
    for cap in ("audit", "evidence"):
        agents = pkit / "capabilities" / cap / "agents"
        agents.mkdir(parents=True)
        (agents / "coordinator.md").write_text(f"# {cap}\n", encoding="utf-8")
    project = pkit / "agents" / "project"
    project.mkdir(parents=True, exist_ok=True)
    (project / "coordinator.md").write_text("# mine\n", encoding="utf-8")

    assert caps.shipped_artefact_paths(
        kit_target, "agent", "coordinator", capability="evidence"
    ) == (core / "coordinator.md", pkit / "capabilities" / "audit" / "agents" / "coordinator.md")
    assert caps.shipped_artefact_paths(kit_target, "skill", "coordinator", capability="x") == ()


def test_project_artefact_paths_finds_each_form(kit_target: Path) -> None:
    skills = kit_target / ".pkit" / "skills" / "project"
    assert caps.project_artefact_paths(kit_target, "skill", "shared") == ()
    flat = _project_skill(kit_target)
    (skills / "shared").mkdir()
    # A folder without its `<name>.md` deploys nothing under the name.
    assert caps.project_artefact_paths(kit_target, "skill", "shared") == (flat,)
    (skills / "shared" / "shared.md").write_text("# composite\n", encoding="utf-8")
    assert caps.project_artefact_paths(kit_target, "skill", "shared") == (flat, skills / "shared")


def test_paths_git_cannot_restore(kit_target: Path) -> None:
    committed = _project_skill(kit_target, "committed")
    with (kit_target / ".gitignore").open("a", encoding="utf-8") as gitignore:
        gitignore.write("\n.pkit/skills/project/ignored.md\n")
    _commit_all(kit_target)
    folder = kit_target / ".pkit" / "skills" / "project" / "composite"
    folder.mkdir()
    (folder / "composite.md").write_text("# composite\n", encoding="utf-8")
    ignored = _project_skill(kit_target, "ignored")

    assert caps.paths_git_cannot_restore(kit_target, [committed]) == ()
    assert caps.paths_git_cannot_restore(kit_target, [committed, ignored, folder]) == (
        ignored,
        folder,
    )
    # A folder with one untracked file beneath a committed one is not held as it stands.
    _commit_all(kit_target)
    assert caps.paths_git_cannot_restore(kit_target, [folder]) == ()
    (folder / "notes.md").write_text("# new\n", encoding="utf-8")
    assert caps.paths_git_cannot_restore(kit_target, [folder]) == (folder,)


def test_paths_git_cannot_restore_outside_git(tmp_path: Path) -> None:
    path = tmp_path / "skill.md"
    path.write_text("# x\n", encoding="utf-8")
    assert caps.paths_git_cannot_restore(tmp_path, [path]) == (path,)


# --- reference detection --------------------------------------------


def test_find_references_picks_up_citations(kit_target: Path, kit_source: Path) -> None:
    _stage_capability_in_source(kit_source, "evidence")
    source = caps.find_capability_in_source(kit_source, "evidence")
    assert source is not None
    caps.install_capability(kit_target, source)
    # Adopter authored prose that cites the capability.
    (kit_target / "docs.md").write_text(
        "Per [evidence:DEC-001-citation-discipline], every claim is cited.\n",
        encoding="utf-8",
    )

    refs = caps.find_references(kit_target, "evidence")
    assert len(refs) == 1
    assert refs[0][0] == kit_target / "docs.md"
    assert "evidence:DEC-001" in refs[0][1]


def test_find_references_picks_up_path_refs(kit_target: Path, kit_source: Path) -> None:
    _stage_capability_in_source(kit_source, "evidence")
    source = caps.find_capability_in_source(kit_source, "evidence")
    assert source is not None
    caps.install_capability(kit_target, source)
    (kit_target / "run.sh").write_text(
        "#!/usr/bin/env bash\npython .pkit/capabilities/evidence/scripts/validate.py\n",
        encoding="utf-8",
    )

    refs = caps.find_references(kit_target, "evidence")
    paths = [str(p[0]) for p in refs]
    assert any("run.sh" in p for p in paths)


def test_find_references_skips_capability_own_files(kit_target: Path, kit_source: Path) -> None:
    """The capability's own files shouldn't count as references to itself."""
    _stage_capability_in_source(kit_source, "evidence", with_decisions=("self-citing",))
    source = caps.find_capability_in_source(kit_source, "evidence")
    assert source is not None
    caps.install_capability(kit_target, source)
    # Add a citation inside the capability's own file — should be ignored.
    cap_decision = (
        kit_target / ".pkit" / "capabilities" / "evidence" / "decisions" / "DEC-001-self-citing.md"
    )
    body = cap_decision.read_text() + "\nSee [evidence:DEC-001-self-citing].\n"
    cap_decision.write_text(body, encoding="utf-8")

    refs = caps.find_references(kit_target, "evidence")
    # No external refs; the capability's own file is excluded.
    assert refs == []


def test_find_references_sees_another_capability_project_config(
    kit_target: Path,
) -> None:
    """A capability's adopter-authored `project/` config is adopter content:
    if it cites another capability, uninstalling that capability must surface
    the reference. The scan must NOT skip capability-level `project/` files."""
    config = kit_target / ".pkit" / "capabilities" / "alpha" / "project" / "config.yaml"
    config.parent.mkdir(parents=True)
    config.write_text("note: depends on [evidence:DEC-001].\n", encoding="utf-8")

    refs = caps.find_references(kit_target, "evidence")

    assert any(path == config for path, _ in refs), (
        "uninstall ref-scan skipped an adopter-authored capability project/ "
        "config — the reference to 'evidence' was missed."
    )


def test_find_references_empty_when_no_refs(kit_target: Path, kit_source: Path) -> None:
    _stage_capability_in_source(kit_source, "evidence")
    source = caps.find_capability_in_source(kit_source, "evidence")
    assert source is not None
    caps.install_capability(kit_target, source)
    refs = caps.find_references(kit_target, "evidence")
    assert refs == []


def _deploy_mark(root: Path) -> str:
    """The mark line the Claude Code adapter's agents deploy writes, read from its script."""
    script = root / ".pkit" / "adapters" / "claude-code" / "deploy-agents.sh"
    return next(
        line.removeprefix('MARKER="').removesuffix('"')
        for line in script.read_text(encoding="utf-8").splitlines()
        if line.startswith('MARKER="')
    )


def _deploy_agents(root: Path) -> dict[str, Path]:
    """Write a copy of each agent to `.claude/agents/`, as `deploy-agents.sh` writes it,
    and return each copy by its agent's name.

    Each name's copy is of its agent, the definition the picker names, and the
    copy is its source with the deploy's mark after the opening line. The
    overlay's placeholders stay unresolved: what the reference scan reads in a copy
    comes from its source.
    """
    mark = _deploy_mark(root)
    folder = root / ".claude" / "agents"
    folder.mkdir(parents=True, exist_ok=True)
    copies: dict[str, Path] = {}
    for name, (_place, source) in agent_definitions.agents(agent_definitions.answer(root)).items():
        first, rest = source.read_text(encoding="utf-8").split("\n", 1)
        copy = folder / f"{name}.md"
        copy.write_text(f"{first}\n{mark}\n{rest}", encoding="utf-8")
        copies[name] = copy
    return copies


_CITING_AGENT = (
    "---\nname: ev-agent\ndescription: t\n---\n# ev-agent\n\n"
    "Per [evidence:DEC-001-x], read .pkit/capabilities/evidence/agents/ev-agent.md.\n"
)


def test_find_references_skips_the_deployed_copies_of_its_agents(
    kit_target: Path, kit_source: Path
) -> None:
    """A copy the deploy wrote of the capability's agent is not the project's file (#2366)."""
    _stage_capability_in_source(kit_source, "evidence", with_agents=("ev-agent",))
    source = caps.find_capability_in_source(kit_source, "evidence")
    assert source is not None
    caps.install_capability(kit_target, source)
    agent = kit_target / ".pkit" / "capabilities" / "evidence" / "agents" / "ev-agent.md"
    agent.write_text(_CITING_AGENT, encoding="utf-8")

    copy = _deploy_agents(kit_target)["ev-agent"]

    assert "[evidence:DEC-001-x]" in copy.read_text(encoding="utf-8")
    assert caps.find_references(kit_target, "evidence") == []


def test_find_references_counts_the_projects_own_agent_files(
    kit_target: Path, kit_source: Path
) -> None:
    """A file of the project's that cites the capability still counts: an agent file
    without the deploy's mark, which the deploy leaves alone, and a definition under
    `.pkit/agents/project/`, even one copied there with the mark."""
    _stage_capability_in_source(kit_source, "evidence", with_agents=("ev-agent",))
    source = caps.find_capability_in_source(kit_source, "evidence")
    assert source is not None
    caps.install_capability(kit_target, source)
    unmarked = kit_target / ".claude" / "agents" / "ev-agent.md"
    unmarked.parent.mkdir(parents=True, exist_ok=True)
    unmarked.write_text(_CITING_AGENT, encoding="utf-8")
    first, rest = _CITING_AGENT.split("\n", 1)
    definition = kit_target / ".pkit" / "agents" / "project" / "ev-agent.md"
    definition.parent.mkdir(parents=True, exist_ok=True)
    definition.write_text(f"{first}\n{_deploy_mark(kit_target)}\n{rest}", encoding="utf-8")

    refs = caps.find_references(kit_target, "evidence")

    assert sorted({path for path, _ in refs}) == sorted({unmarked, definition})


# --- CLI wiring ------------------------------------------------------


def test_cli_list_capabilities_empty(kit_target: Path, kit_source: Path, monkeypatch) -> None:
    from project_kit import cli as cli_mod

    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)
    runner = CliRunner()
    result = runner.invoke(main, ["capabilities", "list"])
    assert result.exit_code == 0
    assert "none ship in this kit version" in result.output


def test_cli_list_capabilities_shows_available(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    _stage_capability_in_source(kit_source, "evidence")
    _stage_capability_in_source(kit_source, "audit")
    from project_kit import cli as cli_mod

    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)
    runner = CliRunner()
    result = runner.invoke(main, ["capabilities", "list"])
    assert result.exit_code == 0
    assert "evidence" in result.output
    assert "audit" in result.output


def test_cli_install_capability_no_collisions(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    _stage_capability_in_source(kit_source, "evidence", with_skills=("add-evidence",))
    from project_kit import cli as cli_mod

    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)
    runner = CliRunner()
    result = runner.invoke(main, ["capabilities", "install", "evidence"])
    assert result.exit_code == 0, result.output
    assert "Installed capability 'evidence'" in result.output
    assert caps.is_installed(kit_target, "evidence")


def test_cli_install_capability_not_in_source_errors(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    from project_kit import cli as cli_mod

    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)
    runner = CliRunner()
    result = runner.invoke(main, ["capabilities", "install", "nonexistent"])
    assert result.exit_code != 0
    assert "no capability named 'nonexistent'" in result.output


def test_cli_uninstall_refuses_with_references(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    _stage_capability_in_source(kit_source, "evidence")
    from project_kit import cli as cli_mod

    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)
    runner = CliRunner()
    runner.invoke(main, ["capabilities", "install", "evidence"])
    (kit_target / "docs.md").write_text("See [evidence:DEC-001-x].\n", encoding="utf-8")

    result = runner.invoke(main, ["capabilities", "uninstall", "evidence"])
    assert result.exit_code != 0
    assert "Refusing" in result.output
    # Capability still installed.
    assert caps.is_installed(kit_target, "evidence")


def test_cli_uninstall_force_overrides(kit_target: Path, kit_source: Path, monkeypatch) -> None:
    _stage_capability_in_source(kit_source, "evidence")
    from project_kit import cli as cli_mod

    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)
    runner = CliRunner()
    runner.invoke(main, ["capabilities", "install", "evidence"])
    (kit_target / "docs.md").write_text("See [evidence:DEC-001-x].\n", encoding="utf-8")

    result = runner.invoke(main, ["capabilities", "uninstall", "evidence", "--force"])
    assert result.exit_code == 0, result.output
    assert "Removed capability 'evidence'" in result.output
    assert not caps.is_installed(kit_target, "evidence")


def test_cli_uninstall_clean_proceeds(kit_target: Path, kit_source: Path, monkeypatch) -> None:
    _stage_capability_in_source(kit_source, "evidence")
    from project_kit import cli as cli_mod

    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)
    runner = CliRunner()
    runner.invoke(main, ["capabilities", "install", "evidence"])

    result = runner.invoke(main, ["capabilities", "uninstall", "evidence"])
    assert result.exit_code == 0, result.output
    assert "Removed capability 'evidence'" in result.output


@pytest.fixture
def deployed_engineering(make_adopter_repo: MakeAdopterRepo, monkeypatch) -> Path:
    """A fresh project with project-management and software-engineering installed and
    every agent deployed, software-engineering's own citing its records (#2366)."""
    monkeypatch.setenv("PKIT_SOURCE_BIN", "/fake/pkit")
    root = make_adopter_repo(capabilities=("project-management", "software-engineering")).root
    copies = _deploy_agents(root)
    assert "[software-engineering:" in copies["docs-reviewer"].read_text(encoding="utf-8")
    return root


def test_cli_uninstall_is_not_held_back_by_the_capability_s_deployed_agents(
    deployed_engineering: Path,
) -> None:
    result = CliRunner().invoke(main, ["capabilities", "uninstall", "software-engineering"])

    assert result.exit_code == 0, result.output
    assert "Removed capability 'software-engineering'" in result.output
    assert not caps.is_installed(deployed_engineering, "software-engineering")


def test_cli_uninstall_still_refuses_a_reference_from_the_project_s_file(
    deployed_engineering: Path,
) -> None:
    notes = deployed_engineering / "docs" / "notes.md"
    notes.parent.mkdir()
    notes.write_text(
        "See [software-engineering:DEC-001-producer-agent-and-conventions-seam].\n",
        encoding="utf-8",
    )

    result = CliRunner().invoke(main, ["capabilities", "uninstall", "software-engineering"])

    assert result.exit_code != 0
    assert "Refusing to uninstall 'software-engineering': 1 reference(s) found:" in result.output
    assert "docs/notes.md: [software-engineering:DEC-001-" in result.output
    assert caps.is_installed(deployed_engineering, "software-engineering")


def test_cli_uninstall_not_installed_errors(kit_target: Path) -> None:
    runner = CliRunner()
    result = runner.invoke(main, ["capabilities", "uninstall", "nothing"])
    assert result.exit_code != 0
    assert "not installed" in result.output


# --- the runtime-ignore render on install and uninstall (ADR-009 rule 7, #2367) ---

#: The runtime-ignore line project-management declares, as `.pkit/.gitignore` renders it.
_PM_IGNORE_LINE = "capabilities/project-management/project/instance/*.json"


@pytest.fixture
def committed_target(make_adopter_repo: MakeAdopterRepo, monkeypatch) -> GitRepo:
    """A project with the backbone installed and committed, as after `pkit init`.
    Provisioning is stubbed out, so neither an install nor a sync here asks uv
    to resolve a query command."""
    monkeypatch.setenv("PKIT_SOURCE_BIN", "/fake/pkit")
    monkeypatch.setattr(install_mod, "provision_query_commands", lambda *_a, **_k: None)
    repo = make_adopter_repo()
    repo.commit("adopter: pkit init")
    return repo


def _ignore_lines(root: Path) -> list[str]:
    return (root / ".pkit" / ".gitignore").read_text(encoding="utf-8").splitlines()


def _what_sync_changes(repo: GitRepo) -> str:
    """Run `pkit sync` and return what it changed, as `git status --porcelain` lists it."""
    result = CliRunner().invoke(main, ["sync"])
    assert result.exit_code == 0, result.output
    return repo.git("status", "--porcelain").stdout


def test_cli_install_writes_the_ignore_lines_so_the_next_sync_changes_nothing(
    committed_target: GitRepo,
) -> None:
    """The install renders `.pkit/.gitignore` with the capability's lines, as sync
    does, so a sync after the committed install leaves git status clean."""
    result = CliRunner().invoke(main, ["capabilities", "install", "project-management"])

    assert result.exit_code == 0, result.output
    assert "rendered      .pkit/.gitignore" in result.output
    assert _PM_IGNORE_LINE in _ignore_lines(committed_target.root)
    committed_target.commit("adopter: install project-management")
    assert _what_sync_changes(committed_target) == ""


def test_cli_uninstall_drops_the_ignore_lines_so_the_next_sync_changes_nothing(
    committed_target: GitRepo,
) -> None:
    """The uninstall renders `.pkit/.gitignore` without the capability's lines, so
    a sync after the committed uninstall leaves git status clean."""
    runner = CliRunner()
    assert runner.invoke(main, ["capabilities", "install", "project-management"]).exit_code == 0
    _what_sync_changes(committed_target)
    committed_target.commit("adopter: install project-management")
    assert _PM_IGNORE_LINE in _ignore_lines(committed_target.root)

    result = runner.invoke(main, ["capabilities", "uninstall", "project-management"])

    assert result.exit_code == 0, result.output
    assert _PM_IGNORE_LINE not in _ignore_lines(committed_target.root)
    committed_target.commit("adopter: uninstall project-management")
    assert _what_sync_changes(committed_target) == ""


# --- pkit capabilities upgrade (per COR-017) ---------------------------


def test_detect_new_collisions_leaves_out_the_names_the_installed_copy_holds(
    kit_target: Path, kit_source: Path
) -> None:
    """A name the capability's installed copy holds is not new (ADR-065 point 6)."""
    _stage_capability_in_source(kit_source, "evidence", with_skills=("add-evidence",))
    source = caps.find_capability_in_source(kit_source, "evidence")
    assert source is not None
    caps.install_capability(kit_target, source)
    _project_skill(kit_target, "add-evidence")

    # Install's check sees the installed copy as a collision against itself.
    assert any(
        c.artifact_name == "add-evidence" for c in caps.detect_collisions(kit_target, source)
    )
    assert caps.detect_new_collisions(kit_target, source) == []


def test_detect_new_collisions_surfaces_one_with_the_projects_own_artefact(
    kit_target: Path, kit_source: Path
) -> None:
    """A skill the new version adds, which the project's own skill already names."""
    _stage_capability_in_source(kit_source, "evidence", with_skills=("add-evidence",))
    source = caps.find_capability_in_source(kit_source, "evidence")
    assert source is not None
    caps.install_capability(kit_target, source)
    project_skill = _project_skill(kit_target, "new-skill")
    _stage_capability_in_source(kit_source, "evidence", with_skills=("add-evidence", "new-skill"))
    source_v2 = caps.find_capability_in_source(kit_source, "evidence")
    assert source_v2 is not None

    found = caps.detect_new_collisions(kit_target, source_v2)

    assert [(c.artifact_kind, c.artifact_name, c.target_path) for c in found] == [
        ("skill", "new-skill", project_skill)
    ]
    # A skip the project already chose is not new either.
    assert caps.detect_new_collisions(kit_target, source_v2, skipped=[("skill", "new-skill")]) == []


def test_detect_new_collisions_leaves_out_the_release_and_externally_sourced_content(
    kit_target: Path, kit_source: Path
) -> None:
    """Core's artefacts and a released capability's are the release's, and an
    externally-sourced one surfaces as COR-041 sets: neither is asked about. An
    incubated capability's is the project's own content, and is (ADR-065 point 6)."""
    _stage_capability_in_source(kit_source, "evidence", with_agents=("core-a", "rel-a", "ext-a"))
    _stage_capability_in_source(kit_source, "evidence", with_agents=("inc-a",))
    source = caps.find_capability_in_source(kit_source, "evidence")
    assert source is not None
    pkit = kit_target / ".pkit"
    (pkit / "agents" / "core").mkdir(parents=True, exist_ok=True)
    (pkit / "agents" / "core" / "core-a.md").write_text("# core\n", encoding="utf-8")
    for cap, agent, origin in (
        ("released", "rel-a", ORIGIN_KIT_SHIPPED),
        ("outside", "ext-a", "externally-sourced"),
        ("homegrown", "inc-a", ORIGIN_INCUBATED_IN_REPO),
    ):
        agents = pkit / "capabilities" / cap / "agents"
        agents.mkdir(parents=True)
        (agents / f"{agent}.md").write_text(f"# {cap}\n", encoding="utf-8")
        backbone = read_backbone_manifest(kit_target)
        assert backbone is not None
        backbone.components.append(
            ComponentRegistryEntry(
                kind="capability",
                name=cap,
                manifest=f".pkit/capabilities/{cap}/project/manifest.yaml",
                origin=origin,
            )
        )
        write_backbone_manifest(kit_target, backbone)

    found = caps.detect_new_collisions(kit_target, source, released={"released"})

    assert [(c.artifact_name, c.target_path.parent.parent.name) for c in found] == [
        ("inc-a", "homegrown")
    ]


def test_detect_new_collisions_reads_the_folder_form_too(
    kit_target: Path, kit_source: Path
) -> None:
    """A skill is a file `<name>.md` or a folder `<name>/` holding it (COR-015), on
    either side of a collision."""
    cap_dir = _stage_capability_in_source(kit_source, "evidence")
    (cap_dir / "skills" / "fold").mkdir(parents=True)
    (cap_dir / "skills" / "fold" / "fold.md").write_text("# fold\n", encoding="utf-8")
    project = kit_target / ".pkit" / "skills" / "project" / "fold"
    project.mkdir(parents=True)
    (project / "fold.md").write_text("# the project's\n", encoding="utf-8")
    source = caps.find_capability_in_source(kit_source, "evidence")
    assert source is not None

    found = caps.detect_new_collisions(kit_target, source)

    assert [(c.artifact_name, c.target_path) for c in found] == [("fold", project / "fold.md")]


def test_a_skipped_folder_form_artefact_is_left_out_of_the_copy(tmp_path: Path) -> None:
    source = tmp_path / "source"
    (source / "skills" / "fold" / "refs").mkdir(parents=True)
    (source / "skills" / "fold" / "fold.md").write_text("# fold\n", encoding="utf-8")
    (source / "skills" / "fold" / "refs" / "more.md").write_text("# more\n", encoding="utf-8")
    (source / "skills" / "kept.md").write_text("# kept\n", encoding="utf-8")
    dest = tmp_path / "dest"

    caps._copy_capability_tree(source, dest, (("skill", "fold"),))

    assert (dest / "skills" / "kept.md").is_file()
    assert not (dest / "skills" / "fold").exists()


def test_record_skips_keeps_the_version_and_the_rest_of_backend_state(
    kit_target: Path, kit_source: Path
) -> None:
    _install_at(kit_target, kit_source, "0.1.0")
    _write_record(kit_target, "evidence", backend_state=_BOARD)

    assert caps.record_skips(kit_target, "evidence", [("skill", "one")], version="0.1.0")

    record = read_component_manifest(_record_path(kit_target, "evidence"))
    assert record is not None
    assert record.version == "0.1.0"
    assert record.backend_state == _BOARD | {"skipped": [{"kind": "skill", "name": "one"}]}


def test_record_skips_writes_a_record_only_where_a_version_is_known(
    kit_target: Path, kit_source: Path
) -> None:
    _install_at(kit_target, kit_source, "0.1.0")
    _record_path(kit_target, "evidence").unlink()

    assert not caps.record_skips(kit_target, "evidence", [("agent", "two")], version=None)
    assert not _record_path(kit_target, "evidence").exists()

    assert caps.record_skips(kit_target, "evidence", [("agent", "two")], version="0.1.0")
    record = read_component_manifest(_record_path(kit_target, "evidence"))
    assert record is not None
    assert (record.version, record.backend_state) == (
        "0.1.0",
        {"skipped": [{"kind": "agent", "name": "two"}]},
    )


# --- pkit capabilities upgrade: a transition of one capability (ADR-065 point 4) ---


def _upgrade_cli(kit_source: Path, monkeypatch, *args: str, answers: str | None = None):
    from project_kit import cli as cli_mod

    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)
    return CliRunner().invoke(main, ["capabilities", "upgrade", "evidence", *args], input=answers)


def test_capabilities_upgrade_runs_a_migration_after_the_copy_then_restamps(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """Copy, migrate, stamp: each migration reads the files of the version it
    migrates to (COR-010's order)."""
    _install_at(kit_target, kit_source, "0.1.0", with_skills=("add-evidence",))
    cap_dir = _stage_capability_in_source(
        kit_source, "evidence", version="0.2.0", with_skills=("add-evidence",)
    )
    (cap_dir / "skills" / "add-evidence.md").write_text("# v0.2 body\n", encoding="utf-8")
    trace = kit_target / "trace.txt"
    script = cap_dir / "migrations" / "0.2.0" / "001-read-the-copy.sh"
    script.parent.mkdir(parents=True)
    script.write_text(
        "#!/usr/bin/env bash\nset -euo pipefail\n"
        'if grep -q "v0.2 body" "$ROOT/.pkit/capabilities/evidence/skills/add-evidence.md"; then\n'
        f'  echo after >> "{trace}"\nelse\n  echo before >> "{trace}"\nfi\n',
        encoding="utf-8",
    )

    result = _upgrade_cli(kit_source, monkeypatch)

    assert result.exit_code == 0, result.output
    assert trace.read_text(encoding="utf-8").split() == ["after"]
    record = read_component_manifest(_record_path(kit_target, "evidence"))
    assert record is not None and record.version == "0.2.0"


def test_capabilities_upgrade_moves_nothing_before_its_checks_pass(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """A new collision without `--interactive` refuses before the manifest moves:
    the record an older release left at the root stays there."""
    _install_at(kit_target, kit_source, "0.1.0")
    _as_an_older_release_left_it(kit_target, _BOARD)
    root = _record_path(kit_target, "evidence", at_root=True)
    before = root.read_bytes()
    _project_skill(kit_target, "clash")
    _stage_capability_in_source(kit_source, "evidence", version="0.2.0", with_skills=("clash",))

    result = _upgrade_cli(kit_source, monkeypatch)

    assert result.exit_code != 0
    assert "--interactive" in result.output
    assert root.read_bytes() == before
    assert not _record_path(kit_target, "evidence").exists()


@pytest.mark.usefixtures("at_a_terminal")
def test_capabilities_upgrade_records_a_skip_before_the_copy_and_never_asks_again(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """A skip chosen under `--interactive` is recorded before the copy, so a refresh
    a migration stops keeps it, and the next upgrade does not ask again."""
    _install_at(kit_target, kit_source, "0.1.0")
    _project_skill(kit_target, "clash")
    cap_dir = _stage_capability_in_source(
        kit_source, "evidence", version="0.2.0", with_skills=("clash",)
    )
    script = cap_dir / "migrations" / "0.2.0" / "001-fails.sh"
    script.parent.mkdir(parents=True)
    script.write_text("#!/usr/bin/env bash\nexit 4\n", encoding="utf-8")

    stopped = _upgrade_cli(kit_source, monkeypatch, "--interactive", answers="skip\n")

    assert stopped.exit_code != 0
    assert "exited with status 4" in stopped.output
    record = read_component_manifest(_record_path(kit_target, "evidence"))
    assert record is not None and record.version == "0.1.0"
    assert record.backend_state["skipped"] == [{"kind": "skill", "name": "clash"}]

    script.unlink()
    finished = _upgrade_cli(kit_source, monkeypatch)

    assert finished.exit_code == 0, finished.output
    record = read_component_manifest(_record_path(kit_target, "evidence"))
    assert record is not None and record.version == "0.2.0"
    assert record.backend_state["skipped"] == [{"kind": "skill", "name": "clash"}]
    assert not (kit_target / ".pkit" / "capabilities" / "evidence" / "skills" / "clash.md").exists()


def test_capabilities_upgrade_refuses_a_version_whose_range_excludes_the_backbone(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """A transition of one capability gates on the same compatibility check as the
    backbone's: the new version's `requires_backbone` against the recorded backbone
    (COR-010)."""
    _install_at(kit_target, kit_source, "0.1.0")
    _stage_capability_in_source(
        kit_source, "evidence", version="0.2.0", requires_backbone=">=0.1.0,<0.2.0"
    )

    result = _upgrade_cli(kit_source, monkeypatch)

    assert result.exit_code != 0
    assert "capability 'evidence' requires backbone >=0.1.0,<0.2.0" in result.output
    record = read_component_manifest(_record_path(kit_target, "evidence"))
    assert record is not None and record.version == "0.1.0"


@pytest.mark.usefixtures("at_a_terminal")
def test_capabilities_upgrade_keeps_an_override_when_a_migration_stops_it(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """The override removes the project's artefact before the copy, so a run a
    migration stops keeps the answer: the next run asks nothing, and the project's
    artefact stays removed."""
    _install_at(kit_target, kit_source, "0.1.0")
    project_skill = _project_skill(kit_target, "clash")
    _commit_all(kit_target)
    cap_dir = _stage_capability_in_source(
        kit_source, "evidence", version="0.2.0", with_skills=("clash",)
    )
    script = cap_dir / "migrations" / "0.2.0" / "001-fails.sh"
    script.parent.mkdir(parents=True)
    script.write_text("#!/usr/bin/env bash\nexit 4\n", encoding="utf-8")

    stopped = _upgrade_cli(kit_source, monkeypatch, "--interactive", answers="override\n")

    assert stopped.exit_code != 0
    assert "exited with status 4" in stopped.output
    assert not project_skill.exists()

    script.unlink()
    finished = _upgrade_cli(kit_source, monkeypatch)

    assert finished.exit_code == 0, finished.output
    assert not project_skill.exists()
    installed = kit_target / ".pkit" / "capabilities" / "evidence" / "skills" / "clash.md"
    assert installed.is_file()
    record = read_component_manifest(_record_path(kit_target, "evidence"))
    assert record is not None and record.version == "0.2.0"
    assert "skipped" not in record.backend_state


def test_read_prior_skipped_artifacts_returns_empty_when_no_manifest(kit_target: Path) -> None:
    assert caps.read_prior_skipped_artifacts(kit_target, "nope") == ()


# --- the capability's record, under its project/ (ADR-065 point 2) --------------

_BOARD = {"project_board": {"uuid": "PVT_kwDOAA12345"}}


def _record_path(target: Path, name: str, *, at_root: bool = False) -> Path:
    cap = target / ".pkit" / "capabilities" / name
    return cap / "manifest.yaml" if at_root else cap / "project" / "manifest.yaml"


def _write_record(
    target: Path,
    name: str,
    *,
    version: str = "0.1.0",
    backend_state: dict[str, Any] | None = None,
    at_root: bool = False,
) -> Path:
    """Write a capability record by hand, at its root as an older release left it, or
    under its project/."""
    path = _record_path(target, name, at_root=at_root)
    path.parent.mkdir(parents=True, exist_ok=True)
    write_component_manifest(
        path,
        ComponentManifest(
            kind="capability",
            name=name,
            version=version,
            installed_at="2026-01-01T00:00:00+00:00",
            requires_backbone=">=0.1.0,<99.0.0",
            backend_state=backend_state or {},
        ),
    )
    return path


def _registry_path(target: Path, name: str) -> str:
    backbone = read_backbone_manifest(target)
    assert backbone is not None
    return next(c.manifest for c in backbone.components if c.name == name)


def _install_at(kit_target: Path, kit_source: Path, version: str, **stage: Any) -> None:
    _stage_capability_in_source(kit_source, "evidence", version=version, **stage)
    source = caps.find_capability_in_source(kit_source, "evidence")
    assert source is not None
    caps.install_capability(kit_target, source)


def _as_an_older_release_left_it(kit_target: Path, backend_state: dict[str, Any]) -> None:
    """Put evidence's record back at its root, as releases before the move wrote it, with
    the registry naming that path."""
    _record_path(kit_target, "evidence").unlink()
    _write_record(kit_target, "evidence", backend_state=backend_state, at_root=True)
    set_component_manifest_path(
        kit_target, "capability", "evidence", ".pkit/capabilities/evidence/manifest.yaml"
    )


def _refresh_to(kit_source: Path, kit_target: Path, version: str, **stage: Any) -> None:
    _stage_capability_in_source(kit_source, "evidence", version=version, **stage)
    source = caps.find_capability_in_source(kit_source, "evidence")
    assert source is not None
    caps.refresh_capability(
        kit_target,
        source,
        skipped_artifacts=caps.read_prior_skipped_artifacts(kit_target, "evidence"),
    )


def test_install_writes_the_record_under_project_and_the_registry_names_it(
    kit_target: Path, kit_source: Path
) -> None:
    _install_at(kit_target, kit_source, "0.1.0")

    assert _record_path(kit_target, "evidence").is_file()
    assert not _record_path(kit_target, "evidence", at_root=True).exists()
    assert _registry_path(kit_target, "evidence") == (
        ".pkit/capabilities/evidence/project/manifest.yaml"
    )


def test_a_refresh_moves_a_root_record_under_project_and_the_registry_follows(
    kit_target: Path, kit_source: Path
) -> None:
    """The record an older release left at the root moves when the code next writes it,
    with its state and its skips."""
    _install_at(kit_target, kit_source, "0.1.0", with_skills=("add-evidence", "shared"))
    skipped = {"skipped": [{"kind": "skill", "name": "shared"}]}
    _as_an_older_release_left_it(kit_target, _BOARD | skipped)

    _refresh_to(kit_source, kit_target, "0.2.0", with_skills=("add-evidence", "shared"))

    assert not _record_path(kit_target, "evidence", at_root=True).exists()
    record = read_component_manifest(_record_path(kit_target, "evidence"))
    assert record is not None
    assert record.version == "0.2.0"
    assert record.backend_state == _BOARD | skipped
    assert _registry_path(kit_target, "evidence") == (
        ".pkit/capabilities/evidence/project/manifest.yaml"
    )
    installed = kit_target / ".pkit" / "capabilities" / "evidence" / "skills"
    assert not (installed / "shared.md").exists()
    assert (installed / "add-evidence.md").is_file()


def test_the_record_moves_before_the_copy_so_an_interrupted_refresh_keeps_it(
    kit_target: Path, kit_source: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The copy prunes the capability's root, so the record is under project/ before
    the copy runs: a refresh stopped after its copy leaves it there, unchanged."""
    _install_at(kit_target, kit_source, "0.1.0")
    _as_an_older_release_left_it(kit_target, _BOARD)
    content = _record_path(kit_target, "evidence", at_root=True).read_bytes()

    def _stopped(*_args: Any, **_kwargs: Any) -> None:
        raise RuntimeError("stopped after the copy")

    monkeypatch.setattr(caps, "_stamp_component_manifest", _stopped)
    with pytest.raises(RuntimeError, match="stopped after the copy"):
        _refresh_to(kit_source, kit_target, "0.2.0")

    assert not _record_path(kit_target, "evidence", at_root=True).exists()
    assert _record_path(kit_target, "evidence").read_bytes() == content
    assert _registry_path(kit_target, "evidence") == (
        ".pkit/capabilities/evidence/project/manifest.yaml"
    )


def test_a_restamp_keeps_backend_state_and_replaces_its_skips(
    kit_target: Path, kit_source: Path
) -> None:
    _install_at(kit_target, kit_source, "0.1.0", with_skills=("one", "two"))
    _write_record(
        kit_target,
        "evidence",
        backend_state=_BOARD | {"skipped": [{"kind": "skill", "name": "one"}]},
    )
    _stage_capability_in_source(kit_source, "evidence", version="0.2.0", with_skills=("one", "two"))
    source = caps.find_capability_in_source(kit_source, "evidence")
    assert source is not None

    caps.refresh_capability(kit_target, source, skipped_artifacts=(("skill", "two"),))

    record = read_component_manifest(_record_path(kit_target, "evidence"))
    assert record is not None
    assert record.version == "0.2.0"
    assert record.installed_at != "2026-01-01T00:00:00+00:00"
    assert record.backend_state == _BOARD | {"skipped": [{"kind": "skill", "name": "two"}]}


def test_a_restamp_with_no_skips_left_drops_them_and_keeps_the_rest(
    kit_target: Path, kit_source: Path
) -> None:
    _install_at(kit_target, kit_source, "0.1.0", with_skills=("one",))
    _write_record(
        kit_target,
        "evidence",
        backend_state=_BOARD | {"skipped": [{"kind": "skill", "name": "one"}]},
    )

    _stage_capability_in_source(kit_source, "evidence", version="0.2.0", with_skills=("one",))
    source = caps.find_capability_in_source(kit_source, "evidence")
    assert source is not None
    caps.refresh_capability(kit_target, source)

    record = read_component_manifest(_record_path(kit_target, "evidence"))
    assert record is not None
    assert record.backend_state == _BOARD


def test_a_refresh_neither_deletes_nor_overwrites_the_record(
    kit_target: Path, kit_source: Path
) -> None:
    """The copy leaves the record under project/ as it is, even where the source holds a
    record of its own there, as the methodology's source does."""
    _install_at(kit_target, kit_source, "0.1.0")
    record_path = _write_record(kit_target, "evidence", backend_state=_BOARD)
    before = record_path.read_bytes()
    _stage_capability_in_source(
        kit_source,
        "evidence",
        version="0.1.0",
        with_project_files={"manifest.yaml": "backend_state:\n  foreign: true\n"},
    )
    source = caps.find_capability_in_source(kit_source, "evidence")
    assert source is not None

    caps._copy_capability_tree(source.path, kit_target / ".pkit" / "capabilities" / "evidence", ())
    assert record_path.read_bytes() == before

    caps.refresh_capability(kit_target, source)
    record = read_component_manifest(record_path)
    assert record is not None
    assert record.backend_state == _BOARD


def test_the_restamp_removes_a_root_manifest_the_copy_brought_from_the_source(
    kit_target: Path, kit_source: Path
) -> None:
    """A source that ships a root manifest is out of contract: what the copy puts at the
    root is the source's record, not the project's, and readers would read it first."""
    _install_at(kit_target, kit_source, "0.1.0")
    _write_record(kit_target, "evidence", backend_state=_BOARD)
    cap_dir = _stage_capability_in_source(kit_source, "evidence", version="0.2.0")
    (cap_dir / "manifest.yaml").write_text(
        "component:\n  version: 9.9.9\nbackend_state:\n  foreign: true\n", encoding="utf-8"
    )
    source = caps.find_capability_in_source(kit_source, "evidence")
    assert source is not None

    caps.refresh_capability(kit_target, source)

    assert not _record_path(kit_target, "evidence", at_root=True).exists()
    record = read_component_manifest(_record_path(kit_target, "evidence"))
    assert record is not None
    assert (record.version, record.backend_state) == ("0.2.0", _BOARD)


def test_the_restamp_keeps_what_a_migration_wrote_into_backend_state(
    kit_target: Path, kit_source: Path
) -> None:
    """The restamp reads the manifest after the migrations ran: a key one wrote stays."""
    _install_at(kit_target, kit_source, "0.1.0")
    _as_an_older_release_left_it(kit_target, _BOARD)
    cap_dir = _stage_capability_in_source(kit_source, "evidence", version="0.2.0")
    script = cap_dir / "migrations" / "0.2.0" / "001-record-a-webhook.sh"
    script.parent.mkdir(parents=True)
    # `backend_state` is the manifest's last block, so an indented line appends a key to it.
    record = "$ROOT/.pkit/capabilities/evidence/project/manifest.yaml"
    script.write_text(
        f'#!/usr/bin/env bash\nset -euo pipefail\nprintf "  webhook: wh-1\\n" >> "{record}"\n',
        encoding="utf-8",
    )
    script.chmod(0o755)
    source = caps.find_capability_in_source(kit_source, "evidence")
    assert source is not None

    caps.refresh_capability(kit_target, source)

    record = read_component_manifest(_record_path(kit_target, "evidence"))
    assert record is not None
    assert record.backend_state == _BOARD | {"webhook": "wh-1"}


@pytest.mark.parametrize("at_root", [False, True], ids=["under-project", "at-root"])
def test_a_refresh_over_a_record_that_does_not_parse_writes_a_new_one(
    kit_target: Path, kit_source: Path, at_root: bool, capsys: pytest.CaptureFixture[str]
) -> None:
    """A record left with merge-conflict markers no longer stops every refresh: the
    restamp writes a new one, as the copy's pruning did at the root before the move, and
    says so."""
    _install_at(kit_target, kit_source, "0.1.0", with_skills=("one",))
    _record_path(kit_target, "evidence").unlink()
    broken = _record_path(kit_target, "evidence", at_root=at_root)
    broken.write_text(
        "<<<<<<< HEAD\ncomponent:\n  version: 0.1.0\n=======\n>>>>>>> theirs\n",
        encoding="utf-8",
    )
    capsys.readouterr()

    for version in ("0.2.0", "0.3.0"):
        _refresh_to(kit_source, kit_target, version, with_skills=("one",))
        record = read_component_manifest(_record_path(kit_target, "evidence"))
        assert record is not None
        assert (record.version, record.backend_state) == (version, {})
    assert not _record_path(kit_target, "evidence", at_root=True).exists()
    replaced = (
        "replaced the manifest of capability 'evidence': "
        ".pkit/capabilities/evidence/project/manifest.yaml did not parse"
    )
    assert capsys.readouterr().out.count(replaced) == 1


def test_the_root_record_wins_when_both_exist(kit_target: Path, kit_source: Path) -> None:
    """Every reader reads the root record first: it names the content the project holds."""
    _install_at(kit_target, kit_source, "0.1.0")
    _write_record(
        kit_target,
        "evidence",
        version="0.2.0",
        backend_state={"skipped": [{"kind": "skill", "name": "under-project"}]},
    )
    _write_record(
        kit_target,
        "evidence",
        version="0.3.0",
        backend_state={"skipped": [{"kind": "agent", "name": "at-root"}]},
        at_root=True,
    )

    record = caps.read_capability_record(kit_target, "evidence")
    assert (record.version, record.skipped, record.at_root) == (
        "0.3.0",
        (("agent", "at-root"),),
        True,
    )
    assert caps.get_installed_capability_version(kit_target, "evidence") == "0.3.0"
    assert caps.read_prior_skipped_artifacts(kit_target, "evidence") == (("agent", "at-root"),)


def test_the_record_under_project_is_read_where_no_root_one_is(
    kit_target: Path, kit_source: Path
) -> None:
    _install_at(kit_target, kit_source, "0.1.0")
    _write_record(
        kit_target,
        "evidence",
        version="0.2.0",
        backend_state={"skipped": [{"kind": "skill", "name": "shared"}]},
    )

    record = caps.read_capability_record(kit_target, "evidence")
    assert (record.version, record.skipped, record.at_root) == (
        "0.2.0",
        (("skill", "shared"),),
        False,
    )


@pytest.mark.parametrize("record", ["none", "malformed-at-root"])
def test_with_no_record_that_reads_the_version_falls_back_to_the_installed_package(
    kit_target: Path, kit_source: Path, record: str
) -> None:
    """A malformed root record is still the one read: it records nothing, so the version
    falls back to the installed package.yaml, never to a record under project/."""
    _install_at(kit_target, kit_source, "0.1.0")
    if record == "none":
        _record_path(kit_target, "evidence").unlink()
    else:
        _write_record(kit_target, "evidence", version="0.2.0")
        _record_path(kit_target, "evidence", at_root=True).write_text(
            "component: [oh: {no", encoding="utf-8"
        )

    assert caps.read_capability_record(kit_target, "evidence").version == "0.1.0"


def test_the_move_replaces_a_record_under_project_with_the_root_one(
    kit_target: Path, kit_source: Path
) -> None:
    """An interrupted move left two copies, the root one rewritten since by an older pkit:
    the move finishes with the root one."""
    _install_at(kit_target, kit_source, "0.1.0")
    root = _write_record(kit_target, "evidence", version="0.3.0", at_root=True)
    content = root.read_bytes()

    assert caps.move_capability_manifest(kit_target, "evidence") is True

    assert not root.exists()
    assert _record_path(kit_target, "evidence").read_bytes() == content
    assert _registry_path(kit_target, "evidence") == (
        ".pkit/capabilities/evidence/project/manifest.yaml"
    )


def test_the_move_does_nothing_without_a_root_record(kit_target: Path, kit_source: Path) -> None:
    _install_at(kit_target, kit_source, "0.1.0")
    before = _record_path(kit_target, "evidence").read_bytes()

    assert caps.move_capability_manifest(kit_target, "evidence") is False
    assert _record_path(kit_target, "evidence").read_bytes() == before


def test_a_dry_run_refresh_names_the_move_and_writes_nothing(
    kit_target: Path, kit_source: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _install_at(kit_target, kit_source, "0.1.0")
    _as_an_older_release_left_it(kit_target, _BOARD)
    root = _record_path(kit_target, "evidence", at_root=True)
    before = root.read_bytes()
    _stage_capability_in_source(kit_source, "evidence", version="0.2.0")
    source = caps.find_capability_in_source(kit_source, "evidence")
    assert source is not None

    caps.refresh_capability(kit_target, source, dry_run=True)

    assert (
        "would move the manifest of capability 'evidence': "
        ".pkit/capabilities/evidence/manifest.yaml -> "
        ".pkit/capabilities/evidence/project/manifest.yaml"
    ) in capsys.readouterr().out
    assert root.read_bytes() == before
    assert not _record_path(kit_target, "evidence").exists()
    assert _registry_path(kit_target, "evidence") == ".pkit/capabilities/evidence/manifest.yaml"


@pytest.mark.usefixtures("at_a_terminal")
def test_cli_upgrade_keeps_a_skip_the_install_recorded(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """The skip chosen at install is read back: the upgrade leaves the artefact out again.

    The project's own skill is gone by then, so no collision asks again: only the
    recorded skip keeps the capability's skill out.
    """
    project_skill = _project_skill(kit_target)
    _commit_all(kit_target)
    _stage_capability_in_source(kit_source, "evidence", with_skills=("shared", "other"))
    installed = _install(kit_source, monkeypatch, "evidence", "skip\n")
    assert installed.exit_code == 0, installed.output
    project_skill.unlink()
    _stage_capability_in_source(
        kit_source, "evidence", version="0.2.0", with_skills=("shared", "other")
    )

    result = CliRunner().invoke(main, ["capabilities", "upgrade", "evidence"])

    assert result.exit_code == 0, result.output
    assert "(1 artifact(s) skipped)" in result.output
    evidence = kit_target / ".pkit" / "capabilities" / "evidence"
    assert not (evidence / "skills" / "shared.md").exists()
    record = read_component_manifest(evidence / "project" / "manifest.yaml")
    assert record is not None
    assert record.version == "0.2.0"
    assert record.backend_state["skipped"] == [{"kind": "skill", "name": "shared"}]


def test_cli_upgrade_capability_refreshes_in_place(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """A v0.2.0 source replaces the v0.1.0 installed content; manifest tracks the new version."""
    _stage_capability_in_source(
        kit_source, "evidence", version="0.1.0", with_skills=("add-evidence",)
    )
    source_v1 = caps.find_capability_in_source(kit_source, "evidence")
    assert source_v1 is not None
    caps.install_capability(kit_target, source_v1)

    # Bump source to v0.2.0 with the same skill but new body.
    (kit_source / "capabilities" / "evidence" / "package.yaml").write_text(
        """schema_version: 1
component:
  kind: capability
  name: evidence
  version: 0.2.0
description: Test capability.
requires_backbone: ">=0.1.0,<99.0.0"
""",
        encoding="utf-8",
    )
    (kit_source / "capabilities" / "evidence" / "skills" / "add-evidence.md").write_text(
        "---\nname: add-evidence\ndescription: t\n---\n# v0.2 body\n",
        encoding="utf-8",
    )

    from project_kit import cli as cli_mod

    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)
    runner = CliRunner()
    result = runner.invoke(main, ["capabilities", "upgrade", "evidence"])
    assert result.exit_code == 0, result.output
    assert "v0.2.0" in result.output

    installed_skill = (
        kit_target / ".pkit" / "capabilities" / "evidence" / "skills" / "add-evidence.md"
    )
    assert "v0.2 body" in installed_skill.read_text(encoding="utf-8")


def test_cli_upgrade_capability_refuses_on_new_collisions_without_interactive(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """When the upgraded source adds a colliding skill, refuse and suggest --interactive."""
    _stage_capability_in_source(
        kit_source, "evidence", version="0.1.0", with_skills=("add-evidence",)
    )
    source_v1 = caps.find_capability_in_source(kit_source, "evidence")
    assert source_v1 is not None
    caps.install_capability(kit_target, source_v1)

    # Adopter has a project skill "new-skill".
    project_skill = kit_target / ".pkit" / "skills" / "project" / "new-skill.md"
    project_skill.parent.mkdir(parents=True, exist_ok=True)
    project_skill.write_text("---\nname: new-skill\n---\n# Adopter's skill\n", encoding="utf-8")

    # Upgraded source adds "new-skill".
    (kit_source / "capabilities" / "evidence" / "skills" / "new-skill.md").write_text(
        "---\nname: new-skill\n---\n# From evidence v0.2\n", encoding="utf-8"
    )

    from project_kit import cli as cli_mod

    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)
    runner = CliRunner()
    result = runner.invoke(main, ["capabilities", "upgrade", "evidence"])
    assert result.exit_code != 0
    assert "collision" in result.output.lower()
    assert "--interactive" in result.output


@pytest.mark.usefixtures("at_a_terminal")
def test_cli_upgrade_capability_interactive_with_skip(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """--interactive prompts per collision; choosing skip records the skip-state."""
    _stage_capability_in_source(
        kit_source, "evidence", version="0.1.0", with_skills=("add-evidence",)
    )
    source_v1 = caps.find_capability_in_source(kit_source, "evidence")
    assert source_v1 is not None
    caps.install_capability(kit_target, source_v1)

    project_skill = kit_target / ".pkit" / "skills" / "project" / "conflict.md"
    project_skill.parent.mkdir(parents=True, exist_ok=True)
    project_skill.write_text("---\nname: conflict\n---\n# Adopter's\n", encoding="utf-8")
    (kit_source / "capabilities" / "evidence" / "skills" / "conflict.md").write_text(
        "---\nname: conflict\n---\n# From evidence\n", encoding="utf-8"
    )

    from project_kit import cli as cli_mod

    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)
    runner = CliRunner()
    # Type "skip" for the one collision.
    result = runner.invoke(
        main, ["capabilities", "upgrade", "evidence", "--interactive"], input="skip\n"
    )
    assert result.exit_code == 0, result.output
    assert "Refreshed capability 'evidence'" in result.output
    # The colliding file was skipped — capability's tree does not contain it.
    skipped_path = kit_target / ".pkit" / "capabilities" / "evidence" / "skills" / "conflict.md"
    assert not skipped_path.exists()
    # Adopter's project skill is untouched.
    assert project_skill.read_text(encoding="utf-8") == "---\nname: conflict\n---\n# Adopter's\n"


def test_cli_upgrade_capability_not_installed_errors(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    from project_kit import cli as cli_mod

    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)
    runner = CliRunner()
    result = runner.invoke(main, ["capabilities", "upgrade", "ghost"])
    assert result.exit_code != 0
    assert "not installed" in result.output


def test_cli_upgrade_capability_orphan_in_source_errors(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """If the capability is installed but no longer in source, error clearly."""
    _stage_capability_in_source(kit_source, "evidence")
    source = caps.find_capability_in_source(kit_source, "evidence")
    assert source is not None
    caps.install_capability(kit_target, source)

    # Wipe the capability from source.
    import shutil

    shutil.rmtree(kit_source / "capabilities" / "evidence")

    from project_kit import cli as cli_mod

    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)
    runner = CliRunner()
    result = runner.invoke(main, ["capabilities", "upgrade", "evidence"])
    assert result.exit_code != 0
    assert "no longer ships from source" in result.output


# --- migrations during refresh (per COR-010 + COR-017) ---------------


def test_refresh_capability_runs_migrations_in_version_order(
    kit_target: Path, kit_source: Path
) -> None:
    """Migrations under <source>/migrations/<X.Y.0>/ run in semver order when bumping versions."""
    # Stage v0.1.0 and install.
    _stage_capability_in_source(kit_source, "evidence", version="0.1.0")
    source_v1 = caps.find_capability_in_source(kit_source, "evidence")
    assert source_v1 is not None
    caps.install_capability(kit_target, source_v1)

    # Source bumps to v0.3.0, ships migrations for 0.2.0 and 0.3.0.
    cap_dir = kit_source / "capabilities" / "evidence"
    (cap_dir / "package.yaml").write_text(
        "schema_version: 1\ncomponent:\n  kind: capability\n  name: evidence\n  version: 0.3.0\n"
        'requires_backbone: ">=0.1.0,<99.0.0"\n',
        encoding="utf-8",
    )
    # Migrations write a trace file under target_root so we can verify
    # they ran AND ran in order.
    trace_file = kit_target / "migration-trace.txt"
    (cap_dir / "migrations" / "0.2.0").mkdir(parents=True)
    (cap_dir / "migrations" / "0.2.0" / "001-first.sh").write_text(
        f'#!/usr/bin/env bash\necho "0.2.0/001" >> "{trace_file}"\n',
        encoding="utf-8",
    )
    (cap_dir / "migrations" / "0.2.0" / "001-first.sh").chmod(0o755)
    (cap_dir / "migrations" / "0.3.0").mkdir(parents=True)
    (cap_dir / "migrations" / "0.3.0" / "001-second.sh").write_text(
        f'#!/usr/bin/env bash\necho "0.3.0/001" >> "{trace_file}"\n',
        encoding="utf-8",
    )
    (cap_dir / "migrations" / "0.3.0" / "001-second.sh").chmod(0o755)

    source_v3 = caps.find_capability_in_source(kit_source, "evidence")
    assert source_v3 is not None
    caps.refresh_capability(kit_target, source_v3)

    assert trace_file.is_file()
    lines = trace_file.read_text(encoding="utf-8").strip().splitlines()
    assert lines == ["0.2.0/001", "0.3.0/001"]


def test_refresh_capability_skips_already_applied_migrations(
    kit_target: Path, kit_source: Path
) -> None:
    """Migrations for minor versions ≤ installed version are not re-run."""
    # Stage v0.2.0 and install (so 0.2.0 is the recorded installed version).
    _stage_capability_in_source(kit_source, "evidence", version="0.2.0")
    source = caps.find_capability_in_source(kit_source, "evidence")
    assert source is not None
    caps.install_capability(kit_target, source)

    cap_dir = kit_source / "capabilities" / "evidence"
    trace_file = kit_target / "migration-trace.txt"
    # Add a 0.2.0 migration AFTER install — should NOT run on next refresh
    # since 0.2.0 is already the installed version.
    (cap_dir / "migrations" / "0.2.0").mkdir(parents=True)
    (cap_dir / "migrations" / "0.2.0" / "001-already-applied.sh").write_text(
        f'#!/usr/bin/env bash\necho "0.2.0/001" >> "{trace_file}"\n',
        encoding="utf-8",
    )
    (cap_dir / "migrations" / "0.2.0" / "001-already-applied.sh").chmod(0o755)
    # Bump source to 0.3.0 with a fresh migration — only this should run.
    (cap_dir / "package.yaml").write_text(
        "schema_version: 1\ncomponent:\n  kind: capability\n  name: evidence\n  version: 0.3.0\n"
        'requires_backbone: ">=0.1.0,<99.0.0"\n',
        encoding="utf-8",
    )
    (cap_dir / "migrations" / "0.3.0").mkdir(parents=True)
    (cap_dir / "migrations" / "0.3.0" / "001-new.sh").write_text(
        f'#!/usr/bin/env bash\necho "0.3.0/001" >> "{trace_file}"\n',
        encoding="utf-8",
    )
    (cap_dir / "migrations" / "0.3.0" / "001-new.sh").chmod(0o755)

    source_v3 = caps.find_capability_in_source(kit_source, "evidence")
    assert source_v3 is not None
    caps.refresh_capability(kit_target, source_v3)

    assert trace_file.is_file()
    lines = trace_file.read_text(encoding="utf-8").strip().splitlines()
    assert lines == ["0.3.0/001"], "only the post-installed-version migration should run"


def test_refresh_capability_halts_on_migration_failure(kit_target: Path, kit_source: Path) -> None:
    """A migration script that exits non-zero halts the refresh; files are NOT updated."""
    _stage_capability_in_source(kit_source, "evidence", version="0.1.0")
    source = caps.find_capability_in_source(kit_source, "evidence")
    assert source is not None
    caps.install_capability(kit_target, source)

    cap_dir = kit_source / "capabilities" / "evidence"
    (cap_dir / "package.yaml").write_text(
        "schema_version: 1\ncomponent:\n  kind: capability\n  name: evidence\n  version: 0.2.0\n"
        'requires_backbone: ">=0.1.0,<99.0.0"\n',
        encoding="utf-8",
    )
    (cap_dir / "migrations" / "0.2.0").mkdir(parents=True)
    (cap_dir / "migrations" / "0.2.0" / "001-fails.sh").write_text(
        '#!/usr/bin/env bash\necho "boom" >&2\nexit 1\n',
        encoding="utf-8",
    )
    (cap_dir / "migrations" / "0.2.0" / "001-fails.sh").chmod(0o755)

    source_v2 = caps.find_capability_in_source(kit_source, "evidence")
    assert source_v2 is not None

    with pytest.raises(click.ClickException, match="exited with status 1"):
        caps.refresh_capability(kit_target, source_v2)

    # Manifest still records the OLD version since the refresh halted before re-stamping.
    installed = caps._read_installed_capability_version(kit_target, "evidence")
    assert installed == "0.1.0"


def test_refresh_capability_with_no_migrations_is_clean(kit_target: Path, kit_source: Path) -> None:
    """A version bump without any migrations succeeds; no migration output emitted."""
    _stage_capability_in_source(kit_source, "evidence", version="0.1.0")
    source = caps.find_capability_in_source(kit_source, "evidence")
    assert source is not None
    caps.install_capability(kit_target, source)

    (kit_source / "capabilities" / "evidence" / "package.yaml").write_text(
        "schema_version: 1\ncomponent:\n  kind: capability\n  name: evidence\n  version: 0.2.0\n"
        'requires_backbone: ">=0.1.0,<99.0.0"\n',
        encoding="utf-8",
    )

    source_v2 = caps.find_capability_in_source(kit_source, "evidence")
    assert source_v2 is not None
    refreshed = caps.refresh_capability(kit_target, source_v2)
    assert refreshed.is_dir()
    installed = caps._read_installed_capability_version(kit_target, "evidence")
    assert installed == "0.2.0"


def test_pending_migration_scripts_walks_version_window(kit_target: Path, kit_source: Path) -> None:
    """The version walker filters strictly (installed, source]."""
    _stage_capability_in_source(kit_source, "evidence", version="0.5.0")
    cap_dir = kit_source / "capabilities" / "evidence"

    for minor in ("0.1.0", "0.2.0", "0.3.0", "0.4.0", "0.5.0", "0.6.0"):
        (cap_dir / "migrations" / minor).mkdir(parents=True)
        (cap_dir / "migrations" / minor / f"001-{minor}.sh").write_text(
            "#!/usr/bin/env bash\nexit 0\n", encoding="utf-8"
        )

    source = caps.find_capability_in_source(kit_source, "evidence")
    assert source is not None

    # Installed at 0.2.0 → expect 0.3.0, 0.4.0, 0.5.0 (0.6.0 is past source).
    scripts = caps._pending_migration_scripts(source, "0.2.0")
    versions = [s.parent.name for s in scripts]
    assert versions == ["0.3.0", "0.4.0", "0.5.0"]

    # Installed unknown → run every shipped migration up to source.
    scripts_unknown = caps._pending_migration_scripts(source, None)
    versions_unknown = [s.parent.name for s in scripts_unknown]
    assert versions_unknown == ["0.1.0", "0.2.0", "0.3.0", "0.4.0", "0.5.0"]


# ============================================================================
# COR-030: requires_capabilities field + lifecycle gates
# ============================================================================


def _install_capability_with_manifest(
    target_root: Path,
    kit_source: Path,
    name: str,
    *,
    version: str = "0.1.0",
    requires_capabilities: list[dict[str, Any]] | None = None,
) -> None:
    """Stage a capability in source and install it into the target.

    Convenience for dependency-check tests that need a capability
    installed (with optional requires_capabilities) without the full CLI.
    """
    _stage_capability_in_source(
        kit_source,
        name,
        version=version,
        requires_capabilities=requires_capabilities,
    )
    source = caps.find_capability_in_source(kit_source, name)
    assert source is not None
    caps.install_capability(target_root, source)


# --- parse / read ---


def test_read_package_yaml_parses_requires_capabilities(kit_source: Path) -> None:
    """requires_capabilities list is parsed from package.yaml into CapabilityDependency tuples."""
    _stage_capability_in_source(
        kit_source,
        "consumer",
        requires_capabilities=[{"name": "evidence", "version": ">=0.2.0,<1.0.0"}],
    )
    source = caps.find_capability_in_source(kit_source, "consumer")
    assert source is not None
    assert len(source.package.requires_capabilities) == 1
    dep = source.package.requires_capabilities[0]
    assert dep.name == "evidence"
    assert dep.version == ">=0.2.0,<1.0.0"


def test_read_package_yaml_no_requires_capabilities_is_empty_tuple(kit_source: Path) -> None:
    """A package.yaml with no requires_capabilities field yields an empty tuple."""
    _stage_capability_in_source(kit_source, "standalone")
    source = caps.find_capability_in_source(kit_source, "standalone")
    assert source is not None
    assert source.package.requires_capabilities == ()


# --- check_capability_dependencies ---


def test_check_deps_empty_when_no_deps(kit_target: Path) -> None:
    """A capability with no requires_capabilities has no conflicts."""
    conflicts = caps.check_capability_dependencies(target_root=kit_target, requires_capabilities=())
    assert conflicts == []


def test_check_deps_conflict_when_dependency_absent(kit_target: Path, kit_source: Path) -> None:
    """Absent dependency → conflict with reason 'absent'."""
    from project_kit.capabilities import CapabilityDependency

    deps = (CapabilityDependency(name="evidence", version=">=0.1.0,<2.0.0"),)
    conflicts = caps.check_capability_dependencies(kit_target, deps)
    assert len(conflicts) == 1
    assert conflicts[0].dep_name == "evidence"
    assert conflicts[0].reason == "absent"
    assert conflicts[0].installed_version is None


def test_check_deps_conflict_when_dependency_out_of_range(
    kit_target: Path, kit_source: Path
) -> None:
    """Installed dependency outside the declared range → conflict with reason 'out-of-range'."""
    from project_kit.capabilities import CapabilityDependency

    # Install evidence at v0.1.0.
    _install_capability_with_manifest(kit_target, kit_source, "evidence", version="0.1.0")
    # Require >=0.2.0 — v0.1.0 is out of range.
    deps = (CapabilityDependency(name="evidence", version=">=0.2.0,<2.0.0"),)
    conflicts = caps.check_capability_dependencies(kit_target, deps)
    assert len(conflicts) == 1
    assert conflicts[0].dep_name == "evidence"
    assert conflicts[0].reason == "out-of-range"
    assert conflicts[0].installed_version == "0.1.0"


def test_check_deps_no_conflict_when_dependency_in_range(
    kit_target: Path, kit_source: Path
) -> None:
    """Installed dependency within the declared range → no conflicts."""
    from project_kit.capabilities import CapabilityDependency

    _install_capability_with_manifest(kit_target, kit_source, "evidence", version="0.3.0")
    deps = (CapabilityDependency(name="evidence", version=">=0.2.0,<1.0.0"),)
    conflicts = caps.check_capability_dependencies(kit_target, deps)
    assert conflicts == []


def test_check_deps_multiple_dependencies_reports_all_conflicts(
    kit_target: Path, kit_source: Path
) -> None:
    """All failing dependencies are reported, not just the first."""
    from project_kit.capabilities import CapabilityDependency

    # Install evidence in range; pm absent.
    _install_capability_with_manifest(kit_target, kit_source, "evidence", version="0.5.0")
    deps = (
        CapabilityDependency(name="evidence", version=">=0.2.0,<1.0.0"),
        CapabilityDependency(name="project-management", version=">=0.1.0,<2.0.0"),
    )
    conflicts = caps.check_capability_dependencies(kit_target, deps)
    assert len(conflicts) == 1
    assert conflicts[0].dep_name == "project-management"
    assert conflicts[0].reason == "absent"


# --- install pre-flight (COR-030) ---


def test_cli_install_refuses_when_dependency_absent(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """Install refuses with hint when a declared dependency is not installed."""
    _stage_capability_in_source(
        kit_source,
        "consumer",
        requires_capabilities=[{"name": "evidence", "version": ">=0.1.0,<2.0.0"}],
    )
    from project_kit import cli as cli_mod

    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)
    runner = CliRunner()
    result = runner.invoke(main, ["capabilities", "install", "consumer"])
    assert result.exit_code != 0
    assert "unsatisfied dependencies" in result.output
    assert "evidence" in result.output
    assert "not installed" in result.output
    assert not caps.is_installed(kit_target, "consumer")


def test_cli_install_refuses_when_dependency_out_of_range(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """Install refuses with hint when a declared dependency is installed but out of range."""
    _install_capability_with_manifest(kit_target, kit_source, "evidence", version="0.1.0")
    _stage_capability_in_source(
        kit_source,
        "consumer",
        requires_capabilities=[{"name": "evidence", "version": ">=0.2.0,<2.0.0"}],
    )
    from project_kit import cli as cli_mod

    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)
    runner = CliRunner()
    result = runner.invoke(main, ["capabilities", "install", "consumer"])
    assert result.exit_code != 0
    assert "unsatisfied dependencies" in result.output
    assert "evidence" in result.output
    assert "0.1.0" in result.output
    assert not caps.is_installed(kit_target, "consumer")


def test_cli_install_succeeds_when_dependency_in_range(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """Install succeeds when the declared dependency is installed and in range."""
    _install_capability_with_manifest(kit_target, kit_source, "evidence", version="0.3.0")
    _stage_capability_in_source(
        kit_source,
        "consumer",
        requires_capabilities=[{"name": "evidence", "version": ">=0.2.0,<1.0.0"}],
    )
    from project_kit import cli as cli_mod

    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)
    runner = CliRunner()
    result = runner.invoke(main, ["capabilities", "install", "consumer"])
    assert result.exit_code == 0, result.output
    assert "Installed capability 'consumer'" in result.output
    assert caps.is_installed(kit_target, "consumer")


def test_cli_install_with_no_deps_unaffected(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """A capability with no requires_capabilities installs normally (no regression)."""
    _stage_capability_in_source(kit_source, "standalone")
    from project_kit import cli as cli_mod

    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)
    runner = CliRunner()
    result = runner.invoke(main, ["capabilities", "install", "standalone"])
    assert result.exit_code == 0, result.output
    assert caps.is_installed(kit_target, "standalone")


# --- install pre-flight: rule-set names (COR-051 point 3) ---


def _rule_set(path: Path, name: str) -> None:
    """A rule-set file at `path` declaring the set `name`."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        f"---\nrule-set: {name}\nversion: 1.0.0\nrules: {{}}\n---\n\n# {name}\n",
        encoding="utf-8",
    )


@pytest.mark.parametrize("flags", [(), ("--dry-run",)])
def test_cli_install_refuses_a_rule_set_name_a_project_set_declares(
    kit_target: Path, kit_source: Path, monkeypatch, flags: tuple[str, ...]
) -> None:
    """The capability's SAN takes the name the project's own set declares: install
    refuses before anything is written, naming the set and both files. A set of
    the capability's with a free name is not named."""
    cap_dir = _stage_capability_in_source(kit_source, "analysis", with_skills=("analyse",))
    _rule_set(cap_dir / "rule-sets" / "san.md", "SAN")
    _rule_set(cap_dir / "rule-sets" / "free.md", "FREE")
    _rule_set(kit_target / "docs" / "rule-sets" / "ours.md", "SAN")
    manifest = (kit_target / ".pkit" / "manifest.yaml").read_text(encoding="utf-8")
    from project_kit import cli as cli_mod

    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)
    result = CliRunner().invoke(main, ["capabilities", "install", "analysis", *flags])
    assert result.exit_code != 0
    assert "ships 1 rule set(s) whose name a project rule set already declares" in result.output
    assert (
        "- SAN: the capability's rule-sets/san.md, and the project's docs/rule-sets/ours.md"
        in result.output
    )
    assert "FREE" not in result.output
    assert "Nothing was installed." in result.output
    assert not caps.is_installed(kit_target, "analysis")
    assert not (kit_target / ".pkit" / "capabilities" / "analysis").exists()
    assert (kit_target / ".pkit" / "manifest.yaml").read_text(encoding="utf-8") == manifest


def test_cli_install_counts_the_capabilitys_sets_and_names_each_project_file(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """Two project sets already share the name the capability's one set takes: the
    refusal counts one shipped set, and names both of the project's files."""
    cap_dir = _stage_capability_in_source(kit_source, "analysis")
    _rule_set(cap_dir / "rule-sets" / "san.md", "SAN")
    _rule_set(kit_target / "docs" / "rule-sets" / "ours.md", "SAN")
    _rule_set(kit_target / "docs" / "rule-sets" / "theirs.md", "SAN")
    from project_kit import cli as cli_mod

    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)
    result = CliRunner().invoke(main, ["capabilities", "install", "analysis"])
    assert result.exit_code != 0
    assert "ships 1 rule set(s) whose name a project rule set already declares" in result.output
    for project_file in ("docs/rule-sets/ours.md", "docs/rule-sets/theirs.md"):
        assert f"- SAN: the capability's rule-sets/san.md, and the project's {project_file}" in (
            result.output
        )
    assert not caps.is_installed(kit_target, "analysis")


def test_cli_install_takes_a_rule_set_whose_name_no_project_set_declares(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    cap_dir = _stage_capability_in_source(kit_source, "analysis")
    _rule_set(cap_dir / "rule-sets" / "san.md", "SAN")
    _rule_set(kit_target / "docs" / "rule-sets" / "ours.md", "ANA")
    from project_kit import cli as cli_mod

    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)
    result = CliRunner().invoke(main, ["capabilities", "install", "analysis"])
    assert result.exit_code == 0, result.output
    assert "Installed capability 'analysis'" in result.output
    assert caps.is_installed(kit_target, "analysis")
    assert (kit_target / ".pkit" / "capabilities" / "analysis" / "rule-sets" / "san.md").is_file()


def test_project_set_names_taken_compares_only_the_projects_own_sets(
    kit_target: Path, kit_source: Path
) -> None:
    """A method set of the same name is another component's, not the project's to
    rename; the signpost and a file declaring no name are never compared."""
    from project_kit import rule_sets

    cap_dir = _stage_capability_in_source(kit_source, "analysis")
    _rule_set(cap_dir / "rule-sets" / "san.md", "SAN")
    _rule_set(cap_dir / "rule-sets" / "deep" / "ana.md", "ANA")
    _rule_set(cap_dir / "rule-sets" / "README.md", "BASE")
    (cap_dir / "rule-sets" / "nameless.md").write_text("# No front matter\n", encoding="utf-8")
    _rule_set(kit_target / ".pkit" / "rule-sets" / "base.md", "BASE")
    _rule_set(kit_target / ".pkit" / "rule-sets" / "san.md", "SAN")
    _rule_set(kit_target / "docs" / "rule-sets" / "ana.md", "ANA")
    owners = {s.path: s.component for s in rule_sets.discover_rule_sets(kit_target).rule_sets}
    assert owners[".pkit/rule-sets/san.md"] == "backbone"
    assert rule_sets.project_set_names_taken(kit_target, "analysis", cap_dir) == (
        rule_sets.SetNameTaken("ANA", "rule-sets/deep/ana.md", "docs/rule-sets/ana.md"),
    )


def test_project_set_names_taken_passes_over_the_components_own_file(kit_target: Path) -> None:
    """A project place reaching into the subtree that is the component's source reads
    the component's own set as a project set: one file, no clash."""
    from project_kit import rule_sets
    from project_kit.project_config import project_config_path

    cap_dir = kit_target / "lab" / "analysis"
    _rule_set(cap_dir / "rule-sets" / "san.md", "SAN")
    config = project_config_path(kit_target)
    config.parent.mkdir(parents=True, exist_ok=True)
    config.write_text("friction:\n  places: [lab/analysis/rule-sets]\n", encoding="utf-8")
    assert [s.path for s in own(rule_sets.discover_rule_sets(kit_target).rule_sets)] == [
        "lab/analysis/rule-sets/san.md"
    ]
    assert rule_sets.project_set_names_taken(kit_target, "analysis", cap_dir) == ()


# --- find_declared_dependents ---


def test_find_declared_dependents_empty_when_none(kit_target: Path, kit_source: Path) -> None:
    """No installed capability declares the target → empty list."""
    _install_capability_with_manifest(kit_target, kit_source, "evidence")
    result = caps.find_declared_dependents(kit_target, "evidence")
    assert result == []


def test_find_declared_dependents_finds_dependent(kit_target: Path, kit_source: Path) -> None:
    """A capability that declares the target in requires_capabilities is found."""
    _install_capability_with_manifest(kit_target, kit_source, "evidence", version="0.3.0")
    _install_capability_with_manifest(
        kit_target,
        kit_source,
        "consumer",
        requires_capabilities=[{"name": "evidence", "version": ">=0.2.0,<1.0.0"}],
    )
    result = caps.find_declared_dependents(kit_target, "evidence")
    assert result == ["consumer"]


def test_find_declared_dependents_excludes_unrelated(kit_target: Path, kit_source: Path) -> None:
    """Capabilities not declaring the target are not included."""
    _install_capability_with_manifest(kit_target, kit_source, "evidence")
    _install_capability_with_manifest(kit_target, kit_source, "other")
    result = caps.find_declared_dependents(kit_target, "evidence")
    assert result == []


# --- uninstall declared-dependent refusal (COR-030) ---


def test_cli_uninstall_refuses_when_declared_dependent(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """Uninstall refuses when another installed capability declares a dependency."""
    _install_capability_with_manifest(kit_target, kit_source, "evidence", version="0.3.0")
    _install_capability_with_manifest(
        kit_target,
        kit_source,
        "consumer",
        requires_capabilities=[{"name": "evidence", "version": ">=0.2.0,<1.0.0"}],
    )
    from project_kit import cli as cli_mod

    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)
    runner = CliRunner()
    result = runner.invoke(main, ["capabilities", "uninstall", "evidence"])
    assert result.exit_code != 0
    assert "Refusing" in result.output
    assert "consumer" in result.output
    assert caps.is_installed(kit_target, "evidence")


def test_cli_uninstall_force_overrides_declared_dependent(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """--force proceeds despite a declared dependent."""
    _install_capability_with_manifest(kit_target, kit_source, "evidence", version="0.3.0")
    _install_capability_with_manifest(
        kit_target,
        kit_source,
        "consumer",
        requires_capabilities=[{"name": "evidence", "version": ">=0.2.0,<1.0.0"}],
    )
    from project_kit import cli as cli_mod

    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)
    runner = CliRunner()
    result = runner.invoke(main, ["capabilities", "uninstall", "evidence", "--force"])
    assert result.exit_code == 0, result.output
    assert "Removed capability 'evidence'" in result.output
    assert not caps.is_installed(kit_target, "evidence")


# --- upgrade_capability_cmd direction-split (COR-030) ---


def test_cli_upgrade_refuses_when_dependent_version_requires_absent_dep(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """Upgrading a dependent capability refuses when its new source version
    requires a dependency that is absent."""
    # Install consumer v0.1.0 with no deps (no requires_capabilities).
    _install_capability_with_manifest(kit_target, kit_source, "consumer", version="0.1.0")

    # Source bumps consumer to v0.2.0 and now requires evidence.
    _stage_capability_in_source(
        kit_source,
        "consumer",
        version="0.2.0",
        requires_capabilities=[{"name": "evidence", "version": ">=0.1.0,<2.0.0"}],
    )
    from project_kit import cli as cli_mod

    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)
    runner = CliRunner()
    result = runner.invoke(main, ["capabilities", "upgrade", "consumer"])
    assert result.exit_code != 0
    assert "unsatisfied dependencies" in result.output
    assert "evidence" in result.output
    assert "not installed" in result.output


def test_cli_upgrade_refuses_when_dependent_version_requires_out_of_range_dep(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """Upgrading a dependent capability refuses when its new source version
    requires a dependency installed at an out-of-range version."""
    _install_capability_with_manifest(kit_target, kit_source, "evidence", version="0.1.0")
    _install_capability_with_manifest(kit_target, kit_source, "consumer", version="0.1.0")

    # Source bumps consumer to v0.2.0 requiring evidence >=0.2.0.
    _stage_capability_in_source(
        kit_source,
        "consumer",
        version="0.2.0",
        requires_capabilities=[{"name": "evidence", "version": ">=0.2.0,<2.0.0"}],
    )
    from project_kit import cli as cli_mod

    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)
    runner = CliRunner()
    result = runner.invoke(main, ["capabilities", "upgrade", "consumer"])
    assert result.exit_code != 0
    assert "unsatisfied dependencies" in result.output
    assert "evidence" in result.output


def test_cli_upgrade_dependency_warns_and_requires_force_when_dependent_would_desync(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """Upgrading a *dependency* capability warns when an installed *dependent*'s
    range would be violated — requires --force to proceed (not a hard block)."""
    # evidence v0.3.0 installed; consumer installed and declares evidence >=0.2.0,<0.4.0.
    _install_capability_with_manifest(kit_target, kit_source, "evidence", version="0.3.0")
    _install_capability_with_manifest(
        kit_target,
        kit_source,
        "consumer",
        requires_capabilities=[{"name": "evidence", "version": ">=0.2.0,<0.4.0"}],
    )
    # Source bumps evidence to v0.5.0 — now outside consumer's range.
    _stage_capability_in_source(kit_source, "evidence", version="0.5.0")
    from project_kit import cli as cli_mod

    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)
    runner = CliRunner()
    # Without --force: refuses.
    result = runner.invoke(main, ["capabilities", "upgrade", "evidence"])
    assert result.exit_code != 0
    assert (
        "desync" in result.output.lower()
        or "desynced" in result.output.lower()
        or "desync" in result.output
    )
    assert "consumer" in result.output
    assert "--force" in result.output

    # With --force: proceeds with warning.
    result_forced = runner.invoke(main, ["capabilities", "upgrade", "evidence", "--force"])
    assert result_forced.exit_code == 0, result_forced.output
    assert "Warning" in result_forced.output
    assert "consumer" in result_forced.output
    # Evidence should now be at v0.5.0.
    installed_ver = caps.get_installed_capability_version(kit_target, "evidence")
    assert installed_ver == "0.5.0"


def test_cli_upgrade_dependency_no_desync_proceeds_cleanly(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """Upgrading a dependency to a version still within all dependents' ranges
    is clean — no warning, no --force needed."""
    _install_capability_with_manifest(kit_target, kit_source, "evidence", version="0.3.0")
    _install_capability_with_manifest(
        kit_target,
        kit_source,
        "consumer",
        requires_capabilities=[{"name": "evidence", "version": ">=0.2.0,<1.0.0"}],
    )
    # Source bumps evidence to v0.5.0 — still inside consumer's range.
    _stage_capability_in_source(kit_source, "evidence", version="0.5.0")
    from project_kit import cli as cli_mod

    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)
    runner = CliRunner()
    result = runner.invoke(main, ["capabilities", "upgrade", "evidence"])
    assert result.exit_code == 0, result.output
    assert "Warning" not in result.output
    installed_ver = caps.get_installed_capability_version(kit_target, "evidence")
    assert installed_ver == "0.5.0"


# --- optional dependencies (COR-030) ---


OPTIONAL_EVIDENCE = {"name": "evidence", "version": ">=0.2.0,<0.4.0", "optional": True}
REQUIRED_EVIDENCE = {"name": "evidence", "version": ">=0.2.0,<0.4.0"}


def _cli(kit_source: Path, monkeypatch, *args: str):
    from project_kit import cli as cli_mod

    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)
    return CliRunner().invoke(main, ["capabilities", *args])


def test_read_package_yaml_parses_the_optional_mark(kit_source: Path) -> None:
    """`optional: true` marks an entry optional; any other value leaves it required."""
    cap_dir = _stage_capability_in_source(kit_source, "consumer")
    package = cap_dir / "package.yaml"
    package.write_text(
        package.read_text(encoding="utf-8")
        + "requires_capabilities:\n"
        + '  - {name: evidence, version: ">=0.1.0", optional: true}\n'
        + '  - {name: living-docs, version: ">=0.1.0", optional: "yes"}\n'
        + '  - {name: software-analysis, version: ">=0.1.0"}\n',
        encoding="utf-8",
    )
    source = caps.find_capability_in_source(kit_source, "consumer")
    assert source is not None
    assert [(d.name, d.optional) for d in source.package.requires_capabilities] == [
        ("evidence", True),
        ("living-docs", False),
        ("software-analysis", False),
    ]


def test_package_as_mapping_keeps_the_optional_mark() -> None:
    """The rendered mapping a hand-built source is validated from keeps the mark."""
    package = caps.CapabilityPackage(
        name="consumer",
        version="0.1.0",
        description="d",
        requires_backbone=">=0.1.0",
        requires_capabilities=(
            caps.CapabilityDependency("evidence", ">=0.1.0", optional=True),
            caps.CapabilityDependency("living-docs", ">=0.1.0"),
        ),
    )
    assert caps._package_as_mapping(package)["requires_capabilities"] == [
        {"name": "evidence", "version": ">=0.1.0", "optional": True},
        {"name": "living-docs", "version": ">=0.1.0"},
    ]


def test_check_deps_passes_an_absent_optional_dependency(kit_target: Path) -> None:
    deps = (caps.CapabilityDependency("evidence", ">=0.1.0,<2.0.0", optional=True),)
    assert caps.check_capability_dependencies(kit_target, deps) == []


def test_check_deps_refuses_an_installed_optional_dependency_out_of_range(
    kit_target: Path, kit_source: Path
) -> None:
    _install_capability_with_manifest(kit_target, kit_source, "evidence", version="0.1.0")
    deps = (caps.CapabilityDependency("evidence", ">=0.2.0,<2.0.0", optional=True),)
    conflicts = caps.check_capability_dependencies(kit_target, deps)
    assert [(c.dep_name, c.reason, c.installed_version) for c in conflicts] == [
        ("evidence", "out-of-range", "0.1.0")
    ]


def test_cli_install_passes_an_absent_optional_dependency(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    _stage_capability_in_source(kit_source, "consumer", requires_capabilities=[OPTIONAL_EVIDENCE])
    result = _cli(kit_source, monkeypatch, "install", "consumer")
    assert result.exit_code == 0, result.output
    assert caps.is_installed(kit_target, "consumer")


def test_cli_install_refuses_an_installed_optional_dependency_out_of_range(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    _install_capability_with_manifest(kit_target, kit_source, "evidence", version="0.5.0")
    _stage_capability_in_source(kit_source, "consumer", requires_capabilities=[OPTIONAL_EVIDENCE])
    result = _cli(kit_source, monkeypatch, "install", "consumer")
    assert result.exit_code != 0
    assert "unsatisfied dependencies" in result.output
    assert "required but v0.5.0 is installed" in result.output
    assert not caps.is_installed(kit_target, "consumer")


@pytest.mark.parametrize(
    "entry", [OPTIONAL_EVIDENCE, REQUIRED_EVIDENCE], ids=["optional", "required"]
)
def test_cli_install_of_a_dependency_outside_a_dependents_range_needs_force(
    kit_target: Path, kit_source: Path, monkeypatch, entry: dict[str, Any]
) -> None:
    """Installing a capability outside a range an installed capability declares for it
    warns, naming the dependent and its range, and refuses unless --force (COR-030).
    A required dependency reaches this state after a forced uninstall."""
    _install_capability_with_manifest(
        kit_target, kit_source, "consumer", requires_capabilities=[entry]
    )
    _stage_capability_in_source(kit_source, "evidence", version="0.5.0")

    refused = _cli(kit_source, monkeypatch, "install", "evidence")
    assert refused.exit_code != 0
    assert "Warning: installing 'evidence' v0.5.0 would desync 1 installed dependent(s)" in (
        refused.output
    )
    assert "'consumer' declares 'evidence' >=0.2.0,<0.4.0 (v0.5.0 is outside this range)" in (
        refused.output
    )
    assert "refusing to install: v0.5.0 would desync installed dependents" in refused.output
    assert "--force" in refused.output
    assert not caps.is_installed(kit_target, "evidence")

    forced = _cli(kit_source, monkeypatch, "install", "evidence", "--force")
    assert forced.exit_code == 0, forced.output
    assert "Warning (--force): installing 'evidence' v0.5.0 desyncs 1 dependent(s)" in (
        forced.output
    )
    assert "'consumer' declares 'evidence' >=0.2.0,<0.4.0" in forced.output
    assert caps.get_installed_capability_version(kit_target, "evidence") == "0.5.0"


def test_cli_install_plan_shows_a_range_an_installed_capability_declares_on_it(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """The plan runs before the gate and shows the desync among the findings it adds."""
    _install_capability_with_manifest(
        kit_target, kit_source, "consumer", requires_capabilities=[OPTIONAL_EVIDENCE]
    )
    _stage_capability_in_source(kit_source, "evidence", version="0.5.0")
    result = _cli(kit_source, monkeypatch, "install", "evidence", "--plan")
    assert result.exit_code == 0, result.output
    assert "requires capability 'evidence' >=0.2.0,<0.4.0 but 0.5.0 is installed" in (result.output)


def test_cli_install_of_a_dependency_inside_its_dependents_range_is_clean(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    _install_capability_with_manifest(
        kit_target, kit_source, "consumer", requires_capabilities=[OPTIONAL_EVIDENCE]
    )
    _stage_capability_in_source(kit_source, "evidence", version="0.3.0")
    result = _cli(kit_source, monkeypatch, "install", "evidence")
    assert result.exit_code == 0, result.output
    assert "Warning" not in result.output
    assert caps.is_installed(kit_target, "evidence")


def test_find_declared_dependents_includes_an_optional_dependent(
    kit_target: Path, kit_source: Path
) -> None:
    """The upgrade and install gates read every declaring capability, optional ones too;
    only the uninstall gate filters them out, at its call site."""
    _install_capability_with_manifest(kit_target, kit_source, "evidence", version="0.3.0")
    _install_capability_with_manifest(
        kit_target, kit_source, "consumer", requires_capabilities=[OPTIONAL_EVIDENCE]
    )
    assert caps.find_declared_dependents(kit_target, "evidence") == ["consumer"]
    entries = caps.declared_dependencies(kit_target, "consumer", "evidence")
    assert [(e.version, e.optional) for e in entries] == [(">=0.2.0,<0.4.0", True)]


def test_cli_uninstall_reads_a_name_listed_twice_strictly(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """A dependent listing the target once optional and once without the mark
    declares it required: the stricter reading blocks the uninstall."""
    _install_capability_with_manifest(kit_target, kit_source, "evidence", version="0.3.0")
    _install_capability_with_manifest(
        kit_target,
        kit_source,
        "consumer",
        requires_capabilities=[OPTIONAL_EVIDENCE, REQUIRED_EVIDENCE],
    )
    result = _cli(kit_source, monkeypatch, "uninstall", "evidence")
    assert result.exit_code != 0
    assert "- consumer" in result.output
    assert caps.is_installed(kit_target, "evidence")


def test_cli_uninstall_is_not_blocked_by_an_optional_dependent(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """An optional dependency never blocks uninstalling its target (COR-030)."""
    _install_capability_with_manifest(kit_target, kit_source, "evidence", version="0.3.0")
    _install_capability_with_manifest(
        kit_target, kit_source, "consumer", requires_capabilities=[OPTIONAL_EVIDENCE]
    )
    result = _cli(kit_source, monkeypatch, "uninstall", "evidence")
    assert result.exit_code == 0, result.output
    assert "Removed capability 'evidence'" in result.output
    assert not caps.is_installed(kit_target, "evidence")
    assert caps.is_installed(kit_target, "consumer")


def test_cli_uninstall_names_only_the_required_dependents(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    _install_capability_with_manifest(kit_target, kit_source, "evidence", version="0.3.0")
    _install_capability_with_manifest(
        kit_target, kit_source, "consumer", requires_capabilities=[OPTIONAL_EVIDENCE]
    )
    _install_capability_with_manifest(
        kit_target, kit_source, "needs-it", requires_capabilities=[REQUIRED_EVIDENCE]
    )
    result = _cli(kit_source, monkeypatch, "uninstall", "evidence")
    assert result.exit_code != 0
    assert "1 installed capability(ies) declare a required dependency on it" in result.output
    assert "- needs-it" in result.output
    assert "- consumer" not in result.output
    assert caps.is_installed(kit_target, "evidence")


def test_cli_upgrade_dependent_passes_an_absent_optional_dependency(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    _install_capability_with_manifest(kit_target, kit_source, "consumer", version="0.1.0")
    _stage_capability_in_source(
        kit_source, "consumer", version="0.2.0", requires_capabilities=[OPTIONAL_EVIDENCE]
    )
    result = _cli(kit_source, monkeypatch, "upgrade", "consumer")
    assert result.exit_code == 0, result.output
    assert caps.get_installed_capability_version(kit_target, "consumer") == "0.2.0"


def test_cli_upgrade_dependent_refuses_an_installed_optional_dependency_out_of_range(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    _install_capability_with_manifest(kit_target, kit_source, "evidence", version="0.1.0")
    _install_capability_with_manifest(kit_target, kit_source, "consumer", version="0.1.0")
    _stage_capability_in_source(
        kit_source, "consumer", version="0.2.0", requires_capabilities=[OPTIONAL_EVIDENCE]
    )
    result = _cli(kit_source, monkeypatch, "upgrade", "consumer")
    assert result.exit_code != 0
    assert "unsatisfied dependencies" in result.output


def test_cli_upgrade_dependency_past_an_optional_dependents_range_needs_force(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    _install_capability_with_manifest(kit_target, kit_source, "evidence", version="0.3.0")
    _install_capability_with_manifest(
        kit_target, kit_source, "consumer", requires_capabilities=[OPTIONAL_EVIDENCE]
    )
    _stage_capability_in_source(kit_source, "evidence", version="0.5.0")
    refused = _cli(kit_source, monkeypatch, "upgrade", "evidence")
    assert refused.exit_code != 0
    assert "refusing to upgrade: the new version would desync installed dependents" in (
        refused.output
    )
    assert "'consumer' declares 'evidence' >=0.2.0,<0.4.0" in refused.output
    forced = _cli(kit_source, monkeypatch, "upgrade", "evidence", "--force")
    assert forced.exit_code == 0, forced.output
    assert caps.get_installed_capability_version(kit_target, "evidence") == "0.5.0"


# --- detect_incubated_collisions (COR-031 register pre-flight) ---------


def test_detect_incubated_collisions_excludes_self(kit_target: Path) -> None:
    """The capability's own in-repo skills/agents are not collisions against itself."""
    _stage_capability_in_repo(
        kit_target, "homegrown", with_skills=("home-skill",), with_agents=("home-agent",)
    )
    source = caps.find_capability_in_repo(kit_target, "homegrown")
    assert source is not None
    raw = caps.detect_collisions(kit_target, source)
    assert any(c.artifact_name == "home-skill" for c in raw)
    filtered = caps.detect_incubated_collisions(kit_target, source)
    assert filtered == []


def test_detect_incubated_collisions_flags_other_installed(
    kit_target: Path, kit_source: Path
) -> None:
    """A genuine collision against *another* installed capability's artifact is surfaced."""
    _stage_capability_in_source(kit_source, "evidence", with_skills=("shared",))
    shipped = caps.find_capability_in_source(kit_source, "evidence")
    assert shipped is not None
    caps.install_capability(kit_target, shipped)

    _stage_capability_in_repo(kit_target, "homegrown", with_skills=("shared",))
    incubated = caps.find_capability_in_repo(kit_target, "homegrown")
    assert incubated is not None
    findings = caps.detect_incubated_collisions(kit_target, incubated)
    assert any(c.artifact_name == "shared" and c.artifact_kind == "skill" for c in findings)


def test_detect_incubated_collisions_is_order_independent(
    kit_target: Path, kit_source: Path
) -> None:
    """A collision against another installed capability is flagged regardless of
    filesystem iteration order (#225).

    Names are chosen so the incubated capability sorts *after* the other
    installed one (`zz-incubated` > `aa-other`): under the old last-writer-wins
    walk over an unsorted `iterdir()`, a sorted-iteration filesystem would let
    the incubated capability's own `shared` skill overwrite the map entry, and
    the post-hoc self-collision filter would then silently drop the finding.

    The order-independence is pinned by asserting the surfaced finding's
    `target_path` resolves under the *other* capability's tree — never the
    incubated one — so it cannot be mistaken for (and filtered as) a
    self-collision under any iteration order.
    """
    other_dir = kit_target / ".pkit" / "capabilities" / "aa-other"
    incubated_dir = kit_target / ".pkit" / "capabilities" / "zz-incubated"

    _stage_capability_in_source(kit_source, "aa-other", with_skills=("shared",))
    shipped = caps.find_capability_in_source(kit_source, "aa-other")
    assert shipped is not None
    caps.install_capability(kit_target, shipped)

    _stage_capability_in_repo(kit_target, "zz-incubated", with_skills=("shared",))
    incubated = caps.find_capability_in_repo(kit_target, "zz-incubated")
    assert incubated is not None

    findings = caps.detect_incubated_collisions(kit_target, incubated)
    shared = [c for c in findings if c.artifact_name == "shared" and c.artifact_kind == "skill"]
    assert len(shared) == 1, findings
    # The collision must point at the *other* capability's skill, not the
    # incubated one's own copy — otherwise it could be filtered as a self-
    # collision (which is exactly the #225 regression).
    shared[0].target_path.relative_to(other_dir)
    with pytest.raises(ValueError):
        shared[0].target_path.relative_to(incubated_dir)


# --- pkit capabilities register (COR-031 capstone) --------------------


def test_cli_register_records_origin_and_does_not_copy(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """The register verb registers the in-repo capability with incubated origin, no copy."""
    _stage_capability_in_repo(
        kit_target, "homegrown", with_skills=("home-skill",), with_agents=("home-agent",)
    )
    skill_path = kit_target / ".pkit" / "capabilities" / "homegrown" / "skills" / "home-skill.md"
    original = skill_path.read_text(encoding="utf-8")

    from project_kit import cli as cli_mod

    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)
    runner = CliRunner()
    result = runner.invoke(main, ["capabilities", "register", "homegrown"])
    assert result.exit_code == 0, result.output
    assert "Registered incubated capability 'homegrown'" in result.output

    assert caps.is_installed(kit_target, "homegrown")
    assert read_capability_origin(kit_target, "homegrown") == ORIGIN_INCUBATED_IN_REPO
    assert skill_path.read_text(encoding="utf-8") == original
    homegrown = kit_target / ".pkit" / "capabilities" / "homegrown"
    assert not (homegrown / "manifest.yaml").is_file()
    assert not (homegrown / "project" / "manifest.yaml").is_file()


def test_cli_register_runs_deploy_primitives(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """Register runs the same harness deploy primitives a kit-source install runs (COR-031 D1)."""
    _stage_capability_in_repo(kit_target, "homegrown", with_skills=("home-skill",))

    from project_kit import cli as cli_mod
    from project_kit import install as install_mod

    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)
    calls = {"deploy": 0}

    def _spy(_ctx: install_mod.InstallContext) -> None:
        calls["deploy"] += 1

    monkeypatch.setattr(install_mod, "run_installed_adapter_primitives", _spy)
    runner = CliRunner()
    result = runner.invoke(main, ["capabilities", "register", "homegrown"])
    assert result.exit_code == 0, result.output
    assert calls["deploy"] == 1


def test_cli_register_not_in_repo_errors(kit_target: Path, kit_source: Path, monkeypatch) -> None:
    """Register refuses a name that isn't authored in the adopter's repo."""
    from project_kit import cli as cli_mod

    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)
    runner = CliRunner()
    result = runner.invoke(main, ["capabilities", "register", "nonexistent"])
    assert result.exit_code != 0
    assert "no capability named 'nonexistent' is authored in this repo" in result.output


def test_cli_register_already_incubated_is_clean_noop(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """Registering an already-incubated capability is a clean, idempotent no-op."""
    _stage_capability_in_repo(kit_target, "homegrown")
    from project_kit import cli as cli_mod

    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)
    runner = CliRunner()
    assert runner.invoke(main, ["capabilities", "register", "homegrown"]).exit_code == 0
    result = runner.invoke(main, ["capabilities", "register", "homegrown"])
    assert result.exit_code == 0, result.output
    assert "already registered as incubated-in-repo; nothing to do" in result.output
    assert read_capability_origin(kit_target, "homegrown") == ORIGIN_INCUBATED_IN_REPO


def test_cli_register_refuses_on_unsatisfied_dependency(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """The COR-030 dependency pre-flight still runs for the in-repo register path."""
    _stage_capability_in_repo(
        kit_target,
        "homegrown",
        requires_capabilities=[{"name": "evidence", "version": ">=0.2.0,<1.0.0"}],
    )
    from project_kit import cli as cli_mod

    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)
    runner = CliRunner()
    result = runner.invoke(main, ["capabilities", "register", "homegrown"])
    assert result.exit_code != 0
    assert "unsatisfied dependencies" in result.output
    assert not caps.is_installed(kit_target, "homegrown")


def test_cli_register_of_a_dependency_outside_a_dependents_range_needs_force(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """Register is install's no-copy variant, so it gates the ranges installed
    capabilities declare for it the same way (COR-030, COR-031 D1)."""
    _install_capability_with_manifest(
        kit_target, kit_source, "consumer", requires_capabilities=[OPTIONAL_EVIDENCE]
    )
    _stage_capability_in_repo(kit_target, "evidence", version="0.5.0")

    refused = _cli(kit_source, monkeypatch, "register", "evidence")
    assert refused.exit_code != 0
    assert "Warning: registering 'evidence' v0.5.0 would desync 1 installed dependent(s)" in (
        refused.output
    )
    assert "'consumer' declares 'evidence' >=0.2.0,<0.4.0" in refused.output
    assert not caps.is_installed(kit_target, "evidence")

    forced = _cli(kit_source, monkeypatch, "register", "evidence", "--force")
    assert forced.exit_code == 0, forced.output
    assert "Warning (--force): registering 'evidence' v0.5.0" in forced.output
    assert caps.is_installed(kit_target, "evidence")


def test_cli_register_refuses_on_backbone_mismatch(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """Backbone-version satisfaction is enforced for the in-repo register path."""
    _stage_capability_in_repo(kit_target, "homegrown", requires_backbone=">=99.0.0,<100.0.0")
    from project_kit import cli as cli_mod

    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)
    runner = CliRunner()
    result = runner.invoke(main, ["capabilities", "register", "homegrown"])
    assert result.exit_code != 0
    assert "requires backbone" in result.output
    assert not caps.is_installed(kit_target, "homegrown")


def test_cli_register_refuses_on_collision_with_other_installed(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """A collision against another installed capability's artifact blocks register."""
    _stage_capability_in_source(kit_source, "evidence", with_skills=("shared",))
    from project_kit import cli as cli_mod

    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)
    runner = CliRunner()
    assert runner.invoke(main, ["capabilities", "install", "evidence"]).exit_code == 0

    _stage_capability_in_repo(kit_target, "homegrown", with_skills=("shared",))
    result = runner.invoke(main, ["capabilities", "register", "homegrown"])
    assert result.exit_code != 0
    assert "naming collision" in result.output
    assert not caps.is_installed(kit_target, "homegrown")


def test_cli_register_dry_run_writes_nothing(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    _stage_capability_in_repo(kit_target, "homegrown")
    from project_kit import cli as cli_mod

    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)
    runner = CliRunner()
    result = runner.invoke(main, ["capabilities", "register", "homegrown", "--dry-run"])
    assert result.exit_code == 0, result.output
    assert "Would register incubated capability 'homegrown'" in result.output
    assert not caps.is_installed(kit_target, "homegrown")


def test_cli_register_surfaces_kit_source_overlap(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """When a same-named capability also ships from kit source, register surfaces it (COR-031
    boundary)."""
    _stage_capability_in_source(kit_source, "homegrown")
    _stage_capability_in_repo(kit_target, "homegrown")
    from project_kit import cli as cli_mod

    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)
    runner = CliRunner()
    result = runner.invoke(main, ["capabilities", "register", "homegrown"])
    assert result.exit_code == 0, result.output
    assert "also ships from kit source" in result.output
    assert read_capability_origin(kit_target, "homegrown") == ORIGIN_INCUBATED_IN_REPO


def _manually_register_origin_unset(kit_target: Path, name: str) -> None:
    """Reproduce the old manual workaround: register in the backbone manifest
    with origin unset (defaults to kit-shipped, omitted from serialization).

    This is the state `register` must now adopt: the subtree is in place and
    the entry exists, but with no origin protecting it from sync (COR-031 D2).
    """
    caps._register_in_backbone_manifest(kit_target, name)


def test_cli_register_adopts_manually_registered_origin_unset(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """Register adopts an already-registered, origin-unset capability as incubated-in-repo."""
    _stage_capability_in_repo(
        kit_target, "homegrown", with_skills=("home-skill",), with_agents=("home-agent",)
    )
    _manually_register_origin_unset(kit_target, "homegrown")
    assert read_capability_origin(kit_target, "homegrown") == ORIGIN_KIT_SHIPPED

    skill_path = kit_target / ".pkit" / "capabilities" / "homegrown" / "skills" / "home-skill.md"
    skill_before = skill_path.read_text(encoding="utf-8")

    from project_kit import cli as cli_mod
    from project_kit import install as install_mod

    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)
    # The adopt path must not re-copy or re-deploy: spy on the deploy primitive.
    calls = {"deploy": 0}
    monkeypatch.setattr(
        install_mod,
        "run_installed_adapter_primitives",
        lambda _ctx: calls.__setitem__("deploy", calls["deploy"] + 1),
    )
    result = CliRunner().invoke(main, ["capabilities", "register", "homegrown"])
    assert result.exit_code == 0, result.output
    assert "Adopted 'homegrown'" in result.output
    assert "incubated-in-repo" in result.output
    assert "was kit-shipped" in result.output

    # Origin flipped on the existing entry; subtree untouched; no re-deploy.
    assert read_capability_origin(kit_target, "homegrown") == ORIGIN_INCUBATED_IN_REPO
    assert skill_path.read_text(encoding="utf-8") == skill_before
    assert calls["deploy"] == 0


def test_cli_register_adopt_dry_run_writes_nothing(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """`--dry-run` on the adopt path reports the change but leaves origin unset."""
    _stage_capability_in_repo(kit_target, "homegrown")
    _manually_register_origin_unset(kit_target, "homegrown")

    from project_kit import cli as cli_mod

    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)
    result = CliRunner().invoke(main, ["capabilities", "register", "homegrown", "--dry-run"])
    assert result.exit_code == 0, result.output
    assert "Would adopt 'homegrown'" in result.output
    # Nothing written: origin still reads as the kit-shipped default.
    assert read_capability_origin(kit_target, "homegrown") == ORIGIN_KIT_SHIPPED


def test_cli_register_adopt_then_sync_skips_incubated(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """After adoption the sync incubated-skip path applies (origin reads incubated)."""
    from project_kit import cli as cli_mod
    from project_kit import install as install_mod
    from project_kit import sync as sync_mod

    _stage_capability_in_repo(kit_target, "homegrown", with_skills=("home-skill",))
    _manually_register_origin_unset(kit_target, "homegrown")

    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)
    assert CliRunner().invoke(main, ["capabilities", "register", "homegrown"]).exit_code == 0
    assert read_capability_origin(kit_target, "homegrown") == ORIGIN_INCUBATED_IN_REPO

    skill_path = kit_target / ".pkit" / "capabilities" / "homegrown" / "skills" / "home-skill.md"
    skill_before = skill_path.read_text(encoding="utf-8")

    monkeypatch.setattr(install_mod, "find_source_kit", lambda: kit_source)
    sync_mod.run_sync(kit_target)

    assert read_capability_origin(kit_target, "homegrown") == ORIGIN_INCUBATED_IN_REPO
    assert skill_path.read_text(encoding="utf-8") == skill_before


def test_cli_list_shows_incubated_origin(kit_target: Path, kit_source: Path, monkeypatch) -> None:
    """`capabilities list` surfaces a registered incubated capability and its origin."""
    _stage_capability_in_repo(kit_target, "homegrown")
    from project_kit import cli as cli_mod

    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)
    runner = CliRunner()
    assert runner.invoke(main, ["capabilities", "register", "homegrown"]).exit_code == 0

    result = runner.invoke(main, ["capabilities", "list"])
    assert result.exit_code == 0, result.output
    assert "homegrown" in result.output
    assert "incubated" in result.output


def test_cli_list_marks_each_installed_capability_by_its_origin(
    kit_target: Path, kit_source: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """`capabilities list` marks an installed capability as `pkit status` does, and names
    a kit-shipped one: one pulled from another repository is `externally-sourced`, never
    `kit-shipped` (COR-041). One only available has no origin."""
    _stage_capability_in_source(kit_source, "offered")
    for name, origin in (
        ("fetched", ORIGIN_EXTERNALLY_SOURCED),
        ("mine", ORIGIN_INCUBATED_IN_REPO),
        ("shipped", ORIGIN_KIT_SHIPPED),
    ):
        caps._register_in_backbone_manifest(kit_target, name, origin=origin)
    from project_kit import cli as cli_mod

    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)
    result = CliRunner().invoke(main, ["capabilities", "list"])
    assert result.exit_code == 0, result.output
    rows = [line.split() for line in result.output.splitlines()]
    assert ["fetched", "installed", "externally-sourced"] in rows
    assert ["mine", "installed", "incubated"] in rows
    assert ["shipped", "installed", "kit-shipped"] in rows
    assert ["offered"] in rows


def test_register_then_sync_leaves_incubated_capability_untouched(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """End-to-end: register an in-repo capability, then sync must not touch it (COR-031 D1)."""
    from project_kit import cli as cli_mod
    from project_kit import install as install_mod
    from project_kit import sync as sync_mod

    _stage_capability_in_repo(
        kit_target, "homegrown", with_skills=("home-skill",), with_agents=("home-agent",)
    )
    cap_dir = kit_target / ".pkit" / "capabilities" / "homegrown"
    skill_path = cap_dir / "skills" / "home-skill.md"
    agent_path = cap_dir / "agents" / "home-agent.md"
    skill_before = skill_path.read_text(encoding="utf-8")
    agent_before = agent_path.read_text(encoding="utf-8")

    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)
    runner = CliRunner()
    assert runner.invoke(main, ["capabilities", "register", "homegrown"]).exit_code == 0
    assert caps.is_installed(kit_target, "homegrown")
    assert read_capability_origin(kit_target, "homegrown") == ORIGIN_INCUBATED_IN_REPO
    assert skill_path.is_file() and agent_path.is_file()

    # Run a real sync against the empty kit_source: propagation is a no-op
    # and the manifest walk must skip source-reconciliation for the
    # incubated entry rather than refresh or orphan-warn it.
    monkeypatch.setattr(install_mod, "find_source_kit", lambda: kit_source)
    sync_mod.run_sync(kit_target)

    assert caps.is_installed(kit_target, "homegrown")
    assert read_capability_origin(kit_target, "homegrown") == ORIGIN_INCUBATED_IN_REPO
    assert skill_path.read_text(encoding="utf-8") == skill_before
    assert agent_path.read_text(encoding="utf-8") == agent_before


# --- origin-aware uninstall (COR-031 D4) ------------------------------


def _register_incubated_via_cli(
    kit_target: Path, kit_source: Path, monkeypatch, name: str, **stage_kwargs
) -> Path:
    """Stage + register an incubated capability through the CLI; return its dir."""
    from project_kit import cli as cli_mod

    _stage_capability_in_repo(kit_target, name, **stage_kwargs)
    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)
    result = CliRunner().invoke(main, ["capabilities", "register", name])
    assert result.exit_code == 0, result.output
    return kit_target / ".pkit" / "capabilities" / name


def test_uninstall_incubated_keeps_subtree_and_drops_registry(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """Uninstalling an incubated capability unregisters in place; the authored subtree stays."""
    cap_dir = _register_incubated_via_cli(
        kit_target,
        kit_source,
        monkeypatch,
        "homegrown",
        with_skills=("home-skill",),
    )
    skill_before = (cap_dir / "skills" / "home-skill.md").read_text(encoding="utf-8")

    outcome = caps.uninstall_capability(kit_target, "homegrown")

    assert outcome.origin == ORIGIN_INCUBATED_IN_REPO
    assert outcome.files_deleted is False
    # Registry entry gone, but the adopter's authored files remain intact.
    assert not caps.is_installed(kit_target, "homegrown")
    assert cap_dir.is_dir()
    assert (cap_dir / "skills" / "home-skill.md").read_text(encoding="utf-8") == skill_before


# The real adapter-script runner, taken before any fixture replaces it: the
# adopter-repo fixture stubs every adapter script out, and the undeploy tests
# below run the real one.
_RUN_ADAPTER_PRIMITIVE = install_mod._run_adapter_primitive

_UNDEPLOY = install_mod.ADAPTER_UNDEPLOY_PRIMITIVE


def _record_adapter_scripts(monkeypatch) -> list[tuple[str, str, tuple[str, ...]]]:
    """Record each adapter script the lifecycle runs, as (adapter, script, arguments)."""
    calls: list[tuple[str, str, tuple[str, ...]]] = []

    def _record(script: Path, _ctx: install_mod.InstallContext, *args: str) -> None:
        calls.append((script.parent.name, script.name, args))

    monkeypatch.setattr(install_mod, "_run_adapter_primitive", _record)
    return calls


def _add_adapter(root: Path, name: str, *, undeploy: str | None) -> Path:
    """Install a further adapter; with `undeploy`, it ships that script as its undeploy one."""
    adapter = root / ".pkit" / "adapters" / name
    adapter.mkdir(parents=True)
    (adapter / "README.md").write_text(f"# {name}\n", encoding="utf-8")
    if undeploy is not None:
        script = adapter / _UNDEPLOY
        script.write_text(undeploy, encoding="utf-8")
        script.chmod(0o755)
    return adapter


def test_uninstall_incubated_undeploys_through_the_adapter_primitive(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """Unregister-in-place runs the claude-code adapter's own undeploy primitive: the
    capability's deployed skill goes though its files stay. Its deployed agent and an
    adopter's agent stay: the agents deploy the caller runs next removes the
    capability's copy (ADR-087 point 4)."""
    cap_dir = _register_incubated_via_cli(
        kit_target,
        kit_source,
        monkeypatch,
        "homegrown",
        with_skills=("home-skill",),
        with_agents=("home-agent",),
    )
    monkeypatch.setattr(install_mod, "_run_adapter_primitive", _RUN_ADAPTER_PRIMITIVE)

    # As the claude-code deploy primitives leave them: a relative SKILL.md link
    # into the capability, and a resolved agent copy carrying deploy-agents.sh's marker.
    adapter = kit_target / ".pkit" / "adapters" / "claude-code"
    marker = next(
        line.removeprefix('MARKER="').removesuffix('"')
        for line in (adapter / "deploy-agents.sh").read_text(encoding="utf-8").splitlines()
        if line.startswith('MARKER="')
    )
    deployed_skill = kit_target / ".claude" / "skills" / "home-skill"
    deployed_skill.mkdir(parents=True)
    (deployed_skill / "SKILL.md").symlink_to(
        "../../../.pkit/capabilities/homegrown/skills/home-skill.md"
    )
    agents = kit_target / ".claude" / "agents"
    agents.mkdir(parents=True, exist_ok=True)
    deployed_agent = agents / "home-agent.md"
    deployed_agent.write_text(f"---\n{marker}\nname: home-agent\n---\n", encoding="utf-8")
    adopters_agent = agents / "mine.md"
    adopters_agent.write_text("---\nname: mine\n---\n", encoding="utf-8")

    outcome = caps.uninstall_capability(kit_target, "homegrown")

    assert outcome.adapters_without_undeploy == ()
    assert not deployed_skill.exists()
    assert deployed_agent.is_file()
    assert adopters_agent.is_file()
    assert cap_dir.is_dir()
    assert (cap_dir / "skills" / "home-skill.md").is_file()
    assert (cap_dir / "agents" / "home-agent.md").is_file()
    assert not caps.is_installed(kit_target, "homegrown")


def test_uninstall_in_place_runs_each_adapters_undeploy_primitive(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """Every installed adapter's undeploy primitive runs, found as the deploy primitives
    are found, and each is told the capability's name and nothing else."""
    _register_incubated_via_cli(kit_target, kit_source, monkeypatch, "homegrown")
    _add_adapter(kit_target, "second-harness", undeploy="#!/bin/sh\nexit 0\n")
    calls = _record_adapter_scripts(monkeypatch)

    outcome = caps.uninstall_capability(kit_target, "homegrown")

    assert calls == [
        ("claude-code", _UNDEPLOY, ("homegrown",)),
        ("second-harness", _UNDEPLOY, ("homegrown",)),
    ]
    assert outcome.adapters_without_undeploy == ()


def test_uninstall_in_place_reports_an_adapter_without_undeploy_primitive(
    kit_target: Path, kit_source: Path, monkeypatch, capsys
) -> None:
    """An adapter that ships no undeploy primitive is named, not skipped silently; the
    adapters that ship one still run."""
    _register_incubated_via_cli(kit_target, kit_source, monkeypatch, "homegrown")
    _add_adapter(kit_target, "bare-harness", undeploy=None)
    calls = _record_adapter_scripts(monkeypatch)
    capsys.readouterr()

    outcome = caps.uninstall_capability(kit_target, "homegrown")

    assert outcome.adapters_without_undeploy == ("bare-harness",)
    said = " ".join(capsys.readouterr().out.split())
    assert (
        f"warning adapter 'bare-harness' ships no {_UNDEPLOY}: capability 'homegrown' "
        "stays deployed in its harness." in said
    )
    assert calls == [("claude-code", _UNDEPLOY, ("homegrown",))]
    assert not caps.is_installed(kit_target, "homegrown")


def test_cli_uninstall_reports_an_adapter_without_undeploy_primitive(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    _register_incubated_via_cli(kit_target, kit_source, monkeypatch, "homegrown")
    _add_adapter(kit_target, "bare-harness", undeploy=None)

    result = CliRunner().invoke(main, ["capabilities", "uninstall", "homegrown"])

    assert result.exit_code == 0, result.output
    assert f"adapter 'bare-harness' ships no {_UNDEPLOY}" in result.output


def test_a_failing_undeploy_primitive_leaves_the_capability_registered(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """The undeploy runs before the unregister, so a failure leaves the uninstall re-runnable."""
    _register_incubated_via_cli(kit_target, kit_source, monkeypatch, "homegrown")
    _add_adapter(kit_target, "broken-harness", undeploy="#!/bin/sh\nexit 3\n")
    monkeypatch.setattr(install_mod, "_run_adapter_primitive", _RUN_ADAPTER_PRIMITIVE)

    with pytest.raises(click.ClickException, match="exited with status 3"):
        caps.uninstall_capability(kit_target, "homegrown")

    assert caps.is_installed(kit_target, "homegrown")


def test_uninstall_kit_shipped_leaves_undeploy_to_the_deploy_rerun(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """A deleted subtree needs no undeploy primitive: the caller's deploy re-run drops
    the harness entries of a source that is gone."""
    _stage_capability_in_source(kit_source, "evidence", with_skills=("ev-skill",))
    source = caps.find_capability_in_source(kit_source, "evidence")
    assert source is not None
    caps.install_capability(kit_target, source)
    calls = _record_adapter_scripts(monkeypatch)

    outcome = caps.uninstall_capability(kit_target, "evidence")

    assert outcome.files_deleted is True
    assert calls == []


# The capability lifecycle's modules. Where a harness keeps skills and agents is
# its adapter's knowledge (COR-013); the lifecycle reaches it through the adapter
# primitives only.
_LIFECYCLE_MODULES = (
    "capabilities.py",
    "capability_plans.py",
    "lifecycle_ownership.py",
    "manifest.py",
    "migrations.py",
    "upgrade.py",
)


@pytest.mark.parametrize("module", _LIFECYCLE_MODULES)
def test_the_lifecycle_carries_no_harness_path(module: str) -> None:
    source = Path(install_mod.__file__).with_name(module).read_text(encoding="utf-8")

    hits = [
        f"{number}: {line.strip()}"
        for number, line in enumerate(source.splitlines(), start=1)
        if ".claude" in line
    ]

    assert hits == [], f"{module} names a harness path:\n" + "\n".join(hits)


def test_uninstall_incubated_purge_deletes_subtree(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """--purge opts in to deleting an incubated capability's authored files."""
    cap_dir = _register_incubated_via_cli(
        kit_target,
        kit_source,
        monkeypatch,
        "homegrown",
    )

    outcome = caps.uninstall_capability(kit_target, "homegrown", purge=True)

    assert outcome.files_deleted is True
    assert not cap_dir.exists()
    assert not caps.is_installed(kit_target, "homegrown")


def test_uninstall_kit_shipped_still_deletes_subtree(kit_target: Path, kit_source: Path) -> None:
    """A kit-shipped capability's subtree is a disposable copy and is still deleted."""
    _stage_capability_in_source(kit_source, "evidence")
    source = caps.find_capability_in_source(kit_source, "evidence")
    assert source is not None
    caps.install_capability(kit_target, source)

    outcome = caps.uninstall_capability(kit_target, "evidence")

    assert outcome.origin == ORIGIN_KIT_SHIPPED
    assert outcome.files_deleted is True
    assert not (kit_target / ".pkit" / "capabilities" / "evidence").exists()
    assert not caps.is_installed(kit_target, "evidence")


def test_cli_uninstall_incubated_keeps_files_and_reports(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """The CLI uninstall of an incubated capability reports keep-in-place, not removal."""
    cap_dir = _register_incubated_via_cli(
        kit_target,
        kit_source,
        monkeypatch,
        "homegrown",
    )
    result = CliRunner().invoke(main, ["capabilities", "uninstall", "homegrown"])

    assert result.exit_code == 0, result.output
    assert "Unregistered incubated capability 'homegrown' in place" in result.output
    assert "your authored files are kept" in result.output
    assert "--purge" in result.output
    assert cap_dir.is_dir()
    assert not caps.is_installed(kit_target, "homegrown")


@pytest.mark.usefixtures("at_a_terminal")
def test_cli_uninstall_incubated_purge_confirms_then_deletes(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """--purge prompts for confirmation; a 'yes' answer deletes the authored subtree."""
    cap_dir = _register_incubated_via_cli(
        kit_target,
        kit_source,
        monkeypatch,
        "homegrown",
    )
    result = CliRunner().invoke(
        main, ["capabilities", "uninstall", "homegrown", "--purge"], input="y\n"
    )

    assert result.exit_code == 0, result.output
    assert "permanently delete" in result.output
    assert "Removed capability 'homegrown'" in result.output
    assert not cap_dir.exists()
    assert not caps.is_installed(kit_target, "homegrown")


def test_cli_uninstall_incubated_purge_refuses_a_piped_yes(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """Off a terminal a `y` piped in does not purge: the uninstall is refused, with no
    ready-made command for the irreversible delete, and the authored subtree and its
    registration both stay (#2003)."""
    cap_dir = _register_incubated_via_cli(
        kit_target,
        kit_source,
        monkeypatch,
        "homegrown",
    )
    result = CliRunner().invoke(
        main, ["capabilities", "uninstall", "homegrown", "--purge"], input="y\n"
    )

    assert result.exit_code == 1
    assert "refusing to purge .pkit/capabilities/homegrown/" in result.output
    assert "Deleting it is a person's decision" in result.output
    assert "pkit capabilities uninstall homegrown --purge --yes" not in result.output
    assert cap_dir.is_dir()
    assert caps.is_installed(kit_target, "homegrown")


@pytest.mark.usefixtures("at_a_terminal")
def test_cli_uninstall_incubated_purge_aborts_on_no(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """Declining the --purge confirmation aborts: files and registry both stay."""
    cap_dir = _register_incubated_via_cli(
        kit_target,
        kit_source,
        monkeypatch,
        "homegrown",
    )
    result = CliRunner().invoke(
        main, ["capabilities", "uninstall", "homegrown", "--purge"], input="n\n"
    )

    assert result.exit_code != 0  # click.confirm(abort=True) exits non-zero
    assert cap_dir.is_dir()
    assert caps.is_installed(kit_target, "homegrown")


def test_cli_uninstall_incubated_purge_yes_skips_prompt(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """--purge --yes deletes without prompting (non-interactive opt-in)."""
    cap_dir = _register_incubated_via_cli(
        kit_target,
        kit_source,
        monkeypatch,
        "homegrown",
    )
    result = CliRunner().invoke(
        main, ["capabilities", "uninstall", "homegrown", "--purge", "--yes"]
    )

    assert result.exit_code == 0, result.output
    assert "Removed capability 'homegrown'" in result.output
    assert not cap_dir.exists()


def test_cli_uninstall_kit_shipped_reports_removal(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """A kit-shipped uninstall still reports 'Removed' (behaviour-preserving)."""
    from project_kit import cli as cli_mod

    _stage_capability_in_source(kit_source, "evidence")
    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)
    runner = CliRunner()
    runner.invoke(main, ["capabilities", "install", "evidence"])

    result = runner.invoke(main, ["capabilities", "uninstall", "evidence"])
    assert result.exit_code == 0, result.output
    assert "Removed capability 'evidence'" in result.output
    assert not (kit_target / ".pkit" / "capabilities" / "evidence").exists()


# --- origin-aware upgrade (COR-031 D1/D4) -----------------------------


def test_cli_upgrade_incubated_does_not_orphan_and_redeploys(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """Upgrading an incubated capability re-deploys in place; never the kit-source orphan path."""
    from project_kit import cli as cli_mod
    from project_kit import install as install_mod

    _register_incubated_via_cli(
        kit_target,
        kit_source,
        monkeypatch,
        "homegrown",
        with_skills=("home-skill",),
    )

    calls = {"deploy": 0}

    def _spy(_ctx: install_mod.InstallContext) -> None:
        calls["deploy"] += 1

    monkeypatch.setattr(install_mod, "run_installed_adapter_primitives", _spy)
    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)

    result = CliRunner().invoke(main, ["capabilities", "upgrade", "homegrown"])

    assert result.exit_code == 0, result.output
    # Must NOT route through the kit-source orphan path.
    assert "no longer ships from source" not in result.output
    assert "uninstall" not in result.output.lower()
    assert "Re-deployed incubated capability 'homegrown'" in result.output
    assert calls["deploy"] == 1
    assert caps.is_installed(kit_target, "homegrown")


def test_cli_upgrade_incubated_dry_run_does_not_deploy(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    from project_kit import cli as cli_mod
    from project_kit import install as install_mod

    _register_incubated_via_cli(
        kit_target,
        kit_source,
        monkeypatch,
        "homegrown",
    )
    calls = {"deploy": 0}
    monkeypatch.setattr(
        install_mod,
        "run_installed_adapter_primitives",
        lambda _ctx: calls.__setitem__("deploy", calls["deploy"] + 1),
    )
    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)

    result = CliRunner().invoke(main, ["capabilities", "upgrade", "homegrown", "--dry-run"])
    assert result.exit_code == 0, result.output
    assert "Would re-deploy incubated capability 'homegrown'" in result.output
    assert calls["deploy"] == 0


# --- register self-consistency validation (COR-031 D1) ----------------


def test_validate_capability_self_consistency_passes_clean(
    kit_target: Path,
) -> None:
    _stage_capability_in_repo(kit_target, "homegrown")
    source = caps.find_capability_in_repo(kit_target, "homegrown")
    assert source is not None
    assert caps.validate_capability_self_consistency(source) == []


def test_validate_capability_self_consistency_flags_missing_readme(
    kit_target: Path,
) -> None:
    _stage_capability_in_repo(kit_target, "homegrown")
    source = caps.find_capability_in_repo(kit_target, "homegrown")
    assert source is not None
    (source.path / "README.md").unlink()

    problems = caps.validate_capability_self_consistency(source)
    assert any("README.md is missing" in p for p in problems)


def test_validate_capability_self_consistency_flags_bad_version(
    kit_target: Path,
) -> None:
    _stage_capability_in_repo(kit_target, "homegrown", version="not-a-version")
    source = caps.find_capability_in_repo(kit_target, "homegrown")
    assert source is not None

    problems = caps.validate_capability_self_consistency(source)
    assert any("not a valid version" in p for p in problems)


def test_cli_register_refuses_structurally_invalid_capability(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """Register refuses an incubated capability that fails its own structural checks (COR-031
    D1)."""
    from project_kit import cli as cli_mod

    _stage_capability_in_repo(kit_target, "homegrown")
    # Break the layout: remove the required README.
    (kit_target / ".pkit" / "capabilities" / "homegrown" / "README.md").unlink()

    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)
    result = CliRunner().invoke(main, ["capabilities", "register", "homegrown"])

    assert result.exit_code != 0
    assert "structurally invalid" in result.output
    assert "README.md is missing" in result.output
    assert not caps.is_installed(kit_target, "homegrown")


# --- backbone-satisfaction parity: install + register (COR-007) -------


def test_cli_install_enforces_backbone_satisfaction(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """`install` now runs the shared backbone-satisfaction gate (parity with `register`)."""
    from project_kit import cli as cli_mod

    _stage_capability_in_source(kit_source, "evidence", requires_backbone=">=99.0.0,<100.0.0")
    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)
    result = CliRunner().invoke(main, ["capabilities", "install", "evidence"])

    assert result.exit_code != 0
    assert "requires backbone" in result.output
    assert not caps.is_installed(kit_target, "evidence")


# --- #812: a capability install never seeds the source project's own state ---


def _capability_src(root: Path) -> Path:
    """A capability source whose `project/` tree holds the SOURCE's own state —
    the shape project-kit itself had: an activation switch, a bootstrap stamp,
    per-issue journals, and its own config and taxonomy."""
    src = root / "project-management"
    (src / "schemas").mkdir(parents=True)
    (src / "schemas" / "issue-types.yaml").write_text("types: {}\n", encoding="utf-8")
    proj = src / "project"
    (proj / "adapter-overlays").mkdir(parents=True)
    (proj / "adapter-overlays" / "claude-code.json").write_text(
        '{"agent": "project-manager"}', encoding="utf-8"
    )
    (proj / "bootstrap-stamp.yaml").write_text(
        "repo: github.com/someone/their-repo\n", encoding="utf-8"
    )
    (proj / "config.yaml").write_text("default_branch: main\n", encoding="utf-8")
    (proj / "workstreams.yaml").write_text("workstreams:\n  cli: cli\n", encoding="utf-8")
    (proj / "process" / "issue-lifecycle").mkdir(parents=True)
    (proj / "process" / "issue-lifecycle" / "446.journal.jsonl").write_text(
        '{"subject":"446","actor":"someone-else"}\n', encoding="utf-8"
    )
    return src


def test_install_seeds_no_source_project_file(tmp_path: Path) -> None:
    """Verified by running the copy and listing the result, not by reading the
    packaging config — reading the config is what everyone did while it was
    wrong."""
    src = _capability_src(tmp_path / "src")
    dest = tmp_path / "adopter" / ".pkit" / "capabilities" / "project-management"

    caps._copy_capability_tree(src, dest, ())

    assert (dest / "schemas" / "issue-types.yaml").is_file(), "kit content must arrive"
    landed = sorted(p.name for p in (dest / "project").rglob("*") if p.is_file())
    assert landed == [".gitkeep"], f"source project state leaked: {landed}"


def test_install_leaves_default_agent_off(tmp_path: Path) -> None:
    """The adapter activates on file PRESENCE, and DEC-030 guarantees install
    creates no activation file."""
    src = _capability_src(tmp_path / "src")
    dest = tmp_path / "adopter" / ".pkit" / "capabilities" / "project-management"

    caps._copy_capability_tree(src, dest, ())

    assert not (dest / "project" / "adapter-overlays" / "claude-code.json").exists()


def test_install_seeds_no_bootstrap_stamp(tmp_path: Path) -> None:
    """A seeded stamp reads as 'already bootstrapped' on a fresh adopter whose
    repo identity cannot be resolved — the setup gate fails open."""
    src = _capability_src(tmp_path / "src")
    dest = tmp_path / "adopter" / ".pkit" / "capabilities" / "project-management"

    caps._copy_capability_tree(src, dest, ())

    assert not (dest / "project" / "bootstrap-stamp.yaml").exists()


def test_sync_never_seeds_and_never_clobbers(tmp_path: Path) -> None:
    """Seed-once is per FILE and sync re-copies, so the leak was continuous:
    every new source file arrived on the adopter's next update. The fix must
    close that without touching what the adopter wrote."""
    src = _capability_src(tmp_path / "src")
    dest = tmp_path / "adopter" / ".pkit" / "capabilities" / "project-management"
    caps._copy_capability_tree(src, dest, ())

    proj = dest / "project"
    (proj / "config.yaml").write_text("default_branch: trunk\n", encoding="utf-8")
    (proj / "process" / "issue-lifecycle").mkdir(parents=True, exist_ok=True)
    (proj / "process" / "issue-lifecycle" / "7.journal.jsonl").write_text(
        '{"subject":"7"}\n', encoding="utf-8"
    )
    # The source accrues a new file, as project-kit's journals did (14 -> 30).
    (src / "project" / "process" / "issue-lifecycle" / "999.journal.jsonl").write_text(
        '{"subject":"999"}\n', encoding="utf-8"
    )

    caps._copy_capability_tree(src, dest, ())

    assert (proj / "config.yaml").read_text(encoding="utf-8") == "default_branch: trunk\n"
    assert (proj / "process" / "issue-lifecycle" / "7.journal.jsonl").is_file()
    assert not (proj / "process" / "issue-lifecycle" / "999.journal.jsonl").exists()
    assert not (proj / "process" / "issue-lifecycle" / "446.journal.jsonl").exists()


# --- the defaults a capability's write categories declare (ADR-088 point 5) ----

_DRAWING_PACKAGE = """schema_version: 1
component:
  kind: capability
  name: drawing
  version: 0.1.0
description: Drawing.
requires_backbone: ">=0.1.0,<99.0.0"
commands:
  default-work:
    script: scripts/default-work.py
    help: Where the designer works.
    query-contract: true
write_categories:
  drawing.work:
    owner: designer
    default-query: default-work
"""


def _stage_drawing(root: Path) -> Path:
    """The capability `drawing` under `root`'s `capabilities/`: `designer` owns
    `drawing.work`, which the query `default-work` answers."""
    cap_dir = _stage_capability_in_source(root, "drawing")
    (cap_dir / "package.yaml").write_text(_DRAWING_PACKAGE, encoding="utf-8")
    (cap_dir / "agents").mkdir()
    (cap_dir / "agents" / "designer.md").write_text(
        "---\nname: designer\ndescription: Draws.\nowns:\n  - <drawing.work>\n---\n# Designer\n",
        encoding="utf-8",
    )
    (cap_dir / "scripts").mkdir()
    (cap_dir / "scripts" / "default-work.py").write_text("print('{}')\n", encoding="utf-8")
    return cap_dir


def _answering(monkeypatch, *paths: str, asked: list[str] | None = None) -> None:
    """The default query answers `paths`, read in this process, and notes each ask."""
    from project_kit import write_categories as wcat

    def _ask(_root: Path, category: wcat.WriteCategory) -> wcat.Answer:
        if asked is not None:
            asked.append(category.name)
        return wcat.Answer(paths=paths)

    monkeypatch.setattr(wcat, "ask", _ask)


def _no_answer(monkeypatch) -> None:
    from project_kit import write_categories as wcat

    monkeypatch.setattr(wcat, "ask", lambda _root, _category: wcat.NoAnswer("it exited 3"))


def _terminal(monkeypatch, at_one: bool) -> None:
    from project_kit import upgrade

    monkeypatch.setattr(upgrade, "at_a_terminal", lambda: at_one)


def _agents_overlay(root: Path) -> str:
    return (root / ".pkit" / "agents" / "project" / "overlay.yaml").read_text(encoding="utf-8")


def _deploy_agents_for_real(monkeypatch) -> None:
    """Run the claude-code adapter's real `deploy-agents.sh` where the lifecycle deploys."""

    def _run(script: Path, ctx: install_mod.InstallContext, *args: str) -> None:
        if script.name == "deploy-agents.sh":
            _RUN_ADAPTER_PRIMITIVE(script, ctx, *args)

    monkeypatch.setattr(install_mod, "_run_adapter_primitive", _run)


_WRITTEN = 'drawing.work: ["visual/"]  # pkit-written: ["visual/"]'


def test_install_writes_the_default_before_the_deploy(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """The owner deploys on the answer install wrote, which it prints with its path."""
    _stage_drawing(kit_source)
    _answering(monkeypatch, "visual/")
    _terminal(monkeypatch, False)
    _deploy_agents_for_real(monkeypatch)

    result = _install(kit_source, monkeypatch, "drawing", "")

    assert result.exit_code == 0, result.output
    assert _WRITTEN in _agents_overlay(kit_target)
    assert (
        "wrote        drawing.work = visual/ in .pkit/agents/project/overlay.yaml; "
        "edit it and the value is the project's." in result.output
    )
    deployed = (kit_target / ".claude" / "agents" / "designer.md").read_text(encoding="utf-8")
    assert "visual/" in deployed
    assert "<drawing.work>" not in deployed


def test_install_keeps_a_value_the_project_set(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """A category the overlay already gives a value is neither asked nor written."""
    _stage_drawing(kit_source)
    overlay = kit_target / ".pkit" / "agents" / "project" / "overlay.yaml"
    overlay.write_text(overlay.read_text(encoding="utf-8") + "drawing.work: [mine/]\n")
    asked: list[str] = []
    _answering(monkeypatch, "visual/", asked=asked)

    result = _install(kit_source, monkeypatch, "drawing", "")

    assert result.exit_code == 0, result.output
    assert asked == []
    assert "pkit-written" not in _agents_overlay(kit_target)
    assert "drawing.work: [mine/]" in _agents_overlay(kit_target)


@pytest.mark.parametrize(
    ("at_one", "answers", "written"),
    [(True, "y\n", True), (True, "n\n", False), (False, "", False)],
    ids=["agreed-at-a-terminal", "refused-at-a-terminal", "off-a-terminal"],
)
def test_install_over_content_asks_once_at_a_terminal(
    kit_target: Path, kit_source: Path, monkeypatch, at_one: bool, answers: str, written: bool
) -> None:
    """Over content, a terminal is asked; a "no", or no terminal, leaves the category
    undefined and names the fill commands, and install still succeeds."""
    _stage_drawing(kit_source)
    (kit_target / "visual").mkdir()
    (kit_target / "visual" / "a.svg").write_text("<svg/>", encoding="utf-8")
    _answering(monkeypatch, "visual/")
    _terminal(monkeypatch, at_one)

    result = _install(kit_source, monkeypatch, "drawing", answers)

    assert result.exit_code == 0, result.output
    assert ("already hold content" in result.output) is at_one
    assert (_WRITTEN in _agents_overlay(kit_target)) is written
    if not written:
        assert "drawing.work" not in _agents_overlay(kit_target)
        assert "pkit agents reconcile --write" in result.output


def test_install_leaves_a_category_with_no_answer_undefined(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    _stage_drawing(kit_source)
    _no_answer(monkeypatch)

    result = _install(kit_source, monkeypatch, "drawing", "")

    assert result.exit_code == 0, result.output
    assert "drawing.work, left undefined: it exited 3" in result.output
    assert "drawing.work" not in _agents_overlay(kit_target)


def test_install_asks_the_releases_picker_for_the_other_agents(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """The agents whose grants a default may not overlap are named by the picker
    of the release install brings, so a project whose tree lacks the picker still
    gets the default (ADR-087 point 2, ADR-088 point 5)."""
    for module in (
        Path("agents") / "definition_source.py",
        Path("lifecycle") / "capability_records.py",
    ):
        (kit_target / ".pkit" / module).unlink()
    _stage_drawing(kit_source)
    _answering(monkeypatch, "visual/")
    _terminal(monkeypatch, False)

    result = _install(kit_source, monkeypatch, "drawing", "")

    assert result.exit_code == 0, result.output
    assert _WRITTEN in _agents_overlay(kit_target)


def test_install_leaves_the_defaults_undefined_where_no_picker_answers(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """Install never fails on a default: a picker it cannot reach leaves the
    category undefined, says why and names the fill commands (ADR-088 point 5)."""
    from project_kit import agent_definitions
    from project_kit import agents_overlay as ao

    def _unreachable(_root: Path, *, release: Path | None = None) -> dict[str, object]:
        raise agent_definitions.Unreachable("the picker is not there")

    _stage_drawing(kit_source)
    _answering(monkeypatch, "visual/")
    monkeypatch.setattr(ao, "discover_kit_agents", _unreachable)

    result = _install(kit_source, monkeypatch, "drawing", "")

    assert result.exit_code == 0, result.output
    assert "the capability's defaults, left undefined: the picker is not there." in result.output
    assert "pkit agents reconcile --write" in result.output
    assert "drawing.work" not in _agents_overlay(kit_target)


def test_install_dry_run_asks_no_query_and_lists_each_state(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    _stage_drawing(kit_source)
    asked: list[str] = []
    _answering(monkeypatch, "visual/", asked=asked)

    result = _install(kit_source, monkeypatch, "drawing", "", "--dry-run")

    assert result.exit_code == 0, result.output
    assert asked == []
    assert (
        "drawing.work: to be written from its query once the capability is in place"
        in result.output
    )
    assert "drawing.work" not in _agents_overlay(kit_target)


def test_register_writes_the_default_in_place(
    kit_target: Path, kit_source: Path, monkeypatch
) -> None:
    """Registration in place writes the default as install does."""
    _stage_drawing(kit_target / ".pkit")
    _answering(monkeypatch, "visual/")
    from project_kit import cli as cli_mod

    monkeypatch.setattr(cli_mod, "find_source_kit", lambda: kit_source)
    result = CliRunner().invoke(main, ["capabilities", "register", "drawing"])

    assert result.exit_code == 0, result.output
    assert _WRITTEN in _agents_overlay(kit_target)
