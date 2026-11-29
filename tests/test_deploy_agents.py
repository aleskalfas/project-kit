"""Integration tests for `.pkit/adapters/claude-code/deploy-agents.sh`.

The script and its Python helper are exercised against synthesised
kit layouts in tmp directories. No mocking — uv installs the script's
declared dependencies (ruamel.yaml) on first invocation via PEP 723
inline metadata, exactly as it does for adopters.
"""

from __future__ import annotations

import ast
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

SOURCE_REPO = Path(__file__).resolve().parents[1]
DEPLOY_SCRIPT = SOURCE_REPO / ".pkit" / "adapters" / "claude-code" / "deploy-agents.sh"
RESOLVE_SCRIPT = SOURCE_REPO / ".pkit" / "adapters" / "claude-code" / "_resolve_agent.py"
TOOL_ACCESS_DECLARATION = SOURCE_REPO / ".pkit" / "adapters" / "claude-code" / "tool-access.json"
OWNERSHIP_MODULE = SOURCE_REPO / ".pkit" / "lifecycle" / "ownership.py"
TOOL_ACCESS_READER = SOURCE_REPO / ".pkit" / "agents" / "tool_access.py"
PICKER = SOURCE_REPO / ".pkit" / "agents" / "definition_source.py"
OVERLAY_VALUES = SOURCE_REPO / ".pkit" / "agents" / "overlay_values.py"
RECORDS_READER = SOURCE_REPO / ".pkit" / "lifecycle" / "capability_records.py"

# The one write-carrying overlay category shipped today (ADR-051). Read from the
# real module rather than restated, so a rename can't leave these tests
# exercising a category nothing guards.
WRITE_CARRYING_CATEGORY = "process-authoring-targets"


@pytest.fixture
def mock_kit(tmp_path: Path) -> Path:
    """Stage a minimal kit layout under tmp_path with the adapter scripts copied in.

    Includes the propagated `.pkit/lifecycle/ownership.py` the resolver imports
    for its write-authority check (ADR-051), the agents area's reader of tool
    access with the adapter's declaration of it (ADR-086), and the agents area's
    picker with the lifecycle's reader of capability records (ADR-087) — a synced
    adopter tree always has them, so staging them is what makes this fixture a
    faithful stand-in.

    Returns the project root (the directory containing `.pkit/`).
    """
    adapter_dir = tmp_path / ".pkit" / "adapters" / "claude-code"
    adapter_dir.mkdir(parents=True)
    shutil.copy2(DEPLOY_SCRIPT, adapter_dir / "deploy-agents.sh")
    shutil.copy2(RESOLVE_SCRIPT, adapter_dir / "_resolve_agent.py")
    shutil.copy2(TOOL_ACCESS_DECLARATION, adapter_dir / "tool-access.json")
    (adapter_dir / "deploy-agents.sh").chmod(0o755)
    (adapter_dir / "_resolve_agent.py").chmod(0o755)

    lifecycle_dir = tmp_path / ".pkit" / "lifecycle"
    lifecycle_dir.mkdir(parents=True)
    shutil.copy2(OWNERSHIP_MODULE, lifecycle_dir / "ownership.py")
    shutil.copy2(RECORDS_READER, lifecycle_dir / "capability_records.py")

    (tmp_path / ".pkit" / "agents" / "core").mkdir(parents=True)
    (tmp_path / ".pkit" / "agents" / "project").mkdir(parents=True)
    shutil.copy2(TOOL_ACCESS_READER, tmp_path / ".pkit" / "agents" / "tool_access.py")
    shutil.copy2(PICKER, tmp_path / ".pkit" / "agents" / "definition_source.py")
    shutil.copy2(OVERLAY_VALUES, tmp_path / ".pkit" / "agents" / "overlay_values.py")

    return tmp_path


def _write_agent(root: Path, namespace: str, name: str, content: str) -> None:
    agent_dir = root / ".pkit" / "agents" / namespace / name
    agent_dir.mkdir(parents=True, exist_ok=True)
    (agent_dir / f"{name}.md").write_text(content, encoding="utf-8")


def _run_deploy(root: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["bash", str(root / ".pkit" / "adapters" / "claude-code" / "deploy-agents.sh")],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )


def test_deploy_no_agents_succeeds(mock_kit: Path) -> None:
    """With zero kit agents, deploy reports 'Done.' and exits 0."""
    result = _run_deploy(mock_kit)
    assert result.returncode == 0, result.stderr
    assert "Done." in result.stdout
    # `.claude/agents/` is created (empty) by the script.
    assert (mock_kit / ".claude" / "agents").is_dir()


def test_deploy_agent_without_placeholders(mock_kit: Path) -> None:
    """An agent with no overlay placeholders deploys cleanly without an overlay."""
    _write_agent(
        mock_kit,
        "core",
        "simple-agent",
        "---\nname: simple-agent\ndescription: Test.\n---\n\n# Simple\n",
    )

    result = _run_deploy(mock_kit)
    assert result.returncode == 0, result.stderr
    assert "created" in result.stdout
    deployed = mock_kit / ".claude" / "agents" / "simple-agent.md"
    assert deployed.is_file()
    content = deployed.read_text()
    assert "name: simple-agent" in content
    assert "# Simple" in content


def test_deploy_resolves_overlay_default_categories(mock_kit: Path) -> None:
    """Placeholders resolve against the overlay's top-level (default) categories."""
    _write_agent(
        mock_kit,
        "core",
        "test-agent",
        "---\nname: test-agent\ndescription: Test.\nowns:\n  - <code-paths>\n---\n\n# Test\n",
    )
    (mock_kit / ".pkit" / "agents" / "project" / "overlay.yaml").write_text(
        "code-paths:\n  - src/foo/\n  - lib/foo/\n", encoding="utf-8"
    )

    result = _run_deploy(mock_kit)
    assert result.returncode == 0, result.stderr
    content = (mock_kit / ".claude" / "agents" / "test-agent.md").read_text()
    assert "- src/foo/" in content
    assert "- lib/foo/" in content
    assert "<code-paths>" not in content


def test_deploy_per_agent_override_replaces_default(mock_kit: Path) -> None:
    """`overrides.<agent>.<category>` fully replaces the default category."""
    _write_agent(
        mock_kit,
        "core",
        "qa-engineer",
        "---\nname: qa-engineer\ndescription: Test.\nowns:\n  - <code-paths>\n---\n\n# QA\n",
    )
    (mock_kit / ".pkit" / "agents" / "project" / "overlay.yaml").write_text(
        "code-paths:\n  - src/\noverrides:\n  qa-engineer:\n    code-paths:\n      - tests/\n",
        encoding="utf-8",
    )

    result = _run_deploy(mock_kit)
    assert result.returncode == 0, result.stderr
    content = (mock_kit / ".claude" / "agents" / "qa-engineer.md").read_text()
    assert "- tests/" in content
    assert "- src/" not in content  # the override replaces the default


def test_deploy_project_wins_over_core_collision(mock_kit: Path) -> None:
    """When the same agent name exists in core and project, project wins."""
    _write_agent(
        mock_kit,
        "core",
        "shared",
        "---\nname: shared\ndescription: From core.\n---\n\n# Core version\n",
    )
    _write_agent(
        mock_kit,
        "project",
        "shared",
        "---\nname: shared\ndescription: From project.\n---\n\n# Project version\n",
    )

    result = _run_deploy(mock_kit)
    assert result.returncode == 0, result.stderr
    content = (mock_kit / ".claude" / "agents" / "shared.md").read_text()
    assert "From project" in content
    assert "# Project version" in content


# --- name-collision precedence: project > capability > core (the agents README) ---


def _register(root: Path, capability: str) -> None:
    """Record `capability` in the component registry, so its definitions count (COR-017)."""
    manifest = root / ".pkit" / "manifest.yaml"
    text = (
        manifest.read_text(encoding="utf-8")
        if manifest.is_file()
        else "schema_version: 1\nbackbone_version: 1.0.0\ncomponents:\n"
    )
    entry = f"  - kind: capability\n    name: {capability}\n"
    if entry not in text:
        manifest.write_text(text + entry, encoding="utf-8")


def _write_capability_agent(
    root: Path, capability: str, name: str, where: str, *, registered: bool = True
) -> Path:
    """A flat agent in `capability` (with its package.yaml), described as coming from
    `where`. The capability is recorded in the registry unless *registered* is False."""
    cap_dir = root / ".pkit" / "capabilities" / capability
    (cap_dir / "agents").mkdir(parents=True, exist_ok=True)
    (cap_dir / "package.yaml").write_text(
        f"component:\n  kind: capability\n  name: {capability}\n  version: 0.1.0\n",
        encoding="utf-8",
    )
    if registered:
        _register(root, capability)
    source = cap_dir / "agents" / f"{name}.md"
    source.write_text(
        f"---\nname: {name}\ndescription: From {where}.\n---\n\n# {name}\n", encoding="utf-8"
    )
    return source


def _write_area_agent(root: Path, namespace: str, name: str) -> None:
    _write_agent(
        root,
        namespace,
        name,
        f"---\nname: {name}\ndescription: From {namespace}.\n---\n\n# {name}\n",
    )


def _deployed_description(root: Path, name: str) -> str:
    return _deployed_front_matter(root, name)["description"]


def test_deploy_capability_wins_over_core_collision(mock_kit: Path) -> None:
    """A capability's agent is the discipline's specialisation of core's (COR-026)."""
    _write_area_agent(mock_kit, "core", "shared")
    _write_capability_agent(mock_kit, "my-cap", "shared", "my-cap")

    result = _run_deploy(mock_kit)
    assert result.returncode == 0, result.stderr
    assert _deployed_description(mock_kit, "shared") == "From my-cap."


def test_deploy_project_wins_over_capability_collision(mock_kit: Path) -> None:
    _write_area_agent(mock_kit, "core", "shared")
    _write_capability_agent(mock_kit, "my-cap", "shared", "my-cap")
    _write_area_agent(mock_kit, "project", "shared")

    result = _run_deploy(mock_kit)
    assert result.returncode == 0, result.stderr
    assert _deployed_description(mock_kit, "shared") == "From project."


