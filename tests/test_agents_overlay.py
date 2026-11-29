"""Tests for the `pkit agents` diagnostic + reconcile (per COR-013).

Includes two guards that the backbone stays in sync with the claude-code
adapter's `_resolve_agent.py` — the (B) factoring's anti-drift net: the
reference-detection key-set, and the *value*-resolution behaviour the backbone's
`expand_placeholders` mirrors (exercised against the real resolver).
"""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

import click
import pytest
from click.testing import CliRunner
from ruamel.yaml import YAML

from project_kit import agent_policy as ap
from project_kit import agents_overlay as ao
from project_kit import project_config as pc
from project_kit.cli import main
from tests.agent_definitions_support import stage_picker
from tests.backbone_manifest import register_capabilities

REPO = Path(__file__).resolve().parent.parent


# --- anti-drift guard: backbone keys must match the adapter resolver ---------


def test_resolvable_keys_match_adapter_resolver():
    """The (B) backbone scan only stays correct if its resolvable-key set — and
    the ADR-052 hard/optional channel split — equals what `_resolve_agent.py`
    actually substitutes. Extract the resolver's *named* module-level tuples and
    pin each against the backbone constant of the same name."""
    resolver = (REPO / ".pkit" / "adapters" / "claude-code" / "_resolve_agent.py").read_text()

    def _named_tuple(name: str) -> tuple[str, ...]:
        # Match the module-level assignment `NAME[: annotation] = (...)` at the
        # start of a line, ignoring any comment mentions of the same name.
        m = re.search(rf"(?m)^{name}[^=(\n]*=\s*\(([^)]*)\)", resolver)
        assert m, f"could not find the {name} tuple in _resolve_agent.py"
        return tuple(re.findall(r'"([a-z]+)"', m.group(1)))

    assert _named_tuple("RESOLVABLE_LIST_KEYS") == ao.RESOLVABLE_LIST_KEYS
    assert _named_tuple("HARD_READS_KEYS") == ao.HARD_READS_KEYS
    assert _named_tuple("OPTIONAL_READS_KEYS") == ao.OPTIONAL_READS_KEYS


def test_policy_vocabulary_matches_adapter_resolver():
    """`pkit agents` and `pkit validate` judge model and effort (#1047) by the
    backbone's vocabulary; the deploy writes by the resolver's. Pin each named
    constant against its twin so the two cannot disagree on what is accepted."""
    resolver = (REPO / ".pkit" / "adapters" / "claude-code" / "_resolve_agent.py").read_text()

    def _named(name: str) -> str:
        m = re.search(rf'(?m)^{name}\s*=\s*(\([^)]*\)|r?"[^"]*")', resolver)
        assert m, f"could not find {name} in _resolve_agent.py"
        return m.group(1)

    def _strings(literal: str) -> tuple[str, ...]:
        return tuple(re.findall(r'"([^"]+)"', literal))

    assert _strings(_named("POLICY_KEYS")) == ap.POLICY_KEYS
    assert _strings(_named("MODEL_ALIASES")) == ap.MODEL_ALIASES
    assert _strings(_named("EFFORT_LEVELS")) == ap.EFFORT_LEVELS
    assert _strings(_named("INHERIT")) == (ap.INHERIT,)
    assert _named("FULL_MODEL_NAME_PATTERN") == f'r"{ap.FULL_MODEL_NAME_PATTERN}"'


# --- fixtures ----------------------------------------------------------------


def _agent(
    dir_: Path, name: str, *, owns=None, reads_paths=None, reads_patterns=None, body="body"
) -> Path:
    dir_.mkdir(parents=True, exist_ok=True)
    fm = ["---"]
    if owns:
        fm.append("owns:")
        fm += [f"  - {x}" for x in owns]
    if reads_paths or reads_patterns:
        fm.append("reads:")
        if reads_paths:
            fm.append("  paths:")
            fm += [f"    - {x}" for x in reads_paths]
        if reads_patterns:
            fm.append("  patterns:")
            fm += [f"    - {x}" for x in reads_patterns]
    fm.append("---")
    (dir_ / f"{name}.md").write_text("\n".join(fm) + f"\n{body}\n", encoding="utf-8")
    return dir_ / f"{name}.md"


def _project(tmp_path: Path, *, overlay: str | None = None) -> Path:
    proj = tmp_path / "proj"
    (proj / ".pkit" / "agents" / "core").mkdir(parents=True)
    (proj / ".pkit" / "agents" / "project").mkdir(parents=True)
    # Root-walk install marker (#656): find_target_root only accepts a .pkit/
    # ancestor that carries manifest.yaml (or decisions/).
    (proj / ".pkit" / "manifest.yaml").write_text("backbone_version: 0.0.0\n", encoding="utf-8")
    # The propagated ownership module (ADR-051): reconcile reads the
    # write-carrying registry from it, exactly as a synced adopter tree does.
    lifecycle = proj / ".pkit" / "lifecycle"
    lifecycle.mkdir(parents=True)
    shutil.copy2(REPO / ".pkit" / "lifecycle" / "ownership.py", lifecycle / "ownership.py")
    # The propagated reader of an agent's tool access (ADR-086), which validation
    # loads where it has a definition to read.
    shutil.copy2(
        REPO / ".pkit" / "agents" / "tool_access.py", proj / ".pkit" / "agents" / "tool_access.py"
    )
    # The propagated picker of an agent's definition, and its reader of the
    # records (ADR-087), which every listing of the agents asks.
    stage_picker(proj / ".pkit")
    if overlay is not None:
        (proj / ".pkit" / "agents" / "project" / "overlay.yaml").write_text(
            overlay, encoding="utf-8"
        )
    return proj


def _tree(root: Path) -> dict[str, bytes | None]:
    """Every path under `root`, a file's bytes or None for a dir — what "nothing was
    written" is held to."""
    return {
        p.relative_to(root).as_posix(): (p.read_bytes() if p.is_file() else None)
        for p in sorted(root.rglob("*"))
    }


# --- resolution parity with the adapter resolver (#699) ---------------------


def _resolve_via_adapter(source: Path, agent_name: str, overlay: Path):
    """Run the adapter resolver on one agent; return (returncode, frontmatter, stderr)."""
    resolver = REPO / ".pkit" / "adapters" / "claude-code" / "_resolve_agent.py"
    proc = subprocess.run(
        [str(resolver), str(source), agent_name, str(overlay)],
        capture_output=True,
        text=True,
        check=False,
    )
    m = re.match(r"^---\n(.*?\n)---\n", proc.stdout, re.DOTALL)
    fm = YAML(typ="safe").load(m.group(1)) if m else None
    return proc.returncode, fm, proc.stderr


def test_expand_placeholders_matches_adapter_resolver(tmp_path):
    """The backbone value-resolution helper must produce what the adapter actually
    substitutes — default, per-agent override (replace, not merge), scalar value,
    and literal pass-through — or every backbone check reasons about a different
    `owns:` than the deployed agent has."""
    overlay_text = (
        "code-paths:\n  - src/app/\n  - src/lib/\n"
        "docs-root: docs/\n"
        "overrides:\n  special:\n    code-paths:\n      - tests/\n"
    )
    proj = _project(tmp_path, overlay=overlay_text)
    overlay = proj / ".pkit" / "agents" / "project" / "overlay.yaml"
    declared = ["<code-paths>", "<docs-root>", "CONTRIBUTING.md"]

    for agent_name in ("plain", "special"):
        src = _agent(proj / ".pkit" / "agents" / "core", agent_name, owns=declared)
        code, fm, stderr = _resolve_via_adapter(src, agent_name, overlay)
        assert code == 0, stderr
        assert fm is not None
        entries, undefined = ao.expand_placeholders(
            declared, agent_name=agent_name, overlay=ao.load_overlay_values(proj)
        )
        assert undefined == []
        assert [e.value for e in entries] == fm["owns"]


@pytest.mark.parametrize(
    ("declared", "override"),
    [
        ({}, {}),
        ({"model": "sonnet", "effort": "low"}, {}),
        ({"model": "opus"}, {"model": "haiku", "effort": "high"}),
        ({"model": "opus", "effort": "max"}, {"model": "inherit", "effort": "inherit"}),
        ({"model": "sonet"}, {"effort": "extreme"}),
    ],
)
def test_effective_policy_matches_adapter_resolver(tmp_path, declared, override):
    """What `pkit agents` reports as an agent's effective model and effort is
    exactly what the deploy writes (#1047): a key for a real value, none for
    inherit — whether it came from the default, the front matter or the overlay,
    and whether or not the written value was refused."""
    overlay_text = (
        "overrides:\n  a:\n" + "".join(f"    {k}: {v}\n" for k, v in override.items())
        if override
        else ""
    )
    proj = _project(tmp_path, overlay=overlay_text)
    src = proj / ".pkit" / "agents" / "core" / "a.md"
    src.write_text(
        "---\nname: a\n" + "".join(f"{k}: {v}\n" for k, v in declared.items()) + "---\nbody\n",
        encoding="utf-8",
    )
    code, fm, stderr = _resolve_via_adapter(
        src, "a", proj / ".pkit" / "agents" / "project" / "overlay.yaml"
    )
    assert code == 0, stderr
    assert fm is not None

    status = {s.name: s for s in ao.agent_overlay_statuses(proj)}["a"]
    reported = {s.key: s.value for s in status.policy if s.value != ap.INHERIT}
    written = {k: fm[k] for k in ap.POLICY_KEYS if k in fm}
    assert written == reported


def test_expand_placeholders_reports_what_the_adapter_refuses(tmp_path):
    """Where the adapter *exits* on an undefined category (deploy skips the agent),
    the backbone helper reports the category name and resolves the rest — the one
    deliberate divergence, so callers can decide what unresolvable means."""
    proj = _project(tmp_path, overlay="docs-root:\n  - docs/\n")
    overlay = proj / ".pkit" / "agents" / "project" / "overlay.yaml"
    declared = ["<code-paths>", "<docs-root>"]
    src = _agent(proj / ".pkit" / "agents" / "core", "a", owns=declared)

    code, _fm, stderr = _resolve_via_adapter(src, "a", overlay)
    assert code != 0
    assert "code-paths" in stderr

    entries, undefined = ao.expand_placeholders(
        declared, agent_name="a", overlay=ao.load_overlay_values(proj)
    )
    assert undefined == ["code-paths"]
    assert [e.value for e in entries] == ["docs/"]


def test_expand_placeholders_records_category_provenance(tmp_path):
    proj = _project(tmp_path, overlay="code-paths:\n  - src/app/\n")
    entries, _ = ao.expand_placeholders(
        ["<code-paths>", "CONTRIBUTING.md"],
        agent_name="a",
        overlay=ao.load_overlay_values(proj),
    )
    assert [(e.value, e.category) for e in entries] == [
        ("src/app/", "code-paths"),
        ("CONTRIBUTING.md", None),
    ]


def test_load_overlay_values_bare_key_resolves_to_undefined(tmp_path):
    """A bare `code-paths:` key carries no value; the adapter treats that as
    undefined (agent skipped), so the value helper must too."""
    proj = _project(tmp_path, overlay="code-paths:\ndocs-root:\n  - docs/\n")
    values = ao.load_overlay_values(proj)
    assert values.resolve("a", "code-paths") is None
    assert values.resolve("a", "docs-root") == ["docs/"]


