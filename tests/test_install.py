"""Tests for `pkit init` (the Python port of the bash dispatcher's `cmd_init`).

The tests use pytest's `tmp_path` fixture to install into a fresh
directory each time, then assert the expected tree shape per the
bash dispatcher's behaviour. Adapter primitives (`merge-settings.sh`,
`deploy-skills.sh`) are stubbed via the `stub_adapter_primitives`
fixture (declared with `usefixtures`) for tests that care about pure
file layout — they're invoked separately and need a real
`.claude/settings.json` baseline to be meaningful.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

import click
import pytest
from click.testing import CliRunner

from project_kit import agents_overlay, harness_support, install, router, session_guard
from project_kit.cli import main


@pytest.fixture
def tmp_target(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Create an empty git repo at `tmp_path` so `find_target_root` resolves it."""
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    monkeypatch.chdir(tmp_path)
    return tmp_path


@pytest.fixture
def stub_adapter_primitives(monkeypatch: pytest.MonkeyPatch) -> None:
    """Bypass the adapter shell scripts during install tests.

    `_run_adapter_primitive` is the seam where the bash primitives are
    invoked. Tests assert tree shape; primitives are out of scope.
    """

    def _noop(_script: Path, _ctx: install.InstallContext, *_args: str) -> None:
        return None

    monkeypatch.setattr(install, "_run_adapter_primitive", _noop)


@pytest.mark.usefixtures("stub_adapter_primitives")
def test_install_kit_writes_expected_top_level_layout(tmp_target: Path) -> None:
    install.install_kit(tmp_target)

    pkit_dir = tmp_target / ".pkit"
    assert pkit_dir.is_dir()

    for area in install.PROPAGATED_AREAS:
        assert (pkit_dir / area).is_dir(), f"area '{area}' not installed"

    # Schemas area is part of PROPAGATED_AREAS — its `_defs/refs.schema.json`
    # carries shared $defs (source block, reference_token) that every
    # capability-shipped schema cross-references. Without this area
    # propagating, every installed capability with schemas would fail
    # validation in the adopter.
    assert (pkit_dir / "schemas" / "_defs" / "refs.schema.json").is_file()