def test_deploy_takes_the_first_capability_by_name_between_two(mock_kit: Path) -> None:
    _write_capability_agent(mock_kit, "b-cap", "twin", "b-cap")
    _write_capability_agent(mock_kit, "a-cap", "twin", "a-cap")

    result = _run_deploy(mock_kit)
    assert result.returncode == 0, result.stderr
    assert _deployed_description(mock_kit, "twin") == "From a-cap."


# --- suspensions: a project agent of a shipped agent's name (COR-074) ---------


def _suspended_lines(output: str) -> list[str]:
    return [line.strip() for line in output.splitlines() if line.startswith("  suspended ")]


def test_a_project_agent_of_a_core_agent_s_name_is_named_with_both_files(mock_kit: Path) -> None:
    """The project's agent deploys in core's place, and every run names both files."""
    _write_area_agent(mock_kit, "core", "critic")
    _write_area_agent(mock_kit, "project", "critic")

    first = _run_deploy(mock_kit)
    again = _run_deploy(mock_kit)

    assert first.returncode == 0, first.stderr
    assert _deployed_description(mock_kit, "critic") == "From project."
    expected = [
        "suspended  .pkit/agents/core/critic/critic.md"
        " (replaced by .pkit/agents/project/critic/critic.md)"
    ]
    assert _suspended_lines(first.stdout) == expected
    assert "1 shipped agent(s) suspended" in first.stdout
    assert "exists     .claude/agents/critic.md" in again.stdout
    assert _suspended_lines(again.stdout) == expected


def test_a_project_agent_of_a_name_no_shipped_agent_has_is_no_suspension(mock_kit: Path) -> None:
    _write_area_agent(mock_kit, "core", "critic")
    _write_area_agent(mock_kit, "project", "release-reviewer")

    result = _run_deploy(mock_kit)

    assert result.returncode == 0, result.stderr
    assert "suspended" not in result.stdout


def test_each_shipped_agent_a_project_agent_replaces_is_named(mock_kit: Path) -> None:
    _write_area_agent(mock_kit, "core", "shared")
    _write_capability_agent(mock_kit, "my-cap", "shared", "my-cap")
    _write_area_agent(mock_kit, "project", "shared")

    result = _run_deploy(mock_kit)

    assert result.returncode == 0, result.stderr
    assert _suspended_lines(result.stdout) == [
        "suspended  .pkit/capabilities/my-cap/agents/shared.md"
        " (replaced by .pkit/agents/project/shared/shared.md)",
        "suspended  .pkit/agents/core/shared/shared.md"
        " (replaced by .pkit/agents/project/shared/shared.md)",
    ]


def test_an_unmarked_file_at_a_core_agent_s_place_is_named_as_replacing_it(
    mock_kit: Path,
) -> None:
    """A file without the deploy's mark keeps core's agent out, as when a release
    adds core's agent under a name the project keeps by hand."""
    _write_area_agent(mock_kit, "core", "critic")
    own = mock_kit / ".claude" / "agents" / "critic.md"
    own.parent.mkdir(parents=True)
    own.write_text("---\nname: critic\ndescription: Kept by hand.\n---\n", encoding="utf-8")

    result = _run_deploy(mock_kit)

    assert result.returncode == 0, result.stderr
    assert "Kept by hand." in own.read_text(encoding="utf-8")
    assert _suspended_lines(result.stdout) == [
        "suspended  .pkit/agents/core/critic/critic.md"
        " (replaced by .claude/agents/critic.md, a file the deploy did not make)"
    ]


def test_a_project_agent_the_deploy_skips_still_suspends_the_shipped_one(
    mock_kit: Path,
) -> None:
    """The project's agent takes the name even on a run that skips it for a gap
    in the overlay, so core's is named as left out."""
    _write_area_agent(mock_kit, "core", "critic")
    _write_agent(
        mock_kit,
        "project",
        "critic",
        "---\nname: critic\ndescription: From project.\nowns:\n  - <undefined-category>\n"
        "---\n\n# Critic\n",
    )

    result = _run_deploy(mock_kit)

    assert result.returncode == 0, result.stderr
    assert "skipped" in result.stdout
    assert _suspended_lines(result.stdout) == [
        "suspended  .pkit/agents/core/critic/critic.md"
        " (replaced by .pkit/agents/project/critic/critic.md)"
    ]


def test_a_project_definition_in_both_layouts_still_suspends_the_shipped_one(
    mock_kit: Path,
) -> None:
    """Refused for holding both layouts, the project's definition stays the agent
    (COR-013 point 8), so core's is named as left out, beside both its files."""
    _write_area_agent(mock_kit, "core", "critic")
    _write_area_agent(mock_kit, "project", "critic")
    (mock_kit / ".pkit" / "agents" / "project" / "critic.md").write_text(
        "---\nname: critic\ndescription: Flat.\n---\n", encoding="utf-8"
    )

    result = _run_deploy(mock_kit)

    assert result.returncode == 0, result.stderr
    assert "ships two texts of it" in result.stdout
    assert _suspended_lines(result.stdout) == [
        "suspended  .pkit/agents/core/critic/critic.md (replaced by"
        " .pkit/agents/project/critic.md and .pkit/agents/project/critic/critic.md)"
    ]


def test_a_definition_the_picker_does_not_count_is_not_named(mock_kit: Path) -> None:
    """A capability's definition the project skipped, or one of a capability the
    registry does not record, is no file the project's keeps out (COR-074,
    "Why the installed files decide")."""
    _write_capability_agent(mock_kit, "skipping-cap", "shared", "skipping-cap")
    state = mock_kit / ".pkit" / "capabilities" / "skipping-cap" / "project" / "manifest.yaml"
    state.parent.mkdir(parents=True)
    state.write_text(
        "backend_state:\n  skipped:\n    - kind: agent\n      name: shared\n", encoding="utf-8"
    )
    _write_capability_agent(
        mock_kit, "unrecorded-cap", "shared", "unrecorded-cap", registered=False
    )
    _write_area_agent(mock_kit, "core", "shared")
    _write_area_agent(mock_kit, "project", "shared")

    result = _run_deploy(mock_kit)

    assert result.returncode == 0, result.stderr
    assert _deployed_description(mock_kit, "shared") == "From project."
    assert _suspended_lines(result.stdout) == [
        "suspended  .pkit/agents/core/shared/shared.md"
        " (replaced by .pkit/agents/project/shared/shared.md)"
    ]


def test_an_unmarked_file_at_a_capability_agent_s_place_names_each_shipped_one(
    mock_kit: Path,
) -> None:
    """A file without the mark keeps out every shipped definition of its name, the
    capability's that would deploy and core's alike."""
    _write_area_agent(mock_kit, "core", "shared")
    _write_capability_agent(mock_kit, "my-cap", "shared", "my-cap")
    own = mock_kit / ".claude" / "agents" / "shared.md"
    own.parent.mkdir(parents=True)
    own.write_text("---\nname: shared\ndescription: Kept by hand.\n---\n", encoding="utf-8")

    result = _run_deploy(mock_kit)

    assert result.returncode == 0, result.stderr
    replaced_by = " (replaced by .claude/agents/shared.md, a file the deploy did not make)"
    assert _suspended_lines(result.stdout) == [
        "suspended  .pkit/capabilities/my-cap/agents/shared.md" + replaced_by,
        "suspended  .pkit/agents/core/shared/shared.md" + replaced_by,
    ]
    assert "2 shipped agent(s) suspended" in result.stdout


def test_a_capability_agent_over_core_s_suspends_nothing(mock_kit: Path) -> None:
    """A capability's agent over core's is precedence between shipped agents."""
    _write_area_agent(mock_kit, "core", "shared")
    _write_capability_agent(mock_kit, "my-cap", "shared", "my-cap")

    result = _run_deploy(mock_kit)

    assert result.returncode == 0, result.stderr
    assert "suspended" not in result.stdout


def test_the_python_resolvers_pick_the_agent_the_deploy_writes(mock_kit: Path) -> None:
    """`pkit agents`, the refs ownership check and `pkit new storyboard` name "the
    agent that deploys" through the picker the deploy asks (ADR-087); each must
    pick the source `deploy-agents.sh` writes, for every shape of collision."""
    from project_kit import agent_definitions, agents_overlay

    for namespace, names in {
        "core": ("core-only", "core-and-cap", "all-three"),
        "project": ("project-and-cap", "all-three"),
    }.items():
        for name in names:
            _write_area_agent(mock_kit, namespace, name)
    for name in ("cap-only", "core-and-cap", "project-and-cap", "all-three"):
        _write_capability_agent(mock_kit, "my-cap", name, "my-cap")

    result = _run_deploy(mock_kit)
    assert result.returncode == 0, result.stderr

    winners = agents_overlay.discover_kit_agents(mock_kit)
    expected = {
        "core-only": "From core.",
        "cap-only": "From my-cap.",
        "core-and-cap": "From my-cap.",
        "project-and-cap": "From project.",
        "all-three": "From project.",
    }
    assert set(winners) == set(expected)
    for name, description in expected.items():
        assert _deployed_description(mock_kit, name) == description, name
        source = winners[name][1]
        assert f"description: {description}" in source.read_text(encoding="utf-8"), name
        assert agent_definitions.answer(mock_kit).picks[name].file == source, name