# --- discovery + reference-detection -----------------------------------------


def test_referenced_categories_only_from_resolvable_keys(tmp_path):
    proj = _project(tmp_path, overlay="")
    src = _agent(
        proj / ".pkit" / "agents" / "core",
        "a",
        owns=["<architecture-docs>"],
        reads_paths=["<workflow-docs>", "README.md"],
        body="prose mentions <not-a-real-ref> which must be ignored",
    )
    cats = ao.agent_referenced_categories(src)
    assert cats == {"architecture-docs", "workflow-docs"}  # body token NOT counted


def test_project_namespace_wins_over_core(tmp_path):
    proj = _project(tmp_path, overlay="")
    _agent(proj / ".pkit" / "agents" / "core", "dup", owns=["<core-cat>"])
    _agent(proj / ".pkit" / "agents" / "project", "dup", owns=["<proj-cat>"])
    found = ao.discover_kit_agents(proj)
    assert found["dup"][0] == "project"


def test_capability_wins_over_core_and_project_over_capability(tmp_path):
    """The agents README's name-collision precedence: project > capability > core,
    for a capability the registry records (COR-017)."""
    proj = _project(tmp_path, overlay="")
    register_capabilities(proj, "my-cap")
    caps = proj / ".pkit" / "capabilities"
    for name in ("cap-over-core", "project-over-cap"):
        _agent(caps / "my-cap" / "agents", name)
    _agent(proj / ".pkit" / "agents" / "core", "cap-over-core")
    _agent(proj / ".pkit" / "agents" / "project", "project-over-cap")
    found = ao.discover_kit_agents(proj)
    assert found["cap-over-core"][0] == "capability:my-cap"
    assert found["project-over-cap"][0] == "project"


# --- status ------------------------------------------------------------------


def test_missing_category_marks_agent_skipped(tmp_path):
    proj = _project(tmp_path, overlay="workflow-docs:\n  - README.md\n")
    _agent(proj / ".pkit" / "agents" / "core", "needs-arch", owns=["<architecture-docs>"])
    statuses = {s.name: s for s in ao.agent_overlay_statuses(proj)}
    st = statuses["needs-arch"]
    assert not st.deployable
    assert st.missing == ("architecture-docs",)
    assert ao.missing_categories(proj) == ["architecture-docs"]


def test_per_agent_override_satisfies_reference(tmp_path):
    overlay = (
        "workflow-docs:\n  - README.md\n"
        "overrides:\n  special:\n    architecture-docs:\n      - docs/ARCH.md\n"
    )
    proj = _project(tmp_path, overlay=overlay)
    _agent(proj / ".pkit" / "agents" / "core", "special", owns=["<architecture-docs>"])
    st = {s.name: s for s in ao.agent_overlay_statuses(proj)}["special"]
    assert st.deployable  # override defines it, even though defaults don't


# --- reconcile ---------------------------------------------------------------


def test_reconcile_dry_run_does_not_write(tmp_path):
    proj = _project(tmp_path, overlay="workflow-docs:\n  - README.md\n")
    _agent(proj / ".pkit" / "agents" / "core", "a", owns=["<architecture-docs>", "<adr-records>"])
    overlay = proj / ".pkit" / "agents" / "project" / "overlay.yaml"
    before = overlay.read_text()
    added, report = ao.reconcile_overlay(proj, write=False)
    assert set(added) == {"architecture-docs", "adr-records"}
    assert overlay.read_text() == before  # untouched
    assert "dry-run" in report


def test_reconcile_write_appends_commented_stubs_idempotently(tmp_path):
    proj = _project(tmp_path, overlay="workflow-docs:\n  - README.md\n")
    _agent(proj / ".pkit" / "agents" / "core", "a", owns=["<architecture-docs>"])
    overlay = proj / ".pkit" / "agents" / "project" / "overlay.yaml"

    added, _ = ao.reconcile_overlay(proj, write=True)
    assert added == ["architecture-docs"]
    text = overlay.read_text()
    assert "# architecture-docs:" in text  # commented, not active
    # The category stays undefined → agent still skipped (commented = visible, not resolved).
    assert ao.missing_categories(proj) == ["architecture-docs"]

    # Idempotent: a second run adds nothing (the commented stub is detected).
    # Crucially, it must surface "uncomment + set real paths" guidance — never
    # a bare "nothing to add" that strands the adopter (regression for issue #40).
    added2, report2 = ao.reconcile_overlay(proj, write=True)
    assert added2 == []
    assert overlay.read_text() == text  # file unchanged
    assert "uncomment" in report2
    assert "pkit sync" in report2
    assert "overlay is complete" not in report2


# --- reconcile repairs a missing overlay (ADR-065 point 11) -------------------


def test_reconcile_write_creates_a_missing_overlay_from_the_seed(tmp_path):
    """A deleted overlay is repaired by the command that needs it: `--write` creates
    it from the seed first install writes, and nothing else, so `--write` records
    no category the dry run has not shown (COR-049 point 5). The next dry run reads
    the categories against it. Sync creates no seed path, so this is the one way
    back short of a transition."""
    from project_kit.install import AGENTS_OVERLAY_SEED

    proj = _project(tmp_path)
    _agent(proj / ".pkit" / "agents" / "core", "a", owns=["<architecture-docs>", "<custom>"])
    overlay = proj / ".pkit" / "agents" / "project" / "overlay.yaml"

    added, report = ao.reconcile_overlay(proj, write=True)

    assert overlay.read_text(encoding="utf-8") == AGENTS_OVERLAY_SEED
    assert report.startswith("created .pkit/agents/project/overlay.yaml from the seed")
    assert added == []

    # The seed defines `architecture-docs`; the next dry run shows the one it lacks.
    added, report = ao.reconcile_overlay(proj, write=False)
    assert added == ["custom"]
    assert overlay.read_text(encoding="utf-8") == AGENTS_OVERLAY_SEED


def test_reconcile_dry_run_names_a_missing_overlay_and_writes_nothing(tmp_path):
    proj = _project(tmp_path)
    _agent(proj / ".pkit" / "agents" / "core", "a", owns=["<architecture-docs>"])
    before = _tree(proj)

    added, report = ao.reconcile_overlay(proj, write=False)

    assert added == []
    assert "the agents overlay is missing" in report
    assert "`--write`" in report
    assert _tree(proj) == before


def test_adopt_names_reconcile_where_the_overlay_is_missing(tmp_path):
    """`pkit init` refuses a project that has one, so adopt names the repair."""
    proj = _project(tmp_path)
    _agent(proj / ".pkit" / "agents" / "core", "a", owns=["<architecture-docs>"])

    with pytest.raises(click.ClickException, match=r"pkit agents reconcile --write"):
        ao.adopt_agent(proj, "a", deploy_fn=_deploy_ok)


# --- reconcile: three-state regression (issue #40) ---------------------------


def test_reconcile_missing_state_adds_stub(tmp_path):
    """State 1 (missing): category absent from overlay → stub is added."""
    proj = _project(tmp_path, overlay="workflow-docs:\n  - README.md\n")
    _agent(proj / ".pkit" / "agents" / "core", "a", owns=["<architecture-docs>"])
    overlay = proj / ".pkit" / "agents" / "project" / "overlay.yaml"

    added, _report = ao.reconcile_overlay(proj, write=True)

    assert "architecture-docs" in added
    assert "# architecture-docs:" in overlay.read_text()
    # Still missing from sync/deploy's perspective (commented ≠ defined).
    assert ao.missing_categories(proj) == ["architecture-docs"]


def test_reconcile_commented_stub_state_reports_guidance_no_duplicate(tmp_path):
    """State 2 (commented-stub): stub exists but unfilled → guidance shown, no
    duplicate stub written, file unchanged."""
    # Overlay already contains a commented stub for architecture-docs.
    overlay_text = (
        "workflow-docs:\n  - README.md\n"
        "# architecture-docs:\n"
        "#   - <path/relative/to/project/root>\n"
    )
    proj = _project(tmp_path, overlay=overlay_text)
    _agent(proj / ".pkit" / "agents" / "core", "a", owns=["<architecture-docs>"])
    overlay = proj / ".pkit" / "agents" / "project" / "overlay.yaml"
    before = overlay.read_text()

    added, report = ao.reconcile_overlay(proj, write=True)

    # No new stubs appended.
    assert added == []
    assert overlay.read_text() == before
    # Actionable guidance must be present — never a bare "nothing to add".
    assert "uncomment" in report
    assert "pkit sync" in report
    assert "overlay is complete" not in report
    # The category name must be called out.
    assert "architecture-docs" in report


def test_reconcile_defined_state_reports_complete(tmp_path):
    """State 3 (defined): uncommented entry with paths → overlay is complete."""
    overlay_text = "workflow-docs:\n  - README.md\narchitecture-docs:\n  - docs/ARCH.md\n"
    proj = _project(tmp_path, overlay=overlay_text)
    _agent(proj / ".pkit" / "agents" / "core", "a", owns=["<architecture-docs>"])

    added, report = ao.reconcile_overlay(proj, write=True)

    assert added == []
    assert "overlay is complete" in report
    # Agent should now be deployable (not missing).
    assert ao.missing_categories(proj) == []


# --- CLI ---------------------------------------------------------------------


def test_cli_agents_lists_status(tmp_path, monkeypatch):
    proj = _project(tmp_path, overlay="workflow-docs:\n  - README.md\n")
    _agent(proj / ".pkit" / "agents" / "core", "needs-arch", owns=["<architecture-docs>"])
    monkeypatch.chdir(proj)
    result = CliRunner().invoke(main, ["agents"])
    assert result.exit_code == 0, result.output
    assert "needs-arch" in result.output
    assert "SKIPPED" in result.output
    assert "architecture-docs" in result.output


def test_cli_agents_skip_report_leads_with_adopt_and_names_reconcile(tmp_path, monkeypatch):
    """The pkit agents skip report leads with `pkit agents adopt` and names
    `pkit agents reconcile --write` as the custom-layout fallback alongside the
    overlay-file path (regression for issue #31; updated for issue #49)."""
    proj = _project(tmp_path, overlay="workflow-docs:\n  - README.md\n")
    _agent(proj / ".pkit" / "agents" / "core", "needs-arch", owns=["<architecture-docs>"])
    monkeypatch.chdir(proj)
    result = CliRunner().invoke(main, ["--color", "never", "agents"])
    assert result.exit_code == 0, result.output
    footer = _skip_footer(result.output)
    assert "Deploy the skipped agent(s):  pkit agents adopt <agent>" in footer
    assert "pkit agents reconcile --write" in footer
    assert "overlay.yaml" in result.output
    assert "No conventional folder" not in footer


def _skip_footer(output: str) -> str:
    """The `pkit agents` status footer: from the `Skipped:` line to the command list,
    which names `pkit agents adopt` whatever is skipped."""
    return output.split("Skipped:", 1)[1].split("Commands", 1)[0]