@pytest.mark.usefixtures("stub_adapter_primitives")
def test_install_kit_records_the_target_first_and_the_completion_last(
    tmp_target: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """First install records the backbone's two states in a transition's order: the
    target before it copies anything, the completion after provisioning, last. It
    registers each adapter after the copy and records it at the version its copy
    ships (ADR-065 points 2 and 4)."""
    from project_kit import manifest

    version = manifest.read_kit_version(install.find_source_kit())
    seen: list[tuple[str, tuple[str, str | None] | None]] = []

    def states() -> tuple[str, str | None] | None:
        recorded = manifest.read_backbone_manifest(tmp_target)
        return None if recorded is None else (recorded.backbone_version, recorded.completed_version)

    real_area, real_provision = install._install_area, install.provision_query_commands

    def area(*args: Any, **kwargs: Any) -> None:
        seen.append(("copy", states()))
        real_area(*args, **kwargs)

    def provision(*args: Any, **kwargs: Any) -> None:
        seen.append(("provisioning", states()))
        real_provision(*args, **kwargs)

    monkeypatch.setattr(install, "_install_area", area)
    monkeypatch.setattr(install, "provision_query_commands", provision)

    install.install_kit(tmp_target)

    assert seen[0] == ("copy", (version, None))
    assert seen[-1] == ("provisioning", (version, None))
    assert states() == (version, version)
    recorded = manifest.read_backbone_manifest(tmp_target)
    assert recorded is not None
    adapters = [c for c in recorded.components if c.kind == "adapter"]
    assert adapters, "every adapter the copy placed is registered"
    for entry in adapters:
        shipped = manifest.read_component_package(
            tmp_target / ".pkit" / "adapters" / entry.name / "package.yaml"
        )
        record = manifest.read_component_manifest(tmp_target / entry.manifest)
        assert shipped is not None and record is not None
        assert record.version == shipped[0]


@pytest.mark.usefixtures("stub_adapter_primitives")
def test_install_kit_copies_decisions_core(tmp_target: Path) -> None:
    install.install_kit(tmp_target)
    cor_files = list((tmp_target / ".pkit" / "decisions" / "core").glob("COR-*.md"))
    assert cor_files, "no COR-*.md records were copied into decisions/core/"


@pytest.mark.usefixtures("stub_adapter_primitives")
def test_install_kit_stubs_empty_project_directories(tmp_target: Path) -> None:
    install.install_kit(tmp_target)
    project_dir = tmp_target / ".pkit" / "decisions" / "project"
    assert project_dir.is_dir()
    assert (project_dir / ".gitkeep").is_file()


@pytest.mark.usefixtures("stub_adapter_primitives")
def test_install_kit_stubs_scratchpad_state_folders(tmp_target: Path) -> None:
    """Per COR-012, scratchpad state folders are adopter-owned. Init must
    create them empty (with .gitkeep) so the layout is there; the source
    kit's own scratchpad content must not propagate."""
    install.install_kit(tmp_target)
    scratchpad = tmp_target / ".pkit" / "scratchpad"
    for state_dir in ("active", "done", "dropped"):
        assert (scratchpad / state_dir).is_dir(), f"state folder '{state_dir}' not stubbed"
        assert (scratchpad / state_dir / ".gitkeep").is_file(), (
            f"state folder '{state_dir}' missing .gitkeep"
        )


@pytest.mark.usefixtures("stub_adapter_primitives")
def test_install_kit_does_not_propagate_scratchpad_notes(tmp_target: Path) -> None:
    """Source kit may have its own scratchpad notes (project-kit self-
    hosts). Those are adopter-owned content from sync's perspective and
    must not appear in a fresh adopter install."""
    install.install_kit(tmp_target)
    done_dir = tmp_target / ".pkit" / "scratchpad" / "done"
    notes = [p for p in done_dir.iterdir() if p.name != ".gitkeep"]
    assert not notes, f"unexpected scratchpad notes propagated: {[p.name for p in notes]}"


@pytest.mark.usefixtures("stub_adapter_primitives")
def test_install_kit_copies_scratchpad_readme(tmp_target: Path) -> None:
    """The area README is kit-owned per COR-012 and propagates on init."""
    install.install_kit(tmp_target)
    readme = tmp_target / ".pkit" / "scratchpad" / "README.md"
    assert readme.is_file(), "scratchpad README not propagated"


@pytest.mark.usefixtures("stub_adapter_primitives")
def test_install_kit_creates_agents_area_with_readme_and_subdirs(tmp_target: Path) -> None:
    """Per COR-013, the agents area is universal-variant. Init creates the
    README (core-shipped) + core/ (core-shipped) + project/ (stubbed)."""
    install.install_kit(tmp_target)
    agents = tmp_target / ".pkit" / "agents"
    assert (agents / "README.md").is_file(), "agents README not propagated"
    assert (agents / "core").is_dir(), "agents/core/ not created"
    assert (agents / "project").is_dir(), "agents/project/ not stubbed"
    assert (agents / "project" / ".gitkeep").is_file(), "agents/project/.gitkeep not stubbed"


@pytest.mark.parametrize("dry_run", [False, True], ids=["run", "dry-run"])
def test_the_seeding_step_creates_only_what_is_missing(tmp_path: Path, dry_run: bool) -> None:
    """One seeding step, for first install and a version transition: it creates each
    seed path that is missing, a shipped capability's `project/` folder included,
    and writes over none that exists (ADR-065 point 11). A dry run writes nothing."""
    target = tmp_path / "target"
    overlay = target / ".pkit" / "agents" / "project" / "overlay.yaml"
    overlay.parent.mkdir(parents=True)
    overlay.write_text("workflow-docs: []\n", encoding="utf-8")
    ctx = install.InstallContext(
        target_root=target, source_kit=install.find_source_kit(), dry_run=dry_run
    )

    install.seed_missing_paths(ctx, capabilities=["evidence"])

    assert overlay.read_text(encoding="utf-8") == "workflow-docs: []\n"
    seeded = (
        target / ".pkit" / "decisions" / "project" / ".gitkeep",
        target / ".pkit" / "scratchpad" / "done" / ".gitkeep",
        target / ".pkit" / "adapters" / "claude-code" / "settings" / "project" / "settings.json",
        target / ".pkit" / "capabilities" / "evidence" / "project" / ".gitkeep",
    )
    for path in seeded:
        assert path.is_file() is not dry_run, path


@pytest.mark.usefixtures("stub_adapter_primitives")
def test_install_kit_copies_pkit_dispatcher_executable(tmp_target: Path) -> None:
    install.install_kit(tmp_target)
    pkit_bin = tmp_target / ".pkit" / "cli" / "pkit"
    assert pkit_bin.is_file()
    # Owner-execute bit set.
    assert pkit_bin.stat().st_mode & 0o100


@pytest.mark.usefixtures("stub_adapter_primitives")
def test_install_kit_seeds_adapter_project_settings(tmp_target: Path) -> None:
    install.install_kit(tmp_target)
    settings = (
        tmp_target / ".pkit" / "adapters" / "claude-code" / "settings" / "project" / "settings.json"
    )
    assert settings.is_file()
    content = settings.read_text(encoding="utf-8")
    assert '"permissions"' in content
    assert '"allow": []' in content


@pytest.mark.usefixtures("stub_adapter_primitives")
def test_install_kit_refuses_when_pkit_dir_already_exists(tmp_target: Path) -> None:
    """A bare `.pkit/` (no install markers) is named as not an install (#913)."""
    (tmp_target / ".pkit").mkdir()
    with pytest.raises(
        click.ClickException, match=r"\.pkit/ exists but is not a project-kit install"
    ):
        install.install_kit(tmp_target)


@pytest.mark.usefixtures("stub_adapter_primitives")
def test_install_kit_refuses_existing_install_pointing_to_sync(tmp_target: Path) -> None:
    (tmp_target / ".pkit").mkdir()
    (tmp_target / ".pkit" / "manifest.yaml").write_text("backbone_version: 1.0.0\n")
    with pytest.raises(click.ClickException, match=r"already a project-kit project"):
        install.install_kit(tmp_target)


@pytest.mark.usefixtures("stub_adapter_primitives")
def test_install_kit_refuses_pkit_file_cleanly(tmp_target: Path) -> None:
    """A `.pkit` that is a file used to crash later in `mkdir`; now refused (#913)."""
    (tmp_target / ".pkit").write_text("not a directory\n")
    with pytest.raises(click.ClickException, match=r"not a directory"):
        install.install_kit(tmp_target)


# Note: the bash dispatcher's `_refuse_if_target_is_source` guard is
# defensive — `.pkit/` always exists in the source repo, so the
# already-initialised guard fires first. The Python port preserves both
# guards in the same order for parity. The target-is-source case is not
# directly testable without manually circumventing the first guard.


@pytest.mark.usefixtures("stub_adapter_primitives")
def test_install_kit_dry_run_writes_nothing(tmp_target: Path) -> None:
    install.install_kit(tmp_target, dry_run=True)
    # In dry-run, .pkit/ should not have been created.
    assert not (tmp_target / ".pkit").exists()


def _a_candidates_source(tmp_path_factory: pytest.TempPathFactory, candidate: str) -> Path:
    """A copy of this source whose bundle records the release candidate *candidate*,
    as a candidate's own pkit carries it."""
    source = tmp_path_factory.mktemp("candidate") / ".pkit"
    shutil.copytree(install.find_source_kit(), source, ignore=shutil.ignore_patterns("__pycache__"))
    (source / "VERSION").write_text(f"{candidate}\n", encoding="utf-8")
    return source


@pytest.mark.usefixtures("stub_adapter_primitives")
@pytest.mark.parametrize("dry_run", [False, True], ids=["run", "dry-run"])
def test_an_init_by_a_candidate_refuses_and_writes_nothing(
    tmp_target: Path,
    tmp_path_factory: pytest.TempPathFactory,
    monkeypatch: pytest.MonkeyPatch,
    dry_run: bool,
) -> None:
    """`pkit init` run by a release candidate refuses, before anything is written and
    under `--dry-run` too, unless routing is bypassed. Its message names the
    bypass and the install of the latest release (ADR-089 point 7)."""
    source = _a_candidates_source(tmp_path_factory, "3.0.0rc1")
    monkeypatch.setattr(install, "find_source_kit", lambda: source)
    monkeypatch.delenv(router._BYPASS_ENV, raising=False)

    with pytest.raises(click.ClickException) as refused:
        install.install_kit(tmp_target, dry_run=dry_run)

    message = " ".join(refused.value.message.split())
    assert "refusing to install pkit 3.0.0rc1" in message
    assert "`PKIT_NO_ROUTE=1 pkit init`" in message
    assert "Nothing was written" in message
    assert not (tmp_target / ".pkit").exists()


@pytest.mark.usefixtures("stub_adapter_primitives")
def test_an_init_by_a_candidate_with_routing_bypassed_pins_the_project_last(
    tmp_target: Path,
    tmp_path_factory: pytest.TempPathFactory,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """With routing bypassed, an `init` run by a candidate installs the project and
    pins it at the candidate, after it records the completion, through the pin's
    one writer (ADR-089 point 7, ADR-064 point 3)."""
    from project_kit import manifest

    source = _a_candidates_source(tmp_path_factory, "3.0.0rc1")
    monkeypatch.setattr(install, "find_source_kit", lambda: source)
    monkeypatch.setenv(router._BYPASS_ENV, "1")
    completed_at_pin: list[str | None] = []
    real_write = install.write_version_pin

    def _write(root: Path, version: str | None) -> None:
        recorded = manifest.read_backbone_manifest(root)
        completed_at_pin.append(recorded.completed_version if recorded is not None else None)
        real_write(root, version)

    monkeypatch.setattr(install, "write_version_pin", _write)

    install.install_kit(tmp_target)

    assert router.read_version_pin(tmp_target) == "3.0.0rc1"
    assert completed_at_pin == ["3.0.0rc1"]
    assert "pinned       .pkit/version-pin -> 3.0.0rc1" in capsys.readouterr().out


@pytest.mark.usefixtures("stub_adapter_primitives")
def test_an_init_by_a_candidate_dry_run_says_it_would_pin_and_writes_nothing(
    tmp_target: Path,
    tmp_path_factory: pytest.TempPathFactory,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = _a_candidates_source(tmp_path_factory, "3.0.0rc1")
    monkeypatch.setattr(install, "find_source_kit", lambda: source)
    monkeypatch.setenv(router._BYPASS_ENV, "1")

    install.install_kit(tmp_target, dry_run=True)

    assert "would pin    .pkit/version-pin -> 3.0.0rc1" in capsys.readouterr().out
    assert not (tmp_target / ".pkit").exists()


@pytest.mark.usefixtures("stub_adapter_primitives")
def test_an_init_by_a_release_writes_no_pin(tmp_target: Path) -> None:
    """A finished `init` by a release writes no pin (ADR-064 point 3)."""
    install.install_kit(tmp_target)

    assert not router.pin_file_path(tmp_target).exists()


@pytest.mark.usefixtures("stub_adapter_primitives")
def test_install_kit_refuses_a_source_shipping_an_adapter_under_a_reserved_name(
    tmp_target: Path, tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Init installs and registers every adapter its source ships, so a source
    shipping one under a name reserved for adapters (`backbone`, whose changesets
    and validators the backbone reads under that name) is refused, giving the
    reason, before anything is written (#1300)."""
    source = tmp_path_factory.mktemp("source") / ".pkit"
    (source / "decisions").mkdir(parents=True)
    (source / "adapters" / "claude-code").mkdir(parents=True)
    (source / "adapters" / "backbone").mkdir(parents=True)
    monkeypatch.setattr(install, "find_source_kit", lambda: source)

    with pytest.raises(
        click.ClickException, match="ships adapter 'backbone' under a reserved"
    ) as refused:
        install.install_kit(tmp_target)
    message = " ".join(refused.value.message.split())
    assert "the component of the backbone's changesets and the owner of its validators" in message
    assert "Nothing was installed" in message
    assert not (tmp_target / ".pkit").exists()


@pytest.mark.usefixtures("stub_adapter_primitives")
def test_init_refuses_a_source_shipping_an_adapter_and_a_capability_of_one_name(
    tmp_target: Path, tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Init registers every adapter its source ships, and a capability of that
    name could then never be installed beside it: an adapter and a capability
    cannot share a name. `pkit init` refuses such a source, giving the reason,
    before anything is written (#1306)."""
    source = tmp_path_factory.mktemp("source") / ".pkit"
    (source / "decisions").mkdir(parents=True)
    (source / "adapters" / "claude-code").mkdir(parents=True)
    (source / "adapters" / "harness").mkdir(parents=True)
    (source / "capabilities" / "harness").mkdir(parents=True)
    (source / "capabilities" / "evidence").mkdir(parents=True)
    monkeypatch.setattr(install, "find_source_kit", lambda: source)

    result = CliRunner().invoke(main, ["init"])
    assert result.exit_code != 0
    output = " ".join(result.output.split())
    assert "ships an adapter and a capability named 'harness'" in output
    assert "an adapter and a capability cannot share a name" in output
    assert "Nothing was installed; one of the two is its source's to rename" in output
    assert not (tmp_target / ".pkit").exists()


def test_the_shipped_source_ships_no_adapter_and_capability_of_one_name() -> None:
    """The adapters and capabilities this distribution ships are named apart, so
    `pkit init` takes the source the binary resolves (#1306)."""
    source = install.find_source_kit()
    adapters = {p.name for p in (source / "adapters").iterdir() if p.is_dir()}
    capabilities = {p.name for p in (source / "capabilities").iterdir() if p.is_dir()}
    assert adapters and capabilities
    assert adapters.isdisjoint(capabilities), sorted(adapters & capabilities)


def test_install_kit_renders_runtime_ignore_gitignore(tmp_target: Path) -> None:
    # The core-tier renderer (ADR-009 rule 7) runs on install,
    # producing a pkit-owned `.pkit/.gitignore`.
    install.install_kit(tmp_target)
    gi = tmp_target / ".pkit" / ".gitignore"
    assert gi.is_file()
    assert "pkit-owned" in gi.read_text(encoding="utf-8")


def test_install_kit_dry_run_does_not_render_gitignore(tmp_target: Path) -> None:
    install.install_kit(tmp_target, dry_run=True)
    assert not (tmp_target / ".pkit" / ".gitignore").exists()


@pytest.mark.usefixtures("stub_adapter_primitives")
def test_init_prints_each_harness_requirement_the_harness_leaves_unmet(tmp_target: Path) -> None:
    """Install shows the harness report's unmet and indeterminate requirements, from
    the files it installed, as a warning that fails nothing (COR-047 point 8; #1864)."""
    result = CliRunner().invoke(main, ["init"])

    assert result.exit_code == 0, result.output
    unmet = [found for adapter in harness_support.report(tmp_target) for found in adapter.unmet]
    assert unmet, "the shipped adapter leaves requirements unconfirmed"
    printed = {tuple(line.split()[:2]) for line in result.output.splitlines() if line.strip()}
    for found in unmet:
        assert (found.result, found.requirement.id) in printed, found.requirement.id


def test_find_target_root_resolves_git_repo(tmp_target: Path) -> None:
    nested = tmp_target / "deep" / "nested" / "dir"
    nested.mkdir(parents=True)
    resolved = install.find_target_root(nested)
    assert resolved is not None
    assert resolved.resolve() == tmp_target.resolve()


def test_find_target_root_returns_none_outside_a_repo(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A directory with no .git/ and no .pkit/ on the way up should resolve None."""
    monkeypatch.chdir(tmp_path)
    # Force-shadow git so subprocess returns non-zero (mimics a directory
    # with no enclosing repo).
    monkeypatch.setenv("PATH", "/nonexistent")
    assert install.find_target_root(tmp_path) is None


def test_find_target_root_walk_recognises_worktree_git_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Stage 2 walk: `.git` may be a file (worktree marker), not a directory.

    Mimics a worktree where git isn't on PATH (forcing Stage 2). The walk
    must recognise `.git` as a tree boundary regardless of whether it's a
    directory or a file.
    """
    worktree_root = tmp_path / "worktree"
    nested = worktree_root / "deep"
    nested.mkdir(parents=True)
    # Worktree marker: a regular file, not a directory.
    (worktree_root / ".git").write_text("gitdir: /elsewhere/.git/worktrees/foo\n", encoding="utf-8")

    # Force Stage 1 to fail by shadowing git.
    monkeypatch.setenv("PATH", "/nonexistent")
    resolved = install.find_target_root(nested)
    assert resolved is not None
    assert resolved.resolve() == worktree_root.resolve()


# ---- .pkit install-marker check in the root walk (#656) -----------------------


def test_find_target_root_skips_bare_pkit_dir(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Stage 2 walk: an empty `.pkit/` (no manifest, no decisions/) is not an
    install — the walk skips it, continues upward, and resolves nothing."""
    (tmp_path / ".pkit").mkdir()
    nested = tmp_path / "work"
    nested.mkdir()
    monkeypatch.setenv("PATH", "/nonexistent")  # force Stage 2
    assert install.find_target_root(nested) is None


def test_find_target_root_skips_stray_home_style_pkit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The #656 repro shape: a stray `~/.pkit/` holding only junk (a leftover
    `shim/` dir) must not make its parent qualify as a project root — the
    walk previously resolved `$HOME` and invited `pkit sync` into it."""
    (tmp_path / ".pkit" / "shim").mkdir(parents=True)
    nested = tmp_path / "pkit_temp"
    nested.mkdir()
    monkeypatch.setenv("PATH", "/nonexistent")
    assert install.find_target_root(nested) is None


def test_find_target_root_accepts_manifest_bearing_pkit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A `.pkit/` carrying `manifest.yaml` (any post-COR-010 install) is a
    real install and qualifies its parent as the root — no `.git` needed."""
    pkit_dir = tmp_path / ".pkit"
    pkit_dir.mkdir()
    (pkit_dir / "manifest.yaml").write_text("backbone_version: 1.0.0\n", encoding="utf-8")
    nested = tmp_path / "deep" / "dir"
    nested.mkdir(parents=True)
    monkeypatch.setenv("PATH", "/nonexistent")
    resolved = install.find_target_root(nested)
    assert resolved is not None
    assert resolved.resolve() == tmp_path.resolve()


def test_find_target_root_accepts_legacy_decisions_bearing_pkit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A `.pkit/` with `decisions/` but no manifest (an install pre-dating the
    manifest layer, COR-010) still qualifies — the legacy marker keeps old
    installs resolvable so upgrade's seed-the-manifest remediation can reach
    them."""
    (tmp_path / ".pkit" / "decisions").mkdir(parents=True)
    nested = tmp_path / "deep"
    nested.mkdir()
    monkeypatch.setenv("PATH", "/nonexistent")
    resolved = install.find_target_root(nested)
    assert resolved is not None
    assert resolved.resolve() == tmp_path.resolve()


# ---- flat-content area propagation (#285) ------------------------------------


@pytest.mark.usefixtures("stub_adapter_primitives")
def test_install_propagates_flat_permissions_and_schemas(tmp_target: Path) -> None:
    """Non-COR-011 areas (permissions/, schemas/) keep kit-owned content as
    flat top-level files + dirs. `_install_area` must propagate them, or the
    whole permission subsystem is dead in adopters (#285: 'decision core not
    found'). Regression guard against the enumerated-subset copy that dropped
    them."""
    install.install_kit(tmp_target)
    perms = tmp_target / ".pkit" / "permissions"
    # The decision core + projector + shipped profiles must land.
    assert (perms / "decide.py").is_file()
    assert (perms / "projection.py").is_file()
    assert (perms / "profiles").is_dir()
    assert any((perms / "profiles").glob("*.yaml"))
    # The schema area's flat top-level schema files must land too.
    schemas = tmp_target / ".pkit" / "schemas"
    assert (schemas / "privilege-catalog.yaml").is_file()
    assert (schemas / "permission-profile.schema.json").is_file()
    assert (schemas / "_defs").is_dir()  # COR-011 subdir still copied


@pytest.mark.usefixtures("stub_adapter_primitives")
def test_install_decision_core_loads_after_propagation(tmp_target: Path) -> None:
    """End-to-end: the propagated decision core is importable + builds a model
    in the adopter tree — i.e. `permissions explain/probe/setup` would work."""
    install.install_kit(tmp_target)
    from project_kit import permissions as perm

    catalog = perm._load_catalog(tmp_target)  # reads .pkit/schemas/privilege-catalog.yaml
    assert catalog.get("privileges")
    model = perm._load_model(tmp_target)  # imports .pkit/permissions/decide.py
    assert "grants" in model  # guardrail denies synthesized


@pytest.mark.usefixtures("stub_adapter_primitives")
def test_install_does_not_propagate_scratchpad_state_contents(tmp_target: Path) -> None:
    """The flat-content pass must NOT sweep in adopter-owned scratchpad state
    (active/done/dropped) — project-kit's own notes must never land in adopters."""
    install.install_kit(tmp_target)
    done = tmp_target / ".pkit" / "scratchpad" / "done"
    # Stubbed empty (only .gitkeep), never populated with the source's own notes.
    notes = [p for p in done.glob("*.md")] if done.is_dir() else []
    assert notes == []


# ---- Python caches stay in the source (#1325) --------------------------------


def _area_holding_python_caches(source_kit: Path) -> Path:
    """A flat area — top-level files, `core/` and a non-standard subdir, as
    `permissions/` ships — each holding a `__pycache__/x.cpython-312.pyc` and a
    stray compiled file, as importing its modules in place leaves them."""
    area = source_kit / "permissions"
    for directory in (area, area / "core", area / "profiles"):
        (directory / "__pycache__").mkdir(parents=True)
        (directory / "module.py").write_text("VALUE = 1\n", encoding="utf-8")
        (directory / "__pycache__" / "x.cpython-312.pyc").write_bytes(b"bytecode")
        (directory / "stray.pyc").write_bytes(b"bytecode")
    return area


@pytest.mark.parametrize("overwrite", [False, True], ids=["init", "sync"])
def test_an_area_copy_leaves_out_python_caches(tmp_path: Path, overwrite: bool) -> None:
    source_kit, target_root = tmp_path / "source", tmp_path / "target"
    area = _area_holding_python_caches(source_kit)
    installed = target_root / ".pkit" / "permissions"
    ctx = install.InstallContext(target_root=target_root, source_kit=source_kit, dry_run=False)

    install._install_area(area, installed, ctx, overwrite=overwrite)

    copied = sorted(p.relative_to(installed).as_posix() for p in installed.rglob("*"))
    assert {"module.py", "core/module.py", "profiles/module.py"} <= set(copied)
    assert [p for p in copied if "__pycache__" in p or p.endswith(".pyc")] == []


# ── rules area propagation (issue #96) ────────────────────────────────────


@pytest.mark.usefixtures("stub_adapter_primitives")
def test_install_propagates_rules_area(tmp_target: Path) -> None:
    """The rules area is in PROPAGATED_AREAS and core.md lands on init."""
    assert "rules" in install.PROPAGATED_AREAS
    install.install_kit(tmp_target)
    rules = tmp_target / ".pkit" / "rules"
    assert rules.is_dir(), ".pkit/rules/ not created on install"
    assert (rules / "core.md").is_file(), ".pkit/rules/core.md not propagated"
    assert (rules / "README.md").is_file(), ".pkit/rules/README.md not propagated"


@pytest.mark.usefixtures("stub_adapter_primitives")
def test_install_does_not_propagate_rules_project_md(tmp_target: Path) -> None:
    """project.md is adopter-owned; init must never copy it into a fresh adopter tree."""
    install.install_kit(tmp_target)
    project_md = tmp_target / ".pkit" / "rules" / "project.md"
    # project.md is in the source kit (project-kit self-hosts) but must not
    # land in adopters — it's authored by each adopter for their own rules.
    assert not project_md.exists(), (
        ".pkit/rules/project.md was copied into the adopter tree; "
        "it is adopter-owned and must not propagate"
    )


# ── lifecycle area propagation + the seeded overlay (ADR-051) ─────────────


@pytest.mark.usefixtures("stub_adapter_primitives")
def test_install_propagates_lifecycle_ownership_module(tmp_target: Path) -> None:
    """`ownership.py` must reach adopters: an adapter's resolver imports it in-tree.

    It is the single implementation of "does sync manage this path?" (ADR-051);
    the resolver runs where `project_kit` is not importable, so an unpropagated
    module means the write-authority check cannot run at all.
    """
    assert "lifecycle" in install.PROPAGATED_AREAS
    install.install_kit(tmp_target)
    lifecycle = tmp_target / ".pkit" / "lifecycle"
    assert (lifecycle / "ownership.py").is_file()
    assert (lifecycle / "README.md").is_file()


@pytest.mark.usefixtures("stub_adapter_primitives")
def test_seeded_overlay_ships_write_carrying_categories_as_empty_lists(
    tmp_target: Path,
) -> None:
    """Fresh installs get the *explicit empty list* form (ADR-051 Decision point 1).

    The distinction is mechanical, not cosmetic: `[]` resolves to an empty
    `owns:` and the agent deploys inert, whereas a bare or absent key does not
    resolve and the agent is skipped. Every write-carrying category the shared
    registry declares must therefore appear in the seed, filled with `[]`.
    """
    install.install_kit(tmp_target)
    overlay = tmp_target / ".pkit" / "agents" / "project" / "overlay.yaml"
    values = agents_overlay.load_overlay_values(tmp_target)
    for category in agents_overlay.write_carrying_categories(tmp_target):
        assert f"{category}: []" in overlay.read_text(encoding="utf-8"), (
            f"seeded overlay is missing `{category}: []`"
        )
        assert values.defaults[category] == (), (
            f"seeded `{category}` must resolve to an empty list, not {values.defaults[category]!r}"
        )
    # Non-vacuous: the registry is populated, so the loop above asserted something.
    assert agents_overlay.write_carrying_categories(tmp_target)


# ── find_source_kit resolution order (ADR-033) ────────────────────────────


def test_find_source_kit_prefers_real_checkout() -> None:
    """In a real project-kit checkout, find_source_kit returns the checkout .pkit/.

    The checkout-first contract (ADR-033 §2): when the package is imported from
    a source checkout, `__file__` sits at `<repo>/src/project_kit/install.py`,
    so the real `.pkit/` is two parents up and qualifies via the `decisions/`
    discriminator. Self-host depends on this preference holding (sync/upgrade
    detect self-host by `source_kit.parent == target_root`).
    """
    resolved = install.find_source_kit()
    expected = Path(install.__file__).resolve().parents[2] / ".pkit"
    assert resolved == expected
    assert (resolved / "decisions").is_dir()


def test_find_source_kit_falls_back_to_bundle_when_no_checkout(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """When no checkout .pkit/ qualifies, find_source_kit returns the bundled tree.

    Simulates the official `uv tool` install (no source checkout reachable from
    the installed package) by forcing the checkout discriminator to fail, and
    points the bundled resolver at a stand-in `_kit/` layout. The resolver must
    return that bundled path, never raise.
    """
    bundle = tmp_path / "site-packages" / "project_kit" / "_kit"
    (bundle / "decisions").mkdir(parents=True)
    (bundle / "VERSION").write_text("9.9.9\n", encoding="utf-8")

    monkeypatch.setattr(install, "_looks_like_source_checkout", lambda _p: False)
    monkeypatch.setattr(install, "_bundled_source_kit", lambda: bundle)

    resolved = install.find_source_kit()
    assert resolved == bundle


def test_bundled_source_kit_returns_on_disk_path_directly(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """For an unzipped install, the bundled tree is real files — returned directly.

    The `uv tool` case: `importlib.resources.files()` yields a directory that
    already exists on disk. `_bundled_source_kit` must return it as-is (no
    temp-dir materialisation, which would be the zipped-wheel path), so the
    long-lived returned path stays valid for the whole install/upgrade run.
    """
    kit = tmp_path / "project_kit" / "_kit"
    kit.mkdir(parents=True)

    class _FakeTraversable:
        def joinpath(self, _name: str) -> Path:
            return kit

    monkeypatch.setattr(install, "files", lambda _pkg: _FakeTraversable())

    resolved = install._bundled_source_kit()
    assert resolved == kit


# ── the install advice init closes with (#1376, #1465) ────────────────────

#: The placeholder the CLI reference and the README write for a release's version.
_VERSION_PLACEHOLDER = "<version>"

_UNTAGGED_INSTALL = f"uv tool install {install.DISTRIBUTION_GIT_URL}"


def _first_code_block_after(text: str, marker: str) -> str:
    """The one command in the first code block after `marker` in `text`."""
    assert marker in text, f"no {marker!r} in the section"
    after = text.split(marker, 1)[1]
    block = re.search(r"```[^\n]*\n(.*?)```", after, re.DOTALL)
    assert block, f"no code block after {marker!r}"
    (command,) = block.group(1).strip().splitlines()
    return command


def _install_the_cli_reference_recommends() -> str:
    """The command in the first code block after "Recommended" in the CLI
    reference's section "Installing pkit on PATH", its placeholder as written."""
    reference = (install.find_source_kit() / "cli" / "README.md").read_text(encoding="utf-8")
    section = reference.split("\n## Installing pkit on PATH\n", 1)[1].split("\n## ", 1)[0]
    return _first_code_block_after(section, "**Recommended")


def _install_the_readme_recommends() -> str:
    """The command in the first code block of the README's section "Install"."""
    readme = (Path(__file__).resolve().parents[1] / "README.md").read_text(encoding="utf-8")
    section = readme.split("\n## Install\n", 1)[1].split("\n## ", 1)[0]
    return _first_code_block_after(section, "Then install `pkit`")


def _next_steps_lines(
    capsys: pytest.CaptureFixture[str],
    *,
    pkit_found: bool = False,
    settings_backed_up: bool = False,
) -> list[str]:
    """The next steps `init` closes with, each line stripped. By default no
    `pkit` is on the PATH, so the install step is among them."""
    ctx = install.InstallContext(
        target_root=Path("."), source_kit=install.find_source_kit(), dry_run=False
    )
    install._print_next_steps(ctx, settings_backed_up=settings_backed_up, pkit_found=pkit_found)
    return [line.strip() for line in capsys.readouterr().out.splitlines()]


def _install_of_a_release_the_cli_reference_gives() -> str:
    """The command in the first code block after "**A given release" in the CLI
    reference's section "Installing pkit on PATH", its placeholder as written."""
    reference = (install.find_source_kit() / "cli" / "README.md").read_text(encoding="utf-8")
    section = reference.split("\n## Installing pkit on PATH\n", 1)[1].split("\n## ", 1)[0]
    return _first_code_block_after(section, "**A given release")


def test_init_recommends_the_install_the_cli_reference_recommends(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """`init`'s closing next steps and the CLI reference recommend one install
    (PRJ-004), so following either gives the same pkit: the highest release,
    through the tag `latest`."""
    recommended = _install_the_cli_reference_recommends()
    assert recommended == f"uv tool install {install.DISTRIBUTION_GIT_URL}@latest"

    assert recommended in _next_steps_lines(capsys)


def test_init_prints_the_install_of_the_latest_tag_not_its_own_version(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """The printed install names `@latest`, the tag the release-tag workflow keeps
    on the highest release's commit (PRJ-004, #2052), not the running pkit's
    version, which ages."""
    lines = _next_steps_lines(capsys)

    assert f"uv tool install {install.DISTRIBUTION_GIT_URL}@latest" in lines
    assert not any(line.endswith(f"@v{router.running_version()}") for line in lines)


def test_init_says_a_clone_holding_an_old_latest_must_force_fetch_it(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """git moves no tag a clone already holds, while `uv tool install` fetches
    the ref afresh: the hint says so in one sentence."""
    text = " ".join(_next_steps_lines(capsys))

    assert (
        "uv fetches `latest` afresh, while a git clone that holds an old `latest` "
        "must force-fetch it." in text
    )


def test_init_does_not_print_the_untagged_install(capsys: pytest.CaptureFixture[str]) -> None:
    """The install from main is the development install, which no version vouches
    for, so init never recommends it: every install it prints names a ref."""
    installs = [line for line in _next_steps_lines(capsys) if line.startswith("uv tool install")]

    assert installs
    assert all(line.rpartition(".git")[2].startswith("@") for line in installs)


def test_recommended_install_command_names_the_latest_tag() -> None:
    assert (
        install.recommended_install_command()
        == f"uv tool install {install.DISTRIBUTION_GIT_URL}@latest"
    )


def test_the_cli_reference_gives_the_install_of_a_given_release() -> None:
    """Beside the recommended `@latest`, the reference names the release tag
    form, `@v<version>`, for a project that needs another release."""
    assert _install_of_a_release_the_cli_reference_gives() == (
        f"uv tool install {install.DISTRIBUTION_GIT_URL}@v{_VERSION_PLACEHOLDER}"
    )


def test_the_cli_reference_says_a_clone_holding_an_old_latest_must_force_fetch_it() -> None:
    reference = (install.find_source_kit() / "cli" / "README.md").read_text(encoding="utf-8")
    section = reference.split("\n## Installing pkit on PATH\n", 1)[1].split("\n## ", 1)[0]

    assert "force-fetch" in section
    assert "git fetch --force origin tag latest" in section


def test_the_readme_recommends_the_install_the_cli_reference_recommends() -> None:
    """The README's install line names the tag `latest`, as the CLI reference does."""
    assert _install_the_readme_recommends() == _install_the_cli_reference_recommends()


@pytest.mark.parametrize("uv_on_path", [False, True])
def test_the_dispatcher_in_a_projects_clone_names_the_install_script(
    tmp_path: Path, uv_on_path: bool
) -> None:
    """In a project's clone, `.pkit/cli/pkit` runs nothing, and where it names how
    to install pkit, it names the install script beside it, never an install of
    `latest` (ADR-090 point 8): with `uv` missing, and with `uv` present."""
    cli = tmp_path / "clone" / ".pkit" / "cli"
    cli.mkdir(parents=True)
    dispatcher = cli / "pkit"
    shutil.copy2(install.find_source_kit() / "cli" / "pkit", dispatcher)
    tools = tmp_path / "tools"
    tools.mkdir()
    if uv_on_path:
        uv = tools / "uv"
        uv.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        uv.chmod(0o755)

    completed = subprocess.run(
        ["bash", str(dispatcher), "status"],
        capture_output=True,
        text=True,
        cwd=tmp_path,
        env={"PATH": f"{tools}:/usr/bin:/bin", "HOME": str(tmp_path)},
        check=False,
    )

    assert completed.returncode == 1
    assert re.search(r'sh "/\S*/clone/\.pkit/cli/install-pkit\.sh"', completed.stderr)
    assert "@latest" not in completed.stderr


def test_the_dispatcher_gives_no_install_of_latest() -> None:
    """`.pkit/cli/pkit` gives no `uv tool install` line: a project's clone is sent
    to the install script, which installs the project's version (ADR-090 point
    8)."""
    dispatcher = (install.find_source_kit() / "cli" / "pkit").read_text(encoding="utf-8")

    assert re.findall(r"^\s*(uv tool install \S+)$", dispatcher, re.MULTILINE) == []


def test_the_cli_reference_names_the_install_from_main_the_development_install() -> None:
    reference = (install.find_source_kit() / "cli" / "README.md").read_text(encoding="utf-8")
    section = reference.split("\n## Installing pkit on PATH\n", 1)[1].split("\n## ", 1)[0]

    assert _first_code_block_after(section, "**The development install") == _UNTAGGED_INSTALL


# ── each next step holds for the project init set up (#2083) ──────────────

_STEP = re.compile(r"^(\d+)\. ")


def _step_numbers(lines: list[str]) -> list[int]:
    return [int(m.group(1)) for line in lines if (m := _STEP.match(line))]


def test_init_leaves_out_the_install_step_where_pkit_is_on_the_path(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """A pkit on the PATH already serves the machine, so init names no install."""
    lines = _next_steps_lines(capsys, pkit_found=True)

    assert not any("Install pkit on PATH" in line for line in lines)
    assert not any(line.startswith("uv tool install") for line in lines)
    assert _step_numbers(lines)[0] == 1


def test_init_names_the_install_step_where_no_pkit_is_on_the_path(
    capsys: pytest.CaptureFixture[str],
) -> None:
    lines = _next_steps_lines(capsys, pkit_found=False)

    assert "1. (Once per machine) Install pkit on PATH:" in lines
    assert install.recommended_install_command() in lines


@pytest.mark.parametrize("pkit_found", [True, False])
def test_init_numbers_its_steps_in_order_and_names_the_private_step(
    capsys: pytest.CaptureFixture[str], pkit_found: bool
) -> None:
    """With the install step in or out, the steps run 1, 2, 3 … and the
    `.gitignore` step points at the step that keeps pkit private."""
    lines = _next_steps_lines(capsys, pkit_found=pkit_found)
    numbers = _step_numbers(lines)

    assert numbers == list(range(1, len(numbers) + 1))
    private = next(
        m for line in lines if "To keep pkit private" in line and (m := _STEP.match(line))
    )
    assert f"(step {private.group(1)})" in " ".join(lines)


@pytest.mark.parametrize("pkit_found", [True, False])
def test_init_ends_with_a_new_session_at_the_projects_root(
    capsys: pytest.CaptureFixture[str], pkit_found: bool
) -> None:
    """The last step names a new session at the root, and says that it loads
    what init wrote (#3005)."""
    lines = _next_steps_lines(capsys, pkit_found=pkit_found)
    last = max(index for index, line in enumerate(lines) if _STEP.match(line))

    assert lines[last].endswith(". Start a new session at the project's root:")
    assert lines[last + 1 :] == [
        "",
        ".",
        "",
        "A new session loads the settings, agents and rules init wrote.",
    ]


# ── a session started elsewhere than the root (#3005) ──────────────────────


def _session_warning(output: str) -> str:
    """The warning about the session's project folder, or "" where there is none."""
    return output.partition("⚠ WARNING: this session's project folder")[2]


def test_no_warning_outside_any_session(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    install.warn_if_session_elsewhere(tmp_path, command="init")

    assert capsys.readouterr().out == ""


def test_no_warning_in_a_session_started_at_the_root(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """The anchor and the root are compared as folders, so a link to the root,
    such as macOS's `/tmp` for `/private/tmp`, is the root."""
    root = tmp_path / "repo"
    root.mkdir()
    (tmp_path / "link").symlink_to(root, target_is_directory=True)

    for anchor in (str(root), str(tmp_path / "link"), f"{root}/"):
        monkeypatch.setenv(session_guard.CLAUDE_CODE_ANCHOR, anchor)
        install.warn_if_session_elsewhere(root, command="sync")

    assert capsys.readouterr().out == ""


@pytest.mark.parametrize("command", ["init", "sync"])
def test_a_warning_in_a_session_started_above_the_root(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    command: str,
) -> None:
    """A repository cloned into a folder below the session's: the harness loads
    nothing the command writes there until a session starts at the root."""
    root = tmp_path / "work" / "repo"
    root.mkdir(parents=True)
    monkeypatch.setenv(session_guard.CLAUDE_CODE_ANCHOR, str(tmp_path / "work"))

    install.warn_if_session_elsewhere(root, command=command)

    warning = " ".join(_session_warning(capsys.readouterr().out).split())
    assert warning == (
        f"is {tmp_path / 'work'}, not {root}. The harness will not load the settings, "
        f"agents and rules `pkit {command}` writes there until a session starts at {root}."
    )


@pytest.mark.usefixtures("stub_adapter_primitives")
def test_init_warns_last_where_the_session_started_elsewhere(
    tmp_target: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(session_guard.CLAUDE_CODE_ANCHOR, str(tmp_target.parent))

    install.install_kit(tmp_target)

    out = capsys.readouterr().out
    assert "A new session loads the settings, agents and rules init wrote." in out
    warning = _session_warning(out)
    assert warning and "`pkit init`" in warning
    assert out.rstrip().endswith(f"until a session starts at {tmp_target}.")


@pytest.mark.usefixtures("stub_adapter_primitives")
def test_init_does_not_warn_in_a_session_started_at_the_root(
    tmp_target: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(session_guard.CLAUDE_CODE_ANCHOR, str(tmp_target))

    install.install_kit(tmp_target)

    out = capsys.readouterr().out
    assert "Install complete." in out
    assert _session_warning(out) == ""


def _folder_with_pkit(folder: Path) -> Path:
    folder.mkdir()
    pkit = folder / "pkit"
    pkit.write_text("#!/bin/sh\n", encoding="utf-8")
    pkit.chmod(0o755)
    return folder


def test_pkit_on_path_finds_a_pkit_installed_on_the_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    empty = tmp_path / "empty"
    empty.mkdir()
    installed = _folder_with_pkit(tmp_path / "bin")

    monkeypatch.setenv("PATH", str(empty))
    assert install.pkit_on_path() is False
    monkeypatch.setenv("PATH", os.pathsep.join([str(empty), str(installed)]))
    assert install.pkit_on_path() is True


def test_pkit_on_path_does_not_count_the_running_environments_own_pkit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """`uv run`, which the source dispatcher's bootstrap uses, and `uvx` put the
    running environment's scripts first on the PATH for one run. That `pkit` is
    gone in the next shell, so init still names the install."""
    own = _folder_with_pkit(tmp_path / "env-bin")
    monkeypatch.setattr(install, "_running_scripts_folder", lambda: own)

    monkeypatch.setenv("PATH", str(own))
    assert install.pkit_on_path() is False

    installed = _folder_with_pkit(tmp_path / "local-bin")
    monkeypatch.setenv("PATH", os.pathsep.join([str(own), str(installed)]))
    assert install.pkit_on_path() is True


def test_pkit_on_path_skips_the_scripts_of_the_environment_running_it(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Unpatched: a PATH of the running environment's scripts alone, as `uv run`
    gives the bootstrap, finds no installed pkit, whether or not that folder
    holds one."""
    monkeypatch.setenv("PATH", str(install._running_scripts_folder()))

    assert install.pkit_on_path() is False


def test_pkit_on_path_finds_a_link_into_another_environment(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """`uv tool install` links `pkit` from a folder of its own into the tool's
    environment. Folders are compared, not where the link resolves, so running
    from that environment still finds the install."""
    own = _folder_with_pkit(tmp_path / "tool-env-bin")
    linked = tmp_path / "local-bin"
    linked.mkdir()
    (linked / "pkit").symlink_to(own / "pkit")
    monkeypatch.setattr(install, "_running_scripts_folder", lambda: own)
    monkeypatch.setenv("PATH", str(linked))

    assert install.pkit_on_path() is True


def test_init_names_no_capability_configuration(capsys: pytest.CaptureFixture[str]) -> None:
    """First install installs no capability, so no step names a capability's
    configuration."""
    lines = _next_steps_lines(capsys)

    assert not any(".pkit/capabilities/" in line for line in lines)
    assert ".pkit/adapters/claude-code/settings/project/settings.json" in lines


@pytest.mark.parametrize("backed_up", [True, False])
def test_init_names_the_settings_backup_only_where_it_made_one(
    capsys: pytest.CaptureFixture[str], backed_up: bool
) -> None:
    text = " ".join(_next_steps_lines(capsys, settings_backed_up=backed_up))

    assert ("settings.json.pre-pkit" in text) is backed_up
    assert "Review .claude/settings.json" in text


def test_init_says_why_it_leaves_the_gitignore_lines_to_the_project(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """pkit never writes the project's `.gitignore` (ADR-009), and the step says so."""
    text = " ".join(_next_steps_lines(capsys))

    assert "your .gitignore is your project's own file, which pkit never writes (ADR-009)" in text


@pytest.mark.usefixtures("stub_adapter_primitives")
def test_install_kit_names_no_backup_where_no_settings_predate_it(
    tmp_target: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    install.install_kit(tmp_target)

    out = capsys.readouterr().out
    assert not (tmp_target / ".claude" / "settings.json.pre-pkit").exists()
    assert "pre-pkit" not in out


@pytest.mark.usefixtures("stub_adapter_primitives")
def test_install_kit_backs_up_settings_that_predate_it_and_names_the_backup(
    tmp_target: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    settings = tmp_target / ".claude" / "settings.json"
    settings.parent.mkdir()
    settings.write_text("{}\n", encoding="utf-8")

    install.install_kit(tmp_target)

    out = capsys.readouterr().out
    assert (tmp_target / ".claude" / "settings.json.pre-pkit").read_text(encoding="utf-8") == "{}\n"
    assert "Backup at .claude/settings.json.pre-pkit" in out


@pytest.mark.usefixtures("stub_adapter_primitives")
@pytest.mark.parametrize("found", [True, False])
def test_install_kit_asks_the_path_for_pkit_before_naming_its_install(
    tmp_target: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    found: bool,
) -> None:
    monkeypatch.setattr(install, "pkit_on_path", lambda: found)

    install.install_kit(tmp_target)

    assert ("Install pkit on PATH" in capsys.readouterr().out) is not found