def test_deploy_unresolved_category_degrades_not_aborts(mock_kit: Path) -> None:
    """An overlay category an agent references but the overlay doesn't define is
    an adopter-config gap, NOT a fatal error (#287). The agent is skipped loudly
    with remediation, the rest deploy, and the run exits 0 — so one stale overlay
    can't abort an unrelated `pkit upgrade`/`sync`."""
    _write_agent(
        mock_kit,
        "core",
        "broken",
        "---\nname: broken\nowns:\n  - <undefined-category>\n---\n\n# Broken\n",
    )
    # A second, resolvable agent must still deploy despite the broken one.
    _write_agent(
        mock_kit,
        "core",
        "fine",
        "---\nname: fine\ndescription: Test.\n---\n\n# Fine\n",
    )

    result = _run_deploy(mock_kit)
    assert result.returncode == 0, result.stderr  # degrade, not abort
    assert "skipped" in result.stdout and "broken" in result.stdout
    assert "<undefined-category>" in result.stdout  # the missing category named
    assert "overlay.yaml" in result.stdout  # remediation pointer
    assert "pkit agents reconcile --write" in result.stdout  # remediation named
    assert "1 agent(s) skipped" in result.stdout  # end-of-run summary
    assert (mock_kit / ".claude" / "agents" / "fine.md").is_file()  # rest deployed
    assert not (mock_kit / ".claude" / "agents" / "broken.md").exists()  # the gap one skipped


# --- the remedy a skip names (#2469) -----------------------------------------
#
# `pkit agents adopt` serves an agent only when every required category it lacks
# has a conventional folder for `adopt` to create; for any other it refuses. So
# the skip names `adopt` only then, and otherwise the remedies that work.


def _owning_agent(root: Path, *categories: str) -> None:
    owns = "".join(f"  - <{c}>\n" for c in categories)
    _write_agent(root, "project", "gapped", f"---\nname: gapped\nowns:\n{owns}---\n\n# Gapped\n")


def test_deploy_names_adopt_for_a_category_with_a_conventional_folder(mock_kit: Path) -> None:
    _owning_agent(mock_kit, "architecture-docs")

    result = _run_deploy(mock_kit)
    assert result.returncode == 0, result.stderr
    assert "gapped: category <architecture-docs> referenced but not defined" in result.stdout
    assert "Deploy it:  pkit agents adopt gapped" in result.stdout
    assert "Conventional doc layout:      pkit agents adopt <agent>" in result.stdout


def test_deploy_names_no_adopt_for_a_category_with_no_conventional_folder(
    mock_kit: Path,
) -> None:
    """The issue's case: a project agent owning `<release-notes>`."""
    _owning_agent(mock_kit, "release-notes")

    result = _run_deploy(mock_kit)
    assert result.returncode == 0, result.stderr
    assert "gapped: category <release-notes> referenced but not defined" in result.stdout
    assert "<release-notes> has no conventional folder to create." in result.stdout
    assert "set its paths in .pkit/agents/project/overlay.yaml" in result.stdout
    assert "pkit agents reconcile --write" in result.stdout
    # Neither under the skip nor in the closing note. (The run prints the overlay's
    # path, which holds this test's name, so the bare word cannot be asserted.)
    assert "pkit agents adopt" not in result.stdout


def test_deploy_names_no_adopt_when_any_category_lacks_a_conventional_folder(
    mock_kit: Path,
) -> None:
    """`adopt` refuses an agent while one category it lacks has no folder, so the
    skip names every undefined category and the remedy of the one without."""
    _owning_agent(mock_kit, "architecture-docs", "release-notes")

    result = _run_deploy(mock_kit)
    assert result.returncode == 0, result.stderr
    assert (
        "gapped: categories <architecture-docs>, <release-notes> referenced but not defined"
        in result.stdout
    )
    assert "<release-notes> has no conventional folder to create." in result.stdout
    assert "pkit agents adopt" not in result.stdout


# --- write-carrying categories (ADR-051) -------------------------------------
#
# `process-authoring-targets` grants the core `process-author` agent write
# authority over paths only the adopter can enumerate. Three properties are
# exercised here: the explicit-`[]` form deploys the agent inert, a bare/absent
# key skips it with remediation that does NOT promise `adopt`, and an entry
# resolving into sync-managed content is refused outright.


def _write_carrying_agent(root: Path, name: str = "process-author") -> None:
    _write_agent(
        root,
        "core",
        name,
        f"---\nname: {name}\ndescription: Test.\n"
        f"owns:\n  - <{WRITE_CARRYING_CATEGORY}>\n---\n\n# Teeth\n",
    )


def _overlay(root: Path, body: str) -> None:
    (root / ".pkit" / "agents" / "project" / "overlay.yaml").write_text(body, encoding="utf-8")


def _register_capability(root: Path, name: str, *, origin: str | None) -> None:
    """Register *name* in the backbone manifest, optionally with an origin."""
    lines = [
        "schema_version: 1",
        "backbone_version: 1.0.0",
        "components:",
        "  - kind: capability",
        f"    name: {name}",
        f"    manifest: .pkit/capabilities/{name}/manifest.yaml",
    ]
    if origin is not None:
        lines.append(f"    origin: {origin}")
    (root / ".pkit" / "manifest.yaml").write_text("\n".join(lines) + "\n", encoding="utf-8")


def test_deploy_write_carrying_explicit_empty_list_deploys_inert(mock_kit: Path) -> None:
    """The shipped form: `cat: []` resolves to an empty `owns:` and the agent deploys."""
    _write_carrying_agent(mock_kit)
    _overlay(mock_kit, f"{WRITE_CARRYING_CATEGORY}: []\n")

    result = _run_deploy(mock_kit)
    assert result.returncode == 0, result.stderr
    assert "created" in result.stdout
    assert "skipped" not in result.stdout
    deployed = mock_kit / ".claude" / "agents" / "process-author.md"
    assert deployed.is_file()
    content = deployed.read_text()
    assert "owns: []" in content  # inert: owns nothing
    assert f"<{WRITE_CARRYING_CATEGORY}>" not in content  # placeholder resolved


def test_deploy_write_carrying_bare_key_skips_with_honest_remediation(mock_kit: Path) -> None:
    """A bare key (`cat:` with no value) does not resolve → the agent is skipped.

    The remediation must not advertise `pkit agents adopt`: there is no
    conventional default for paths core cannot enumerate, so adopt would refuse.
    """
    _write_carrying_agent(mock_kit)
    _overlay(mock_kit, f"{WRITE_CARRYING_CATEGORY}:\n")

    result = _run_deploy(mock_kit)
    assert result.returncode == 0, result.stderr
    assert "skipped" in result.stdout and "process-author" in result.stdout
    assert f"<{WRITE_CARRYING_CATEGORY}>" in result.stdout  # the category named
    assert "cannot serve" in result.stdout  # adopt ruled out …
    assert "pkit agents reconcile --write" in result.stdout  # … the real path named
    assert "Deploy it:  pkit agents adopt" not in result.stdout  # generic advice suppressed
    assert not (mock_kit / ".claude" / "agents" / "process-author.md").exists()


def test_deploy_write_carrying_absent_key_skips(mock_kit: Path) -> None:
    """An absent key skips exactly as a bare one does — no overlay file at all."""
    _write_carrying_agent(mock_kit)

    result = _run_deploy(mock_kit)
    assert result.returncode == 0, result.stderr
    assert "skipped" in result.stdout and "process-author" in result.stdout
    assert not (mock_kit / ".claude" / "agents" / "process-author.md").exists()


def test_deploy_write_carrying_rejects_sync_managed_path(mock_kit: Path) -> None:
    """A core area is sync-managed, so the category may not name it (ADR-051)."""
    _write_carrying_agent(mock_kit)
    _overlay(mock_kit, f"{WRITE_CARRYING_CATEGORY}:\n  - .pkit/agents/core/\n")

    result = _run_deploy(mock_kit)
    assert result.returncode == 0, result.stderr  # degrade, not abort
    assert "skipped" in result.stdout
    assert "sync-managed" in result.stdout  # the reason
    assert ".pkit/agents/core/" in result.stdout  # the offending path, named
    assert "overlay.yaml" in result.stdout  # where to fix it
    assert not (mock_kit / ".claude" / "agents" / "process-author.md").exists()


def test_deploy_write_carrying_rejects_kit_shipped_capability_subtree(mock_kit: Path) -> None:
    """A registered kit-shipped capability's own subtree is sync-managed."""
    _write_carrying_agent(mock_kit)
    _register_capability(mock_kit, "shipped-cap", origin="kit-shipped")
    _overlay(
        mock_kit,
        f"{WRITE_CARRYING_CATEGORY}:\n  - .pkit/capabilities/shipped-cap/schemas/flow.yaml\n",
    )

    result = _run_deploy(mock_kit)
    assert result.returncode == 0, result.stderr
    assert "skipped" in result.stdout and "sync-managed" in result.stdout
    assert ".pkit/capabilities/shipped-cap/schemas/flow.yaml" in result.stdout


def test_deploy_write_carrying_accepts_project_tree_in_kit_shipped_capability(
    mock_kit: Path,
) -> None:
    """`project/` inside a kit-shipped capability is adopter-owned by tier (ADR-051)."""
    _write_carrying_agent(mock_kit)
    _register_capability(mock_kit, "shipped-cap", origin="kit-shipped")
    target = ".pkit/capabilities/shipped-cap/project/process/predicates/"
    _overlay(mock_kit, f"{WRITE_CARRYING_CATEGORY}:\n  - {target}\n")

    result = _run_deploy(mock_kit)
    assert result.returncode == 0, result.stderr
    assert "created" in result.stdout
    assert "skipped" not in result.stdout
    content = (mock_kit / ".claude" / "agents" / "process-author.md").read_text()
    assert target in content


def test_deploy_write_carrying_accepts_unregistered_capability_subtree(mock_kit: Path) -> None:
    """The bootstrap window: a subtree authored but not yet registered is admissible."""
    _write_carrying_agent(mock_kit)
    _register_capability(mock_kit, "some-other-cap", origin="kit-shipped")
    target = ".pkit/capabilities/fresh-cap/schemas/renovation.yaml"
    _overlay(mock_kit, f"{WRITE_CARRYING_CATEGORY}:\n  - {target}\n")

    result = _run_deploy(mock_kit)
    assert result.returncode == 0, result.stderr
    assert "created" in result.stdout
    assert "skipped" not in result.stdout
    assert target in (mock_kit / ".claude" / "agents" / "process-author.md").read_text()