def test_cli_agents_names_no_adopt_for_a_category_with_no_conventional_folder(
    tmp_path, monkeypatch
):
    """`adopt` refuses a category with no conventional folder, so the skip report
    names only what works: the overlay, or `reconcile --write` (#2469)."""
    proj = _project(tmp_path, overlay="workflow-docs:\n  - README.md\n")
    _agent(proj / ".pkit" / "agents" / "project", "release-checker", owns=["<release-notes>"])
    monkeypatch.chdir(proj)
    result = CliRunner().invoke(main, ["--color", "never", "agents"])
    assert result.exit_code == 0, result.output
    footer = _skip_footer(result.output)
    assert "No conventional folder (release-notes)" in footer
    assert "overlay.yaml" in footer and "pkit agents reconcile --write" in footer
    assert "adopt" not in footer


def test_cli_agents_names_adopt_only_for_the_agents_it_serves(tmp_path, monkeypatch):
    """An agent lacking a category with no conventional folder is no agent `adopt`
    serves, even where another category it lacks has one."""
    proj = _project(tmp_path, overlay="workflow-docs:\n  - README.md\n")
    core = proj / ".pkit" / "agents" / "core"
    _agent(core, "needs-arch", owns=["<architecture-docs>"])
    _agent(core, "mixed", owns=["<architecture-docs>", "<release-notes>"])
    monkeypatch.chdir(proj)
    result = CliRunner().invoke(main, ["--color", "never", "agents"])
    assert result.exit_code == 0, result.output
    footer = _skip_footer(result.output)
    assert "Deploy needs-arch:  pkit agents adopt <agent>" in footer
    assert "Deploy the skipped agent(s)" not in footer
    assert "No conventional folder (release-notes)" in footer


def test_cli_agents_never_load_bearing(tmp_path, monkeypatch):
    from project_kit import cli_render

    proj = _project(tmp_path, overlay="workflow-docs:\n  - README.md\n")
    _agent(proj / ".pkit" / "agents" / "core", "needs-arch", owns=["<architecture-docs>"])
    monkeypatch.chdir(proj)
    always = CliRunner().invoke(main, ["--color", "always", "agents"]).output
    never = CliRunner().invoke(main, ["--color", "never", "agents"]).output
    assert "\033[" in always
    assert cli_render.strip_ansi(always) == never


# --- reconcile: detect-then-fill (issue #45) ---------------------------------


def test_reconcile_auto_fills_when_conventional_dir_exists(tmp_path):
    """State 4 (detect-then-fill): missing category + conventional default dir
    exists → written uncommented; agent becomes deployable after write."""
    proj = _project(tmp_path, overlay="workflow-docs:\n  - README.md\n")
    _agent(proj / ".pkit" / "agents" / "core", "a", owns=["<architecture-docs>"])
    overlay = proj / ".pkit" / "agents" / "project" / "overlay.yaml"

    # Create the conventional default directory.
    (proj / "docs" / "architecture").mkdir(parents=True)

    added, _report = ao.reconcile_overlay(proj, write=True)

    assert "architecture-docs" in added
    text = overlay.read_text()
    # Written uncommented — no leading `#` on the category key line.
    assert "architecture-docs:" in text
    assert "# architecture-docs:" not in text
    # Verify the conventional path was written.
    assert "docs/architecture" in text
    # Category is now defined → agent is deployable.
    assert ao.missing_categories(proj) == []


def test_reconcile_auto_fill_dry_run_does_not_write(tmp_path):
    """Dry-run with conventional dir present: reports what would be written but
    does not touch the file."""
    proj = _project(tmp_path, overlay="workflow-docs:\n  - README.md\n")
    _agent(proj / ".pkit" / "agents" / "core", "a", owns=["<architecture-docs>"])
    overlay = proj / ".pkit" / "agents" / "project" / "overlay.yaml"
    before = overlay.read_text()

    (proj / "docs" / "architecture").mkdir(parents=True)

    added, report = ao.reconcile_overlay(proj, write=False)

    assert "architecture-docs" in added
    assert overlay.read_text() == before  # untouched
    assert "dry-run" in report
    assert "architecture-docs" in report


def test_reconcile_stubs_when_conventional_dir_absent(tmp_path):
    """Missing category without a conventional dir → commented stub (unchanged
    from issue #40 behaviour)."""
    proj = _project(tmp_path, overlay="workflow-docs:\n  - README.md\n")
    _agent(proj / ".pkit" / "agents" / "core", "a", owns=["<architecture-docs>"])
    overlay = proj / ".pkit" / "agents" / "project" / "overlay.yaml"

    # Do NOT create docs/architecture.
    added, report = ao.reconcile_overlay(proj, write=True)

    assert "architecture-docs" in added
    text = overlay.read_text()
    # Must be commented — dir was absent so we can't auto-fill.
    assert "# architecture-docs:" in text
    # Category still missing from deploy's perspective.
    assert ao.missing_categories(proj) == ["architecture-docs"]
    assert "uncomment" in report


def test_reconcile_does_not_overwrite_adopter_set_value(tmp_path):
    """An adopter-set (uncommented, non-conventional) value is never clobbered."""
    overlay_text = "workflow-docs:\n  - README.md\narchitecture-docs:\n  - docs/custom-arch/\n"
    proj = _project(tmp_path, overlay=overlay_text)
    _agent(proj / ".pkit" / "agents" / "core", "a", owns=["<architecture-docs>"])
    overlay = proj / ".pkit" / "agents" / "project" / "overlay.yaml"
    before = overlay.read_text()

    # Create conventional dir — reconcile must NOT overwrite the adopter value.
    (proj / "docs" / "architecture").mkdir(parents=True)

    added, report = ao.reconcile_overlay(proj, write=True)

    assert added == []
    assert overlay.read_text() == before  # unchanged
    assert "overlay is complete" in report
    # Confirm the adopter's custom path survived.
    assert "docs/custom-arch/" in overlay.read_text()


def test_reconcile_mixed_auto_fill_and_stub(tmp_path):
    """Two missing categories: one with the conventional dir present (auto-fill),
    one without (stub).  Both returned in added; correct form for each."""
    proj = _project(tmp_path, overlay="workflow-docs:\n  - README.md\n")
    # Agent references both architecture-docs and adr-records.
    _agent(proj / ".pkit" / "agents" / "core", "a", owns=["<architecture-docs>", "<adr-records>"])
    overlay = proj / ".pkit" / "agents" / "project" / "overlay.yaml"

    # Only architecture-docs conventional dir exists; adr-records dir does not.
    (proj / "docs" / "architecture").mkdir(parents=True)

    added, _report = ao.reconcile_overlay(proj, write=True)

    assert set(added) == {"architecture-docs", "adr-records"}
    text = overlay.read_text()
    # architecture-docs → uncommented (dir existed).
    assert "architecture-docs:" in text
    assert "# architecture-docs:" not in text
    # adr-records → commented stub (dir absent).
    assert "# adr-records:" in text
    # Only architecture-docs is now deployable; adr-records still missing.
    assert ao.missing_categories(proj) == ["adr-records"]


def test_reconcile_auto_fill_idempotent(tmp_path):
    """After auto-fill, a second reconcile call reports 'overlay is complete'
    and does not re-append the category."""
    proj = _project(tmp_path, overlay="workflow-docs:\n  - README.md\n")
    _agent(proj / ".pkit" / "agents" / "core", "a", owns=["<architecture-docs>"])
    overlay = proj / ".pkit" / "agents" / "project" / "overlay.yaml"

    (proj / "docs" / "architecture").mkdir(parents=True)

    ao.reconcile_overlay(proj, write=True)
    text_after_first = overlay.read_text()

    added2, report2 = ao.reconcile_overlay(proj, write=True)
    assert added2 == []
    assert overlay.read_text() == text_after_first  # unchanged
    assert "overlay is complete" in report2


def _reconcile_cli(monkeypatch, proj: Path, *args: str) -> tuple[int, str]:
    """`pkit agents reconcile` at a terminal that answers nothing: a prompt would abort."""
    monkeypatch.chdir(proj)
    monkeypatch.setattr(pc, "stdin_is_tty", lambda: True)
    result = CliRunner().invoke(main, ["--color", "never", "agents", "reconcile", *args], input="")
    return result.exit_code, result.output


def test_reconcile_shows_each_category_over_documents_and_writes_nothing(tmp_path, monkeypatch):
    """Without `--write` reconcile is the preview: each `category = path` with the agents
    that reach it, and the tree byte-identical."""
    proj = _project(tmp_path, overlay="workflow-docs:\n  - README.md\n")
    _agent(proj / ".pkit" / "agents" / "core", "a", owns=["<architecture-docs>"])
    _agent(proj / ".pkit" / "agents" / "core", "b", reads_paths=["<architecture-docs>"])
    arch = proj / "docs" / "architecture"
    arch.mkdir(parents=True)
    (arch / "overview.md").write_text("# kept\n", encoding="utf-8")
    before = _tree(proj)

    code, output = _reconcile_cli(monkeypatch, proj)

    assert code == 0, output
    assert "  architecture-docs = docs/architecture  (reached by a, b)\n" in output
    assert _tree(proj) == before


@pytest.mark.parametrize("terminal", [True, False])
def test_reconcile_write_records_over_documents_with_no_prompt(tmp_path, monkeypatch, terminal):
    """`--write` is the confirmation flag of a command that otherwise only shows what it
    would record (COR-049 point 5): nothing is asked, at a terminal or off one, and each
    recording prints its notice."""
    proj = _project(tmp_path, overlay="workflow-docs:\n  - README.md\n")
    _agent(proj / ".pkit" / "agents" / "core", "a", owns=["<architecture-docs>"])
    arch = proj / "docs" / "architecture"
    arch.mkdir(parents=True)
    (arch / "overview.md").write_text("# kept\n", encoding="utf-8")
    monkeypatch.chdir(proj)
    monkeypatch.setattr(pc, "stdin_is_tty", lambda: terminal)

    result = CliRunner().invoke(
        main, ["--color", "never", "agents", "reconcile", "--write"], input=""
    )

    assert result.exit_code == 0, result.output
    assert "[Y/n]" not in result.output
    assert (
        "recorded architecture-docs = docs/architecture  (.pkit/agents/project/overlay.yaml)\n"
        "  derived from the internal root, docs (default). Agents that reference "
        "architecture-docs now reach this folder. To change it: edit that entry, then "
        "pkit sync.\n"
    ) in result.output
    assert ao.missing_categories(proj) == []
    assert not (arch / "README.md").exists()


def test_reconcile_conventional_defaults_map_covers_architect_categories():
    """The CONVENTIONAL_CATEGORY_DEFAULTS map must declare defaults for every
    category referenced by the core architect agent, matching the paths
    documented in that agent's prose."""
    architect_src = REPO / ".pkit" / "agents" / "core" / "architect.md"
    cats = ao.agent_referenced_categories(architect_src)
    # Both architect categories have a registered conventional default.
    for cat in cats:
        assert cat in ao.CONVENTIONAL_CATEGORY_DEFAULTS, (
            f"architect category <{cat}> has no entry in CONVENTIONAL_CATEGORY_DEFAULTS"
        )


# --- reconcile: write-carrying categories ship empty (ADR-051) ---------------

_WRITE_CARRYING = "process-authoring-targets"