def test_deploy_write_carrying_accepts_incubated_capability_subtree(mock_kit: Path) -> None:
    """An incubated capability is adopter-owned (COR-031 D1) — admissible."""
    _write_carrying_agent(mock_kit)
    _register_capability(mock_kit, "mine", origin="incubated-in-repo")
    target = ".pkit/capabilities/mine/schemas/renovation.yaml"
    _overlay(mock_kit, f"{WRITE_CARRYING_CATEGORY}:\n  - {target}\n")

    result = _run_deploy(mock_kit)
    assert result.returncode == 0, result.stderr
    assert "created" in result.stdout
    assert target in (mock_kit / ".claude" / "agents" / "process-author.md").read_text()


def test_deploy_read_carrying_category_may_name_sync_managed_paths(mock_kit: Path) -> None:
    """The constraint guards *write* authority only.

    `architecture-docs` legitimately points at kit-shipped records (project-kit's
    own overlay does exactly that), so a non-write-carrying category must not be
    checked — otherwise shipping the constraint would break existing installs.
    """
    _write_agent(
        mock_kit,
        "core",
        "architect",
        "---\nname: architect\ndescription: Test.\nowns:\n  - <architecture-docs>\n---\n\n# Arch\n",
    )
    _overlay(mock_kit, "architecture-docs:\n  - .pkit/decisions/core/\n")

    result = _run_deploy(mock_kit)
    assert result.returncode == 0, result.stderr
    assert "created" in result.stdout
    assert ".pkit/decisions/core/" in (mock_kit / ".claude" / "agents" / "architect.md").read_text()


def test_deploy_missing_ownership_module_fails_loudly(mock_kit: Path) -> None:
    """Without the shared predicate the check cannot run — an error, never silent.

    Deploying an agent whose write grant was never validated is the outcome
    ADR-051 exists to prevent, so an absent `.pkit/lifecycle/ownership.py` leaves
    every placeholder-bearing agent undeployed, with an `error` line and a `pkit
    sync` pointer. The deploy cannot tell, so it changes nothing for the name
    (COR-013 point 8).
    """
    (mock_kit / ".pkit" / "lifecycle" / "ownership.py").unlink()
    _write_carrying_agent(mock_kit)
    _overlay(mock_kit, f"{WRITE_CARRYING_CATEGORY}: []\n")

    result = _run_deploy(mock_kit)
    assert result.returncode == 0, result.stderr  # still degrades, not aborts
    assert "error" in result.stdout
    assert "ownership.py" in result.stdout
    assert "pkit sync" in result.stdout
    assert not (mock_kit / ".claude" / "agents" / "process-author.md").exists()


# --- every category a capability's agent owns (ADR-088 point 7) --------------
#
# The check binds each category in the `owns` of an agent a capability ships, in any
# definition that names it, and refuses a grant that lies in, or holds, what sync
# overwrites, or an externally-sourced copy.

_CAPABILITY_CATEGORY = "drawing.work"


def _capability_designer(root: Path) -> None:
    """The capability `drawing`, registered so its definitions count (COR-017),
    shipping `designer`, which owns `drawing.work`."""
    cap_dir = root / ".pkit" / "capabilities" / "drawing"
    (cap_dir / "agents").mkdir(parents=True, exist_ok=True)
    (cap_dir / "package.yaml").write_text(
        "component:\n  kind: capability\n  name: drawing\n  version: 0.1.0\n", encoding="utf-8"
    )
    (cap_dir / "agents" / "designer.md").write_text(
        f"---\nname: designer\ndescription: From drawing.\nowns:\n  - <{_CAPABILITY_CATEGORY}>\n"
        "---\n\n# Designer\n",
        encoding="utf-8",
    )
    _register(root, "drawing")


@pytest.mark.parametrize("grant", [".pkit/agents/core/", ".pkit/", "."])
def test_deploy_refuses_a_capability_agent_a_grant_reaching_managed_content(
    mock_kit: Path, grant: str
) -> None:
    _capability_designer(mock_kit)
    _overlay(mock_kit, f'{_CAPABILITY_CATEGORY}: ["{grant}"]\n')

    result = _run_deploy(mock_kit)
    assert result.returncode == 0, result.stderr
    assert "skipped" in result.stdout and "designer" in result.stdout
    assert f"<{_CAPABILITY_CATEGORY}>" in result.stdout and "sync-managed" in result.stdout
    assert not (mock_kit / ".claude" / "agents" / "designer.md").exists()


def test_deploy_refuses_a_capability_agent_an_externally_sourced_copy(mock_kit: Path) -> None:
    _capability_designer(mock_kit)
    _register_capability(mock_kit, "pulled", origin="externally-sourced")
    _register(mock_kit, "drawing")  # the line above rewrites the registry
    _overlay(mock_kit, f'{_CAPABILITY_CATEGORY}: [".pkit/capabilities/pulled/scripts/"]\n')

    result = _run_deploy(mock_kit)
    assert result.returncode == 0, result.stderr
    assert "skipped" in result.stdout and ".pkit/capabilities/pulled/scripts/" in result.stdout
    assert not (mock_kit / ".claude" / "agents" / "designer.md").exists()


def test_deploy_refuses_a_projects_copy_of_a_capability_agent_alike(mock_kit: Path) -> None:
    """The project's definition wins by name, and is bound by the capability's."""
    _capability_designer(mock_kit)
    _write_agent(
        mock_kit,
        "project",
        "designer",
        f"---\nname: designer\ndescription: From project.\nreads:\n  paths:\n"
        f"    - <{_CAPABILITY_CATEGORY}>\n---\n\n# Mine\n",
    )
    _overlay(mock_kit, f'{_CAPABILITY_CATEGORY}: [".pkit/"]\n')

    result = _run_deploy(mock_kit)
    assert result.returncode == 0, result.stderr
    assert "skipped" in result.stdout and "sync-managed" in result.stdout
    assert not (mock_kit / ".claude" / "agents" / "designer.md").exists()


def test_deploy_grants_a_capability_agent_its_folder(mock_kit: Path) -> None:
    _capability_designer(mock_kit)
    _overlay(mock_kit, f'{_CAPABILITY_CATEGORY}: ["visual/"]  # pkit-written: ["visual/"]\n')

    result = _run_deploy(mock_kit)
    assert result.returncode == 0, result.stderr
    assert "skipped" not in result.stdout
    assert "visual/" in (mock_kit / ".claude" / "agents" / "designer.md").read_text()


def test_deploy_names_the_fill_commands_for_an_undefined_capability_category(
    mock_kit: Path,
) -> None:
    _capability_designer(mock_kit)

    result = _run_deploy(mock_kit)
    assert result.returncode == 0, result.stderr
    assert f"<{_CAPABILITY_CATEGORY}> is a capability's category" in result.stdout
    assert "pkit agents reconcile --write" in result.stdout
    assert "Deploy it:  pkit agents adopt designer" not in result.stdout


def test_deploy_reports_bare_optional_key_and_still_deploys(mock_kit: Path) -> None:
    """A bare optional key deploys the agent (ADR-052) and the run says so (#916)."""
    _write_agent(
        mock_kit,
        "core",
        "producer",
        "---\nname: producer\ndescription: Test.\n"
        "reads:\n  patterns:\n    - <project-conventions>\n---\n\n# Producer\n",
    )
    _overlay(mock_kit, "project-conventions:\n")

    result = _run_deploy(mock_kit)
    assert result.returncode == 0, result.stderr
    assert "warning" in result.stdout and "producer" in result.stdout
    assert "<project-conventions>" in result.stdout
    assert "skipped" not in result.stdout
    assert (mock_kit / ".claude" / "agents" / "producer.md").is_file()


def test_deploy_idempotent_reports_exists(mock_kit: Path) -> None:
    """Re-running deploy on already-deployed content reports 'exists', not 'updated'."""
    _write_agent(
        mock_kit,
        "core",
        "stable",
        "---\nname: stable\ndescription: Test.\n---\n\n# Stable\n",
    )
    first = _run_deploy(mock_kit)
    assert first.returncode == 0
    assert "created" in first.stdout

    second = _run_deploy(mock_kit)
    assert second.returncode == 0
    assert "exists" in second.stdout
    assert "created" not in second.stdout
    assert "updated" not in second.stdout


def test_deploy_emits_kit_marker_in_resolved_file(mock_kit: Path) -> None:
    """Every kit-deployed agent file carries the `managed-by` marker in frontmatter."""
    _write_agent(
        mock_kit,
        "core",
        "marked",
        "---\nname: marked\ndescription: Test.\n---\n\n# Marked\n",
    )
    _run_deploy(mock_kit)
    deployed = (mock_kit / ".claude" / "agents" / "marked.md").read_text()
    # Marker is on line 2 (line 1 is `---`).
    assert "managed-by: project-kit" in deployed
    second_line = deployed.splitlines()[1]
    assert "managed-by: project-kit" in second_line


# The adapter's workspace sentence (#2026): every body the deploy writes ends
# with it, once. `tests/test_claude_code_start_hook.py` holds it equal to the
# start hook's.
WORKSPACE_NOTE = (
    "The session scratch directory your environment names is replaced by "
    "`.agent-workspace/` at the repository root: keep every intermediate file there, "
    "never in that directory."
)


def test_deploy_ends_every_body_with_the_workspace_sentence(mock_kit: Path) -> None:
    _write_agent(
        mock_kit,
        "core",
        "noted",
        "---\nname: noted\ndescription: Test.\n---\n\n# Noted\n\nThe last paragraph.\n\n\n",
    )
    _run_deploy(mock_kit)
    deployed = (mock_kit / ".claude" / "agents" / "noted.md").read_text()
    assert deployed.endswith(f"\n\nThe last paragraph.\n\n{WORKSPACE_NOTE}\n")
    assert deployed.count(WORKSPACE_NOTE) == 1
    second = _run_deploy(mock_kit)
    assert "exists" in second.stdout and "updated" not in second.stdout


def test_deploy_adds_the_workspace_sentence_once_to_a_body_that_holds_it(
    mock_kit: Path,
) -> None:
    _write_agent(
        mock_kit,
        "core",
        "already",
        f"---\nname: already\ndescription: Test.\n---\n\n# Already\n\n{WORKSPACE_NOTE}\n",
    )
    _run_deploy(mock_kit)
    deployed = (mock_kit / ".claude" / "agents" / "already.md").read_text()
    assert deployed.count(WORKSPACE_NOTE) == 1


def test_deploy_skips_existing_user_content_without_marker(mock_kit: Path) -> None:
    """An adopter-authored agent at the same name is NOT overwritten — `skipped` status, kit's
    version is dropped.

    Regression for the silent-overwrite bug discovered in
    example-brownfield: kit's `product-manager.md` deployed over the
    adopter's pre-existing `product-manager.md`, destroying their work.
    Kit-deployed files now carry a marker; deploy refuses to overwrite
    a file that lacks the marker.
    """
    _write_agent(
        mock_kit,
        "core",
        "product-manager",
        "---\nname: product-manager\ndescription: Kit version.\n---\n\n# Kit version\n",
    )
    user_content = (
        "---\nname: product-manager\ndescription: My CA-specific PM.\n---\n\n# Adopter version\n"
    )
    user_file = mock_kit / ".claude" / "agents" / "product-manager.md"
    user_file.parent.mkdir(parents=True, exist_ok=True)
    user_file.write_text(user_content, encoding="utf-8")

    result = _run_deploy(mock_kit)
    assert result.returncode == 0
    assert "skipped" in result.stdout
    assert "carries no deploy mark" in result.stdout
    assert "the harness may run it in place of the agent product-manager" in result.stdout
    # File is untouched.
    assert user_file.read_text() == user_content


def test_deploy_updates_its_own_marked_files(mock_kit: Path) -> None:
    """A previously-deployed (marked) file gets refreshed on the next deploy when source changes."""
    _write_agent(
        mock_kit,
        "core",
        "stable",
        "---\nname: stable\ndescription: First.\n---\n\n# First\n",
    )
    _run_deploy(mock_kit)

    # Update the source so the resolved content changes.
    (mock_kit / ".pkit" / "agents" / "core" / "stable" / "stable.md").write_text(
        "---\nname: stable\ndescription: Second.\n---\n\n# Second\n",
        encoding="utf-8",
    )

    result = _run_deploy(mock_kit)
    assert result.returncode == 0
    assert "updated" in result.stdout
    assert "skipped" not in result.stdout
    content = (mock_kit / ".claude" / "agents" / "stable.md").read_text()
    assert "Second" in content


def test_deploy_picks_up_agents_from_installed_capabilities(mock_kit: Path) -> None:
    """An agent shipped by an installed capability gets deployed alongside core agents (per
    COR-017)."""
    # No core agent — just an agent inside an installed capability.
    cap_agents_dir = mock_kit / ".pkit" / "capabilities" / "evidence" / "agents"
    cap_agents_dir.mkdir(parents=True)
    _register(mock_kit, "evidence")
    (cap_agents_dir / "evidence-reviewer.md").write_text(
        "---\nname: evidence-reviewer\ndescription: From the evidence capability.\n---\n\n"
        "# Reviewer\n",
        encoding="utf-8",
    )

    result = _run_deploy(mock_kit)
    assert result.returncode == 0, result.stderr
    assert "created" in result.stdout
    deployed = mock_kit / ".claude" / "agents" / "evidence-reviewer.md"
    assert deployed.is_file()
    assert "evidence-reviewer" in deployed.read_text()


# --- storyboard references (#1101) --------------------------------------------


def _capability_agent_with_storyboards(root: Path, body: str, *entries: str) -> Path:
    """A folder-form capability agent declaring `entries`, each written beside it."""
    folder = root / ".pkit" / "capabilities" / "cap" / "agents" / "scripted"
    folder.mkdir(parents=True)
    _register(root, "cap")
    for entry in entries:
        (folder / Path(entry).name).write_text("---\nconsumers: []\n---\n# SB\n", encoding="utf-8")
    listed = "".join(f"  - {entry}\n" for entry in entries)
    (folder / "scripted.md").write_text(
        f"---\nname: scripted\ndescription: t\ntools: [Read]\nstoryboards:\n{listed}---\n\n{body}",
        encoding="utf-8",
    )
    return folder


def test_deploy_rewrites_a_sibling_storyboard_to_its_source_path(mock_kit: Path) -> None:
    """The copy in .claude/agents/ cannot resolve a bare sibling, so the deploy rebases it."""
    folder = _capability_agent_with_storyboards(
        mock_kit,
        "Load `storyboard.md` at session start; storyboard.md is the source.\n",
        "storyboard.md",
    )
    result = _run_deploy(mock_kit)
    assert result.returncode == 0, result.stderr

    source_path = ".pkit/capabilities/cap/agents/scripted/storyboard.md"
    assert _deployed_front_matter(mock_kit, "scripted")["storyboards"] == [source_path]
    deployed = (mock_kit / ".claude" / "agents" / "scripted.md").read_text(encoding="utf-8")
    assert f"Load `{source_path}` at session start; {source_path} is the source." in deployed
    # The deployed reference resolves from the project root, where the runtime reads it.
    assert (mock_kit / source_path).is_file()
    # The source keeps the portable sibling form.
    assert "  - storyboard.md\n" in (folder / "scripted.md").read_text(encoding="utf-8")


def test_deploy_rewrites_whole_tokens_only(mock_kit: Path) -> None:
    """`storyboard.md` inside a scenario file's name, or inside a longer path, is left alone."""
    _capability_agent_with_storyboards(
        mock_kit,
        "Read `storyboard.md` and `review.storyboard.md`; not `docs/storyboard.md`.\n",
        "storyboard.md",
        "review.storyboard.md",
    )
    result = _run_deploy(mock_kit)
    assert result.returncode == 0, result.stderr

    base = ".pkit/capabilities/cap/agents/scripted"
    assert _deployed_front_matter(mock_kit, "scripted")["storyboards"] == [
        f"{base}/storyboard.md",
        f"{base}/review.storyboard.md",
    ]
    deployed = (mock_kit / ".claude" / "agents" / "scripted.md").read_text(encoding="utf-8")
    expected = (
        f"Read `{base}/storyboard.md` and `{base}/review.storyboard.md`; not `docs/storyboard.md`."
    )
    assert expected in deployed


def test_deploy_leaves_a_source_path_storyboard_as_written(mock_kit: Path) -> None:
    source_path = ".pkit/capabilities/cap/agents/scripted/storyboard.md"
    _capability_agent_with_storyboards(mock_kit, f"Load `{source_path}`.\n", source_path)
    result = _run_deploy(mock_kit)
    assert result.returncode == 0, result.stderr

    assert _deployed_front_matter(mock_kit, "scripted")["storyboards"] == [source_path]
    deployed = (mock_kit / ".claude" / "agents" / "scripted.md").read_text(encoding="utf-8")
    assert f"Load `{source_path}`." in deployed


def test_committed_deployed_storyboards_resolve() -> None:
    """Every committed deployed agent's storyboards resolve from the project root and are cited."""
    from ruamel.yaml import YAML

    checked = 0
    for deployed in sorted((SOURCE_REPO / ".claude" / "agents").glob("*.md")):
        _, front, body = deployed.read_text(encoding="utf-8").split("---\n", 2)
        for entry in (YAML(typ="safe").load(front) or {}).get("storyboards") or []:
            checked += 1
            assert (SOURCE_REPO / entry).is_file(), f"{deployed.name}: {entry} does not resolve"
            assert entry in body, f"{deployed.name}: body does not cite {entry}"
    assert checked, "no deployed agent declares a storyboard — the check has nothing to hold"


def test_the_deploy_and_the_resolver_hold_one_mark_and_one_set_of_statuses() -> None:
    """The deploy reads the mark the resolver writes, and acts on the statuses it
    exits with, so each value both name is one value (ADR-087 point 4)."""
    text = RESOLVE_SCRIPT.read_text(encoding="utf-8")
    script = DEPLOY_SCRIPT.read_text(encoding="utf-8")
    for name in (
        "MARKER",
        "MARK_DEFINITION",
        "NOT_KEPT",
        "REFUSED",
        "TOOL_ACCESS_REFUSED",
        "KEEP_EARLIER",
        "CANNOT_TELL",
    ):
        in_script = re.search(rf'^{name}="?([^"\n]*)"?$', script, re.MULTILINE)
        in_resolver = re.search(rf"^{name} = (.+)$", text, re.MULTILINE)
        assert in_script is not None and in_resolver is not None, name
        assert in_script[1] == str(ast.literal_eval(in_resolver[1])), name


# --- stale-removal pass ------------------------------------------------------

# The frontmatter marker deploy-agents.sh stamps into its own deployed copies.
# Kept in sync with deploy-agents.sh's MARKER (a drift would fail these tests
# loudly, which is the intent).
_MARKER = "# managed-by: project-kit (deploy-agents.sh) — do not edit; regenerated on sync"


def _predeploy(root: Path, name: str, *, marked: bool) -> Path:
    """Place a file directly in .claude/agents/ as if a prior deploy left it."""
    dest_dir = root / ".claude" / "agents"
    dest_dir.mkdir(parents=True, exist_ok=True)
    fm = ["---"]
    if marked:
        fm.append(_MARKER)
    fm += [f"name: {name}", "---", "body"]
    dest = dest_dir / f"{name}.md"
    dest.write_text("\n".join(fm) + "\n", encoding="utf-8")
    return dest


def test_stale_marked_agent_is_pruned(mock_kit: Path) -> None:
    """A deployed agent carrying the marker whose source no longer ships is removed."""
    orphan = _predeploy(mock_kit, "orphan", marked=True)
    result = _run_deploy(mock_kit)
    assert result.returncode == 0, result.stderr
    assert not orphan.exists()
    assert "removed" in result.stdout and "orphan.md" in result.stdout


def test_unmarked_agent_is_preserved(mock_kit: Path) -> None:
    """An adopter-authored agent (no marker) is never pruned, even if unshipped."""
    mine = _predeploy(mock_kit, "myown", marked=False)
    result = _run_deploy(mock_kit)
    assert result.returncode == 0, result.stderr
    assert mine.exists()  # untouched — not ours to remove