def test_reconcile_write_fills_write_carrying_category_with_empty_list(tmp_path):
    """`reconcile --write` writes `cat: []` uncommented, restoring fresh-install parity.

    A commented stub would leave the agent *skipped*; the explicit empty list
    makes it deploy *inert*, which is the state a fresh install gets from the
    seed (ADR-051 Decision point 1).
    """
    proj = _project(tmp_path, overlay="workflow-docs:\n  - README.md\n")
    _agent(
        proj / ".pkit" / "agents" / "core",
        "process-author",
        owns=[f"<{_WRITE_CARRYING}>"],
        body=f"owns `<{_WRITE_CARRYING}>`",
    )

    added, report = ao.reconcile_overlay(proj, write=True)
    assert added == [_WRITE_CARRYING]
    text = (proj / ".pkit" / "agents" / "project" / "overlay.yaml").read_text()
    assert f"{_WRITE_CARRYING}: []" in text
    assert f"# {_WRITE_CARRYING}:" not in text  # uncommented, not a stub
    assert "empty list" in report
    # The category now resolves — the agent is no longer skipped.
    assert ao.missing_categories(proj) == []
    assert all(s.deployable for s in ao.agent_overlay_statuses(proj))


def test_reconcile_write_carrying_resolves_to_empty_owns(tmp_path):
    """The filled value resolves to zero paths — the agent owns nothing (inert)."""
    proj = _project(tmp_path, overlay=f"{_WRITE_CARRYING}: []\n")
    values = ao.load_overlay_values(proj)
    entries, undefined = ao.expand_placeholders(
        [f"<{_WRITE_CARRYING}>"], agent_name="process-author", overlay=values
    )
    assert entries == [] and undefined == []


def test_reconcile_write_carrying_dry_run_does_not_write(tmp_path):
    proj = _project(tmp_path, overlay="workflow-docs:\n  - README.md\n")
    _agent(
        proj / ".pkit" / "agents" / "core",
        "process-author",
        owns=[f"<{_WRITE_CARRYING}>"],
        body=f"owns `<{_WRITE_CARRYING}>`",
    )
    before = (proj / ".pkit" / "agents" / "project" / "overlay.yaml").read_text()

    added, report = ao.reconcile_overlay(proj, write=False)
    assert added == [_WRITE_CARRYING]
    assert "dry-run" in report
    assert (proj / ".pkit" / "agents" / "project" / "overlay.yaml").read_text() == before


def test_reconcile_write_carrying_idempotent(tmp_path):
    proj = _project(tmp_path, overlay="workflow-docs:\n  - README.md\n")
    _agent(
        proj / ".pkit" / "agents" / "core",
        "process-author",
        owns=[f"<{_WRITE_CARRYING}>"],
        body=f"owns `<{_WRITE_CARRYING}>`",
    )
    ao.reconcile_overlay(proj, write=True)
    after_first = (proj / ".pkit" / "agents" / "project" / "overlay.yaml").read_text()

    added, report = ao.reconcile_overlay(proj, write=True)
    assert added == []
    assert (proj / ".pkit" / "agents" / "project" / "overlay.yaml").read_text() == after_first
    assert "overlay is complete" in report


def test_reconcile_write_carrying_does_not_overwrite_adopter_paths(tmp_path):
    """An adopter who nominated real paths keeps them — never reset to `[]`."""
    overlay = f"{_WRITE_CARRYING}:\n  - .pkit/capabilities/mine/schemas/flow.yaml\n"
    proj = _project(tmp_path, overlay=overlay)
    _agent(
        proj / ".pkit" / "agents" / "core",
        "process-author",
        owns=[f"<{_WRITE_CARRYING}>"],
        body=f"owns `<{_WRITE_CARRYING}>`",
    )

    added, _ = ao.reconcile_overlay(proj, write=True)
    assert added == []
    assert (proj / ".pkit" / "agents" / "project" / "overlay.yaml").read_text() == overlay


def test_reconcile_mixes_empty_fill_with_conventional_fill(tmp_path):
    """The two fill kinds coexist: one gets `[]`, the other its conventional dir."""
    proj = _project(tmp_path, overlay="workflow-docs:\n  - README.md\n")
    (proj / "docs" / "architecture").mkdir(parents=True)
    _agent(
        proj / ".pkit" / "agents" / "core",
        "process-author",
        owns=[f"<{_WRITE_CARRYING}>"],
        body=f"owns `<{_WRITE_CARRYING}>`",
    )
    _agent(
        proj / ".pkit" / "agents" / "core",
        "architect",
        owns=["<architecture-docs>"],
        body="owns `<architecture-docs>`",
    )

    added, _ = ao.reconcile_overlay(proj, write=True)
    assert set(added) == {_WRITE_CARRYING, "architecture-docs"}
    text = (proj / ".pkit" / "agents" / "project" / "overlay.yaml").read_text()
    assert f"{_WRITE_CARRYING}: []" in text
    assert "architecture-docs:\n  - docs/architecture" in text


def test_agents_status_says_write_carrying_is_not_adoptable(tmp_path, monkeypatch):
    """The `pkit agents` skip report must not send the adopter to a command that refuses."""
    proj = _project(tmp_path, overlay="workflow-docs:\n  - README.md\n")
    _agent(
        proj / ".pkit" / "agents" / "core",
        "process-author",
        owns=[f"<{_WRITE_CARRYING}>"],
        body=f"owns `<{_WRITE_CARRYING}>`",
    )
    monkeypatch.chdir(proj)
    result = CliRunner().invoke(main, ["agents"])
    assert result.exit_code == 0, result.output
    assert "Not adoptable" in result.output
    assert _WRITE_CARRYING in result.output
    assert "reconcile --write" in result.output


# --- optional reads: patterns-only categories (ADR-052) ----------------------


def test_optional_undefined_deploys_and_drops_item(tmp_path):
    """A patterns-only category undefined in the overlay: the resolver deploys
    the agent (exit 0) and drops the item; the backbone reports it deployable
    with the category classed optional (ADR-052 Decision 3)."""
    proj = _project(tmp_path, overlay="")
    overlay = proj / ".pkit" / "agents" / "project" / "overlay.yaml"
    src = _agent(
        proj / ".pkit" / "agents" / "core", "producer", reads_patterns=["<project-conventions>"]
    )

    code, fm, stderr = _resolve_via_adapter(src, "producer", overlay)
    assert code == 0, stderr
    assert fm is not None
    reads = fm.get("reads") or {}
    assert reads.get("patterns", []) == []  # the undefined optional item dropped

    st = {s.name: s for s in ao.agent_overlay_statuses(proj)}["producer"]
    assert st.deployable
    assert st.optional == ("project-conventions",)
    assert st.missing == ("project-conventions",)  # undefined, but non-blocking


def test_optional_defined_substitutes_the_path(tmp_path):
    """When the optional category *is* defined, the resolver substitutes the
    resolved path just like any placeholder (ADR-052: defined → the path)."""
    proj = _project(tmp_path, overlay="project-conventions:\n  - docs/conventions/\n")
    overlay = proj / ".pkit" / "agents" / "project" / "overlay.yaml"
    src = _agent(
        proj / ".pkit" / "agents" / "core", "producer", reads_patterns=["<project-conventions>"]
    )

    code, fm, stderr = _resolve_via_adapter(src, "producer", overlay)
    assert code == 0, stderr
    assert fm is not None
    assert fm["reads"]["patterns"] == ["docs/conventions/"]

    st = {s.name: s for s in ao.agent_overlay_statuses(proj)}["producer"]
    assert st.deployable
    assert st.missing == ()


def test_patterns_plus_hard_reference_stays_hard(tmp_path):
    """A category referenced both under `reads.patterns` and a hard key (`owns`)
    is *hard* — the hard reference wins (ADR-052 Decision 2). Undefined → the
    resolver exits non-zero and the backbone reports it not deployable."""
    proj = _project(tmp_path, overlay="")
    overlay = proj / ".pkit" / "agents" / "project" / "overlay.yaml"
    src = _agent(
        proj / ".pkit" / "agents" / "core",
        "dual",
        owns=["<shared-cat>"],
        reads_patterns=["<shared-cat>"],
        body="owns `<shared-cat>`",
    )

    code, _fm, stderr = _resolve_via_adapter(src, "dual", overlay)
    assert code != 0
    assert "shared-cat" in stderr

    st = {s.name: s for s in ao.agent_overlay_statuses(proj)}["dual"]
    assert not st.deployable
    assert "shared-cat" not in st.optional  # hard reference wins


def test_reconcile_surfaces_optional_category_as_optional(tmp_path):
    """reconcile adds a patterns-only category as an *optional* commented stub,
    framed 'the agent already deploys', and the agent stays deployable."""
    proj = _project(tmp_path, overlay="workflow-docs:\n  - README.md\n")
    _agent(proj / ".pkit" / "agents" / "core", "producer", reads_patterns=["<project-conventions>"])
    overlay = proj / ".pkit" / "agents" / "project" / "overlay.yaml"

    added, report = ao.reconcile_overlay(proj, write=True)
    assert "project-conventions" in added
    text = overlay.read_text()
    assert "# project-conventions:" in text  # commented (not a hard blocker)
    assert "optional" in report.lower()

    # The agent deploys regardless — the optional category never blocks it.
    st = {s.name: s for s in ao.agent_overlay_statuses(proj)}["producer"]
    assert st.deployable
    assert ao.optional_categories(proj) == {"project-conventions"}


def test_optional_drop_parity_with_adapter_resolver(tmp_path):
    """The backbone deployability verdict and the real adapter resolver agree on
    an undefined optional read: both let the agent deploy (resolver exit 0), and
    the resolved patterns list is empty."""
    proj = _project(tmp_path, overlay="")
    overlay = proj / ".pkit" / "agents" / "project" / "overlay.yaml"
    src = _agent(
        proj / ".pkit" / "agents" / "core", "producer", reads_patterns=["<project-conventions>"]
    )

    code, fm, _stderr = _resolve_via_adapter(src, "producer", overlay)
    st = {s.name: s for s in ao.agent_overlay_statuses(proj)}["producer"]
    assert (code == 0) is st.deployable is True
    assert fm is not None
    assert (fm.get("reads") or {}).get("patterns", []) == []


def test_optional_bare_key_deploys_but_is_reported(tmp_path):
    """A bare optional key (`cat:` with no value) deploys the agent — an optional
    read never blocks (ADR-052) — but the resolver reports it on stderr as a
    `warning:` line instead of dropping it silently (#916)."""
    proj = _project(tmp_path, overlay="project-conventions:\n")
    overlay = proj / ".pkit" / "agents" / "project" / "overlay.yaml"
    src = _agent(
        proj / ".pkit" / "agents" / "core", "producer", reads_patterns=["<project-conventions>"]
    )

    code, fm, stderr = _resolve_via_adapter(src, "producer", overlay)
    assert code == 0, stderr
    assert fm is not None
    assert (fm.get("reads") or {}).get("patterns", []) == []
    assert "warning: " in stderr and "<project-conventions>" in stderr


def test_optional_absent_key_is_not_reported(tmp_path):
    """An absent optional key is the normal early state: dropped with no warning."""
    proj = _project(tmp_path, overlay="")
    overlay = proj / ".pkit" / "agents" / "project" / "overlay.yaml"
    src = _agent(
        proj / ".pkit" / "agents" / "core", "producer", reads_patterns=["<project-conventions>"]
    )

    code, _fm, stderr = _resolve_via_adapter(src, "producer", overlay)
    assert code == 0, stderr
    assert "warning: " not in stderr