def test_shipped_agent_survives_prune(mock_kit: Path) -> None:
    """A still-shipped agent deploys and is not swept by the prune pass."""
    _write_agent(
        mock_kit,
        "core",
        "keeper",
        "---\nname: keeper\ndescription: t\n---\n# keeper\n",
    )
    _predeploy(mock_kit, "orphan", marked=True)  # also stale, to mix
    result = _run_deploy(mock_kit)
    assert result.returncode == 0, result.stderr
    assert (mock_kit / ".claude" / "agents" / "keeper.md").exists()
    assert not (mock_kit / ".claude" / "agents" / "orphan.md").exists()


# --- per-agent model and effort (#1047) ---------------------------------------


def _deployed_front_matter(root: Path, name: str) -> dict:
    """The deployed agent's front matter, parsed."""
    from ruamel.yaml import YAML

    text = (root / ".claude" / "agents" / f"{name}.md").read_text(encoding="utf-8")
    return YAML(typ="safe").load(text.split("---\n")[1]) or {}


def _policy_agent(root: Path, name: str, policy: str = "") -> None:
    _write_agent(
        root,
        "core",
        name,
        f"---\nname: {name}\ndescription: Test.\n{policy}---\n\n# {name}\n",
    )


def test_deploy_carries_front_matter_model_and_effort(mock_kit: Path) -> None:
    _policy_agent(mock_kit, "tuned", "model: sonnet\neffort: medium\n")
    result = _run_deploy(mock_kit)
    assert result.returncode == 0, result.stderr
    fm = _deployed_front_matter(mock_kit, "tuned")
    assert fm["model"] == "sonnet"
    assert fm["effort"] == "medium"


def test_deploy_emits_nothing_when_no_policy_is_set(mock_kit: Path) -> None:
    """Absent = inherit: the deployed file carries no key, so nothing changes."""
    _policy_agent(mock_kit, "plain")
    result = _run_deploy(mock_kit)
    assert result.returncode == 0, result.stderr
    fm = _deployed_front_matter(mock_kit, "plain")
    assert "model" not in fm and "effort" not in fm


def test_deploy_overlay_override_wins_over_front_matter(mock_kit: Path) -> None:
    _policy_agent(mock_kit, "tuned", "model: opus\neffort: low\n")
    _overlay(mock_kit, "overrides:\n  tuned:\n    model: haiku\n    effort: high\n")
    result = _run_deploy(mock_kit)
    assert result.returncode == 0, result.stderr
    fm = _deployed_front_matter(mock_kit, "tuned")
    assert (fm["model"], fm["effort"]) == ("haiku", "high")


def test_deploy_override_sets_policy_on_an_agent_that_declares_none(mock_kit: Path) -> None:
    _policy_agent(mock_kit, "plain")
    _overlay(mock_kit, "overrides:\n  plain:\n    effort: xhigh\n")
    result = _run_deploy(mock_kit)
    assert result.returncode == 0, result.stderr
    fm = _deployed_front_matter(mock_kit, "plain")
    assert fm["effort"] == "xhigh"
    assert "model" not in fm


def test_deploy_override_to_inherit_drops_a_shipped_value(mock_kit: Path) -> None:
    _policy_agent(mock_kit, "tuned", "model: opus\neffort: max\n")
    _overlay(mock_kit, "overrides:\n  tuned:\n    model: inherit\n    effort: inherit\n")
    result = _run_deploy(mock_kit)
    assert result.returncode == 0, result.stderr
    fm = _deployed_front_matter(mock_kit, "tuned")
    assert "model" not in fm and "effort" not in fm


def test_deploy_policy_override_is_not_an_overlay_category(mock_kit: Path) -> None:
    """The policy keys sit beside category overrides in one block without
    becoming categories: the category still resolves, the model still lands."""
    _write_agent(
        mock_kit,
        "core",
        "qa",
        "---\nname: qa\ndescription: Test.\nowns:\n  - <code-paths>\n---\n\n# QA\n",
    )
    _overlay(
        mock_kit,
        "code-paths:\n  - src/\n"
        "overrides:\n  qa:\n    model: sonnet\n    code-paths:\n      - tests/\n",
    )
    result = _run_deploy(mock_kit)
    assert result.returncode == 0, result.stderr
    fm = _deployed_front_matter(mock_kit, "qa")
    assert fm["owns"] == ["tests/"]
    assert fm["model"] == "sonnet"


def test_deploy_refuses_to_write_a_value_the_harness_rejects(mock_kit: Path) -> None:
    """An invalid value never reaches the harness: the agent deploys, inherits,
    and the run names the value."""
    _policy_agent(mock_kit, "typo", "model: sonnet\neffort: extreme\n")
    _overlay(mock_kit, "overrides:\n  typo:\n    model: sonet\n")
    result = _run_deploy(mock_kit)
    assert result.returncode == 0, result.stderr
    assert "skipped" not in result.stdout
    fm = _deployed_front_matter(mock_kit, "typo")
    assert "model" not in fm and "effort" not in fm
    assert "warning" in result.stdout
    assert "'sonet'" in result.stdout and "overrides.typo.model" in result.stdout
    assert "'extreme'" in result.stdout


# --- the agent's tool access (COR-013 point 7, ADR-085, ADR-086) ---------------------------


def _front_matter(path: Path) -> str:
    return path.read_text(encoding="utf-8").split("---\n")[1]


def _tooled(root: Path, access: str, name: str = "tooled") -> Path:
    """Write agent *name* with *access* as its tool access; its deployed copy's path."""
    _write_agent(
        root, "core", name, f"---\nname: {name}\ndescription: Test.\n{access}---\n\n# Body\n"
    )
    return root / ".claude" / "agents" / f"{name}.md"


def test_deploy_writes_a_withheld_list_as_disallowed_tools(mock_kit: Path) -> None:
    deployed = _tooled(
        mock_kit, "withheld:\n  - Workflow  # starts work outside the session\n  - SendMessage\n"
    )
    result = _run_deploy(mock_kit)
    assert result.returncode == 0, result.stderr
    front_matter = _front_matter(deployed)
    assert "disallowedTools: [Workflow, SendMessage]\n" in front_matter
    keys = "".join(line for line in front_matter.splitlines(True) if not line.startswith("#"))
    assert "withheld" not in keys
    # The mark records the access the reader read, in the methodology's keys.
    assert '# pkit-tool-access: withheld: ["Workflow", "SendMessage"]\n' in front_matter
    assert "tools:" not in front_matter.replace("disallowedTools:", "")


@pytest.mark.parametrize(
    ("access", "written"),
    [
        ("tools: [Read, Grep]\n", "tools: [Read, Grep]\n"),
        ("tools: Read, Grep\n", "tools: [Read, Grep]\n"),
        ("tools:\n  - Read\n  - Grep  # why\n", "tools: [Read, Grep]\n"),
        ("tools: []\n", "tools: []\n"),
        ("tools:\n", "tools: []\n"),
        ("tools: Read, Agent(worker, reviewer)\n", "tools: [Read, 'Agent(worker, reviewer)']\n"),
    ],
)
def test_deploy_writes_a_grant_from_the_readers_answer(
    mock_kit: Path, access: str, written: str
) -> None:
    """Never the author's text: each entry whole, and an empty grant as an empty list."""
    deployed = _tooled(mock_kit, access)
    assert _run_deploy(mock_kit).returncode == 0
    assert written in _front_matter(deployed)


def test_deploy_writes_no_tool_key_for_a_definition_naming_neither(mock_kit: Path) -> None:
    deployed = _tooled(mock_kit, "")
    assert _run_deploy(mock_kit).returncode == 0
    front_matter = _front_matter(deployed)
    assert "tools" not in front_matter
    assert "disallowedTools" not in front_matter


@pytest.mark.parametrize(
    ("access", "cause"),
    [
        ("tools: [Read]\nwithheld: [Workflow]\n", "names both `tools` and `withheld`"),
        ("withheld: [Wrokflow]\n", "`withheld` names `Wrokflow`, which this adapter does not know"),
        ("withheld: ['Bash(rm:*)']\n", "measured to withhold only a whole built-in tool"),
        ("withheld: [Workflow]\ndisallowedTools: [Monitor]\n", "own key `disallowedTools`"),
        ("tools: [read-file]\n", "a name in a form Claude Code does not take"),
        ("tools: [Read,\n  Grep]\n", "goes on over more than one line"),
    ],
)
def test_deploy_refuses_a_tool_access_and_removes_the_earlier_copy(
    mock_kit: Path, access: str, cause: str
) -> None:
    deployed = _tooled(mock_kit, "tools: [Read]\n")
    assert _run_deploy(mock_kit).returncode == 0
    assert deployed.is_file()
    _tooled(mock_kit, access)
    result = _run_deploy(mock_kit)
    assert result.returncode == 0, result.stderr
    assert "skipped    tooled — tooled: its tool access is refused" in result.stdout
    assert cause in result.stdout
    assert "removed    .claude/agents/tooled.md (the copy deployed before" in result.stdout
    assert "Mend its tool access in .pkit/agents/core/tooled/tooled.md" in result.stdout
    assert "1 agent(s) refused for their tool access" in result.stdout
    assert not deployed.exists()


def test_deploy_refuses_a_tool_access_before_an_undefined_category(mock_kit: Path) -> None:
    """The refusal removes the earlier copy whatever else the definition gets wrong."""
    deployed = _tooled(mock_kit, "tools: [Read]\n")
    assert _run_deploy(mock_kit).returncode == 0
    _tooled(mock_kit, "tools: [Read]\nwithheld: []\nowns:\n  - <no-such-category>\n")
    result = _run_deploy(mock_kit)
    assert "its tool access is refused" in result.stdout
    assert "no-such-category" not in result.stdout
    assert not deployed.exists()