def test_a_bare_key_is_undefined_as_the_deploy_reads_it(tmp_path):
    """A bare key carries no value, so the deploy skips an agent that requires its
    category and drops it where it is an optional read. The scan answers the same
    of each agent."""
    proj = _project(tmp_path, overlay="architecture-docs:\nproject-conventions:\n")
    overlay = proj / ".pkit" / "agents" / "project" / "overlay.yaml"
    core = proj / ".pkit" / "agents" / "core"
    requires = _agent(core, "requires", owns=["<architecture-docs>"])
    reads = _agent(core, "reads", reads_patterns=["<project-conventions>"])

    statuses = {s.name: s for s in ao.agent_overlay_statuses(proj)}
    for src, name, category in (
        (requires, "requires", "architecture-docs"),
        (reads, "reads", "project-conventions"),
    ):
        code, _fm, _stderr = _resolve_via_adapter(src, name, overlay)
        assert (code == 0) is statuses[name].deployable
        assert statuses[name].missing == (category,)
    assert not statuses["requires"].deployable
    assert statuses["reads"].deployable


def test_an_agent_whose_own_override_is_bare_reaches_no_value_recorded_for_the_rest(tmp_path):
    """An agent's own override wins over the top level, a bare one too. So a value
    recorded at the top level is reached by the agents with no override of their own."""
    proj = _project(tmp_path, overlay="overrides:\n  shadowed:\n    architecture-docs:\n")
    core = proj / ".pkit" / "agents" / "core"
    _agent(core, "plain", owns=["<architecture-docs>"])
    _agent(core, "shadowed", owns=["<architecture-docs>"])

    statuses = {s.name: s for s in ao.agent_overlay_statuses(proj)}
    assert statuses["plain"].missing == statuses["shadowed"].missing == ("architecture-docs",)
    assert ao.agents_reaching(proj) == {"architecture-docs": ["plain"]}


# --- one reading of "undefined" (#3569) ---------------------------------------

_OVERLAY = Path(".pkit") / "agents" / "project" / "overlay.yaml"


def _two_architects(tmp_path: Path, overlay: str) -> Path:
    """A project whose agents `one` and `two` both require `architecture-docs`."""
    proj = _project(tmp_path, overlay=overlay)
    core = proj / ".pkit" / "agents" / "core"
    for name in ("one", "two"):
        _agent(core, name, owns=["<architecture-docs>"])
    return proj


_UNDEFINED_FOR_AN_AGENT = [
    pytest.param("workflow-docs:\n  - README.md\n", id="left-out"),
    pytest.param("architecture-docs:\n", id="key-with-no-value"),
    pytest.param(
        "overrides:\n  one:\n    architecture-docs:\n      - docs/custom/\n",
        id="defined-only-in-another-agents-override",
    ),
    pytest.param(
        "architecture-docs:\n  - docs/architecture\noverrides:\n  one:\n    architecture-docs:\n",
        id="no-value-in-the-agents-own-override",
    ),
]


@pytest.mark.parametrize("overlay", _UNDEFINED_FOR_AN_AGENT)
@pytest.mark.parametrize("write", [False, True], ids=["dry-run", "write"])
def test_reconcile_reports_no_complete_overlay_while_an_agent_lacks_a_category(
    tmp_path, overlay, write
):
    """`reconcile` takes "undefined" from the reading the deploy and `pkit agents`
    take: it never says the overlay is complete while an agent that requires a
    category is skipped for it, however the overlay leaves it undefined."""
    proj = _two_architects(tmp_path, overlay)
    statuses = {s.name: s for s in ao.agent_overlay_statuses(proj)}
    for name, status in statuses.items():
        source = proj / ".pkit" / "agents" / "core" / f"{name}.md"
        code, _fm, _stderr = _resolve_via_adapter(source, name, proj / _OVERLAY)
        assert (code == 0) is status.deployable
    assert not all(s.deployable for s in statuses.values())

    _added, report = ao.reconcile_overlay(proj, write=write)

    assert "overlay is complete" not in report
    assert "architecture-docs" in report


def test_reconcile_fills_a_key_given_with_no_value_on_its_own_line(tmp_path):
    """A key given with no value leaves its category undefined, so `reconcile --write`
    records the conventional folder on that key, and the empty list on a
    write-carrying one, keeping every other line. One with nothing to fill it is
    reported, and nothing is written for it."""
    text = (
        "# the project's overlay\n"
        "architecture-docs:\n"
        f"{_WRITE_CARRYING}:\n"
        "project-conventions:\n"
        "workflow-docs:\n  - README.md\n"
    )
    proj = _project(tmp_path, overlay=text)
    core = proj / ".pkit" / "agents" / "core"
    _agent(core, "requires", owns=["<architecture-docs>"])
    _agent(core, "process-author", owns=[f"<{_WRITE_CARRYING}>"])
    _agent(core, "reads", reads_patterns=["<project-conventions>"])
    (proj / "docs" / "architecture").mkdir(parents=True)  # the conventional folder, present
    overlay = proj / _OVERLAY

    added, report = ao.reconcile_overlay(proj, write=False)
    assert set(added) == {"architecture-docs", _WRITE_CARRYING}
    assert f"  {_WRITE_CARRYING}: []  (on its key, given with no value)" in report
    assert "architecture-docs = docs/architecture" in report
    assert "given as a key with no value" in report
    assert "  project-conventions:  (optional: the agent already deploys without it)" in report
    assert overlay.read_text() == text

    added, report = ao.reconcile_overlay(proj, write=True)
    assert set(added) == {"architecture-docs", _WRITE_CARRYING}
    written = overlay.read_text()
    assert written.startswith("# the project's overlay\n")
    assert re.search(r"(?m)^architecture-docs:\n  - docs/architecture$", written)
    assert f"\n{_WRITE_CARRYING}: []\n" in written
    assert "\nproject-conventions:\nworkflow-docs:\n  - README.md\n" in written
    assert len(re.findall(r"(?m)^architecture-docs:", written)) == 1
    assert ao.missing_categories(proj) == ["project-conventions"]

    # A second run writes nothing, and still names the key that has no value.
    added, report = ao.reconcile_overlay(proj, write=True)
    assert added == []
    assert overlay.read_text() == written
    assert "project-conventions:" in report and "overlay is complete" not in report


def test_reconcile_records_at_the_top_level_a_category_another_agents_override_defines(
    tmp_path,
):
    """A category defined only in one agent's override is undefined for the rest, so
    `reconcile --write` records it at the top level, which reaches them; the override
    stays the agent's own."""
    text = "overrides:\n  one:\n    architecture-docs:\n      - docs/custom/\n"
    proj = _two_architects(tmp_path, text)
    (proj / "docs" / "architecture").mkdir(parents=True)

    _added, report = ao.reconcile_overlay(proj, write=False)
    assert "  architecture-docs = docs/architecture  (reached by two)" in report

    added, _report = ao.reconcile_overlay(proj, write=True)
    assert added == ["architecture-docs"]
    assert ao.missing_categories(proj) == []
    values = ao.load_overlay_values(proj)
    assert values.resolve("one", "architecture-docs") == ["docs/custom/"]
    assert values.resolve("two", "architecture-docs") == ["docs/architecture"]


def test_reconcile_stubs_a_category_another_agents_override_defines(tmp_path):
    """With no conventional folder, the category is stubbed at the top level for the
    agents it is undefined for, rather than read as defined by another's override."""
    text = "overrides:\n  one:\n    architecture-docs:\n      - docs/custom/\n"
    proj = _two_architects(tmp_path, text)

    added, report = ao.reconcile_overlay(proj, write=True)
    assert added == ["architecture-docs"]
    assert "# architecture-docs:" in (proj / _OVERLAY).read_text()
    assert "overlay is complete" not in report


def test_reconcile_reports_a_key_with_no_value_in_an_agents_own_override(tmp_path):
    """An agent's own override wins over the top level, a key with no value too, so
    `reconcile` names that key and writes nothing: no top-level value reaches it."""
    text = "architecture-docs:\n  - docs/architecture\noverrides:\n  one:\n    architecture-docs:\n"
    proj = _two_architects(tmp_path, text)

    added, report = ao.reconcile_overlay(proj, write=True)
    assert added == []
    assert (proj / _OVERLAY).read_text() == text
    assert "  overrides.one.architecture-docs:" in report
    assert "remove it so the top level reaches the agent" in report


_OPTIONAL = "house-style"


@pytest.mark.parametrize(
    ("overlay", "without"),
    [
        pytest.param("workflow-docs:\n  - README.md\n", ["producer", "reviewer"], id="left-out"),
        pytest.param(f"{_OPTIONAL}:\n", ["producer", "reviewer"], id="bare-key"),
        pytest.param(f"{_OPTIONAL}: []\n", None, id="empty-list"),
        pytest.param(
            f"overrides:\n  producer:\n    {_OPTIONAL}:\n      - docs/style.md\n",
            ["reviewer"],
            id="one-agents-override",
        ),
        pytest.param(f"{_OPTIONAL}:\n  - docs/style.md\n", None, id="defined"),
    ],
)
def test_undefined_optional_reads_name_the_agents_that_deploy_without_each(
    tmp_path, monkeypatch, overlay, without
):
    """An optional category is listed with each agent the overlay gives it no value
    for, and not at all once every agent that reads it has one, an explicit empty
    list among them. `pkit agents` says so in the one line `pkit status` says too."""
    proj = _project(tmp_path, overlay=overlay)
    core = proj / ".pkit" / "agents" / "core"
    for name in ("producer", "reviewer"):
        _agent(core, name, reads_patterns=[f"<{_OPTIONAL}>"])
    _agent(core, "unrelated", reads_paths=["README.md"])

    undefined = ao.undefined_optional_reads(proj)
    assert undefined == ({_OPTIONAL: without} if without else {})

    monkeypatch.chdir(proj)
    result = CliRunner().invoke(main, ["--color", "never", "agents"])
    assert result.exit_code == 0, result.output
    assert "SKIPPED" not in result.output
    if without:
        assert ao.optional_reads_line(undefined) in result.output
        assert f"{_OPTIONAL} ({', '.join(without)})" in result.output
    else:
        assert "Optional" not in result.output


def test_a_category_one_agent_requires_is_no_optional_read(tmp_path):
    """A category any agent names in a required channel is a skip cause, never an
    enrichment, though another agent reads it optionally (`optional_categories`)."""
    proj = _project(tmp_path, overlay="")
    core = proj / ".pkit" / "agents" / "core"
    _agent(core, "reader", reads_patterns=["<shared-cat>"])
    _agent(core, "owner", owns=["<shared-cat>"])

    assert ao.undefined_optional_reads(proj) == {}


@pytest.mark.parametrize(
    "overlay",
    [
        pytest.param(f"{_OPTIONAL}:\n", id="key-with-no-value"),
        pytest.param(
            f"overrides:\n  producer:\n    {_OPTIONAL}:\n      - docs/style.md\n",
            id="defined-only-in-another-agents-override",
        ),
        pytest.param(
            f"{_OPTIONAL}:\n  - docs/style.md\noverrides:\n  producer:\n    {_OPTIONAL}:\n",
            id="no-value-in-the-agents-own-override",
        ),
    ],
)
def test_the_optional_line_names_a_reconcile_that_reports_the_category(tmp_path, overlay):
    """The line `pkit agents` and `pkit status` both print closes by naming
    `pkit agents reconcile`, so that command reports each category the line names,
    and never says the overlay is complete (#3569)."""
    proj = _project(tmp_path, overlay=overlay)
    core = proj / ".pkit" / "agents" / "core"
    for name in ("producer", "reviewer"):
        _agent(core, name, reads_patterns=[f"<{_OPTIONAL}>"])

    undefined = ao.undefined_optional_reads(proj)
    assert list(undefined) == [_OPTIONAL]
    assert "`pkit agents reconcile`" in ao.optional_reads_line(undefined)

    _added, report = ao.reconcile_overlay(proj, write=False)
    assert _OPTIONAL in report
    assert "overlay is complete" not in report


# --- the skip report's hints act (#3569) -------------------------------------


def test_cli_agents_sends_a_required_key_with_no_value_and_no_folder_to_the_overlay(
    tmp_path, monkeypatch
):
    """`reconcile --write` adds no stub beside a key that is there, so the skip report
    sends a key given with no value straight to its paths."""
    proj = _project(tmp_path, overlay="release-notes:\n")
    _agent(proj / ".pkit" / "agents" / "project", "release-checker", owns=["<release-notes>"])
    monkeypatch.chdir(proj)
    result = CliRunner().invoke(main, ["--color", "never", "agents"])
    assert result.exit_code == 0, result.output
    footer = _skip_footer(result.output)
    assert "Given with no value (release-notes): set the paths on each key" in footer
    assert "reconcile --write" not in footer and "adopt" not in footer


def test_cli_agents_names_adopt_for_a_conventional_key_with_no_value_and_adopt_fills_it(
    tmp_path, monkeypatch
):
    """A key given with no value, of a category with a conventional folder: the skip
    report names `adopt`, which fills the key, and no stub."""
    proj = _project(tmp_path, overlay="architecture-docs:\n")
    _agent(proj / ".pkit" / "agents" / "core", "needs-arch", owns=["<architecture-docs>"])
    monkeypatch.chdir(proj)
    result = CliRunner().invoke(main, ["--color", "never", "agents"])
    assert result.exit_code == 0, result.output
    footer = _skip_footer(result.output)
    assert "Deploy the skipped agent(s):  pkit agents adopt <agent>" in footer
    assert "Custom doc layout:            set paths in overlay.yaml → pkit sync" in footer
    assert "reconcile --write" not in footer

    ao.adopt_agent(proj, "needs-arch", deploy_fn=_deploy_ok)
    assert ao.missing_categories(proj) == []


def test_cli_agents_names_adopt_for_an_agent_another_agents_override_leaves_out(
    tmp_path, monkeypatch
):
    """A category defined only in one agent's override skips the rest, which `adopt`
    serves by recording the category at the top level."""
    text = "overrides:\n  one:\n    architecture-docs:\n      - docs/custom/\n"
    proj = _two_architects(tmp_path, text)
    monkeypatch.chdir(proj)
    result = CliRunner().invoke(main, ["--color", "never", "agents"])
    assert result.exit_code == 0, result.output
    footer = _skip_footer(result.output)
    assert "Deploy the skipped agent(s):  pkit agents adopt <agent>" in footer
    assert "pkit agents reconcile --write → set paths → pkit sync" in footer

    ao.adopt_agent(proj, "two", deploy_fn=_deploy_ok)
    assert all(s.deployable for s in ao.agent_overlay_statuses(proj))


def test_cli_agents_sends_a_key_with_no_value_in_an_agents_own_override_to_that_key(
    tmp_path, monkeypatch
):
    """No fill command reaches an agent whose own override gives the category no
    value, so the skip report names that key, and neither `adopt` nor `reconcile`."""
    text = "architecture-docs:\n  - docs/architecture\noverrides:\n  one:\n    architecture-docs:\n"
    proj = _two_architects(tmp_path, text)
    monkeypatch.chdir(proj)
    result = CliRunner().invoke(main, ["--color", "never", "agents"])
    assert result.exit_code == 0, result.output
    footer = _skip_footer(result.output)
    assert "No value in an agent's own override (overrides.one.architecture-docs)" in footer
    assert "adopt" not in footer and "reconcile" not in footer


def test_cli_agents_says_reconcile_fills_a_write_carrying_key_with_no_value(tmp_path, monkeypatch):
    """The skip report's `reconcile --write` fills a write-carrying key given with no
    value with the empty list, as it does one left out."""
    proj = _project(tmp_path, overlay=f"{_WRITE_CARRYING}:\n")
    _agent(proj / ".pkit" / "agents" / "core", "process-author", owns=[f"<{_WRITE_CARRYING}>"])
    monkeypatch.chdir(proj)
    result = CliRunner().invoke(main, ["--color", "never", "agents"])
    assert result.exit_code == 0, result.output
    assert f"Not adoptable ({_WRITE_CARRYING}): reconcile --write fills" in result.output

    ao.reconcile_overlay(proj, write=True)
    assert all(s.deployable for s in ao.agent_overlay_statuses(proj))


# --- adopt (issue #47) -------------------------------------------------------


def _deploy_ok(target_root: Path, agent_name: str) -> bool:
    """Stub deploy_fn that always succeeds (avoids invoking deploy-agents.sh in tests)."""
    return True


def test_adopt_refuses_write_carrying_category_with_the_honest_reason(tmp_path):
    """`adopt` structurally cannot serve a write-carrying category (ADR-051).

    The refusal must say *why* — no conventional default exists for paths core
    cannot enumerate — and point at reconcile, not at a stub the adopter would
    then have to fill by hand.
    """
    proj = _project(tmp_path, overlay="workflow-docs:\n  - README.md\n")
    _agent(
        proj / ".pkit" / "agents" / "core",
        "process-author",
        owns=[f"<{_WRITE_CARRYING}>"],
        body=f"owns `<{_WRITE_CARRYING}>`",
    )

    with pytest.raises(click.ClickException) as exc:
        ao.adopt_agent(proj, "process-author", deploy_fn=_deploy_ok)
    message = str(exc.value)
    assert "cannot serve" in message and _WRITE_CARRYING in message
    assert "pkit agents reconcile --write" in message


def test_adopt_deploys_when_write_carrying_category_already_set(tmp_path):
    """Already `[]`: nothing to create, so adopt just deploys rather than erroring."""
    proj = _project(tmp_path, overlay=f"{_WRITE_CARRYING}: []\n")
    _agent(
        proj / ".pkit" / "agents" / "core",
        "process-author",
        owns=[f"<{_WRITE_CARRYING}>"],
        body=f"owns `<{_WRITE_CARRYING}>`",
    )

    result = ao.adopt_agent(proj, "process-author", deploy_fn=_deploy_ok)
    assert result.categories_wired == ()
    assert result.categories_already_set == (_WRITE_CARRYING,)
    assert result.deployed is True


def test_adopt_deploys_agent_whose_optional_category_is_undefined(tmp_path):
    """An optional read with no conventional default is not a prerequisite
    (ADR-052): adopt deploys the agent, leaves the overlay alone, and reports the
    category as optional-unset instead of refusing (#916)."""
    overlay_text = "workflow-docs:\n  - README.md\n"
    proj = _project(tmp_path, overlay=overlay_text)
    _agent(proj / ".pkit" / "agents" / "core", "producer", reads_patterns=["<project-conventions>"])
    overlay = proj / ".pkit" / "agents" / "project" / "overlay.yaml"

    result = ao.adopt_agent(proj, "producer", deploy_fn=_deploy_ok)
    assert result.deployed is True
    assert result.categories_optional_unset == ("project-conventions",)
    assert result.categories_wired == ()
    assert overlay.read_text() == overlay_text


def test_adopt_wires_hard_category_and_sets_optional_aside(tmp_path):
    """Mixed agent: the hard category is wired to its conventional default, the
    optional one is set aside — neither blocks the other."""
    proj = _project(tmp_path, overlay="workflow-docs:\n  - README.md\n")
    _agent(
        proj / ".pkit" / "agents" / "core",
        "mixed",
        owns=["<architecture-docs>"],
        reads_patterns=["<project-conventions>"],
    )

    result = ao.adopt_agent(proj, "mixed", deploy_fn=_deploy_ok)
    assert result.categories_wired == ("architecture-docs",)
    assert result.categories_optional_unset == ("project-conventions",)
    assert result.deployed is True


def test_adopt_cli_reports_optional_category_left_undefined(tmp_path, monkeypatch):
    """CLI: the optional category is named as optional, not as a blocker."""
    proj = _project(tmp_path, overlay="workflow-docs:\n  - README.md\n")
    _agent(proj / ".pkit" / "agents" / "core", "producer", reads_patterns=["<project-conventions>"])
    monkeypatch.chdir(proj)
    monkeypatch.setattr(ao, "_deploy_agent", lambda *a, **k: True)

    result = CliRunner().invoke(main, ["agents", "adopt", "producer"])
    assert result.exit_code == 0, result.output
    assert "optional" in result.output and "project-conventions" in result.output
    assert "overlay already complete" not in result.output
    assert "deployed" in result.output


def test_adopt_fresh_creates_dirs_and_wires_overlay(tmp_path, monkeypatch):
    """Fresh adopt: conventional dirs created + overlay wired uncommented + deployed —
    off a terminal, with no prompt: `adr-records` lies inside `architecture-docs` and is
    created first, yet the parent was absent when the run began, so nothing is asked
    (COR-049 point 5) and both get their seed README."""
    monkeypatch.setattr(pc, "stdin_is_tty", lambda: False)
    proj = _project(tmp_path, overlay="workflow-docs:\n  - README.md\n")
    _agent(proj / ".pkit" / "agents" / "core", "a", owns=["<architecture-docs>", "<adr-records>"])
    overlay = proj / ".pkit" / "agents" / "project" / "overlay.yaml"

    result = ao.adopt_agent(proj, "a", deploy_fn=_deploy_ok)

    # Both categories should be wired.
    assert set(result.categories_wired) == {"architecture-docs", "adr-records"}
    assert result.dirs_created == ("docs/architecture/decisions", "docs/architecture")
    assert result.deployed is True
    assert result.categories_already_set == ()

    # Dirs and seed READMEs exist on disk.
    assert (proj / "docs" / "architecture").is_dir()
    assert (proj / "docs" / "architecture" / "decisions").is_dir()
    assert (proj / "docs" / "architecture" / "decisions" / "README.md").is_file()
    assert (proj / "docs" / "architecture" / "README.md").is_file()

    # Overlay updated with both categories uncommented.
    text = overlay.read_text()
    assert re.search(r"(?m)^architecture-docs:", text)
    assert "docs/architecture" in text
    assert re.search(r"(?m)^adr-records:", text)
    assert "docs/architecture/decisions" in text
    # Not commented.
    assert "# architecture-docs:" not in text
    assert "# adr-records:" not in text

    # Agent is now deployable.
    assert ao.missing_categories(proj) == []