def test_deploy_leaves_an_adopters_own_copy_of_a_refused_agent(mock_kit: Path) -> None:
    deployed = _tooled(mock_kit, "tools: [Read]\nwithheld: [Workflow]\n")
    deployed.parent.mkdir(parents=True, exist_ok=True)
    deployed.write_text("---\nname: tooled\n---\nThe adopter's own.\n", encoding="utf-8")
    result = _run_deploy(mock_kit)
    assert "carries no deploy mark, so the deploy leaves it" in result.stdout
    assert "removed" not in result.stdout
    assert deployed.read_text(encoding="utf-8") == "---\nname: tooled\n---\nThe adopter's own.\n"


def test_deploy_without_the_reader_skips_and_keeps_the_earlier_copy(mock_kit: Path) -> None:
    """A tree with no reader cannot tell a refused access from a sound one, so the agent is
    skipped as any other skip is, and its earlier copy stays."""
    deployed = _tooled(mock_kit, "tools: [Read]\n")
    assert _run_deploy(mock_kit).returncode == 0
    (mock_kit / ".pkit" / "agents" / "tool_access.py").unlink()
    (mock_kit / ".pkit" / "agents" / "core" / "tooled" / "tooled.md").write_text(
        "---\nname: tooled\ndescription: Changed.\ntools: [Read]\n---\n\n# Body\n",
        encoding="utf-8",
    )
    result = _run_deploy(mock_kit)
    assert result.returncode == 0, result.stderr
    assert "cannot read the agent's tool access" in result.stdout
    assert "pkit sync" in result.stdout
    assert "removed" not in result.stdout
    assert "description: Test." in deployed.read_text(encoding="utf-8")


@pytest.mark.parametrize(
    ("declaration", "cause"),
    [
        (None, "tool-access.json, is not there"),
        ('{"schema_version": 2}', "cannot be read: its schema version is 2"),
    ],
)
def test_deploy_without_a_declaration_it_reads_skips_and_keeps_the_earlier_copy(
    mock_kit: Path, declaration: str | None, cause: str
) -> None:
    """With no declaration of tool access it reads, the deploy cannot tell what Claude Code
    can enforce, so the agent is skipped as any other skip is, and its earlier copy stays."""
    deployed = _tooled(mock_kit, "withheld: [Workflow]\n")
    assert _run_deploy(mock_kit).returncode == 0
    path = mock_kit / ".pkit" / "adapters" / "claude-code" / "tool-access.json"
    if declaration is None:
        path.unlink()
    else:
        path.write_text(declaration, encoding="utf-8")
    _tooled(mock_kit, "withheld: [Wrokflow]\n")
    result = _run_deploy(mock_kit)
    assert result.returncode == 0, result.stderr
    assert "cannot check the agent's tool access" in result.stdout
    assert cause in result.stdout
    assert "removed" not in result.stdout
    assert "disallowedTools: [Workflow]" in deployed.read_text(encoding="utf-8")


# --- the picker's agent, and the copies that are not its (ADR-087) ------------------------


def _copy_lines(root: Path, name: str) -> list[str]:
    """The first lines of the deployed copy of *name*: the opening, the mark, and the
    three lines beside the mark."""
    text = (root / ".claude" / "agents" / f"{name}.md").read_text(encoding="utf-8")
    return text.splitlines()[:5]


def test_the_mark_records_the_definition_its_digest_and_its_tool_access(mock_kit: Path) -> None:
    import hashlib

    deployed = _tooled(mock_kit, "withheld: [Workflow]\n")
    assert _run_deploy(mock_kit).returncode == 0
    source = mock_kit / ".pkit" / "agents" / "core" / "tooled" / "tooled.md"
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    assert _copy_lines(mock_kit, "tooled") == [
        "---",
        _MARKER,
        "# pkit-definition: core",
        f"# pkit-digest: sha256:{digest}",
        '# pkit-tool-access: withheld: ["Workflow"]',
    ]
    assert deployed.is_file()


def test_an_unregistered_capabilitys_agent_is_not_deployed_and_its_copy_goes(
    mock_kit: Path,
) -> None:
    """Uninstalled, a capability's folder may stay on disk: the deploy then removes its
    copies, and writes the definition another place ships (COR-017, ADR-087 point 4)."""
    _write_area_agent(mock_kit, "core", "shared")
    _write_capability_agent(mock_kit, "kept-on-disk", "shared", "kept-on-disk")
    _write_capability_agent(mock_kit, "kept-on-disk", "lonely", "kept-on-disk")
    assert _run_deploy(mock_kit).returncode == 0
    assert _deployed_description(mock_kit, "lonely") == "From kept-on-disk."

    (mock_kit / ".pkit" / "manifest.yaml").write_text(
        "schema_version: 1\nbackbone_version: 1.0.0\ncomponents: []\n", encoding="utf-8"
    )
    result = _run_deploy(mock_kit)

    assert result.returncode == 0, result.stderr
    assert not (mock_kit / ".claude" / "agents" / "lonely.md").exists()
    assert "removed    .claude/agents/lonely.md (lonely has no agent)" in result.stdout
    assert _deployed_description(mock_kit, "shared") == "From core."


def test_the_projects_choice_between_two_capabilities_deploys(mock_kit: Path) -> None:
    _write_capability_agent(mock_kit, "a-cap", "twin", "a-cap")
    _write_capability_agent(mock_kit, "b-cap", "twin", "b-cap")
    manifest = mock_kit / ".pkit" / "manifest.yaml"
    manifest.write_text(
        manifest.read_text(encoding="utf-8") + "agent_choices:\n  twin: b-cap\n", "utf-8"
    )
    assert _run_deploy(mock_kit).returncode == 0
    assert _deployed_description(mock_kit, "twin") == "From b-cap."


def test_the_order_between_capabilities_is_by_code_points_under_any_locale(
    mock_kit: Path,
) -> None:
    """`a-z` comes before `ab` by code points; a locale's collation that ignores the
    hyphen would put `ab` first."""
    _write_capability_agent(mock_kit, "ab", "twin", "ab")
    _write_capability_agent(mock_kit, "a-z", "twin", "a-z")
    script = mock_kit / ".pkit" / "adapters" / "claude-code" / "deploy-agents.sh"
    result = subprocess.run(
        ["bash", str(script)],
        cwd=mock_kit,
        capture_output=True,
        text=True,
        check=False,
        env={**os.environ, "LC_ALL": "en_US.UTF-8", "LANG": "en_US.UTF-8"},
    )
    assert result.returncode == 0, result.stderr
    assert _deployed_description(mock_kit, "twin") == "From a-z."


def test_a_skipped_definition_yields_to_the_next_place(mock_kit: Path) -> None:
    _write_area_agent(mock_kit, "core", "shared")
    _write_capability_agent(mock_kit, "my-cap", "shared", "my-cap")
    state = mock_kit / ".pkit" / "capabilities" / "my-cap" / "project" / "manifest.yaml"
    state.parent.mkdir(parents=True)
    state.write_text(
        "backend_state:\n  skipped:\n    - kind: agent\n      name: shared\n", encoding="utf-8"
    )
    assert _run_deploy(mock_kit).returncode == 0
    assert _deployed_description(mock_kit, "shared") == "From core."


def test_a_name_it_cannot_tell_is_left_as_it_is_and_the_rest_deploy(mock_kit: Path) -> None:
    """A registry with a merge conflict decides nothing a capability ships: its copy
    stays, an error line names why, and the run exits 0 (ADR-087 point 4)."""
    _write_capability_agent(mock_kit, "my-cap", "from-cap", "my-cap")
    _write_area_agent(mock_kit, "project", "mine")
    assert _run_deploy(mock_kit).returncode == 0
    before = (mock_kit / ".claude" / "agents" / "from-cap.md").read_bytes()
    (mock_kit / ".pkit" / "manifest.yaml").write_text("components: [\n", encoding="utf-8")
    _write_area_agent(mock_kit, "core", "new-core")

    result = _run_deploy(mock_kit)

    assert result.returncode == 0, result.stderr
    assert "error      from-cap — cannot tell which is the agent" in result.stdout
    assert (mock_kit / ".claude" / "agents" / "from-cap.md").read_bytes() == before
    assert (mock_kit / ".claude" / "agents" / "new-core.md").is_file()
    assert (mock_kit / ".claude" / "agents" / "mine.md").is_file()


def test_both_layouts_refuse_the_agent_and_remove_its_copy(mock_kit: Path) -> None:
    _write_area_agent(mock_kit, "project", "twice")
    assert _run_deploy(mock_kit).returncode == 0
    flat = mock_kit / ".pkit" / "agents" / "project" / "twice.md"
    flat.write_text("---\nname: twice\ndescription: Flat.\n---\n", encoding="utf-8")
    _write_area_agent(mock_kit, "core", "twice")

    result = _run_deploy(mock_kit)

    assert result.returncode == 0, result.stderr
    assert "ships two texts of it" in result.stdout
    assert not (mock_kit / ".claude" / "agents" / "twice.md").exists()


def test_a_definition_naming_another_agent_is_refused(mock_kit: Path) -> None:
    _write_agent(mock_kit, "core", "named", "---\nname: other\ndescription: Test.\n---\n\n# Body\n")
    result = _run_deploy(mock_kit)
    assert result.returncode == 0, result.stderr
    assert "its front matter names the agent 'other', not 'named'" in result.stdout
    assert not (mock_kit / ".claude" / "agents" / "named.md").exists()


def test_a_refused_text_keeps_the_earlier_copy_where_it_gives_nothing_more(
    mock_kit: Path,
) -> None:
    """A gap in the overlay refuses the current text; the earlier copy gives no tool it
    does not, so it stays, and is said not to be of the current text."""
    deployed = _tooled(mock_kit, "tools: [Read]\n")
    assert _run_deploy(mock_kit).returncode == 0
    _tooled(mock_kit, "tools: [Read, Grep]\nowns:\n  - <undefined-category>\n")

    result = _run_deploy(mock_kit)

    assert result.returncode == 0, result.stderr
    assert "kept       .claude/agents/tooled.md — written from an earlier text" in result.stdout
    assert '# pkit-tool-access: tools: ["Read"]' in deployed.read_text(encoding="utf-8")