def test_adopt_idempotent(tmp_path):
    """Re-running adopt on an already-adopted agent → no overlay changes, no error."""
    proj = _project(tmp_path, overlay="workflow-docs:\n  - README.md\n")
    _agent(proj / ".pkit" / "agents" / "core", "a", owns=["<architecture-docs>"])
    overlay = proj / ".pkit" / "agents" / "project" / "overlay.yaml"

    ao.adopt_agent(proj, "a", deploy_fn=_deploy_ok)
    text_after_first = overlay.read_text()

    result2 = ao.adopt_agent(proj, "a", deploy_fn=_deploy_ok)
    assert result2.categories_wired == ()
    assert result2.dirs_created == ()
    assert result2.deployed is True
    assert overlay.read_text() == text_after_first  # overlay unchanged


def test_adopt_does_not_overwrite_adopter_set_value(tmp_path):
    """Adopter-set overlay value is never clobbered by adopt."""
    overlay_text = "workflow-docs:\n  - README.md\narchitecture-docs:\n  - docs/custom-arch/\n"
    proj = _project(tmp_path, overlay=overlay_text)
    _agent(proj / ".pkit" / "agents" / "core", "a", owns=["<architecture-docs>"])
    overlay = proj / ".pkit" / "agents" / "project" / "overlay.yaml"

    result = ao.adopt_agent(proj, "a", deploy_fn=_deploy_ok)

    # Category was already defined — no change.
    assert result.categories_wired == ()
    assert result.dirs_created == ()
    assert "architecture-docs" in result.categories_already_set
    assert overlay.read_text() == overlay_text  # custom path survives


def test_adopt_fills_a_key_given_with_no_value(tmp_path):
    """A key given with no value defines nothing, so `adopt` records the conventional
    folder on that key, keeping every other line, and the agent deploys (#3569)."""
    text = "# the project's overlay\narchitecture-docs:\nworkflow-docs:\n  - README.md\n"
    proj = _project(tmp_path, overlay=text)
    _agent(proj / ".pkit" / "agents" / "core", "a", owns=["<architecture-docs>"])

    result = ao.adopt_agent(proj, "a", deploy_fn=_deploy_ok)

    assert result.categories_wired == ("architecture-docs",)
    assert result.categories_already_set == ()
    assert result.dirs_created == ("docs/architecture",)
    written = (proj / _OVERLAY).read_text()
    assert written.startswith("# the project's overlay\n")
    assert written.endswith(
        "architecture-docs:\n  - docs/architecture\nworkflow-docs:\n  - README.md\n"
    )
    assert len(re.findall(r"(?m)^architecture-docs:", written)) == 1
    assert ao.missing_categories(proj) == []


def test_adopt_records_at_the_top_level_a_category_another_agents_override_defines(tmp_path):
    """Another agent's override defines nothing for this one, so `adopt` records the
    category at the top level, and the other agent keeps its own value."""
    text = "overrides:\n  one:\n    architecture-docs:\n      - docs/custom/\n"
    proj = _two_architects(tmp_path, text)

    result = ao.adopt_agent(proj, "two", deploy_fn=_deploy_ok)

    assert result.categories_wired == ("architecture-docs",)
    values = ao.load_overlay_values(proj)
    assert values.resolve("one", "architecture-docs") == ["docs/custom/"]
    assert values.resolve("two", "architecture-docs") == ["docs/architecture"]


def test_adopt_refuses_an_agent_whose_own_override_gives_a_required_category_no_value(
    tmp_path,
):
    """The agent's own override wins over any value `adopt` records at the top level,
    so `adopt` names that key and writes nothing, deploying nothing."""
    text = "overrides:\n  one:\n    architecture-docs:\n"
    proj = _two_architects(tmp_path, text)
    before = _tree(proj)
    deployed: list[str] = []

    with pytest.raises(click.ClickException) as exc:
        ao.adopt_agent(proj, "one", deploy_fn=lambda _root, name: deployed.append(name) or True)

    message = str(exc.value)
    assert "overrides.one.architecture-docs" in message
    assert "Nothing was written" in message
    assert _tree(proj) == before
    assert deployed == []


def test_adopt_sets_aside_an_optional_category_its_own_override_gives_no_value(tmp_path):
    """An optional read the agent's own override gives no value is no prerequisite,
    and no wiring reaches it: `adopt` leaves it, names it, and deploys the agent."""
    text = "overrides:\n  producer:\n    architecture-docs:\n"
    proj = _project(tmp_path, overlay=text)
    _agent(proj / ".pkit" / "agents" / "core", "producer", reads_patterns=["<architecture-docs>"])

    result = ao.adopt_agent(proj, "producer", deploy_fn=_deploy_ok)

    assert result.categories_optional_unset == ("architecture-docs",)
    assert result.categories_wired == ()
    assert (proj / _OVERLAY).read_text() == text
    assert result.deployed is True


def test_adopt_sends_a_key_with_no_value_and_no_conventional_folder_to_its_key(tmp_path):
    """`reconcile --write` adds no stub beside a key that is there, so `adopt`'s
    refusal names the key to set rather than the stub."""
    proj = _project(tmp_path, overlay="release-notes:\n")
    _agent(proj / ".pkit" / "agents" / "project", "release-checker", owns=["<release-notes>"])

    with pytest.raises(click.ClickException) as exc:
        ao.adopt_agent(proj, "release-checker", deploy_fn=_deploy_ok)

    message = str(exc.value)
    assert "Set real paths on the key of release-notes, given with no value" in message
    assert "reconcile" not in message


def test_adopt_unknown_agent_raises(tmp_path):
    """Requesting adopt for an unknown agent → clear ClickException."""
    import click

    proj = _project(tmp_path, overlay="workflow-docs:\n  - README.md\n")
    with pytest.raises(click.ClickException, match="unknown agent"):
        ao.adopt_agent(proj, "does-not-exist", deploy_fn=_deploy_ok)


def test_adopt_agent_no_categories_raises(tmp_path):
    """Agent that references no overlay categories → clear ClickException."""
    import click

    proj = _project(tmp_path, overlay="workflow-docs:\n  - README.md\n")
    # Agent with no placeholder owns/reads.
    _agent(proj / ".pkit" / "agents" / "core", "plain", body="nothing special")
    with pytest.raises(click.ClickException, match="references no overlay categories"):
        ao.adopt_agent(proj, "plain", deploy_fn=_deploy_ok)


# --- adopt: consent to record over documents (COR-049 point 5) ---------------


def _adopt_cli(
    monkeypatch, proj: Path, *args: str, terminal: bool, answer: str | None = None
) -> tuple[int, str, list[str]]:
    """Run `pkit agents adopt` at a terminal or off one; return (exit code, output,
    agents deployed)."""
    monkeypatch.chdir(proj)
    monkeypatch.setattr(pc, "stdin_is_tty", lambda: terminal)
    deployed: list[str] = []

    def deploy(_root: Path, name: str, **_kwargs: object) -> bool:
        deployed.append(name)
        return True

    monkeypatch.setattr(ao, "_deploy_agent", deploy)
    result = CliRunner().invoke(main, ["--color", "never", "agents", "adopt", *args], input=answer)
    return result.exit_code, result.output, deployed


def _architect_like(tmp_path: Path) -> Path:
    proj = _project(tmp_path, overlay="workflow-docs:\n  - README.md\n")
    _agent(proj / ".pkit" / "agents" / "core", "a", owns=["<architecture-docs>", "<adr-records>"])
    return proj


@pytest.mark.parametrize("terminal", [True, False])
def test_adopt_records_an_absent_folder_without_asking(tmp_path, monkeypatch, terminal):
    """A folder the command creates hands nothing over: recorded with no prompt, at a
    terminal and off one, and the notice says which root the path came from."""
    proj = _project(tmp_path, overlay="workflow-docs:\n  - README.md\n")
    _agent(proj / ".pkit" / "agents" / "core", "a", owns=["<architecture-docs>"])

    code, output, deployed = _adopt_cli(monkeypatch, proj, "a", terminal=terminal)

    assert code == 0, output
    assert "[Y/n]" not in output
    assert (
        "recorded architecture-docs = docs/architecture  (.pkit/agents/project/overlay.yaml)\n"
        "  derived from the internal root, docs (default). Agents that reference "
        "architecture-docs now reach this folder. To change it: edit that entry, then "
        "pkit sync.\n"
    ) in output
    assert (proj / "docs" / "architecture" / "README.md").is_file()
    assert deployed == ["a"]


def test_adopt_seeds_and_records_an_empty_folder_without_asking(tmp_path, monkeypatch):
    """A folder that exists but holds nothing is treated as absent: seed README, recorded,
    no prompt — and said to be seeded, not created."""
    monkeypatch.setattr(pc, "stdin_is_tty", lambda: False)
    proj = _project(tmp_path, overlay="workflow-docs:\n  - README.md\n")
    _agent(proj / ".pkit" / "agents" / "core", "a", owns=["<architecture-docs>"])
    (proj / "docs" / "architecture").mkdir(parents=True)

    result = ao.adopt_agent(proj, "a", deploy_fn=_deploy_ok)

    assert result.dirs_created == ()
    assert result.dirs_seeded == ("docs/architecture",)
    assert result.categories_wired == ("architecture-docs",)
    assert (proj / "docs" / "architecture" / "README.md").is_file()
    assert ao.missing_categories(proj) == []


def test_adopt_over_a_folder_holding_documents_off_a_terminal_refuses_without_yes(
    tmp_path, monkeypatch
):
    """Recording over existing documents hands them to every agent referencing the
    category: off a terminal without `--yes` the run refuses whole — exit 1, the overlay
    and the tree byte-identical, no deploy — naming `--yes` and the preview."""
    proj = _architect_like(tmp_path)
    decisions = proj / "docs" / "architecture" / "decisions"
    decisions.mkdir(parents=True)
    (decisions / "ADR-001-existing.md").write_text("# kept\n", encoding="utf-8")
    before = _tree(proj)

    code, output, deployed = _adopt_cli(monkeypatch, proj, "a", terminal=False)

    assert code == 1
    assert _tree(proj) == before
    assert deployed == []
    assert (
        "refusing to write .pkit/agents/project/overlay.yaml without consent: stdin is not a "
        "terminal and --yes was not given (COR-049 point 5).\n"
        "These folders already hold documents; recording each category puts them within "
        "reach of the agents named:\n"
        "  adr-records = docs/architecture/decisions  (reached by a)\n"
        "  architecture-docs = docs/architecture  (reached by a)\n"
        "Nothing was written. To see the change first, run:\n"
        "  pkit agents reconcile\n"
        "To consent non-interactively, run:\n"
        "  pkit agents adopt a --yes\n"
    ) in output


def test_adopt_over_a_folder_holding_documents_with_yes_records_and_deploys(tmp_path, monkeypatch):
    proj = _architect_like(tmp_path)
    arch = proj / "docs" / "architecture"
    arch.mkdir(parents=True)
    (arch / "overview.md").write_text("# kept\n", encoding="utf-8")

    code, output, deployed = _adopt_cli(monkeypatch, proj, "a", "--yes", terminal=False)

    assert code == 0, output
    assert deployed == ["a"]
    assert "[Y/n]" not in output
    assert "recorded architecture-docs = docs/architecture  (" in output
    assert "recorded adr-records = docs/architecture/decisions  (" in output
    assert ao.missing_categories(proj) == []
    # The folder holding documents gets no seed README; the one created inside it does.
    assert not (arch / "README.md").exists()
    assert (arch / "overview.md").read_text(encoding="utf-8") == "# kept\n"
    assert (arch / "decisions" / "README.md").is_file()


def test_adopt_at_a_terminal_asks_once_and_a_no_writes_nothing(tmp_path, monkeypatch):
    proj = _architect_like(tmp_path)
    arch = proj / "docs" / "architecture"
    arch.mkdir(parents=True)
    (arch / "overview.md").write_text("# kept\n", encoding="utf-8")
    before = _tree(proj)

    code, output, deployed = _adopt_cli(monkeypatch, proj, "a", terminal=True, answer="n\n")

    assert code == 1
    assert output.count("[Y/n]") == 1
    assert _tree(proj) == before
    assert deployed == []


def test_adopt_at_a_terminal_a_yes_records(tmp_path, monkeypatch):
    """The one question lists each category over documents with the agents that reach it,
    then the rest of the run, which waits on the same answer."""
    proj = _architect_like(tmp_path)
    arch = proj / "docs" / "architecture"
    arch.mkdir(parents=True)
    (arch / "overview.md").write_text("# kept\n", encoding="utf-8")

    code, output, deployed = _adopt_cli(monkeypatch, proj, "a", terminal=True, answer="y\n")

    assert code == 0, output
    assert output.startswith(
        "These folders already hold documents; recording each category puts them within "
        "reach of the agents named:\n"
        "  architecture-docs = docs/architecture  (reached by a)\n"
        "The run also records these, over folders it creates or that hold nothing:\n"
        "  adr-records = docs/architecture/decisions  (reached by a)\n"
        "Record them in .pkit/agents/project/overlay.yaml? [Y/n]: y\n"
    )
    assert deployed == ["a"]
    assert ao.missing_categories(proj) == []


def test_adopt_mixed_run_off_a_terminal_refuses_whole(tmp_path, monkeypatch):
    """One folder absent, one holding documents: one consent for the run, so a refusal
    leaves the absent folder uncreated too."""
    proj = _architect_like(tmp_path)
    arch = proj / "docs" / "architecture"
    arch.mkdir(parents=True)
    (arch / "overview.md").write_text("# kept\n", encoding="utf-8")
    before = _tree(proj)

    code, output, deployed = _adopt_cli(monkeypatch, proj, "a", terminal=False)

    assert code == 1
    assert "pkit agents adopt a --yes" in output
    assert not (arch / "decisions").exists()
    assert _tree(proj) == before
    assert deployed == []


def test_adopt_rerun_over_documents_asks_nothing(tmp_path, monkeypatch):
    """Once recorded, the categories are explicit: a re-run off a terminal without `--yes`
    asks nothing, changes nothing, and deploys again."""
    proj = _architect_like(tmp_path)
    arch = proj / "docs" / "architecture"
    arch.mkdir(parents=True)
    (arch / "overview.md").write_text("# kept\n", encoding="utf-8")
    assert _adopt_cli(monkeypatch, proj, "a", "--yes", terminal=False)[0] == 0
    before = _tree(proj)

    code, output, deployed = _adopt_cli(monkeypatch, proj, "a", terminal=False)

    assert code == 0, output
    assert "overlay already complete" in output
    assert _tree(proj) == before
    assert deployed == ["a"]


def test_adopt_cli_fresh(tmp_path, monkeypatch):
    """CLI: `pkit agents adopt <agent>` outputs dirs-created + wired categories."""
    proj = _project(tmp_path, overlay="workflow-docs:\n  - README.md\n")
    _agent(proj / ".pkit" / "agents" / "core", "a", owns=["<architecture-docs>"])
    monkeypatch.chdir(proj)

    # Patch adopt_agent to avoid real disk + deploy side-effects.
    import project_kit.agents_overlay as ao_mod

    called: list[str] = []

    def fake_adopt(target_root: Path, agent_name: str, **kwargs: object) -> ao_mod.AdoptResult:
        called.append(agent_name)
        return ao_mod.AdoptResult(
            agent=agent_name,
            dirs_created=("docs/architecture",),
            categories_wired=("architecture-docs",),
            categories_already_set=(),
            deployed=True,
            notices=("recorded architecture-docs = docs/architecture  (overlay.yaml)",),
        )

    monkeypatch.setattr(ao_mod, "adopt_agent", fake_adopt)

    result = CliRunner().invoke(main, ["agents", "adopt", "a"])
    assert result.exit_code == 0, result.output
    assert "docs/architecture" in result.output
    assert "architecture-docs" in result.output
    assert "deployed" in result.output
    assert called == ["a"]


def test_adopt_cli_unknown_agent(tmp_path, monkeypatch):
    """CLI: unknown agent → non-zero exit with error message."""
    proj = _project(tmp_path, overlay="workflow-docs:\n  - README.md\n")
    monkeypatch.chdir(proj)
    result = CliRunner().invoke(main, ["agents", "adopt", "no-such-agent"])
    assert result.exit_code != 0
    assert "unknown agent" in result.output


def test_adopt_guidance_in_reconcile_output(tmp_path):
    """reconcile's dir-absent stub output mentions `pkit agents adopt <agent>`."""
    proj = _project(tmp_path, overlay="workflow-docs:\n  - README.md\n")
    _agent(proj / ".pkit" / "agents" / "core", "a", owns=["<architecture-docs>"])
    # Do NOT create docs/architecture — so reconcile stubs it.
    _added, report = ao.reconcile_overlay(proj, write=True)
    assert "pkit agents adopt" in report


def test_adopt_guidance_in_reconcile_commented_stub_output(tmp_path):
    """reconcile's commented-stub output also mentions `pkit agents adopt <agent>`."""
    overlay_text = (
        "workflow-docs:\n  - README.md\n"
        "# architecture-docs:\n"
        "#   - <path/relative/to/project/root>\n"
    )
    proj = _project(tmp_path, overlay=overlay_text)
    _agent(proj / ".pkit" / "agents" / "core", "a", owns=["<architecture-docs>"])
    _added, report = ao.reconcile_overlay(proj, write=True)
    assert "pkit agents adopt" in report


def test_adopt_guidance_in_render_status(tmp_path, monkeypatch):
    """render_status warn message mentions `pkit agents adopt`."""
    proj = _project(tmp_path, overlay="workflow-docs:\n  - README.md\n")
    _agent(proj / ".pkit" / "agents" / "core", "needs-arch", owns=["<architecture-docs>"])
    monkeypatch.chdir(proj)
    result = CliRunner().invoke(main, ["agents"])
    assert result.exit_code == 0, result.output
    assert "pkit agents adopt" in result.output


# --- unknown overrides (#2468) ------------------------------------------------

# Each kind of `overrides:` entry once: two the deploy ignores and three it reads.
_OVERRIDES = (
    "code-paths:\n  - src/\n"
    "overrides:\n"
    "  critc:\n    model: sonnet\n"  # an agent no source ships
    "  critic:\n"
    "    code-pths:\n      - lib/\n"  # a category critic's definition does not name
    "    code-paths:\n      - app/\n"  # resolves
    "    effort: high\n"  # a policy key, no category
    "  cap-agent:\n    docs:\n      - d/\n"  # resolves, for a capability's agent
)


def _overrides_project(tmp_path: Path, overlay: str = _OVERRIDES) -> Path:
    proj = _project(tmp_path, overlay=overlay)
    _agent(proj / ".pkit" / "agents" / "core", "critic", owns=["<code-paths>"], body="<code-paths>")
    _agent(
        proj / ".pkit" / "capabilities" / "my-cap" / "agents",
        "cap-agent",
        reads_patterns=["<docs>"],
        body="<docs>",
    )
    return proj


def test_unknown_overrides_name_each_key_the_deploy_ignores(tmp_path):
    found = ao.unknown_overrides(_overrides_project(tmp_path))

    assert [u.key for u in found] == ["overrides.critc", "overrides.critic.code-pths"]
    assert found[0].reason == "no source ships an agent named critc"
    assert found[1].reason == (
        "critic's definition, .pkit/agents/core/critic.md, names no category <code-pths>"
    )


def test_an_override_that_resolves_is_no_unknown_override(tmp_path):
    overlay = "overrides:\n  critic:\n    code-paths:\n      - app/\n    model: sonnet\n"
    proj = _overrides_project(tmp_path, overlay)

    assert ao.unknown_overrides(proj) == []
    st = {s.name: s for s in ao.agent_overlay_statuses(proj)}["critic"]
    assert st.deployable


def test_an_unknown_category_is_judged_by_the_definition_that_deploys(tmp_path):
    """A shadowed definition deploys nothing, so a category only it names is unknown."""
    proj = _overrides_project(tmp_path, "overrides:\n  critic:\n    code-paths:\n      - app/\n")
    _agent(proj / ".pkit" / "agents" / "project", "critic", owns=["<own-paths>"])

    (found,) = ao.unknown_overrides(proj)
    assert found.key == "overrides.critic.code-paths"
    assert ".pkit/agents/project/critic.md" in found.reason


def test_the_deploy_still_deploys_an_agent_beside_an_unknown_override(tmp_path):
    proj = _overrides_project(tmp_path)
    overlay = proj / ".pkit" / "agents" / "project" / "overlay.yaml"

    code, fm, _err = _resolve_via_adapter(
        proj / ".pkit" / "agents" / "core" / "critic.md", "critic", overlay
    )
    assert code == 0
    assert fm is not None and fm["owns"] == ["app/"]


def test_cli_agents_warns_of_each_unknown_override_and_passes(tmp_path, monkeypatch):
    monkeypatch.chdir(_overrides_project(tmp_path))
    result = CliRunner().invoke(main, ["--color", "never", "agents"])

    assert result.exit_code == 0, result.output
    section = result.output.split("UNKNOWN OVERRIDES", 1)[1].split("Commands", 1)[0]
    assert "⚠ overrides.critc  " in section
    assert "no source ships an agent named critc" in section
    assert "⚠ overrides.critic.code-pths  " in section
    assert "overrides.critic.code-paths" not in section
    assert "cap-agent" not in section


def test_cli_agents_shows_no_unknown_overrides_where_each_resolves(tmp_path, monkeypatch):
    overlay = "overrides:\n  critic:\n    code-paths:\n      - app/\n"
    monkeypatch.chdir(_overrides_project(tmp_path, overlay))
    result = CliRunner().invoke(main, ["--color", "never", "agents"])

    assert result.exit_code == 0, result.output
    assert "UNKNOWN OVERRIDES" not in result.output


def test_validation_warns_of_each_unknown_override_and_passes(tmp_path, monkeypatch):
    from project_kit import refs
    from project_kit.validators import Severity

    proj = _overrides_project(tmp_path)
    findings = [f for f in refs.outcome(proj).findings if "is ignored" in f.message]

    assert [(f.location, f.severity) for f in findings] == [
        (".pkit/agents/project/overlay.yaml", Severity.WARNING)
    ] * 2
    assert findings[0].message.startswith("`overrides.critc` is ignored: no source ships")
    assert findings[1].message.startswith("`overrides.critic.code-pths` is ignored: critic's")

    monkeypatch.chdir(proj)
    result = CliRunner().invoke(main, ["--color", "never", "refs", "validate"])
    assert result.exit_code == 0, result.output
    assert "2 warning(s) of an override the deploy ignores" in result.output