def test_a_refused_text_removes_an_earlier_copy_that_gives_more(mock_kit: Path) -> None:
    deployed = _tooled(mock_kit, "tools: [Read, Grep]\n")
    assert _run_deploy(mock_kit).returncode == 0
    _tooled(mock_kit, "tools: [Read]\nowns:\n  - <undefined-category>\n")

    result = _run_deploy(mock_kit)

    assert result.returncode == 0, result.stderr
    assert not deployed.exists()
    assert "removed    .claude/agents/tooled.md" in result.stdout


def test_cores_copy_does_not_stand_in_for_a_refused_capability_definition(
    mock_kit: Path,
) -> None:
    """A refused agent stays the agent: the copy written from core's definition is not
    its, so it goes (COR-013 point 8)."""
    _write_area_agent(mock_kit, "core", "shared")
    assert _run_deploy(mock_kit).returncode == 0
    cap = _write_capability_agent(mock_kit, "my-cap", "shared", "my-cap")
    cap.write_text("---\nname: shared\nowns:\n  - <undefined-category>\n---\n\n# shared\n", "utf-8")

    result = _run_deploy(mock_kit)

    assert result.returncode == 0, result.stderr
    assert not (mock_kit / ".claude" / "agents" / "shared.md").exists()


# --- the statement of the overlay's values (COR-075, ADR-110) -----------------------


def _resolver_constant(name: str) -> str:
    text = RESOLVE_SCRIPT.read_text(encoding="utf-8")
    found = re.search(rf"^{name} = (\(.*?\n\)|\"[^\n]*\")$", text, re.MULTILINE | re.DOTALL)
    assert found is not None, name
    return str(ast.literal_eval(found[1]))


def _stated(deployed: Path) -> tuple[str, dict, str]:
    """The deployed copy's mark payload, the mapping its statement shows, and its body
    after the front matter."""
    text = deployed.read_text(encoding="utf-8")
    _, front, body = text.split("---\n", 2)
    payload = next(
        line[len("# pkit-overlay: ") :]
        for line in front.splitlines()
        if line.startswith("# pkit-overlay: ")
    )
    block = re.search(r"\n(`{3,})json\n(.*?)\n\1\n", body, re.DOTALL)
    assert block is not None, body
    return payload, json.loads(block[2]), body


def _named_agent(root: Path, name: str, front: str, body: str = "# Body\n") -> Path:
    _write_agent(root, "core", name, f"---\nname: {name}\n{front}---\n\n{body}")
    return root / ".claude" / "agents" / f"{name}.md"


def test_the_body_opens_with_the_statement_of_each_category_named(mock_kit: Path) -> None:
    deployed = _named_agent(
        mock_kit,
        "teller",
        "description: Reads <in-description>.\n"
        f"owns:\n  - <{WRITE_CARRYING_CATEGORY}>\n"
        "reads:\n  paths:\n    - <folder>\n  records:\n    - <records>\n"
        "  patterns:\n    - <glob>\n    - <unset>\n",
    )
    _overlay(
        mock_kit,
        f"{WRITE_CARRYING_CATEGORY}: []\nfolder: docs/\nrecords: [ADR-1]\n"
        "glob: ['**/*.md']\noverrides:\n  teller:\n    folder: [own/]\n",
    )

    result = _run_deploy(mock_kit)

    assert result.returncode == 0, result.stderr
    payload, shown, body = _stated(deployed)
    expected = {
        WRITE_CARRYING_CATEGORY: [],
        "folder": ["own/"],
        "records": ["ADR-1"],
        "glob": ["**/*.md"],
        "unset": None,
    }
    assert shown == expected
    assert json.loads(payload) == expected
    assert body.lstrip("\n").startswith(_resolver_constant("STATEMENT_OPENING"))
    assert _resolver_constant("STATEMENT_REQUEST") in body
    assert ".agent-workspace/" in body
    assert "Reads <in-description>." in _front_matter(deployed)


def test_a_body_naming_no_category_has_no_statement(mock_kit: Path) -> None:
    deployed = _named_agent(mock_kit, "plain", "description: Test.\n")
    assert _run_deploy(mock_kit).returncode == 0
    text = deployed.read_text(encoding="utf-8")
    assert _resolver_constant("STATEMENT_OPENING") not in text
    assert "# pkit-overlay: {}" in text


def test_no_value_closes_the_statements_fence(mock_kit: Path) -> None:
    deployed = _named_agent(mock_kit, "fenced", "reads:\n  paths:\n    - <odd>\n")
    _overlay(mock_kit, "odd: ['a````b', 'c‮d', 'e​f']\n")
    assert _run_deploy(mock_kit).returncode == 0
    _payload, shown, body = _stated(deployed)
    assert shown == {"odd": ["a````b", "c‮d", "e​f"]}
    assert "`````json" in body
    assert "‮" not in body and "​" not in body


def test_an_entry_written_as_a_list_is_warned_of_and_deployed(mock_kit: Path) -> None:
    deployed = _named_agent(mock_kit, "listed", "reads:\n  paths:\n    - <cat>\n")
    _overlay(mock_kit, "cat:\n  - [a, b]\n  - ~\n  - docs/\n")
    result = _run_deploy(mock_kit)
    assert result.returncode == 0, result.stderr
    assert result.stdout.count("overlay value cat") == 2  # the list, and the null
    _payload, shown, _body = _stated(deployed)
    assert shown == {"cat": ['["a","b"]', "docs/"]}


@pytest.mark.parametrize(
    "text",
    [
        "cat: [a]\ncat: [b]\n",
        "cat: [a\n",
        "- a\n",
        "overrides: [a]\n",
        "overrides:\n  someone-else: [a]\n",
    ],
    ids=["key-twice", "no-parse", "top-list", "overrides-list", "other-agents-override"],
)
def test_an_overlay_that_does_not_read_changes_no_copy(mock_kit: Path, text: str) -> None:
    """Every copy is left as it is, the error named for each name, the last case for
    every agent and not only the one overridden (ADR-110 point 1)."""
    first = _named_agent(mock_kit, "first", "reads:\n  paths:\n    - <cat>\n")
    second = _named_agent(mock_kit, "second", "description: Test.\n")
    _overlay(mock_kit, "cat: [docs/]\n")
    assert _run_deploy(mock_kit).returncode == 0
    before = (first.read_bytes(), second.read_bytes())
    _overlay(mock_kit, text)

    result = _run_deploy(mock_kit)

    assert result.returncode == 0, result.stderr
    assert (first.read_bytes(), second.read_bytes()) == before
    assert result.stdout.count("error") >= 2
    assert "its deployed copy is left as it is" in result.stdout


# --- the kept copy (ADR-110 point 5) ------------------------------------------------


def _refuse_text(root: Path, name: str, front: str) -> None:
    """Rewrite *name*'s definition so an undefined required category refuses it."""
    _named_agent(root, name, f"{front}needs:\n  - <undefined-category>\n")


def test_a_copy_whose_mapping_is_the_overlays_is_kept(mock_kit: Path) -> None:
    front = "reads:\n  paths:\n    - <cat>\n"
    deployed = _named_agent(mock_kit, "keeper", front)
    _overlay(mock_kit, "cat: [docs/]\n")
    assert _run_deploy(mock_kit).returncode == 0
    _refuse_text(mock_kit, "keeper", front)

    result = _run_deploy(mock_kit)

    assert result.returncode == 0, result.stderr
    assert "kept       .claude/agents/keeper.md" in result.stdout
    assert deployed.is_file()


@pytest.mark.parametrize(
    "now",
    ["cat: [other/]\n", "cat: [docs]\n", "cat:\n", ""],
    ids=["another-value", "docs-not-docs-slash", "bare", "absent"],
)
def test_a_copy_whose_mapping_differs_is_removed_naming_why(mock_kit: Path, now: str) -> None:
    front = "reads:\n  paths:\n    - <cat>\n"
    deployed = _named_agent(mock_kit, "stale", front)
    _overlay(mock_kit, "cat: [docs/]\n")
    assert _run_deploy(mock_kit).returncode == 0
    _overlay(mock_kit, now)
    _refuse_text(mock_kit, "stale", front)

    result = _run_deploy(mock_kit)

    assert result.returncode == 0, result.stderr
    assert not deployed.exists()
    assert "the overlay now gives <cat> otherwise than it states" in result.stdout
    assert "not kept: " not in result.stdout


def test_a_copy_deployed_before_the_statement_is_removed_on_a_refusal(mock_kit: Path) -> None:
    deployed = _named_agent(mock_kit, "older", "description: Test.\n")
    assert _run_deploy(mock_kit).returncode == 0
    text = deployed.read_text(encoding="utf-8")
    deployed.write_text(re.sub(r"(?m)^# pkit-overlay: .*\n", "", text), encoding="utf-8")
    _refuse_text(mock_kit, "older", "description: Test.\n")

    result = _run_deploy(mock_kit)

    assert result.returncode == 0, result.stderr
    assert not deployed.exists()
    assert "as a copy deployed before the statement" in result.stdout


def test_a_copy_recording_a_grant_sync_overwrites_is_removed(mock_kit: Path) -> None:
    """Refused for its name, before the check of write grants is met, the earlier copy
    whose recorded write grant reaches what sync overwrites is not kept."""
    front = f"owns:\n  - <{WRITE_CARRYING_CATEGORY}>\n"
    deployed = _named_agent(mock_kit, "granted", front)
    _overlay(mock_kit, f"{WRITE_CARRYING_CATEGORY}: [src/]\n")
    assert _run_deploy(mock_kit).returncode == 0
    reaching = ".pkit/agents/core/"
    text = deployed.read_text(encoding="utf-8").replace('["src/"]', f'["{reaching}"]')
    deployed.write_text(text, encoding="utf-8")
    _overlay(mock_kit, f"{WRITE_CARRYING_CATEGORY}: [{reaching}]\n")
    _write_agent(mock_kit, "core", "granted", f"---\nname: someone-else\n{front}---\n\n# B\n")

    result = _run_deploy(mock_kit)

    assert result.returncode == 0, result.stderr
    assert not deployed.exists()
    assert "reaches what sync overwrites" in result.stdout
