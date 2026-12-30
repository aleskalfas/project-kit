"""Tests for the reference-graph and hook-registry surface (per COR-013 / #74)."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest
from click.testing import CliRunner
from ruamel.yaml import YAML

from project_kit import refs
from project_kit.cli import main
from tests.adopter_repo import MakeAdopterRepo
from tests.adr_folders import (
    FOLDER,
    NAMES_NONE,
    OVERLAY,
    UNTOLD,
    leave_untold,
    name_adr_folder,
)
from tests.agent_definitions_support import stage_picker
from tests.backbone_manifest import register_capabilities

REPO = Path(__file__).resolve().parents[1]
READER = REPO / ".pkit" / "agents" / "tool_access.py"

# --- fixtures -------------------------------------------------------


@pytest.fixture
def kit_target(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Minimal tree: `.pkit/agents/{core,project}/`, `.pkit/skills/{core,project}/`,
    `.pkit/decisions/{core,project}/`."""
    for area in ("agents", "skills", "decisions"):
        for ns in ("core", "project"):
            (tmp_path / ".pkit" / area / ns).mkdir(parents=True)
    # The reader of an agent's tool access, as sync copies it (ADR-086 point 1), and
    # the picker of an agent's definition with the reader of the records (ADR-087).
    shutil.copy2(READER, tmp_path / ".pkit" / "agents" / READER.name)
    stage_picker(tmp_path / ".pkit")
    # The one test of a deploy's refusal (ADR-124 point 2).
    shutil.copy2(READER.with_name("agent_categories.py"), tmp_path / ".pkit" / "agents")
    # The ownership module, whose rule the check of owners compares paths by
    # (ADR-110 point 1).
    (tmp_path / ".pkit" / "lifecycle").mkdir(exist_ok=True)
    shutil.copy2(REPO / ".pkit" / "lifecycle" / "ownership.py", tmp_path / ".pkit" / "lifecycle")
    monkeypatch.chdir(tmp_path)
    return tmp_path


def _write_agent(root: Path, namespace: str, name: str, body: str) -> Path:
    target = root / ".pkit" / "agents" / namespace / f"{name}.md"
    target.write_text(body, encoding="utf-8")
    return target


def _write_skill(root: Path, namespace: str, name: str, body: str) -> Path:
    target = root / ".pkit" / "skills" / namespace / f"{name}.md"
    target.write_text(body, encoding="utf-8")
    return target


def _write_decision(root: Path, namespace: str, prefix: str, num: str, slug: str) -> Path:
    target = root / ".pkit" / "decisions" / namespace / f"{prefix}-{num}-{slug}.md"
    target.write_text(
        f"---\nid: {prefix}-{num}\ntitle: Test\nstatus: accepted\ndate: 2026-01-01\nauthor: t\n"
        "---\n",
        encoding="utf-8",
    )
    return target


# --- body parser ----------------------------------------------------


def test_parser_extracts_backticked_paths() -> None:
    body = "See `.pkit/decisions/README.md` for details."
    refs_ = refs.extract_body_refs(body)
    assert ".pkit/decisions/README.md" in refs_.paths


def test_parser_extracts_markdown_link_targets() -> None:
    body = "Read [the spec](.pkit/agents/README.md) first."
    refs_ = refs.extract_body_refs(body)
    assert ".pkit/agents/README.md" in refs_.paths


def test_parser_skips_url_link_targets() -> None:
    body = "Visit [docs](https://example.com/docs) and [internal](.pkit/foo.md)."
    refs_ = refs.extract_body_refs(body)
    assert "https://example.com/docs" not in refs_.paths
    assert ".pkit/foo.md" in refs_.paths


def test_parser_extracts_record_ids_as_bare_tokens() -> None:
    body = "Per COR-005 and PRJ-002, this rule applies."
    refs_ = refs.extract_body_refs(body)
    assert "COR-005" in refs_.records
    assert "PRJ-002" in refs_.records


def test_parser_extracts_hook_names() -> None:
    body = "This agent calls `workflow.promote-issue` and `workflow.github.create-pr`."
    refs_ = refs.extract_body_refs(body)
    assert "workflow.promote-issue" in refs_.hooks
    assert "workflow.github.create-pr" in refs_.hooks


def test_parser_does_not_flag_a_capability_categorys_placeholder_as_a_hook() -> None:
    """A capability's category holds a dot (COR-073 point 1), so its placeholder is no hook."""
    body = "You write within `<drawing.work>`, and <drawing.work> again; call `drawing.work`."
    refs_ = refs.extract_body_refs(body)
    assert refs_.hooks == frozenset({"drawing.work"})


def test_parser_skips_fenced_code_blocks() -> None:
    body = (
        "Outside text references COR-005.\n\n```yaml\nreads:\n  records: [COR-999]\n```\n\n"
        "More text."
    )
    refs_ = refs.extract_body_refs(body)
    assert "COR-005" in refs_.records
    assert "COR-999" not in refs_.records, "fenced code block leaked through"


def test_parser_skips_html_comments() -> None:
    body = "Real text refs COR-005. <!-- ignored COR-999 mentioned here --> end."
    refs_ = refs.extract_body_refs(body)
    assert "COR-005" in refs_.records
    assert "COR-999" not in refs_.records


def test_parser_skips_strikethrough() -> None:
    body = "Keep COR-005. ~~Old reference to COR-999 dropped.~~"
    refs_ = refs.extract_body_refs(body)
    assert "COR-005" in refs_.records
    assert "COR-999" not in refs_.records


def test_parser_skips_template_placeholders_in_paths() -> None:
    """Illustrative paths like `.pkit/agents/<name>.md` must not be flagged as literal refs."""
    body = "Stamp at `.pkit/agents/<name>.md` and walk `.pkit/skills/...`."
    refs_ = refs.extract_body_refs(body)
    assert all("<" not in p and "..." not in p for p in refs_.paths)


def test_parser_does_not_flag_yaml_field_paths_as_hooks() -> None:
    """`reads.records` looks hook-shaped but is a YAML schema field path."""
    body = "Declare references under the `reads.records` field of the frontmatter."
    refs_ = refs.extract_body_refs(body)
    assert "reads.records" not in refs_.hooks


def test_parser_does_not_flag_command_examples_as_paths() -> None:
    """Backticked command examples like `pkit init` aren't paths."""
    body = "Run `pkit init` first, then `pkit sync`."
    refs_ = refs.extract_body_refs(body)
    assert "pkit init" not in refs_.paths
    assert "pkit sync" not in refs_.paths


# --- declared (frontmatter) loader ----------------------------------


def test_declared_reads_typed_buckets() -> None:
    fm = {
        "reads": {
            "paths": [".pkit/foo.md"],
            "records": ["COR-001"],
            "patterns": ["code-paths"],
        },
        "owns": ["src/foo/"],
        "needs": ["workflow.do-thing"],
        "answers": ["workflow.answer-that"],
        "gates": ["COR-002"],
    }
    declared = refs.extract_declared(fm)
    assert declared.reads_paths == frozenset({".pkit/foo.md"})
    assert declared.reads_records == frozenset({"COR-001"})
    assert declared.reads_patterns == frozenset({"code-paths"})
    assert declared.owns == frozenset({"src/foo/"})
    assert declared.needs == frozenset({"workflow.do-thing"})
    assert declared.answers == frozenset({"workflow.answer-that"})
    assert declared.gates == frozenset({"COR-002"})


def test_declared_handles_missing_buckets() -> None:
    declared = refs.extract_declared({})
    assert declared.reads_paths == frozenset()
    assert declared.gates == frozenset()


# --- corpus loader --------------------------------------------------


def test_load_artifacts_discovers_agents_and_skills(kit_target: Path) -> None:
    _write_agent(kit_target, "core", "agent-a", "---\nname: agent-a\n---\n# A\n")
    _write_skill(kit_target, "project", "skill-b", "---\nname: skill-b\n---\n# B\n")

    artifacts = refs.load_artifacts(kit_target)
    kinds = {(a.kind, a.namespace, a.name) for a in artifacts}
    assert ("agent", "core", "agent-a") in kinds
    assert ("skill", "project", "skill-b") in kinds


def test_load_artifacts_handles_both_flat_and_folder_layouts(kit_target: Path) -> None:
    # Flat
    _write_agent(kit_target, "core", "flat-agent", "---\nname: flat-agent\n---\n# F\n")
    # Folder form
    folder = kit_target / ".pkit" / "agents" / "core" / "folder-agent"
    folder.mkdir()
    (folder / "folder-agent.md").write_text("---\nname: folder-agent\n---\n# F\n", encoding="utf-8")

    artifacts = refs.load_artifacts(kit_target)
    names = {a.name for a in artifacts}
    assert "flat-agent" in names
    assert "folder-agent" in names


# --- capabilities (per COR-017) -------------------------------------


def test_load_artifacts_discovers_capability_skills_and_agents(kit_target: Path) -> None:
    """Skills + agents under an installed capability subtree are loaded and tagged."""
    cap_skills = kit_target / ".pkit" / "capabilities" / "evidence" / "skills"
    cap_skills.mkdir(parents=True)
    (cap_skills / "evidence-citer.md").write_text(
        "---\nname: evidence-citer\n---\n# Evidence citer\n", encoding="utf-8"
    )
    cap_agents = kit_target / ".pkit" / "capabilities" / "evidence" / "agents"
    cap_agents.mkdir(parents=True)
    (cap_agents / "evidence-reviewer.md").write_text(
        "---\nname: evidence-reviewer\n---\n# Reviewer\n", encoding="utf-8"
    )

    artifacts = refs.load_artifacts(kit_target)
    by_name = {a.name: a for a in artifacts}
    assert "evidence-citer" in by_name
    assert by_name["evidence-citer"].capability == "evidence"
    assert "evidence-reviewer" in by_name
    assert by_name["evidence-reviewer"].capability == "evidence"


def test_composes_field_parsed_from_frontmatter(kit_target: Path) -> None:
    """A composite skill's `composes:` list is extracted into declared.composes."""
    family = kit_target / ".pkit" / "skills" / "core" / "composite"
    family.mkdir(parents=True)
    (family / "composite.md").write_text(
        "---\nname: composite\ncomposes:\n  - op-a.md\n  - op-b.md\n---\n# Composite\n",
        encoding="utf-8",
    )
    (family / "op-a.md").write_text("# A\n", encoding="utf-8")
    (family / "op-b.md").write_text("# B\n", encoding="utf-8")
    artifacts = refs.load_artifacts(kit_target)
    c = next((a for a in artifacts if a.name == "composite"), None)
    assert c is not None
    assert c.declared.composes == frozenset({"op-a.md", "op-b.md"})


def test_validate_corpus_clean_when_composes_paths_exist(kit_target: Path) -> None:
    family = kit_target / ".pkit" / "skills" / "core" / "composite"
    family.mkdir(parents=True)
    (family / "composite.md").write_text(
        "---\nname: composite\ncomposes:\n  - op-a.md\n  - scripts/helper.py\n---\n# Composite\n",
        encoding="utf-8",
    )
    (family / "op-a.md").write_text("# A\n", encoding="utf-8")
    (family / "scripts").mkdir()
    (family / "scripts" / "helper.py").write_text("# script\n", encoding="utf-8")
    issues = refs.validate_corpus(kit_target)
    composes_issues = [i for i in issues if "composes" in i.diagnosis]
    assert composes_issues == []


def test_validate_corpus_flags_missing_composes_entry(kit_target: Path) -> None:
    family = kit_target / ".pkit" / "skills" / "core" / "composite"
    family.mkdir(parents=True)
    (family / "composite.md").write_text(
        "---\nname: composite\ncomposes:\n  - op-a.md\n  - op-missing.md\n---\n# Composite\n",
        encoding="utf-8",
    )
    (family / "op-a.md").write_text("# A\n", encoding="utf-8")
    issues = refs.validate_corpus(kit_target)
    msgs = [i.diagnosis for i in issues]
    assert any("op-missing.md" in m and "not found" in m for m in msgs), msgs
    assert not any("op-a.md" in m and "not found" in m for m in msgs), msgs


def test_validate_corpus_flags_composes_on_flat_skill(kit_target: Path) -> None:
    """A flat skill can't declare composes — only folder-form composites can."""
    _write_skill(
        kit_target,
        "core",
        "flat-with-composes",
        "---\nname: flat-with-composes\ncomposes:\n  - op-a.md\n---\n# Flat\n",
    )
    issues = refs.validate_corpus(kit_target)
    msgs = [i.diagnosis for i in issues]
    assert any("flat-form" in m and "composes" in m for m in msgs), msgs


def test_load_artifacts_composite_skill_unions_sibling_body_refs(kit_target: Path) -> None:
    """For composite skills (COR-020), sub-procedure file bodies contribute to body_refs."""
    family_dir = kit_target / ".pkit" / "skills" / "core" / "schema"
    family_dir.mkdir(parents=True)
    # Dispatcher cites COR-018 in body.
    (family_dir / "schema.md").write_text(
        "---\nname: schema\n---\n# Working with schemas\n\nPer COR-018, schemas...\n",
        encoding="utf-8",
    )
    # Sub-procedure author.md cites COR-019.
    (family_dir / "author.md").write_text(
        "# Author\n\nPer COR-019, references use typed tokens.\n",
        encoding="utf-8",
    )
    # Sub-procedure extend.md cites a path.
    (family_dir / "extend.md").write_text(
        "# Extend\n\nSee `.pkit/schemas/README.md` for the mechanism.\n",
        encoding="utf-8",
    )

    artifacts = refs.load_artifacts(kit_target)
    schema = next((a for a in artifacts if a.name == "schema"), None)
    assert schema is not None
    # Records from BOTH the dispatcher and sub-procedure files appear.
    assert "COR-018" in schema.body_refs.records
    assert "COR-019" in schema.body_refs.records
    # Paths from sub-procedure files also appear.
    assert ".pkit/schemas/README.md" in schema.body_refs.paths


def test_load_artifacts_capability_supports_folder_form(kit_target: Path) -> None:
    """Folder-form artifacts under a capability are picked up just like area folder-form."""
    folder = kit_target / ".pkit" / "capabilities" / "product" / "agents" / "pm-agent"
    folder.mkdir(parents=True)
    (folder / "pm-agent.md").write_text("---\nname: pm-agent\n---\n# PM\n", encoding="utf-8")

    artifacts = refs.load_artifacts(kit_target)
    pm = next((a for a in artifacts if a.name == "pm-agent"), None)
    assert pm is not None
    assert pm.capability == "product"


def test_load_artifacts_no_capabilities_dir_is_fine(kit_target: Path) -> None:
    """Absence of `.pkit/capabilities/` is not an error — just yields no capability artifacts."""
    _write_agent(kit_target, "core", "lone", "---\nname: lone\n---\n# X\n")
    artifacts = refs.load_artifacts(kit_target)
    assert all(a.capability is None for a in artifacts)


def test_parser_extracts_capability_citation() -> None:
    body = "Per [evidence:DEC-001-citation-discipline] every claim must cite a source."
    body_refs = refs.extract_body_refs(body)
    assert ("evidence", "DEC-001-citation-discipline") in body_refs.capability_citations


def test_parser_extracts_multiple_capability_citations() -> None:
    body = "See [evidence:DEC-001] and [product:DEC-002-prioritisation] for context."
    body_refs = refs.extract_body_refs(body)
    assert ("evidence", "DEC-001") in body_refs.capability_citations
    assert ("product", "DEC-002-prioritisation") in body_refs.capability_citations


def test_parser_skips_capability_citations_in_fenced_blocks() -> None:
    body = "Outside [real:DEC-001-foo].\n\n```\n[fake:DEC-999-bar]\n```\n"
    body_refs = refs.extract_body_refs(body)
    assert ("real", "DEC-001-foo") in body_refs.capability_citations
    assert ("fake", "DEC-999-bar") not in body_refs.capability_citations


def test_validate_capability_citation_resolves_to_installed_decision(kit_target: Path) -> None:
    """A cited capability decision that exists on disk produces no issue."""
    # Stage the capability with a decision file.
    cap_decisions = kit_target / ".pkit" / "capabilities" / "evidence" / "decisions"
    cap_decisions.mkdir(parents=True)
    (cap_decisions / "DEC-001-citation-discipline.md").write_text(
        "---\nid: DEC-001\nstatus: accepted\n---\n# Cite\n", encoding="utf-8"
    )
    body = """---
name: skill-a
description: t
---
# Skill
See [evidence:DEC-001-citation-discipline] for the rule.
"""
    _write_skill(kit_target, "core", "skill-a", body)

    issues = refs.validate_corpus(kit_target)
    citation_issues = [i for i in issues if "evidence:DEC-001-citation-discipline" in i.diagnosis]
    assert citation_issues == []


def test_validate_capability_citation_to_missing_decision_fires_issue(
    kit_target: Path,
) -> None:
    """A capability citation that doesn't resolve to a file is flagged."""
    body = """---
name: skill-a
description: t
---
# Skill
We rely on [evidence:DEC-001-citation-discipline] here.
"""
    _write_skill(kit_target, "core", "skill-a", body)

    issues = refs.validate_corpus(kit_target)
    diagnostics = [i.diagnosis for i in issues]
    assert any(
        "evidence:DEC-001-citation-discipline" in d
        and "no file at .pkit/capabilities/evidence/decisions/" in d
        for d in diagnostics
    ), f"expected unresolved capability citation issue; got: {diagnostics}"


# --- validation -----------------------------------------------------


def test_validate_passes_when_declared_matches_body(kit_target: Path) -> None:
    _write_decision(kit_target, "core", "COR", "001", "a-thing")
    body = """---
name: skill-a
description: test
gates: [COR-001]
reads:
  records: [COR-001]
---
# Skill
Per COR-001 this is fine.
"""
    _write_skill(kit_target, "core", "skill-a", body)
    issues = refs.validate_corpus(kit_target)
    assert issues == [], f"clean corpus produced issues: {issues}"


def test_validate_flags_forward_drift_record_in_frontmatter_not_in_body(kit_target: Path) -> None:
    body = """---
name: skill-a
description: test
reads:
  records: [COR-005]
---
# Skill
Body never mentions the record.
"""
    _write_skill(kit_target, "core", "skill-a", body)
    issues = refs.validate_corpus(kit_target)
    assert any("frontmatter declares record 'COR-005'" in i.diagnosis for i in issues)


def test_validate_flags_backward_drift_record_in_body_not_declared(kit_target: Path) -> None:
    body = """---
name: skill-a
description: test
---
# Skill
Mentions COR-999 without declaring it.
"""
    _write_skill(kit_target, "core", "skill-a", body)
    issues = refs.validate_corpus(kit_target)
    assert any("body cites record 'COR-999'" in i.diagnosis for i in issues)


def test_validate_flags_a_bare_reads_patterns_entry_of_an_agent(kit_target: Path) -> None:
    """An agent's bare `reads.patterns` name is reported, and a placeholder or a path
    passes; a skill's is not, as a skill's `reads.patterns` is never filled (#2481)."""
    front = """reads:
  patterns: [code-paths, <project-conventions>, docs/notes.md]
---
# {name}
Reads `<project-conventions>`, `<code-paths>` and `docs/notes.md`.
"""
    _write_agent(kit_target, "core", "agent-a", "---\nname: agent-a\n" + front.format(name="A"))
    _write_skill(kit_target, "core", "skill-b", "---\nname: skill-b\n" + front.format(name="B"))
    issues = refs.validate_corpus(kit_target)
    assert [(i.kind, i.location) for i in issues] == [
        (refs.READS_PATTERN, ".pkit/agents/core/agent-a.md")
    ]
    assert issues[0].diagnosis == (
        "`reads.patterns` entry 'code-paths' is neither a `<category>` placeholder nor a "
        "path, so the deploy does not resolve it. Write it `<code-paths>`."
    )


# --- backward-citation exemptions (#584) ----------------------------
#
# The backward check must not flag references that are not overlay-resolved
# external reads: decision-record links (the record is the real reference) and
# a capability artifact's pointers into its own tree. Real external gaps and
# record citations must still surface.


def _write_capability_skill(root: Path, cap: str, name: str, body: str) -> Path:
    folder = root / ".pkit" / "capabilities" / cap / "skills" / name
    folder.mkdir(parents=True)
    target = folder / f"{name}.md"
    target.write_text(body, encoding="utf-8")
    return target


def test_backward_decision_link_path_is_exempt(kit_target: Path) -> None:
    """A `[COR-001](.../COR-001-*.md)` markdown link is not required in reads.paths."""
    _write_decision(kit_target, "core", "COR", "001", "a-thing")
    body = """---
name: skill-a
description: t
reads:
  records: [COR-001]
---
# Skill
Per [COR-001](../../decisions/core/COR-001-a-thing.md) this holds.
"""
    _write_skill(kit_target, "core", "skill-a", body)
    issues = refs.validate_corpus(kit_target)
    assert not any(
        "body cites path" in i.diagnosis and "COR-001-a-thing.md" in i.diagnosis for i in issues
    ), [i.diagnosis for i in issues]


def test_backward_intra_capability_path_is_exempt(kit_target: Path) -> None:
    """A capability skill pointing at its own scripts / sub-procedures is exempt."""
    body = """---
name: s
description: t
---
# S
Invoke `scripts/do-thing.py`, follow `sub-procedure.md`, read `project/config.yaml`.
"""
    _write_capability_skill(kit_target, "mycap", "s", body)
    issues = refs.validate_corpus(kit_target)
    flagged = [i.diagnosis for i in issues if "body cites path" in i.diagnosis]
    assert flagged == [], flagged


def test_backward_cross_tier_pkit_path_still_flagged(kit_target: Path) -> None:
    """A target-root-relative `.pkit/...` path into *another* capability is still
    flagged — the intra-capability exemption resolves `.pkit/`-prefixed paths from
    the target root, so a cross-tier reference is not falsely treated as internal."""
    body = """---
name: s
description: t
---
# S
This reads `.pkit/capabilities/other/project/state.yaml` from another capability.
"""
    _write_capability_skill(kit_target, "mycap", "s", body)
    issues = refs.validate_corpus(kit_target)
    assert any(
        "body cites path '.pkit/capabilities/other/project/state.yaml'" in i.diagnosis
        for i in issues
    ), [i.diagnosis for i in issues]


def test_backward_truly_absolute_path_still_flagged(kit_target: Path) -> None:
    """A genuinely `/`-absolute path is still flagged — the `is_absolute()`
    early-return in `_is_intra_capability_path` means an absolute path is never
    intra-capability, so the exemption cannot hide it."""
    body = """---
name: s
description: t
---
# S
This reads `/etc/pkit/other-capability/state.yaml` off the host.
"""
    _write_capability_skill(kit_target, "mycap", "s", body)
    issues = refs.validate_corpus(kit_target)
    assert any(
        "body cites path '/etc/pkit/other-capability/state.yaml'" in i.diagnosis for i in issues
    ), [i.diagnosis for i in issues]


def test_backward_record_citation_still_flagged_after_exemptions(kit_target: Path) -> None:
    """Record citations are never path-exempt — an undeclared record still flags."""
    body = """---
name: s
description: t
---
# S
Relies on COR-777 for rationale.
"""
    _write_capability_skill(kit_target, "mycap", "s", body)
    issues = refs.validate_corpus(kit_target)
    assert any("body cites record 'COR-777'" in i.diagnosis for i in issues)


def test_is_decision_link_unit() -> None:
    assert refs._is_decision_link("../../decisions/core/COR-016-x.md")
    assert refs._is_decision_link("DEC-030-capability-contributed-adapter-overlays.md")
    assert refs._is_decision_link("a/b/decisions/PRJ-002-y.md")
    assert not refs._is_decision_link("scripts/move-issue.py")
    assert not refs._is_decision_link("project/config.yaml")


# --- forward citation of a declared path (#2471) --------------------
#
# A path the front matter declares must appear in the body. The front matter
# holds the declaration itself, so what the check reads for it is the body
# alone, a composite skill's siblings included.


def _uncited_paths(root: Path) -> list[str]:
    issues = refs.validate_corpus(root)
    return [i.diagnosis for i in issues if "frontmatter declares path" in i.diagnosis]


def test_forward_declared_path_the_body_cites_is_not_reported(kit_target: Path) -> None:
    body = """---
name: s
description: t
reads:
  paths: [docs/release-notes.md]
---
# S
Append the change to `docs/release-notes.md`.
"""
    _write_skill(kit_target, "project", "s", body)
    assert _uncited_paths(kit_target) == []


def test_forward_declared_path_only_the_front_matter_names_is_reported(kit_target: Path) -> None:
    body = """---
name: s
description: t
reads:
  paths: [docs/release-notes.md]
---
# S
Write the release notes.
"""
    _write_skill(kit_target, "project", "s", body)
    assert _uncited_paths(kit_target) == [
        "frontmatter declares path 'docs/release-notes.md' but body does not cite it."
    ]


def test_forward_bare_file_name_the_body_names_is_not_reported(kit_target: Path) -> None:
    """A bare file name is no path the parser reads, so the body's text is searched."""
    body = """---
name: a
description: t
reads:
  paths: [CONTRIBUTING.md]
---
# A
Read CONTRIBUTING.md before you review.
"""
    _write_agent(kit_target, "project", "a", body)
    assert _uncited_paths(kit_target) == []


def test_forward_bare_file_name_only_the_front_matter_names_is_reported(kit_target: Path) -> None:
    body = """---
name: a
description: t
reads:
  paths: [CONTRIBUTING.md]
---
# A
Read the contributing guide before you review.
"""
    _write_agent(kit_target, "project", "a", body)
    assert _uncited_paths(kit_target) == [
        "frontmatter declares path 'CONTRIBUTING.md' but body does not cite it."
    ]


def test_forward_bare_file_name_a_composite_sibling_names_is_not_reported(
    kit_target: Path,
) -> None:
    folder = kit_target / ".pkit" / "skills" / "project" / "family"
    folder.mkdir()
    (folder / "family.md").write_text(
        "---\nname: family\ndescription: t\ncomposes: [op.md]\n"
        "reads:\n  paths: [CONTRIBUTING.md]\n---\n# Family\nFollow `op.md`.\n",
        encoding="utf-8",
    )
    (folder / "op.md").write_text("# Op\nRead CONTRIBUTING.md first.\n", encoding="utf-8")
    assert _uncited_paths(kit_target) == []


def test_forward_relative_link_to_the_declared_file_cites_it(kit_target: Path) -> None:
    """A link is read from the body's folder, so it names the declared file another way."""
    (kit_target / ".pkit" / "agents" / "README.md").write_text("# Agents\n", encoding="utf-8")
    body = """---
name: s
description: t
reads:
  paths: [.pkit/agents/README.md]
---
# S
See [the agents README](../../agents/README.md#the-reference-graph).
"""
    _write_skill(kit_target, "core", "s", body)
    assert _uncited_paths(kit_target) == []


def test_forward_declared_decision_file_is_cited_by_its_record(kit_target: Path) -> None:
    """A record's file is cited by the record's id, a capability's decision in brackets."""
    _write_decision(kit_target, "core", "COR", "001", "a-thing")
    decisions = kit_target / ".pkit" / "capabilities" / "mycap" / "decisions"
    decisions.mkdir(parents=True)
    (decisions / "DEC-002-other.md").write_text("---\nid: DEC-002\n---\n", encoding="utf-8")
    body = """---
name: s
description: t
reads:
  records: [COR-001]
  paths:
    - .pkit/decisions/core/COR-001-a-thing.md
    - .pkit/capabilities/mycap/decisions/DEC-002-other.md
---
# S
Per COR-001 and [mycap:DEC-002-other] this holds.
"""
    _write_capability_skill(kit_target, "mycap", "s", body)
    assert _uncited_paths(kit_target) == []


def test_forward_decision_file_whose_record_the_body_never_cites_is_reported(
    kit_target: Path,
) -> None:
    decisions = kit_target / ".pkit" / "capabilities" / "mycap" / "decisions"
    decisions.mkdir(parents=True)
    (decisions / "DEC-002-other.md").write_text("---\nid: DEC-002\n---\n", encoding="utf-8")
    (decisions / "DEC-003-third.md").write_text("---\nid: DEC-003\n---\n", encoding="utf-8")
    body = """---
name: s
description: t
reads:
  paths: [.pkit/capabilities/mycap/decisions/DEC-002-other.md]
---
# S
Per [mycap:DEC-003-third] this holds, and DEC-002 is named bare.
"""
    _write_capability_skill(kit_target, "mycap", "s", body)
    assert _uncited_paths(kit_target) == [
        "frontmatter declares path '.pkit/capabilities/mycap/decisions/DEC-002-other.md' "
        "but body does not cite it."
    ]


def test_storyboard_bare_sibling_resolves(kit_target: Path) -> None:
    """A bare `storyboard.md` declared by a capability agent resolves against the
    agent's own directory, not target-root (#584)."""
    folder = kit_target / ".pkit" / "capabilities" / "cap" / "agents" / "a"
    folder.mkdir(parents=True)
    (folder / "a.md").write_text(
        """---
name: a
description: t
tools: [Read]
storyboards:
  - storyboard.md
---
# A
Follow `storyboard.md` for the scripted scenarios.
""",
        encoding="utf-8",
    )
    (folder / "storyboard.md").write_text("---\nconsumers: []\n---\n# SB\n", encoding="utf-8")
    issues = refs.validate_corpus(kit_target)
    assert not any(
        "storyboard" in i.diagnosis and "does not exist" in i.diagnosis for i in issues
    ), [i.diagnosis for i in issues]


def test_validate_flags_hook_closure_violation(kit_target: Path) -> None:
    """Agent needs a hook no provider answers/provides."""
    body = """---
name: agent-a
description: test
needs: [workflow.unknown]
---
# A
Calls workflow.unknown to do things.
"""
    _write_agent(kit_target, "project", "agent-a", body)
    issues = refs.validate_corpus(kit_target)
    assert any("no provider exists" in i.diagnosis for i in issues)


def test_validate_passes_when_hook_provider_exists(kit_target: Path) -> None:
    skill_body = """---
name: provider-skill
description: provides
answers: [workflow.do-thing]
---
# Provider
Implements workflow.do-thing.
"""
    agent_body = """---
name: consumer-agent
description: consumes
needs: [workflow.do-thing]
---
# Consumer
Calls workflow.do-thing.
"""
    _write_skill(kit_target, "core", "provider-skill", skill_body)
    _write_agent(kit_target, "project", "consumer-agent", agent_body)
    issues = refs.validate_corpus(kit_target)
    # Should have no hook-closure issue; only forward/backward bidirectional
    # which are clean here.
    assert not any("no provider exists" in i.diagnosis for i in issues)


# --- unsatisfied needs, which every deploy warns of (COR-013 point 4, #2467) ---

_CONSUMER_AGENT = """---
name: consumer-agent
description: consumes
needs: [workflow.do-thing]
---
# Consumer
Calls workflow.do-thing.
"""


def _answering_skill(name: str) -> str:
    return f"""---
name: {name}
description: provides
answers: [workflow.do-thing]
---
# Provider
Implements workflow.do-thing.
"""


def _unsatisfied(root: Path) -> list[refs.UnsatisfiedNeed]:
    return refs.unsatisfied_needs(refs.load_artifacts(root), refs.load_hook_providers(root))


def test_unsatisfied_needs_names_the_agent_and_the_hook_no_provider_answers(
    kit_target: Path,
) -> None:
    _write_agent(kit_target, "project", "consumer-agent", _CONSUMER_AGENT)
    needs = _unsatisfied(kit_target)
    assert [(n.artifact.name, n.hook, n.colliding) for n in needs] == [
        ("consumer-agent", "workflow.do-thing", ())
    ]
    assert needs[0].describe(kit_target) == (
        "agent 'consumer-agent' (.pkit/agents/project/consumer-agent.md) needs hook "
        "'workflow.do-thing', which no skill answers and no package provides (COR-013 point 4)."
    )


def _validate_with_prose(root: Path, prose: str) -> str:
    """What `pkit validate` says of the references of an agent whose body holds *prose*,
    where a skill answers `workflow.do-thing` and another agent needs it."""
    _write_skill(root, "core", "provider-skill", _answering_skill("provider-skill"))
    _write_agent(root, "project", "consumer-agent", _CONSUMER_AGENT)
    _write_agent(
        root, "project", "prose-agent", f"---\nname: prose-agent\ndescription: d\n---\n{prose}\n"
    )
    return CliRunner().invoke(main, ["validate", "--only", "refs"]).output


def test_validate_reads_no_hook_in_a_dotted_word_of_no_hooks_topic(kit_target: Path) -> None:
    """A brand role's name or a tool's setting has a hook name's form and is none (#4022)."""
    output = _validate_with_prose(kit_target, "Set text in `type.body`; git's push.default holds.")
    assert "3 artifact(s)" in output
    assert "mentions hook" not in output


@pytest.mark.parametrize("hook", ["workflow.do-thing", "workflow.do-thign"])
def test_validate_warns_of_an_undeclared_hook_of_a_known_topic(kit_target: Path, hook: str) -> None:
    """A hook the project knows, and one of its topic whose operation is mistyped."""
    output = _validate_with_prose(kit_target, f"Runs `{hook}`.")
    assert f"body mentions hook '{hook}' but it is not declared" in output


def test_unsatisfied_needs_passes_a_need_a_skill_answers(kit_target: Path) -> None:
    _write_agent(kit_target, "project", "consumer-agent", _CONSUMER_AGENT)
    _write_skill(kit_target, "core", "provider-skill", _answering_skill("provider-skill"))
    assert _unsatisfied(kit_target) == []


def test_unsatisfied_needs_names_a_need_whose_providers_collide(kit_target: Path) -> None:
    """Two providers at the hook's winning tier bind neither, so the need is unsatisfied;
    validation leaves it to the collision's own finding, which names the hook."""
    _write_agent(kit_target, "project", "consumer-agent", _CONSUMER_AGENT)
    for name in ("first-skill", "second-skill"):
        _write_skill(kit_target, "core", name, _answering_skill(name))
    [need] = _unsatisfied(kit_target)
    assert [p.source for p in need.colliding] == ["first-skill", "second-skill"]
    assert need.describe(kit_target).startswith(
        "agent 'consumer-agent' (.pkit/agents/project/consumer-agent.md) needs hook "
        "'workflow.do-thing', which binds no provider: same-tier collision at tier 'core'"
    )
    issues = refs.validate_corpus(kit_target)
    assert not any("no provider exists" in i.diagnosis for i in issues)
    assert any(i.location == "hooks/workflow.do-thing" for i in issues)


# --- lookups --------------------------------------------------------


def test_resolve_record_returns_file_path(kit_target: Path) -> None:
    target = _write_decision(kit_target, "core", "COR", "005", "bundle-pattern")
    found = refs.resolve_record(kit_target, "COR-005")
    assert found == target


def test_resolve_record_returns_none_for_missing(kit_target: Path) -> None:
    assert refs.resolve_record(kit_target, "COR-999") is None


def test_resolve_record_rejects_malformed_id(kit_target: Path) -> None:
    assert refs.resolve_record(kit_target, "not-a-record") is None


def test_resolve_record_finds_a_capability_s_decision_with_its_slug_or_without(
    kit_target: Path,
) -> None:
    """A capability's decision, `<capability>:DEC-NNN`, lies in its capability's
    `decisions` folder: the id names it with its slug or without, never a longer number,
    and the files of a listing are read by the same rule."""
    folder = kit_target / ".pkit" / "capabilities" / "widgets" / "decisions"
    folder.mkdir(parents=True)
    for name in ("DEC-001-first.md", "DEC-0011-other.md", "DEC-002.md"):
        (folder / name).write_text("---\nid: DEC-001\n---\n", encoding="utf-8")
    first = folder / "DEC-001-first.md"
    assert refs.resolve_record(kit_target, "widgets:DEC-001") == first
    assert refs.resolve_record(kit_target, "widgets:DEC-001-first") == first
    assert refs.resolve_record(kit_target, "widgets:DEC-002") == folder / "DEC-002.md"
    assert refs.resolve_record(kit_target, "widgets:DEC-001-second") is None
    assert refs.resolve_record(kit_target, "widgets:DEC-003") is None
    assert refs.resolve_record(kit_target, "gadgets:DEC-001") is None
    listing = [".pkit/capabilities/widgets/decisions/DEC-0011-other.md", "DEC-001-first.md"]
    assert refs.resolve_record(kit_target, "widgets:DEC-001", files=listing) is None
    listing.append(".pkit/capabilities/widgets/decisions/DEC-001-first.md")
    assert refs.resolve_record(kit_target, "widgets:DEC-001", files=listing) == first


def test_cli_refs_lookup_prints_a_capability_s_decision(kit_target: Path) -> None:
    folder = kit_target / ".pkit" / "capabilities" / "widgets" / "decisions"
    folder.mkdir(parents=True)
    (folder / "DEC-004-thing.md").write_text("---\nid: DEC-004\n---\n", encoding="utf-8")
    result = CliRunner().invoke(main, ["refs", "lookup", "widgets:DEC-004"])
    assert result.exit_code == 0, result.output
    assert result.output.strip() == ".pkit/capabilities/widgets/decisions/DEC-004-thing.md"
    missing = CliRunner().invoke(main, ["refs", "lookup", "widgets:DEC-005"])
    assert missing.exit_code != 0
    assert "no record matches" in missing.output


def test_resolve_record_in_a_listing_finds_only_a_file_of_the_records_folder(
    kit_target: Path,
) -> None:
    """In a listing, the record is the first file of its folder whose name the id's
    pattern matches: the id elsewhere in a path, a longer id, a file in a folder
    beneath, and a name with no slug are passed over, as they always were."""
    core = ".pkit/decisions/core"
    files = [
        "docs/COR-005-notes/COR-005-elsewhere.md",
        f"{core}/COR-0050-longer.md",
        f"{core}/sub/COR-005-beneath.md",
        f"{core}/COR-005.md",
        f"{core}/COR-005-b.md",
        f"{core}/COR-005-a.md",
        f"{core}/COR-005-a.txt",
    ]
    assert refs.resolve_record(kit_target, "COR-005", files=files) == kit_target / (
        f"{core}/COR-005-a.md"
    )
    assert refs.resolve_record(kit_target, "COR-005", files=files[:4]) is None
    assert refs.resolve_record(kit_target, "PRJ-005", files=files) is None


def _adr_folder_with_a_proposed_ground(kit_target: Path) -> None:
    """An ADR folder the overlay names, holding the accepted ADR-001 and the proposed
    ADR-002, and an accepted PRJ-001 whose body cites ADR-002, a ground `refs rot` lists."""
    folder = name_adr_folder(kit_target)
    for record, status in (("ADR-001", "accepted"), ("ADR-002", "proposed")):
        (folder / f"{record}-decided.md").write_text(
            f"---\nid: {record}\ntitle: T\nstatus: {status}\ndate: 2026-01-01\nauthor: t\n---\n",
            encoding="utf-8",
        )
    (kit_target / ".pkit" / "decisions" / "project" / "PRJ-001-rests.md").write_text(
        "---\nid: PRJ-001\ntitle: T\nstatus: accepted\ndate: 2026-01-01\nauthor: t\n---\n\n"
        "It rests on ADR-002.\n",
        encoding="utf-8",
    )


def test_an_adr_folder_the_overlay_names_is_read(kit_target: Path) -> None:
    _adr_folder_with_a_proposed_ground(kit_target)
    assert refs.lookup(kit_target, "ADR-001").paths == (f"{FOLDER}/ADR-001-decided.md",)
    assert not [i for i in refs.validate_corpus(kit_target) if i.kind == refs.ADR_FOLDER]
    (rot,) = refs.find_rot(kit_target, refs.load_artifacts(kit_target))
    assert "cites proposed record 'ADR-002'" in rot.diagnosis


@pytest.mark.parametrize(("way", "location"), UNTOLD)
def test_an_adr_folder_that_cannot_be_told_is_said_and_never_read_as_none(
    kit_target: Path, way: str, location: str
) -> None:
    """Where the tree cannot reach the reader of overlay values or the rule for comparing
    a repository path, or the overlay does not read, a lookup of an ADR, the check and
    the rot listing each say they cannot tell, naming why, rather than reading the
    project as having no ADR (ADR-110 point 1)."""
    _adr_folder_with_a_proposed_ground(kit_target)
    leave_untold(kit_target, way)

    looked_up = refs.lookup(kit_target, "ADR-001")
    assert looked_up.problem is not None
    assert looked_up.problem.startswith(
        "'ADR-001' cannot be looked up: cannot tell which folder holds the ADR records: "
    )
    said = "cannot tell which records the ADR id-space holds, so no citation of an ADR "
    (untold,) = [i for i in refs.validate_corpus(kit_target) if i.kind == refs.ADR_FOLDER]
    assert untold.location == location and untold.diagnosis.startswith(said)
    errors = [f for f in refs.outcome(kit_target).errors if f.message.startswith(said)]
    assert [f.location for f in errors] == [location]
    assert refs.find_rot(kit_target, refs.load_artifacts(kit_target)) == [untold]

    shown = CliRunner().invoke(main, ["refs", "lookup", "ADR-001"])
    assert shown.exit_code == 1 and "cannot be looked up" in shown.output
    rot = CliRunner().invoke(main, ["refs", "rot"])
    assert rot.exit_code == 0, rot.output
    assert f"  {location}\n    → {said}" in rot.output
    assert "no rotten references found." in rot.output


def test_an_overlay_naming_no_adr_folder_is_no_issue_to_refs(kit_target: Path) -> None:
    """An overlay the reader reads, naming no ADR folder: the project has no ADR, which
    is no issue, and an ADR's id matches no record."""
    _adr_folder_with_a_proposed_ground(kit_target)
    (kit_target / OVERLAY).write_text(NAMES_NONE, encoding="utf-8")

    assert refs.lookup(kit_target, "ADR-001").problem == "no record matches 'ADR-001'"
    assert not [i for i in refs.validate_corpus(kit_target) if i.kind == refs.ADR_FOLDER]
    assert refs.find_rot(kit_target, refs.load_artifacts(kit_target)) == []


def test_resolve_hook_picks_project_over_core(kit_target: Path) -> None:
    providers = [
        refs.Provider(hook="x.y", tier="core", source="core-skill", implementation="/core-skill"),
        refs.Provider(
            hook="x.y", tier="project", source="proj-skill", implementation="/proj-skill"
        ),
    ]
    winner = refs.resolve_hook(providers, "x.y")
    assert winner is not None
    assert winner.tier == "project"


# --- same-tier collisions (COR-013 point 4, #2480) ------------------


def _write_capability_package(root: Path, name: str, provides: dict[str, str]) -> None:
    folder = root / ".pkit" / "capabilities" / name
    folder.mkdir(parents=True)
    lines = [f"component:\n  name: {name}\n", "provides:\n"]
    lines += [f"  {hook}: {impl}\n" for hook, impl in provides.items()]
    (folder / "package.yaml").write_text("".join(lines), encoding="utf-8")


def _two_capabilities_provide(root: Path, hook: str) -> None:
    _write_capability_package(root, "tracker-b", {hook: "scripts/b.py"})
    _write_capability_package(root, "tracker-a", {hook: "scripts/a.py"})


def _project_skill_answers(root: Path, hook: str) -> None:
    body = f"---\nname: own-tracker\ndescription: own\nanswers: [{hook}]\n---\n# Own\n{hook}.\n"
    _write_skill(root, "project", "own-tracker", body)


def _collisions(root: Path) -> list[refs.Issue]:
    return [i for i in refs.validate_corpus(root) if i.kind == refs.COLLISION]


def test_a_same_tier_collision_binds_neither_provider() -> None:
    providers = [
        refs.Provider(hook="x.y", tier="core", source="below", implementation="/below"),
        refs.Provider(hook="x.y", tier="capability", source="b", implementation="b.py"),
        refs.Provider(hook="x.y", tier="capability", source="a", implementation="a.py"),
    ]
    assert [p.source for p in refs.winning_providers(providers, "x.y")] == ["a", "b"]
    assert refs.resolve_hook(providers, "x.y") is None
    assert refs.winning_providers(providers, "x.unknown") == []


def test_a_higher_tier_provider_settles_a_collision_below_it() -> None:
    providers = [
        refs.Provider(hook="x.y", tier="core", source="b", implementation="/b"),
        refs.Provider(hook="x.y", tier="core", source="a", implementation="/a"),
        refs.Provider(hook="x.y", tier="adapter", source="harness", implementation="h.sh"),
    ]
    winner = refs.resolve_hook(providers, "x.y")
    assert winner is not None
    assert (winner.tier, winner.source) == ("adapter", "harness")


def test_validate_fails_a_same_tier_collision_naming_both_providers(kit_target: Path) -> None:
    _two_capabilities_provide(kit_target, "tracker.create-issue")
    collisions = _collisions(kit_target)
    assert [i.location for i in collisions] == ["hooks/tracker.create-issue"]
    assert "tier 'capability'" in collisions[0].diagnosis
    assert "(tracker-a, tracker-b)" in collisions[0].diagnosis


def test_validate_passes_a_collision_a_project_provider_settles(kit_target: Path) -> None:
    _two_capabilities_provide(kit_target, "tracker.create-issue")
    _project_skill_answers(kit_target, "tracker.create-issue")
    assert _collisions(kit_target) == []


def test_validate_fails_a_collision_at_the_project_tier(kit_target: Path) -> None:
    _project_skill_answers(kit_target, "project.do-thing")
    body = "---\nname: other\ndescription: o\nanswers: [project.do-thing]\n---\n# O\n"
    _write_skill(kit_target, "project", "other", body + "project.do-thing.\n")
    collisions = _collisions(kit_target)
    assert len(collisions) == 1
    assert "tier 'project'" in collisions[0].diagnosis
    assert "`answers:`" in collisions[0].diagnosis


def test_cli_hooks_resolve_refuses_a_same_tier_collision(kit_target: Path) -> None:
    _two_capabilities_provide(kit_target, "tracker.create-issue")
    result = CliRunner().invoke(main, ["hooks", "resolve", "tracker.create-issue"])
    assert result.exit_code == 1
    assert "same-tier collision at tier 'capability'" in result.output
    assert "(tracker-a, tracker-b)" in result.output


def test_cli_hooks_list_marks_a_same_tier_collision(kit_target: Path) -> None:
    _two_capabilities_provide(kit_target, "tracker.create-issue")
    result = CliRunner().invoke(main, ["hooks", "list"])
    assert result.exit_code == 0
    assert (
        "tracker.create-issue (same-tier collision at capability: tracker-a, tracker-b)"
        in result.output
    )


def test_cli_hooks_resolve_and_list_name_the_project_provider_that_settles_one(
    kit_target: Path,
) -> None:
    _two_capabilities_provide(kit_target, "tracker.create-issue")
    _project_skill_answers(kit_target, "tracker.create-issue")
    resolved = CliRunner().invoke(main, ["hooks", "resolve", "tracker.create-issue"])
    assert resolved.exit_code == 0
    assert "tracker.create-issue -> project:own-tracker (/own-tracker)" in resolved.output
    listed = CliRunner().invoke(main, ["hooks", "list"])
    assert "tracker.create-issue -> project:own-tracker" in listed.output


def test_who_references_finds_declared_and_body_mentions(kit_target: Path) -> None:
    _write_decision(kit_target, "core", "COR", "005", "test")
    body = """---
name: skill-a
description: test
gates: [COR-005]
reads:
  records: [COR-005]
---
# A
Per COR-005 this matters.
"""
    _write_skill(kit_target, "core", "skill-a", body)
    artifacts = refs.load_artifacts(kit_target)
    matches = refs.who_references(artifacts, "COR-005")
    assert len(matches) == 1
    assert matches[0].name == "skill-a"


# --- CLI wiring -----------------------------------------------------


def test_cli_refs_validate_reports_clean_on_empty_corpus(kit_target: Path) -> None:
    runner = CliRunner()
    result = runner.invoke(main, ["refs", "validate"])
    assert result.exit_code == 0
    assert "All checks passed." in result.output


def test_cli_refs_lookup_returns_record_path(kit_target: Path) -> None:
    _write_decision(kit_target, "core", "COR", "001", "thing")
    runner = CliRunner()
    result = runner.invoke(main, ["refs", "lookup", "COR-001"])
    assert result.exit_code == 0
    assert ".pkit/decisions/core/COR-001-thing.md" in result.output


def test_cli_refs_lookup_errors_on_missing_record(kit_target: Path) -> None:
    runner = CliRunner()
    result = runner.invoke(main, ["refs", "lookup", "COR-999"])
    assert result.exit_code != 0
    assert "no record matches" in result.output


def test_cli_refs_lookup_json_answers_every_id_in_one_document(kit_target: Path) -> None:
    """`--json` answers each id given, in its order, in one document: where it lies, or why
    it does not resolve. The exit is 0 either way, since the document says which, so a
    script asks once for every record it reads (#2025)."""
    _write_decision(kit_target, "core", "COR", "001", "thing")
    folder = kit_target / ".pkit" / "capabilities" / "widgets" / "decisions"
    folder.mkdir(parents=True)
    (folder / "DEC-004-thing.md").write_text("---\nid: DEC-004\n---\n", encoding="utf-8")
    ids = ["COR-001", "widgets:DEC-004", "COR-999", "-x"]
    result = CliRunner().invoke(main, ["refs", "lookup", "--json", "--", *ids])
    assert result.exit_code == 0, result.output
    document = json.loads(result.output)
    # Each answer also gives its file, the anchor of a cited point's or rule's heading and
    # whether the file is a synced copy (tests/test_refs_lookup_points.py).
    assert [(e["path"], e["anchor"]) for e in document["lookups"]] == [
        (".pkit/decisions/core/COR-001-thing.md", None),
        (".pkit/capabilities/widgets/decisions/DEC-004-thing.md", None),
        (None, None),
        (None, None),
    ]
    shared = ("id", "resolved", "paths", "problem")
    assert {
        "schema_version": document["schema_version"],
        "lookups": [{k: e[k] for k in shared} for e in document["lookups"]],
    } == {
        "schema_version": 1,
        "lookups": [
            {
                "id": "COR-001",
                "resolved": True,
                "paths": [".pkit/decisions/core/COR-001-thing.md"],
                "problem": None,
            },
            {
                "id": "widgets:DEC-004",
                "resolved": True,
                "paths": [".pkit/capabilities/widgets/decisions/DEC-004-thing.md"],
                "problem": None,
            },
            {
                "id": "COR-999",
                "resolved": False,
                "paths": [],
                "problem": "no record matches 'COR-999'",
            },
            {"id": "-x", "resolved": False, "paths": [], "problem": "no record matches '-x'"},
        ],
    }
    one = CliRunner().invoke(main, ["refs", "lookup", "--json", "COR-001"])
    assert json.loads(one.output)["lookups"] == json.loads(result.output)["lookups"][:1]


def test_a_lookup_of_many_adrs_finds_their_folder_once(
    kit_target: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Finding the folder starts git, so a lookup of hundreds of ADRs finds it once for
    them all (#4287)."""
    folder = name_adr_folder(kit_target)
    ids = [f"ADR-{n:03}" for n in range(1, 6)]
    for adr in ids:
        (folder / f"{adr}-thing.md").write_text(f"---\nid: {adr}\n---\n", encoding="utf-8")
    found = refs.decisions.adr_records_dir_or_none
    asked: list[Path] = []

    def counted(target_root: Path) -> Path | None:
        asked.append(target_root)
        return found(target_root)

    monkeypatch.setattr(refs.decisions, "adr_records_dir_or_none", counted)
    looked_up = refs.lookup_citations(kit_target, ids)
    assert [f.path for f in looked_up] == [f"{FOLDER}/{adr}-thing.md" for adr in ids]
    assert asked == [kit_target]


def test_cli_refs_lookup_takes_several_ids_only_with_json(kit_target: Path) -> None:
    """Without `--json` it prints one id's paths, so several ids are refused rather
    than printed with nothing to tell whose line is whose."""
    _write_decision(kit_target, "core", "COR", "001", "thing")
    result = CliRunner().invoke(main, ["refs", "lookup", "COR-001", "COR-001"])
    assert result.exit_code == 2
    assert "--json" in result.output


def test_cli_hooks_list_shows_winning_provider(kit_target: Path) -> None:
    skill_body = """---
name: provider
description: provides
answers: [workflow.do-thing]
---
# P
Implements workflow.do-thing.
"""
    _write_skill(kit_target, "core", "provider", skill_body)
    runner = CliRunner()
    result = runner.invoke(main, ["hooks", "list"])
    assert result.exit_code == 0
    assert "workflow.do-thing" in result.output
    assert "core:provider" in result.output


def test_cli_hooks_resolve_returns_provider(kit_target: Path) -> None:
    skill_body = """---
name: provider
description: provides
answers: [workflow.do-thing]
---
# P
Implements workflow.do-thing.
"""
    _write_skill(kit_target, "core", "provider", skill_body)
    runner = CliRunner()
    result = runner.invoke(main, ["hooks", "resolve", "workflow.do-thing"])
    assert result.exit_code == 0
    assert "core:provider" in result.output


# --- storyboard queries (show / who-references / graph) -------------


def _agent_with_storyboard(root: Path, name: str, sb_path: str) -> Path:
    sb_file = root / sb_path
    sb_file.parent.mkdir(parents=True, exist_ok=True)
    sb_file.write_text("# Storyboard\n", encoding="utf-8")
    agent_path = root / ".pkit" / "agents" / "project" / f"{name}.md"
    agent_path.parent.mkdir(parents=True, exist_ok=True)
    agent_path.write_text(
        f"---\nname: {name}\ndescription: test\ntools: [Read]\nstoryboards:\n  - {sb_path}\n---\n"
        f"# A\nLoad `{sb_path}` at session start.\n",
        encoding="utf-8",
    )
    return agent_path


def test_outgoing_refs_includes_storyboards_bucket(kit_target: Path) -> None:
    """`pkit refs show` displays a `storyboards` bucket when declared."""
    _agent_with_storyboard(kit_target, "a", ".pkit/agents/project/a-storyboards/storyboard.md")
    artifacts = refs.load_artifacts(kit_target)
    art = next(a for a in artifacts if a.name == "a")
    buckets = refs.outgoing_refs(art)
    assert "storyboards" in buckets
    assert ".pkit/agents/project/a-storyboards/storyboard.md" in buckets["storyboards"]


def test_who_references_finds_storyboard_path(kit_target: Path) -> None:
    """`pkit refs who-references <storyboard>` finds the owning agent."""
    sb_path = ".pkit/agents/project/r-storyboards/storyboard.md"
    _agent_with_storyboard(kit_target, "r", sb_path)
    artifacts = refs.load_artifacts(kit_target)
    matches = refs.who_references(artifacts, sb_path)
    assert len(matches) == 1
    assert matches[0].name == "r"


def test_graph_dot_emits_storyboard_edges(kit_target: Path) -> None:
    """The DOT graph carries a labeled edge for each `storyboards:` entry."""
    sb_path = ".pkit/agents/project/g-storyboards/storyboard.md"
    _agent_with_storyboard(kit_target, "g", sb_path)
    artifacts = refs.load_artifacts(kit_target)
    dot = refs.emit_graph_dot(artifacts)
    assert "storyboards" in dot
    assert f'-> "{sb_path}"' in dot


# --- storyboard validation (COR-016) --------------------------------


def test_validate_storyboards_passes_when_declared_path_exists_and_body_cites(
    kit_target: Path,
) -> None:
    """Happy path: storyboard declared, file exists, body cites it, Read in tools."""
    storyboard = kit_target / ".pkit" / "agents" / "project" / "a" / "storyboard.md"
    storyboard.parent.mkdir(parents=True)
    storyboard.write_text(
        "---\nconsumers:\n  - kind: agent\n    name: a\n    namespace: project\n---\n\n"
        "# Storyboard\n",
        encoding="utf-8",
    )

    agent_body = """---
name: a
description: test
tools: [Read, Edit]
storyboards:
  - .pkit/agents/project/a/storyboard.md
---
# A
Load `.pkit/agents/project/a/storyboard.md` at session start.
"""
    agent_path = kit_target / ".pkit" / "agents" / "project" / "a" / "a.md"
    agent_path.write_text(agent_body, encoding="utf-8")

    issues = refs.validate_corpus(kit_target)
    assert all("storyboard" not in i.diagnosis for i in issues), (
        f"unexpected storyboard issues on clean fixture: {issues}"
    )


def test_validate_storyboards_flags_missing_file(kit_target: Path) -> None:
    """Declared storyboard path that doesn't resolve on disk gets flagged."""
    agent_path = kit_target / ".pkit" / "agents" / "project" / "a.md"
    agent_path.write_text(
        """---
name: a
description: test
tools: [Read]
storyboards:
  - .pkit/agents/project/a/missing.md
---
# A
Body cites `.pkit/agents/project/a/missing.md`.
""",
        encoding="utf-8",
    )

    issues = refs.validate_corpus(kit_target)
    assert any("file does not exist" in i.diagnosis for i in issues)


def test_validate_storyboards_flags_body_not_citing(kit_target: Path) -> None:
    """A declared storyboard whose path doesn't appear in body is a load-bearing-ref violation."""
    storyboard = kit_target / ".pkit" / "agents" / "project" / "a" / "storyboard.md"
    storyboard.parent.mkdir(parents=True)
    storyboard.write_text("# Storyboard\n", encoding="utf-8")

    agent_path = kit_target / ".pkit" / "agents" / "project" / "a" / "a.md"
    agent_path.write_text(
        """---
name: a
description: test
tools: [Read]
storyboards:
  - .pkit/agents/project/a/storyboard.md
---
# A
Body never mentions the storyboard path.
""",
        encoding="utf-8",
    )

    issues = refs.validate_corpus(kit_target)
    assert any("body does not cite" in i.diagnosis for i in issues)


def test_validate_storyboards_flags_missing_read_tool(kit_target: Path) -> None:
    """Declaring storyboards under a grant without Read is a violation — runtime can't load
    them."""
    storyboard = kit_target / ".pkit" / "agents" / "project" / "a" / "storyboard.md"
    storyboard.parent.mkdir(parents=True)
    storyboard.write_text("# Storyboard\n", encoding="utf-8")

    agent_path = kit_target / ".pkit" / "agents" / "project" / "a" / "a.md"
    agent_path.write_text(
        """---
name: a
description: test
tools: [Edit, Bash]
storyboards:
  - .pkit/agents/project/a/storyboard.md
---
# A
Body cites `.pkit/agents/project/a/storyboard.md`.
""",
        encoding="utf-8",
    )

    issues = refs.validate_corpus(kit_target)
    assert any("tool access does not give it `Read`" in i.diagnosis for i in issues)


def _storyboarded(root: Path, access: str) -> list[refs.Issue]:
    """The storyboard findings for agent `a`, which declares and cites its storyboard,
    with *access* as its tool access."""
    storyboard = root / ".pkit" / "agents" / "project" / "a" / "storyboard.md"
    storyboard.parent.mkdir(parents=True)
    storyboard.write_text(
        "---\nconsumers:\n  - kind: agent\n    name: a\n    namespace: project\n---\n",
        encoding="utf-8",
    )
    (storyboard.parent / "a.md").write_text(
        f"---\nname: a\ndescription: test\n{access}storyboards:\n"
        "  - .pkit/agents/project/a/storyboard.md\n---\n"
        "Load `.pkit/agents/project/a/storyboard.md` at session start.\n",
        encoding="utf-8",
    )
    return [i for i in refs.validate_corpus(root) if i.kind == refs.STORYBOARD]


@pytest.mark.parametrize(
    "access",
    ["", "withheld: [Workflow, SendMessage]\n", "tools: [Read(src/**), Edit]\n", "withheld:\n"],
)
def test_the_storyboard_check_passes_an_agent_its_tool_access_gives_read(
    kit_target: Path, access: str
) -> None:
    """No grant gives `Read`, and neither does a withheld list that leaves it out; a
    grant naming `Read` with an argument holds it (ADR-085 point 2)."""
    assert _storyboarded(kit_target, access) == []


@pytest.mark.parametrize(
    "access", ["withheld: [Workflow, Read]\n", "tools: []\n", "tools: Edit, Bash\n"]
)
def test_the_storyboard_check_fails_an_agent_its_tool_access_denies_read(
    kit_target: Path, access: str
) -> None:
    issues = _storyboarded(kit_target, access)
    assert [i.diagnosis.split(":")[0] for i in issues] == [
        "declares storyboards but its tool access does not give it `Read`"
    ]


# --- tool access (ADR-086) --------------------------------------------


def test_a_tool_access_the_reader_refuses_is_an_error(kit_target: Path) -> None:
    _write_agent(
        kit_target,
        "project",
        "both",
        "---\nname: both\ntools: [Read]\nwithheld: [Workflow]\n---\n# Both\n",
    )
    found = [i for i in refs.validate_corpus(kit_target) if i.kind == refs.TOOL_ACCESS]
    assert [i.location for i in found] == [".pkit/agents/project/both.md"]
    assert "its tool access is refused: it names both `tools` and `withheld`" in found[0].diagnosis
    outcome = refs.outcome(kit_target)
    assert any(f.severity.value == "error" and "names both" in f.message for f in outcome.findings)


def test_a_tool_access_in_a_form_the_reader_does_not_read_is_an_error(kit_target: Path) -> None:
    _write_agent(kit_target, "project", "a", "---\nname: a\ntools: [Read,\n  Grep]\n---\n# A\n")
    found = [i for i in refs.validate_corpus(kit_target) if i.kind == refs.TOOL_ACCESS]
    assert len(found) == 1
    assert "goes on over more than one line" in found[0].diagnosis


def test_a_key_outside_a_definitions_fields_is_a_warning(kit_target: Path) -> None:
    _write_agent(
        kit_target,
        "project",
        "a",
        "---\nname: a\ndescription: x\ndisallowedTools: [Workflow]\ncolor: blue\n---\n# A\n",
    )
    found = [i for i in refs.validate_corpus(kit_target) if i.kind == refs.UNKNOWN_FIELD]
    assert [i.diagnosis.split(",")[0] for i in found] == [
        "holds `disallowedTools`",
        "holds `color`",
    ]
    assert refs.UNKNOWN_FIELD in refs.WARNING_KINDS
    outcome = refs.outcome(kit_target)
    assert {f.severity.value for f in outcome.findings} == {"warning"}


def test_a_skills_own_keys_are_no_definition_fields_finding(kit_target: Path) -> None:
    _write_skill(kit_target, "project", "s", "---\nname: s\nargument-hint: x\n---\n# S\n")
    assert not [i for i in refs.validate_corpus(kit_target) if i.kind == refs.UNKNOWN_FIELD]


def test_an_unreachable_reader_is_one_error_where_there_is_an_agent_to_read(
    kit_target: Path,
) -> None:
    (kit_target / ".pkit" / "agents" / "tool_access.py").unlink()
    assert not [i for i in refs.validate_corpus(kit_target) if i.kind == refs.TOOL_ACCESS]
    for name in ("a", "b"):
        _write_agent(kit_target, "project", name, f"---\nname: {name}\n---\n# A\n")
    found = [i for i in refs.validate_corpus(kit_target) if i.kind == refs.TOOL_ACCESS]
    assert [i.location for i in found] == [".pkit/agents/tool_access.py"]
    assert "holds no reader of an agent's tool access" in found[0].diagnosis
    assert "run `pkit sync`" in found[0].diagnosis


def test_a_reader_without_a_function_the_validator_calls_is_an_error(kit_target: Path) -> None:
    (kit_target / ".pkit" / "agents" / "tool_access.py").write_text(
        "def tool_access(text):\n    return None\n", encoding="utf-8"
    )
    _write_agent(kit_target, "project", "a", "---\nname: a\n---\n# A\n")
    found = [i for i in refs.validate_corpus(kit_target) if i.kind == refs.TOOL_ACCESS]
    assert len(found) == 1
    assert "has no holds, Refused, which this command calls" in found[0].diagnosis


# --- what an adapter that deploys agents refuses (ADR-086 point 6) -----------------------------

CLAUDE_CODE = REPO / ".pkit" / "adapters" / "claude-code"


def _adapters(root: Path, *adapters: tuple[str, str]) -> None:
    """Register each adapter of *adapters*, as `(name, how)`: `deploy` ships a deploy of
    agents, `runner` registers an agent runner, and `neither` does neither. Each holds the
    Claude Code adapter's declaration of tool access and support declaration, which a test
    then changes or removes."""
    (root / ".pkit" / "schemas").mkdir(parents=True, exist_ok=True)
    shutil.copy2(
        REPO / ".pkit" / "schemas" / "harness-support.schema.json",
        root / ".pkit" / "schemas" / "harness-support.schema.json",
    )
    for name, how in adapters:
        folder = root / ".pkit" / "adapters" / name
        folder.mkdir(parents=True)
        package = f"schema_version: 1\ncomponent:\n  kind: adapter\n  name: {name}\n"
        if how == "deploy":
            (folder / "deploy-agents.sh").write_text("#!/bin/sh\n", encoding="utf-8")
        if how == "runner":
            (folder / "run-agent.py").write_text("", encoding="utf-8")
            package += "commands:\n  run-agent:\n    script: run-agent.py\n    help: Run.\n"
        (folder / "package.yaml").write_text(package, encoding="utf-8")
        for declaration in ("tool-access.json", "harness-support.yaml"):
            shutil.copy2(CLAUDE_CODE / declaration, folder / declaration)
    (root / ".pkit" / "manifest.yaml").write_text(
        "schema_version: 1\nbackbone_version: 2.1.0\ncomponents:\n"
        + "".join(
            f"  - kind: adapter\n    name: {name}\n    manifest: m.yaml\n" for name, _ in adapters
        ),
        encoding="utf-8",
    )


def _access_findings(root: Path, access: str = "") -> list[refs.Issue]:
    _write_agent(root, "project", "a", f"---\nname: a\ndescription: x\n{access}---\n# A\n")
    return [i for i in refs.validate_corpus(root) if i.kind == refs.TOOL_ACCESS]


@pytest.mark.parametrize(
    ("access", "cause"),
    [
        ("withheld: [Wrokflow]\n", "`withheld` names `Wrokflow`, which this adapter does not know"),
        ("withheld: ['Bash(rm:*)']\n", "measured to withhold only a whole built-in tool"),
        ("tools: [read-file]\n", "a name in a form Claude Code does not take"),
        ("withheld: [Workflow]\ndisallowedTools: [Monitor]\n", "own key `disallowedTools`"),
    ],
)
def test_a_tool_access_an_adapter_refuses_is_an_error_naming_the_adapter(
    kit_target: Path, access: str, cause: str
) -> None:
    _adapters(kit_target, ("claude-code", "deploy"))
    found = _access_findings(kit_target, access)
    assert [i.location for i in found] == [".pkit/agents/project/a.md"]
    assert found[0].diagnosis.startswith(
        "the claude-code adapter refuses its tool access, since Claude Code cannot enforce or "
        "translate it: "
    )
    assert cause in found[0].diagnosis
    outcome = refs.outcome(kit_target)
    assert any(f.severity.value == "error" and cause in f.message for f in outcome.findings)


@pytest.mark.parametrize("access", ["", "withheld: [Workflow, Monitor]\n", "tools: [Read]\n"])
def test_a_tool_access_every_adapter_takes_is_no_finding(kit_target: Path, access: str) -> None:
    _adapters(kit_target, ("claude-code", "deploy"))
    assert _access_findings(kit_target, access) == []


def test_a_definition_passes_only_where_every_adapter_that_deploys_agents_takes_it(
    kit_target: Path,
) -> None:
    _adapters(kit_target, ("claude-code", "deploy"), ("other", "runner"))
    declaration = kit_target / ".pkit" / "adapters" / "other" / "tool-access.json"
    document = json.loads(declaration.read_text(encoding="utf-8"))
    document.update(harness="Other", withheld_admits=[])
    declaration.write_text(json.dumps(document), encoding="utf-8")
    found = _access_findings(kit_target, "withheld: [Workflow]\n")
    assert [i.diagnosis.split(",")[0] for i in found] == [
        "the other adapter refuses its tool access"
    ]
    assert "Other was not measured to withhold any tool" in found[0].diagnosis


@pytest.mark.parametrize("how", ["deploy", "runner"])
def test_an_adapter_that_deploys_agents_with_no_declaration_is_an_error(
    kit_target: Path, how: str
) -> None:
    _adapters(kit_target, ("claude-code", how))
    (kit_target / ".pkit" / "adapters" / "claude-code" / "tool-access.json").unlink()
    found = _access_findings(kit_target)
    assert [i.location for i in found] == [".pkit/adapters/claude-code/tool-access.json"]
    assert "the claude-code adapter deploys agents and declares no tool access" in (
        found[0].diagnosis
    )


def test_an_adapter_that_deploys_no_agents_owes_no_declaration(kit_target: Path) -> None:
    _adapters(kit_target, ("claude-code", "neither"))
    (kit_target / ".pkit" / "adapters" / "claude-code" / "tool-access.json").unlink()
    assert _access_findings(kit_target, "withheld: [Wrokflow]\n") == []


def test_a_declaration_the_reader_cannot_read_is_an_error(kit_target: Path) -> None:
    _adapters(kit_target, ("claude-code", "deploy"))
    (kit_target / ".pkit" / "adapters" / "claude-code" / "tool-access.json").write_text(
        '{"schema_version": 3}', encoding="utf-8"
    )
    found = _access_findings(kit_target, "withheld: [Wrokflow]\n")
    assert [i.location for i in found] == [".pkit/adapters/claude-code/tool-access.json"]
    assert "its declaration of tool access cannot be read: its schema version is 3" in (
        found[0].diagnosis
    )


@pytest.mark.parametrize(
    ("support", "why"),
    [
        (None, "does not answer `session-agent-withheld-tools` as achievable"),
        ("[]", "does not answer `session-agent-withheld-tools` as achievable"),
        ("not-achievable", "does not answer `session-agent-withheld-tools` as achievable"),
        ("unparsable", "its support declaration cannot be read"),
    ],
)
def test_admitting_a_withheld_entry_the_support_declaration_does_not_answer_is_an_error(
    kit_target: Path, support: str | None, why: str
) -> None:
    _adapters(kit_target, ("claude-code", "deploy"))
    path = kit_target / ".pkit" / "adapters" / "claude-code" / "harness-support.yaml"
    text = path.read_text(encoding="utf-8")
    if support is None:
        path.unlink()
    elif support == "[]":
        path.write_text(
            text.replace('harness_versions: ["2.1.319", "2.1.319"]', "harness_versions: []"),
            encoding="utf-8",
        )
    elif support == "not-achievable":
        answer = text.index("  session-agent-withheld-tools:")
        path.write_text(
            text[:answer]
            + "  session-agent-withheld-tools:\n    grade: not-achievable\n"
            + "    harness_versions: unbounded\n    evidence: e\n",
            encoding="utf-8",
        )
    else:
        path.write_text("requirements: [\n", encoding="utf-8")
    # The tools that start an agent rest on another answer of the same file.
    found = [
        issue
        for issue in _access_findings(kit_target)
        if not issue.location.endswith("/agent_starting_tools")
    ]
    assert [i.location for i in found] == [
        ".pkit/adapters/claude-code/tool-access.json/withheld_admits"
    ]
    assert "declaration of tool access admits a withheld entry, while" in found[0].diagnosis
    assert why in found[0].diagnosis


def test_the_shipped_adapters_declarations_agree(kit_target: Path) -> None:
    """The Claude Code adapter admits a withheld entry, and its support declaration answers
    a session's agent withheld tools from a measurement."""
    _adapters(kit_target, ("claude-code", "deploy"))
    assert _access_findings(kit_target) == []


def test_a_reader_that_reads_no_declaration_is_an_error_where_an_adapter_deploys_agents(
    kit_target: Path,
) -> None:
    _adapters(kit_target, ("claude-code", "deploy"))
    reader = kit_target / ".pkit" / "agents" / "tool_access.py"
    text = reader.read_text(encoding="utf-8")
    reader.write_text(
        text.replace("def adapter_declaration(", "def _adapter_declaration("), "utf-8"
    )
    found = _access_findings(kit_target)
    assert [i.location for i in found] == [".pkit/agents/tool_access.py"]
    assert "has no adapter_declaration, which this command calls" in found[0].diagnosis


def _measured(root: Path, adapter: str, *, several: bool) -> None:
    """The adapter's declaration at version 2: `Agent` measured to be narrowed to one agent,
    and to several where *several* is set, as its support declaration then answers."""
    support = root / ".pkit" / "adapters" / adapter / "harness-support.yaml"
    answers = YAML(typ="safe").load(support.read_text(encoding="utf-8"))
    answers["requirements"]["session-agent-start-narrowed"] = {
        "grade": "supported",
        "harness_versions": ["2.1.358", "2.1.358"],
        "agents_named": "several" if several else "one",
        "evidence": "One run of the probe.",
    }
    support.write_text(json.dumps(answers), encoding="utf-8")
    path = root / ".pkit" / "adapters" / adapter / "tool-access.json"
    agent = {
        "tool": "Agent",
        "one_name_narrows": True,
        "several_names_narrow": several,
        "several_names_separators": [", "] if several else [],
    }
    document = json.loads(path.read_text(encoding="utf-8"))
    document.update(schema_version=2, agent_starting_tools=[agent])
    path.write_text(json.dumps(document), encoding="utf-8")


def test_each_adapters_own_measurement_decides_a_grant_that_names_agents(
    kit_target: Path,
) -> None:
    """One adapter measured to narrow the tool to several agents, and one to one alone."""
    _adapters(kit_target, ("claude-code", "deploy"), ("other", "runner"))
    _measured(kit_target, "claude-code", several=True)
    _measured(kit_target, "other", several=False)
    assert _access_findings(kit_target, "tools: [Agent(b), Agent(<p.c>)]\n") == []
    [found] = _access_findings(kit_target, "tools: ['Agent(b, c)']\n")
    assert found.diagnosis.startswith("the other adapter refuses its tool access, since ")
    assert "measured not to narrow `Agent` to several agents" in found.diagnosis
    withheld = _access_findings(kit_target, "withheld: [Agent(<p.c>)]\n")
    assert len(withheld) == 2
    assert all("a withheld list never names one" in i.diagnosis for i in withheld)


def test_a_definitions_other_faults_are_no_finding_on_its_tool_access(kit_target: Path) -> None:
    """The one test of a deploy's refusal names them too, and other checks report them. What
    it cannot tell past the tool access, as where the overlay does not read, hides none."""
    _adapters(kit_target, ("claude-code", "deploy"))
    assert _access_findings(kit_target, "owns: [<undefined>]\n") == []
    overlay = kit_target / ".pkit" / "agents" / "project" / "overlay.yaml"
    overlay.write_text("a: [\n", encoding="utf-8")
    assert _access_findings(kit_target, "owns: [<undefined>]\n") == []
    [found] = _access_findings(kit_target, "owns: [<undefined>]\nwithheld: [Wrokflow]\n")
    assert "Wrokflow" in found.diagnosis


@pytest.mark.parametrize("closing", ["--- \n# A\n", "---\t\n# A\n", "---"])
@pytest.mark.parametrize("access", ["withheld: [Wrokflow]\n", "tools: [read-file]\n"])
def test_a_front_matter_the_deploy_does_not_read_hides_no_tool_access(
    kit_target: Path, closing: str, access: str
) -> None:
    """A blank after the closing line, or no line break, which the reader of tool access and
    this command read past and the deploy does not."""
    _adapters(kit_target, ("claude-code", "deploy"))
    text = f"---\nname: a\ndescription: x\n{access}{closing}"
    _write_agent(kit_target, "project", "a", text)
    [found] = [i for i in refs.validate_corpus(kit_target) if i.kind == refs.TOOL_ACCESS]
    assert found.location == ".pkit/agents/project/a.md"
    assert "claude-code adapter cannot judge its tool access" in found.diagnosis
    assert "a line of `---` alone" in found.diagnosis


@pytest.mark.parametrize("how", ["older", "missing"])
def test_a_half_synced_tree_hides_no_tool_access(kit_target: Path, how: str) -> None:
    """One finding, whatever the number of agents, where a module the test needs is behind."""
    _adapters(kit_target, ("claude-code", "deploy"))
    _write_agent(kit_target, "project", "b", "---\nname: b\ndescription: x\n---\n# B\n")
    values = kit_target / ".pkit" / "agents" / "overlay_values.py"
    if how == "older":
        text = values.read_text(encoding="utf-8")
        values.write_text(text.replace("def access_placeholders(", "def _older("), "utf-8")
    else:
        values.unlink()
    [found] = _access_findings(kit_target, "withheld: [Wrokflow]\n")
    assert found.location == ".pkit/agents/agent_categories.py"
    assert "overlay_values.py" in found.diagnosis and "pkit sync" in found.diagnosis


def test_two_categories_in_one_entry_are_an_error_that_says_how_to_write_them(
    kit_target: Path,
) -> None:
    _adapters(kit_target, ("claude-code", "deploy"))
    access = "tools: ['Agent(<p.sketcher>, <p.painter>)']\n"
    [found] = _access_findings(kit_target, access)
    assert found.location == ".pkit/agents/project/a.md"
    assert "give each category an entry of its own" in found.diagnosis
    assert _access_findings(kit_target, "tools: [Agent(<p.sketcher>), Agent(<p.painter>)]\n") == []


def test_a_tree_without_the_test_of_a_deploys_refusal_is_an_error(kit_target: Path) -> None:
    _adapters(kit_target, ("claude-code", "deploy"))
    (kit_target / ".pkit" / "agents" / "agent_categories.py").unlink()
    found = _access_findings(kit_target)
    assert [i.location for i in found] == [".pkit/agents/agent_categories.py"]
    assert "pkit sync" in found[0].diagnosis


# --- a backbone manifest that does not parse (#3008) ------------------------------------------


def _unparsed_manifest(root: Path) -> None:
    """An adapter that deploys agents registered, then the manifest broken, and an agent
    whose tool access the reader refuses, holding a key outside a definition's fields and
    citing a rule and an address, each of which a check reads the manifest for."""
    _adapters(root, ("claude-code", "deploy"))
    (root / ".pkit" / "manifest.yaml").write_text("components: [\n", encoding="utf-8")
    _write_agent(
        root,
        "project",
        "a",
        "---\nname: a\ndescription: x\ntools: [Read]\nwithheld: [Workflow]\ncolor: blue\n---\n"
        "# A\nFollows RS-OPS-001 through [project-management::tracker].\n",
    )


def test_a_manifest_that_does_not_parse_is_one_error_and_the_checks_go_on(
    kit_target: Path,
) -> None:
    _unparsed_manifest(kit_target)

    found = refs.validate_corpus(kit_target)

    at_manifest = [i for i in found if i.location == ".pkit/manifest.yaml"]
    assert [i.kind for i in at_manifest] == [refs.UNPARSED_MANIFEST]
    assert at_manifest[0].diagnosis.startswith(".pkit/manifest.yaml does not parse (")
    assert "so nothing it registers is read" in at_manifest[0].diagnosis
    assert {i.kind for i in found} == {refs.UNPARSED_MANIFEST, refs.TOOL_ACCESS, refs.UNKNOWN_FIELD}
    access = [i for i in found if i.kind == refs.TOOL_ACCESS]
    assert "its tool access is refused: it names both `tools` and `withheld`" in (
        access[0].diagnosis
    )
    outcome = refs.outcome(kit_target)
    assert any(
        f.severity.value == "error" and "does not parse" in f.message for f in outcome.findings
    )


@pytest.mark.parametrize("module", ["tool_access.py", "definition_source.py"])
def test_a_manifest_that_does_not_parse_leaves_an_unreachable_module_reported(
    kit_target: Path, module: str
) -> None:
    """Telling which side is behind reads the manifest's version, which one that does not
    parse records none of."""
    _unparsed_manifest(kit_target)
    (kit_target / ".pkit" / "agents" / module).unlink()

    found = refs.validate_corpus(kit_target)

    assert [i.kind for i in found if i.location == ".pkit/manifest.yaml"] == [
        refs.UNPARSED_MANIFEST
    ]
    unreachable = [i for i in found if i.location == f".pkit/agents/{module}"]
    assert len(unreachable) == 1
    assert "the project's backbone (not recorded)" in unreachable[0].diagnosis


def _make_storyboarded_agent(
    root: Path, name: str, sb_filename: str = "storyboard.md"
) -> tuple[Path, Path]:
    """Stamp a folder-form agent with a properly-declared storyboard sibling."""
    folder = root / ".pkit" / "agents" / "project" / name
    folder.mkdir(parents=True, exist_ok=True)
    agent_file = folder / f"{name}.md"
    sb_path_rel = f".pkit/agents/project/{name}/{sb_filename}"
    agent_file.write_text(
        f"---\nname: {name}\ndescription: t\ntools: [Read]\nstoryboards:\n  - {sb_path_rel}\n---\n"
        f"# A\nLoad `{sb_path_rel}` at session start.\n",
        encoding="utf-8",
    )
    sb_file = folder / sb_filename
    sb_file.write_text(
        f"---\nconsumers:\n  - kind: agent\n    name: {name}\n    namespace: project\n---\n\n"
        "# Storyboard\n",
        encoding="utf-8",
    )
    return agent_file, sb_file


def test_validate_storyboard_missing_consumers_frontmatter(kit_target: Path) -> None:
    """A storyboard file without `consumers:` frontmatter is flagged."""
    _agent_file, sb_file = _make_storyboarded_agent(kit_target, "a")
    sb_file.write_text("# Storyboard\n\nNo frontmatter.\n", encoding="utf-8")

    issues = refs.validate_corpus(kit_target)
    assert any("missing a non-empty `consumers:`" in i.diagnosis for i in issues)


def test_validate_storyboard_consumer_back_reference(kit_target: Path) -> None:
    """If a storyboard declares an agent consumer, that agent must declare this storyboard back."""
    agent_file, _sb_file = _make_storyboarded_agent(kit_target, "a")
    # Strip the storyboards: declaration from the agent — now back-reference fails.
    agent_file.write_text(
        "---\nname: a\ndescription: t\ntools: [Read]\n---\n# A\n",
        encoding="utf-8",
    )

    issues = refs.validate_corpus(kit_target)
    assert any(
        "consumer agent project/a" in i.diagnosis and "does not include this path" in i.diagnosis
        for i in issues
    )


def test_validate_storyboard_consumer_must_exist(kit_target: Path) -> None:
    """If a storyboard names a consumer that doesn't exist, the validator flags it."""
    folder = kit_target / ".pkit" / "agents" / "project" / "orphan-folder"
    folder.mkdir(parents=True)
    sb_file = folder / "storyboard.md"
    sb_file.write_text(
        "---\nconsumers:\n  - kind: agent\n    name: nonexistent\n    namespace: project\n---\n\n"
        "# Orphan\n",
        encoding="utf-8",
    )

    issues = refs.validate_corpus(kit_target)
    assert any("no such agent exists" in i.diagnosis for i in issues)


def test_validate_storyboard_unsupported_kind(kit_target: Path) -> None:
    """A consumer of an unsupported kind (e.g. `cli`) is flagged until kinds are added."""
    folder = kit_target / ".pkit" / "agents" / "project" / "future-cli"
    folder.mkdir(parents=True)
    sb_file = folder / "storyboard.md"
    sb_file.write_text(
        "---\nconsumers:\n  - kind: cli\n    name: pkit-upgrade\n    namespace: core\n---\n\n"
        "# Future\n",
        encoding="utf-8",
    )

    issues = refs.validate_corpus(kit_target)
    assert any("only `agent` is supported" in i.diagnosis for i in issues)


def test_validate_storyboard_orphan_file_flagged(kit_target: Path) -> None:
    """A storyboard file in an agent folder that no agent declares is flagged as orphan."""
    folder = kit_target / ".pkit" / "agents" / "project" / "a"
    folder.mkdir(parents=True)
    (folder / "a.md").write_text("---\nname: a\ndescription: t\n---\n# A\n", encoding="utf-8")
    # Drop a storyboard alongside that the agent doesn't declare.
    orphan = folder / "orphan.storyboard.md"
    orphan.write_text(
        "---\nconsumers:\n  - kind: agent\n    name: a\n    namespace: project\n---\n# Orphan\n",
        encoding="utf-8",
    )

    issues = refs.validate_corpus(kit_target)
    assert any("orphan" in i.diagnosis.lower() for i in issues)


def test_validate_storyboard_quiet_on_clean_two_sided_pair(kit_target: Path) -> None:
    """A properly-declared two-sided pair produces no storyboard-related findings."""
    _make_storyboarded_agent(kit_target, "clean-agent")
    issues = refs.validate_corpus(kit_target)
    assert all("storyboard" not in i.diagnosis.lower() for i in issues), (
        f"unexpected storyboard findings on clean pair: {issues}"
    )


def test_validate_storyboards_quiet_when_no_storyboards_declared(kit_target: Path) -> None:
    """Agents without `storyboards:` get no storyboard-related findings."""
    _write_agent(kit_target, "project", "judgement-agent", "---\nname: judgement-agent\n---\n# A\n")
    issues = refs.validate_corpus(kit_target)
    assert all("storyboard" not in i.diagnosis.lower() for i in issues), (
        f"unexpected storyboard findings on storyboardless agent: {issues}"
    )


# --- capability storyboards (#1101) ---------------------------------


#: The storyboard `_make_capability_storyboarded_agent` writes, project-root-relative.
_CAP_STORYBOARD = ".pkit/capabilities/cap/agents/cap-agent/storyboard.md"


def _make_capability_storyboarded_agent(
    root: Path, *, declared: str = "storyboard.md", consumer_ns: str = "cap"
) -> tuple[Path, Path]:
    """Capability `cap`'s agent `cap-agent`, folder form, with a sibling storyboard.

    The agent declares the storyboard as `declared` (the bare sibling by default)
    and cites it; the storyboard names the agent with `consumer_ns` (the
    capability's name by default).
    """
    folder = root / ".pkit" / "capabilities" / "cap" / "agents" / "cap-agent"
    folder.mkdir(parents=True)
    agent_file = folder / "cap-agent.md"
    agent_file.write_text(
        f"---\nname: cap-agent\ndescription: t\ntools: [Read]\nstoryboards:\n  - {declared}\n"
        f"---\n# A\nLoad `{declared}` at session start.\n",
        encoding="utf-8",
    )
    sb_file = folder / "storyboard.md"
    sb_file.write_text(
        f"---\nconsumers:\n  - kind: agent\n    name: cap-agent\n    namespace: {consumer_ns}\n"
        f"---\n\n# Storyboard\n",
        encoding="utf-8",
    )
    return agent_file, sb_file


def _storyboard_findings(root: Path, location_prefix: str) -> list[str]:
    return [
        i.diagnosis
        for i in refs.validate_corpus(root)
        if i.location.startswith(location_prefix) and "storyboard" in i.diagnosis.lower()
    ]


def test_capability_storyboard_quiet_on_clean_pair(kit_target: Path) -> None:
    """A capability agent declaring its sibling storyboard, named back by capability."""
    _make_capability_storyboarded_agent(kit_target)
    assert _storyboard_findings(kit_target, ".pkit/capabilities/cap") == []


def test_capability_storyboard_root_relative_form_names_the_same_file(kit_target: Path) -> None:
    """The project-root-relative form satisfies the link-back as the sibling form does."""
    _make_capability_storyboarded_agent(kit_target, declared=_CAP_STORYBOARD)
    assert _storyboard_findings(kit_target, ".pkit/capabilities/cap") == []


def test_capability_storyboard_broken_link_back_is_flagged(kit_target: Path) -> None:
    """The storyboard names the agent, but the agent does not declare the storyboard."""
    agent_file, _ = _make_capability_storyboarded_agent(kit_target)
    agent_file.write_text(
        "---\nname: cap-agent\ndescription: t\ntools: [Read]\n---\n# A\n", encoding="utf-8"
    )

    findings = _storyboard_findings(kit_target, _CAP_STORYBOARD)
    assert any(
        "consumer agent cap/cap-agent" in f and "does not include this path" in f for f in findings
    ), findings
    assert any("no agent declares it" in f for f in findings), findings


def test_capability_storyboard_naming_a_missing_agent_is_flagged(kit_target: Path) -> None:
    """A capability agent is named by its capability; `core` names no such agent."""
    _make_capability_storyboarded_agent(kit_target, consumer_ns="core")

    findings = _storyboard_findings(kit_target, _CAP_STORYBOARD)
    expected = "consumer agent core/cap-agent but no such agent exists"
    assert any(expected in f for f in findings), findings


def test_capability_storyboard_without_consumers_is_flagged(kit_target: Path) -> None:
    _, sb_file = _make_capability_storyboarded_agent(kit_target)
    sb_file.write_text("# Storyboard\n\nNo front matter.\n", encoding="utf-8")

    findings = _storyboard_findings(kit_target, _CAP_STORYBOARD)
    assert any("missing a non-empty `consumers:`" in f for f in findings), findings


# --- rot detection --------------------------------------------------


def test_rot_flags_superseded_record_reference(kit_target: Path) -> None:
    """Citing a record whose status is `superseded` is rotten."""
    super_path = _write_decision(kit_target, "core", "COR", "010", "old-thing")
    super_path.write_text(
        "---\nid: COR-010\ntitle: t\nstatus: superseded\ndate: 2026-01-01\nauthor: a\n---\n",
        encoding="utf-8",
    )
    body = """---
name: skill-a
description: t
reads:
  records: [COR-010]
---
# A
Per COR-010 this matters.
"""
    _write_skill(kit_target, "core", "skill-a", body)
    artifacts = refs.load_artifacts(kit_target)
    issues = refs.find_rot(kit_target, artifacts)
    assert any("superseded" in i.diagnosis and "COR-010" in i.diagnosis for i in issues)


def test_rot_flags_dropped_scratchpad_reference(kit_target: Path) -> None:
    dropped = kit_target / ".pkit" / "scratchpad" / "dropped"
    dropped.mkdir(parents=True)
    (dropped / "2026-05-01-old-idea.md").write_text(
        "---\nretired: 2026-05-10\n---\n# old\n", encoding="utf-8"
    )
    body = """---
name: skill-a
description: t
reads:
  paths: [.pkit/scratchpad/dropped/2026-05-01-old-idea.md]
---
# A
Cites `.pkit/scratchpad/dropped/2026-05-01-old-idea.md`.
"""
    _write_skill(kit_target, "core", "skill-a", body)
    artifacts = refs.load_artifacts(kit_target)
    issues = refs.find_rot(kit_target, artifacts)
    assert any("dropped scratchpad" in i.diagnosis for i in issues)


def test_rot_flags_missing_path(kit_target: Path) -> None:
    body = """---
name: skill-a
description: t
reads:
  paths: [.pkit/does-not-exist.md]
---
# A
Cites `.pkit/does-not-exist.md`.
"""
    _write_skill(kit_target, "core", "skill-a", body)
    artifacts = refs.load_artifacts(kit_target)
    issues = refs.find_rot(kit_target, artifacts)
    assert any("missing path" in i.diagnosis and "does-not-exist" in i.diagnosis for i in issues)


def _record(path: Path, record_id: str, status: str, body: str = "") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        f"---\nid: {record_id}\ntitle: t\nstatus: {status}\ndate: 2026-01-01\nauthor: a\n---\n\n"
        + body,
        encoding="utf-8",
    )
    return path


def _cap_record(root: Path, cap: str, num: str, slug: str, status: str, body: str = "") -> Path:
    path = root / ".pkit" / "capabilities" / cap / "decisions" / f"DEC-{num}-{slug}.md"
    return _record(path, f"DEC-{num}", status, body)


def _resting(kit_target: Path) -> list[refs.Issue]:
    return [i for i in refs.find_rot(kit_target, []) if "proposed record" in i.diagnosis]


def test_status_index_holds_capability_decisions(kit_target: Path) -> None:
    """A capability's decision is indexed by its capability and its number."""
    _cap_record(kit_target, "cap-a", "001", "lanes", "proposed")
    _write_decision(kit_target, "core", "COR", "001", "thing")
    index = refs._index_decision_statuses(kit_target)
    assert index["cap-a:DEC-001"] == "proposed"
    assert index["COR-001"] == "accepted"
    assert "DEC-001" not in index


def test_rot_flags_accepted_record_citing_proposed_one_bare_in_its_capability(
    kit_target: Path,
) -> None:
    """A bare `DEC-NNN` inside a capability's record cites that capability's decision."""
    _cap_record(kit_target, "cap-a", "001", "lanes", "proposed")
    _cap_record(
        kit_target, "cap-a", "002", "instances", "accepted", "Per DEC-001.\n\nAgain DEC-001.\n"
    )
    issues = _resting(kit_target)
    assert len(issues) == 1, issues
    assert issues[0].location == ".pkit/capabilities/cap-a/decisions/DEC-002-instances.md"
    assert "'cap-a:DEC-001'" in issues[0].diagnosis
    assert "lines 9, 11" in issues[0].diagnosis


def test_rot_flags_accepted_record_citing_proposed_one_qualified(kit_target: Path) -> None:
    """`[<capability>:DEC-NNN-slug]` cites that capability's decision from any record."""
    _cap_record(kit_target, "cap-a", "001", "lanes", "proposed")
    _record(
        kit_target / ".pkit" / "decisions" / "core" / "COR-001-thing.md",
        "COR-001",
        "accepted",
        "Builds on [cap-a:DEC-001-lanes].\n",
    )
    issues = _resting(kit_target)
    assert [i.location for i in issues] == [".pkit/decisions/core/COR-001-thing.md"]
    assert "'cap-a:DEC-001'" in issues[0].diagnosis
    assert "line 9" in issues[0].diagnosis


def test_rot_flags_accepted_record_citing_proposed_record_of_another_namespace(
    kit_target: Path,
) -> None:
    _record(kit_target / ".pkit" / "decisions" / "project" / "PRJ-001-x.md", "PRJ-001", "proposed")
    _cap_record(kit_target, "cap-a", "001", "lanes", "accepted", "Rests on PRJ-001.\n")
    issues = _resting(kit_target)
    assert [i.location for i in issues] == [".pkit/capabilities/cap-a/decisions/DEC-001-lanes.md"]
    assert "'PRJ-001'" in issues[0].diagnosis


def test_rot_reads_no_project_record_in_a_record_the_project_receives(
    make_adopter_repo: MakeAdopterRepo,
) -> None:
    """A core record an adopter receives is authored in the methodology's source, so a
    `PRJ-` or `ADR-` id it cites names a record of the source: COR-021 cites the PRJ-001
    that names the CLI, and COR-037 cites ADR-022. The adopter's own proposed PRJ-001
    and ADR-022 are no grounds of theirs, while its own accepted record citing them
    still rests on proposals (#2484)."""
    root = make_adopter_repo().root
    core = root / ".pkit" / "decisions" / "core"
    received = {
        ".pkit/decisions/core/" + path.name: key
        for pattern, key in (("COR-021-*.md", "PRJ-001"), ("COR-037-*.md", "ADR-022"))
        for path in core.glob(pattern)
    }
    for rel, key in received.items():
        assert key in refs.record_citations((root / rel).read_text(encoding="utf-8"), None)
    assert len(received) == 2

    (root / ".pkit" / "agents" / "project" / "overlay.yaml").write_text(
        "adr-records:\n  - docs/architecture/decisions/\n", encoding="utf-8"
    )
    adrs = root / "docs" / "architecture" / "decisions"
    _record(adrs / "ADR-022-own.md", "ADR-022", "proposed")
    project = root / ".pkit" / "decisions" / "project"
    _record(project / "PRJ-001-own.md", "PRJ-001", "proposed")
    _record(project / "PRJ-002-on-own.md", "PRJ-002", "accepted", "Per PRJ-001 and ADR-022.\n")

    issues = _resting(root)
    assert [i for i in issues if i.location in received] == []
    own = [i.diagnosis for i in issues if i.location == ".pkit/decisions/project/PRJ-002-on-own.md"]
    assert len(own) == 2
    assert "'ADR-022'" in own[0]
    assert "'PRJ-001'" in own[1]


def test_rot_reads_a_core_records_project_citation_in_the_methodologys_source(
    kit_target: Path,
) -> None:
    """In the methodology's source the core records are authored, so a `PRJ-` id one
    cites names the project's own record, and a proposed one is listed."""
    for marker in ("src/project_kit/__init__.py", ".pkit/lifecycle/ownership.py"):
        (kit_target / marker).parent.mkdir(parents=True, exist_ok=True)
        (kit_target / marker).write_bytes((REPO / marker).read_bytes())
    project = kit_target / ".pkit" / "decisions" / "project"
    _record(project / "PRJ-001-cli.md", "PRJ-001", "proposed")
    core = kit_target / ".pkit" / "decisions" / "core"
    _record(core / "COR-021-dispatch.md", "COR-021", "accepted", "Named per PRJ-001.\n")

    issues = _resting(kit_target)
    assert [i.location for i in issues] == [".pkit/decisions/core/COR-021-dispatch.md"]
    assert "'PRJ-001'" in issues[0].diagnosis


def test_rot_reads_only_accepted_records_and_proposed_grounds(kit_target: Path) -> None:
    """A proposed record may cite a proposed one; an accepted one citing accepted is clean."""
    _cap_record(kit_target, "cap-a", "001", "lanes", "proposed")
    _cap_record(kit_target, "cap-a", "002", "draft", "proposed", "Per DEC-001.\n")
    _cap_record(kit_target, "cap-a", "003", "base", "accepted")
    _cap_record(kit_target, "cap-a", "004", "on-base", "accepted", "Per DEC-003 and DEC-004.\n")
    _cap_record(kit_target, "cap-a", "005", "old", "superseded", "Per DEC-001.\n")
    assert _resting(kit_target) == []


_SCOPE = "### 1. Scope\n\nAll of it.\n"

#: Each way a new record, PRJ-002, changes the accepted PRJ-001: PRJ-001's status and body
#: once the edit is made, citing PRJ-002.
_EDITS_TO_THE_OLD_RECORD = {
    "refines": ("accepted", "### 1. Scope\n\nAll of it (refinement per PRJ-002).\n"),
    "overturns in part": ("accepted", f"*Partially superseded by PRJ-002.*\n\n{_SCOPE}"),
    "replaces whole": ("superseded", f"*Superseded by PRJ-002.*\n\n{_SCOPE}"),
}


@pytest.mark.parametrize("how", list(_EDITS_TO_THE_OLD_RECORD))
def test_rot_finds_nothing_where_a_new_record_is_accepted_before_its_edits(
    kit_target: Path, how: str
) -> None:
    """A new record is accepted in its change, and its edits to the accepted record it
    refines, overturns in part or replaces whole follow there, citing it (the decisions
    README, "The acceptance gate"). The report finds nothing at any of those steps."""
    project = kit_target / ".pkit" / "decisions" / "project"
    old, new = project / "PRJ-001-base.md", project / "PRJ-002-new.md"
    _record(old, "PRJ-001", "accepted", _SCOPE)
    _record(new, "PRJ-002", "proposed", "### 1. Narrower\n\nChanges PRJ-001.\n")
    assert _resting(kit_target) == []

    _record(new, "PRJ-002", "accepted", "### 1. Narrower\n\nChanges PRJ-001.\n")
    assert _resting(kit_target) == []

    status, edited = _EDITS_TO_THE_OLD_RECORD[how]
    _record(old, "PRJ-001", status, edited)
    assert _resting(kit_target) == []
    result = CliRunner().invoke(main, ["refs", "rot"])
    assert result.exit_code == 0, result.output
    assert "no rotten references found." in result.output


@pytest.mark.parametrize("how", ["refines", "overturns in part"])
def test_rot_lists_an_edit_made_before_its_new_record_is_accepted(
    kit_target: Path, how: str
) -> None:
    """An edit that cites a new record still proposed rests on a proposal, against the
    acceptance gate: the report lists the edited record, which stays accepted."""
    project = kit_target / ".pkit" / "decisions" / "project"
    _record(project / "PRJ-002-new.md", "PRJ-002", "proposed", "### 1. Narrower\n\nPart.\n")
    status, edited = _EDITS_TO_THE_OLD_RECORD[how]
    _record(project / "PRJ-001-base.md", "PRJ-001", status, edited)

    issues = _resting(kit_target)
    assert [i.location for i in issues] == [".pkit/decisions/project/PRJ-001-base.md"]
    assert "'PRJ-002'" in issues[0].diagnosis


def test_rot_attributes_a_citation_to_the_capability_it_names(kit_target: Path) -> None:
    """A qualified citation, or a bare id after another capability's name, is not the
    citing record's own capability's decision."""
    _cap_record(kit_target, "cap-a", "001", "lanes", "proposed")
    _cap_record(kit_target, "cap-b", "001", "base", "accepted")
    _cap_record(
        kit_target,
        "cap-a",
        "002",
        "on-b",
        "accepted",
        "Per [cap-b:DEC-001-base], and cap-b DEC-001 point 1.\n",
    )
    assert _resting(kit_target) == []


def test_rot_skips_citations_in_code_blocks_and_comments(kit_target: Path) -> None:
    _cap_record(kit_target, "cap-a", "001", "lanes", "proposed")
    _cap_record(
        kit_target,
        "cap-a",
        "002",
        "quoted",
        "accepted",
        "```\nDEC-001\n```\n\n<!-- DEC-001 -->\n\n~~DEC-001~~\n",
    )
    assert _resting(kit_target) == []


def test_rot_flags_artifact_citing_superseded_capability_decision(kit_target: Path) -> None:
    """The superseded check reads capability citations too, now that they are indexed."""
    _cap_record(kit_target, "cap-a", "001", "lanes", "superseded")
    body = "---\nname: skill-a\ndescription: t\n---\n# A\nPer [cap-a:DEC-001-lanes].\n"
    _write_skill(kit_target, "core", "skill-a", body)
    issues = refs.find_rot(kit_target, refs.load_artifacts(kit_target))
    assert any("superseded" in i.diagnosis and "cap-a:DEC-001" in i.diagnosis for i in issues), (
        issues
    )


def test_cli_refs_rot_reports_a_proposed_ground_and_exits_zero(kit_target: Path) -> None:
    _cap_record(kit_target, "cap-a", "001", "lanes", "proposed")
    _cap_record(kit_target, "cap-a", "002", "instances", "accepted", "Per DEC-001.\n")
    result = CliRunner().invoke(main, ["refs", "rot"])
    assert result.exit_code == 0, result.output
    assert "DEC-002-instances.md" in result.output
    assert "cites proposed record 'cap-a:DEC-001'" in result.output


def test_rot_clean_corpus_returns_no_issues(kit_target: Path) -> None:
    """Accepted records + existing files + no superseded refs = no rot."""
    _write_decision(kit_target, "core", "COR", "001", "thing")
    body = """---
name: skill-a
description: t
reads:
  records: [COR-001]
---
# A
Per COR-001 it works.
"""
    _write_skill(kit_target, "core", "skill-a", body)
    artifacts = refs.load_artifacts(kit_target)
    issues = refs.find_rot(kit_target, artifacts)
    assert issues == []


def _missing(kit_target: Path) -> list[str]:
    """The paths `find_rot` reports missing, as cited."""
    found = refs.find_rot(kit_target, refs.load_artifacts(kit_target))
    return sorted(i.diagnosis.split("'")[1] for i in found if "missing path" in i.diagnosis)


def test_rot_reads_a_link_from_the_folder_of_the_file_that_holds_it(kit_target: Path) -> None:
    """A relative link that resolves from its file's folder is no rot, its section
    included; one that does not is, though the project's root holds the path (#2465)."""
    _write_decision(kit_target, "core", "COR", "001", "thing")
    body = (
        "---\nname: skill-a\ndescription: t\nreads:\n  records: [COR-001]\n---\n# A\n"
        "Per [COR-001](../../decisions/core/COR-001-thing.md), "
        "[its section](../../decisions/core/COR-001-thing.md#1-scope), "
        "[a lost one](../decisions/core/COR-001-thing.md) "
        "and [one from the root](.pkit/decisions/core/COR-001-thing.md).\n"
    )
    _write_skill(kit_target, "core", "skill-a", body)
    assert _missing(kit_target) == [
        "../decisions/core/COR-001-thing.md",
        ".pkit/decisions/core/COR-001-thing.md",
    ]


def test_rot_reads_a_path_in_backticks_from_the_project_root(kit_target: Path) -> None:
    """A project-rooted path in backticks is read from the root, never from the file's
    folder; a path that opens with `./` is read from the file's folder."""
    _write_decision(kit_target, "core", "COR", "001", "thing")
    (kit_target / ".pkit" / "skills" / "core" / "beside.md").write_text("x", encoding="utf-8")
    body = (
        "---\nname: skill-a\ndescription: t\n---\n# A\n"
        "Read `.pkit/decisions/core/COR-001-thing.md`, `./beside.md`, "
        "`decisions/core/COR-001-thing.md` and `./decisions/core/COR-001-thing.md`.\n"
    )
    _write_skill(kit_target, "core", "skill-a", body)
    assert _missing(kit_target) == [
        "./decisions/core/COR-001-thing.md",
        "decisions/core/COR-001-thing.md",
    ]


def test_rot_reads_a_capabilitys_paths_inside_its_own_folder(kit_target: Path) -> None:
    """A capability's skill names its scripts from the capability's root and its
    sub-procedures beside it, as the reference graph reads them; a `.pkit/` path is
    read from the project root only."""
    skill = _write_capability_skill(
        kit_target,
        "mycap",
        "s",
        "---\nname: s\ndescription: t\n---\n# S\n"
        "Run `scripts/do-thing.py`, follow [the walk](walk.md#2-step) and `project/gone.yaml`, "
        "read `.pkit/capabilities/mycap/scripts/do-thing.py` and `.pkit/scripts/do-thing.py`.\n",
    )
    (skill.parent / "walk.md").write_text(
        "Then [the script](../../scripts/do-thing.py).\n", encoding="utf-8"
    )
    scripts = kit_target / ".pkit" / "capabilities" / "mycap" / "scripts"
    scripts.mkdir()
    (scripts / "do-thing.py").write_text("", encoding="utf-8")
    assert _missing(kit_target) == [".pkit/scripts/do-thing.py", "project/gone.yaml"]


def test_rot_reads_a_link_to_a_dropped_scratchpad_note_from_its_folder(kit_target: Path) -> None:
    dropped = kit_target / ".pkit" / "scratchpad" / "dropped"
    dropped.mkdir(parents=True)
    (dropped / "2026-05-01-old-idea.md").write_text("# old\n", encoding="utf-8")
    body = (
        "---\nname: skill-a\ndescription: t\n---\n# A\n"
        "See [the note](../../scratchpad/active/2026-05-01-old-idea.md).\n"
    )
    _write_skill(kit_target, "core", "skill-a", body)
    issues = refs.find_rot(kit_target, refs.load_artifacts(kit_target))
    assert [i.diagnosis for i in issues] == [
        "references dropped scratchpad note '../../scratchpad/active/2026-05-01-old-idea.md'."
    ]


# Slow, some five seconds: a real `pkit init`, the adapter's primitives included,
# since they write files the shipped agents read, such as `CLAUDE.md`, which the
# adopter fixture's stubbed install leaves out.
def test_rot_finds_nothing_in_a_fresh_project(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A project `pkit init` just made reports no rotten reference (#2465)."""
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(main, ["init", "--root", str(tmp_path)])
    assert result.exit_code == 0, result.output
    assert refs.find_rot(tmp_path, refs.load_artifacts(tmp_path)) == []


# --- rename ---------------------------------------------------------


def test_rename_updates_frontmatter_record(kit_target: Path) -> None:
    body = """---
name: skill-a
description: t
reads:
  records: [COR-001]
gates: [COR-001]
---
# A
Per COR-001 yes.
"""
    skill = _write_skill(kit_target, "core", "skill-a", body)
    modified = refs.rename_reference(kit_target, "COR-001", "COR-099")
    assert skill in modified
    new_text = skill.read_text()
    assert "COR-099" in new_text
    assert "COR-001" not in new_text


def test_rename_updates_body_record(kit_target: Path) -> None:
    body = """---
name: skill-a
description: t
---
# A
Bare body mention of COR-005 here.
"""
    skill = _write_skill(kit_target, "core", "skill-a", body)
    refs.rename_reference(kit_target, "COR-005", "COR-099")
    new_text = skill.read_text()
    assert "COR-099" in new_text
    assert "COR-005" not in new_text


def test_rename_updates_path_in_backticks_and_links(kit_target: Path) -> None:
    body = """---
name: skill-a
description: t
reads:
  paths: [.pkit/old.md]
---
# A
See `.pkit/old.md` and also [the doc](.pkit/old.md).
"""
    skill = _write_skill(kit_target, "core", "skill-a", body)
    refs.rename_reference(kit_target, ".pkit/old.md", ".pkit/new.md")
    new_text = skill.read_text()
    assert ".pkit/new.md" in new_text
    assert ".pkit/old.md" not in new_text


def test_rename_updates_hook_token(kit_target: Path) -> None:
    body = """---
name: agent-a
description: t
needs: [workflow.old-name]
---
# A
Calls workflow.old-name now.
"""
    agent = _write_agent(kit_target, "project", "agent-a", body)
    refs.rename_reference(kit_target, "workflow.old-name", "workflow.new-name")
    new_text = agent.read_text()
    assert "workflow.new-name" in new_text
    assert "workflow.old-name" not in new_text


def test_rename_dry_run_writes_nothing(kit_target: Path) -> None:
    body = """---
name: skill-a
description: t
reads:
  records: [COR-001]
---
# A
Per COR-001.
"""
    skill = _write_skill(kit_target, "core", "skill-a", body)
    before = skill.read_text()
    modified = refs.rename_reference(kit_target, "COR-001", "COR-099", dry_run=True)
    assert skill in modified  # reported as would-modify
    assert skill.read_text() == before  # but file unchanged


def test_rename_noop_returns_empty(kit_target: Path) -> None:
    """Renaming a value that doesn't appear anywhere returns no modifications."""
    body = "---\nname: skill-a\ndescription: t\n---\n# A\n"
    _write_skill(kit_target, "core", "skill-a", body)
    modified = refs.rename_reference(kit_target, "COR-999", "COR-998")
    assert modified == []


# --- graph emission -------------------------------------------------


def test_emit_graph_dot_includes_nodes_and_edges(kit_target: Path) -> None:
    _write_decision(kit_target, "core", "COR", "001", "thing")
    body = """---
name: skill-a
description: t
reads:
  records: [COR-001]
---
# A
Per COR-001.
"""
    _write_skill(kit_target, "core", "skill-a", body)
    artifacts = refs.load_artifacts(kit_target)
    dot = refs.emit_graph_dot(artifacts)
    assert dot.startswith("digraph refs")
    assert "skill-a" in dot
    assert "COR-001" in dot
    assert "reads.records" in dot


def test_emit_graph_ascii_uses_tree_style_layout(kit_target: Path) -> None:
    """The ASCII format renders each artifact as a tree with box-drawing characters."""
    _write_decision(kit_target, "core", "COR", "001", "thing")
    body = """---
name: skill-a
description: test
gates: [COR-001]
reads:
  records: [COR-001]
---
# A
Per COR-001 this matters.
"""
    _write_skill(kit_target, "core", "skill-a", body)
    artifacts = refs.load_artifacts(kit_target)
    ascii_out = refs.emit_graph_ascii(artifacts)
    # Header line for the artifact
    assert "skill core/skill-a" in ascii_out
    # Tree branch characters
    assert "├──" in ascii_out or "└──" in ascii_out
    # Branch labels match bucket names from outgoing_refs
    assert "reads.records" in ascii_out
    assert "gates" in ascii_out
    # The actual ref values appear as tree leaves
    assert "COR-001" in ascii_out


def test_emit_graph_ascii_separates_artifacts_with_blank_line(kit_target: Path) -> None:
    """Multiple artifacts are separated by a blank line so trees are visually distinct."""
    body_a = "---\nname: a\ndescription: t\ngates: [COR-001]\n---\n# A\nPer COR-001.\n"
    body_b = "---\nname: b\ndescription: t\ngates: [COR-002]\n---\n# B\nPer COR-002.\n"
    _write_decision(kit_target, "core", "COR", "001", "thing")
    _write_decision(kit_target, "core", "COR", "002", "other")
    _write_skill(kit_target, "core", "a", body_a)
    _write_skill(kit_target, "core", "b", body_b)
    artifacts = refs.load_artifacts(kit_target)
    ascii_out = refs.emit_graph_ascii(artifacts)
    # Two artifact headers, separated by exactly one blank line
    assert "skill core/a" in ascii_out
    assert "skill core/b" in ascii_out
    assert "\n\nskill core/b" in ascii_out


def test_cli_refs_graph_ascii_format(kit_target: Path) -> None:
    """`pkit refs graph --format ascii` returns the tree-style output."""
    body = "---\nname: skill-a\ndescription: t\ngates: [COR-001]\n---\n# A\nPer COR-001.\n"
    _write_decision(kit_target, "core", "COR", "001", "thing")
    _write_skill(kit_target, "core", "skill-a", body)
    runner = CliRunner()
    result = runner.invoke(main, ["refs", "graph", "--format", "ascii"])
    assert result.exit_code == 0
    assert "skill core/skill-a" in result.output
    assert "├──" in result.output or "└──" in result.output


def test_cli_refs_graph_defaults_to_ascii(kit_target: Path) -> None:
    """No `--format` flag uses the ascii tree-style output (the new default)."""
    body = "---\nname: skill-a\ndescription: t\ngates: [COR-001]\n---\n# A\nPer COR-001.\n"
    _write_decision(kit_target, "core", "COR", "001", "thing")
    _write_skill(kit_target, "core", "skill-a", body)
    runner = CliRunner()
    result = runner.invoke(main, ["refs", "graph"])
    assert result.exit_code == 0
    # Box-drawing characters confirm ascii (tree) format, not text (plain) or dot.
    assert "├──" in result.output or "└──" in result.output
    assert "digraph" not in result.output


def test_emit_graph_text_lists_artifacts_and_refs(kit_target: Path) -> None:
    body = """---
name: skill-a
description: t
gates: [COR-001]
---
# A
Per COR-001 yes.
"""
    _write_skill(kit_target, "core", "skill-a", body)
    artifacts = refs.load_artifacts(kit_target)
    text = refs.emit_graph_text(artifacts)
    assert "skill core/skill-a" in text
    assert "gates:" in text
    assert "COR-001" in text


# --- owns resolution + exactly-one-owner (#699) ----------------------
#
# `owns:` entries may be `<category>` placeholders the adopter overlay
# populates; per COR-013 rule 5 the check operates on the *resolved* paths.
# Overlap is path-prefix containment across two distinct agents; nesting inside
# one agent's own set is benign; empty and undefined categories are clean.


def _write_overlay(root: Path, text: str) -> Path:
    target = root / ".pkit" / "agents" / "project" / "overlay.yaml"
    target.write_text(text, encoding="utf-8")
    return target


def _write_owning_agent(root: Path, name: str, owns: list[str], *, namespace: str = "core") -> Path:
    entries = "\n".join(f"  - {entry}" for entry in owns)
    body = f"""---
name: {name}
description: t
owns:
{entries}
---
# {name}
Write authority is whatever its frontmatter declares.
"""
    return _write_agent(root, namespace, name, body)


def _ownership_diagnoses(root: Path) -> list[str]:
    return [i.diagnosis for i in refs.validate_corpus(root) if "ownership conflict" in i.diagnosis]


def test_owns_placeholder_resolves_through_overlay_and_flags_containment(
    kit_target: Path,
) -> None:
    """A `<category>` owns entry is checked against the paths it resolves to."""
    _write_overlay(kit_target, "code-paths:\n  - src/app/\n")
    _write_owning_agent(kit_target, "alpha", ["<code-paths>"])
    _write_owning_agent(kit_target, "beta", ["src/app/module/"])

    diagnoses = _ownership_diagnoses(kit_target)
    assert len(diagnoses) == 1, diagnoses
    assert "'alpha'" in diagnoses[0] and "'beta'" in diagnoses[0]
    assert "'src/app'" in diagnoses[0] and "'src/app/module'" in diagnoses[0]
    # The resolved path's provenance is named, and no winner is picked.
    assert "via overlay category <code-paths>" in diagnoses[0]
    assert "never picks a winner" in diagnoses[0]


def test_owns_conflict_is_located_at_an_owning_agent_file(kit_target: Path) -> None:
    _write_overlay(kit_target, "code-paths:\n  - src/app/\n")
    _write_owning_agent(kit_target, "alpha", ["<code-paths>"])
    _write_owning_agent(kit_target, "beta", ["src/app/module/"])

    conflicts = [i for i in refs.validate_corpus(kit_target) if "ownership conflict" in i.diagnosis]
    assert conflicts[0].location == ".pkit/agents/core/alpha.md"


def test_owns_per_agent_override_replaces_the_default(kit_target: Path) -> None:
    """Two agents on one category do NOT overlap once an override moves one away."""
    _write_overlay(
        kit_target,
        "code-paths:\n  - src/app/\noverrides:\n  beta:\n    code-paths:\n      - tests/\n",
    )
    _write_owning_agent(kit_target, "alpha", ["<code-paths>"])
    _write_owning_agent(kit_target, "beta", ["<code-paths>"])

    assert _ownership_diagnoses(kit_target) == []


def test_owns_per_agent_override_value_is_what_participates(kit_target: Path) -> None:
    """The override's own paths — not the default's — enter the overlap check."""
    _write_overlay(
        kit_target,
        "code-paths:\n  - src/app/\noverrides:\n  beta:\n    code-paths:\n      - tests/\n",
    )
    _write_owning_agent(kit_target, "alpha", ["<code-paths>"])
    _write_owning_agent(kit_target, "beta", ["<code-paths>"])
    _write_owning_agent(kit_target, "gamma", ["tests/unit/"])

    diagnoses = _ownership_diagnoses(kit_target)
    assert len(diagnoses) == 1, diagnoses
    assert "'beta'" in diagnoses[0] and "'gamma'" in diagnoses[0]
    assert "'tests'" in diagnoses[0] and "'tests/unit'" in diagnoses[0]
    assert "src/app" not in diagnoses[0]


def test_owns_category_resolving_to_empty_list_is_clean(kit_target: Path) -> None:
    """A category the adopter has not populated yet must not fail validation."""
    _write_overlay(kit_target, "code-paths: []\n")
    _write_owning_agent(kit_target, "alpha", ["<code-paths>"])
    _write_owning_agent(kit_target, "beta", ["<code-paths>"])

    assert _ownership_diagnoses(kit_target) == []


def test_owns_absent_category_is_clean(kit_target: Path) -> None:
    """An undefined category is already surfaced by the deploy skip; don't double-punish."""
    _write_overlay(kit_target, "other-paths:\n  - docs/\n")
    _write_owning_agent(kit_target, "alpha", ["<code-paths>"])
    _write_owning_agent(kit_target, "beta", ["<code-paths>"])

    assert _ownership_diagnoses(kit_target) == []


def test_owns_bare_category_key_is_clean(kit_target: Path) -> None:
    """A bare `code-paths:` key resolves to nothing — same clean state as absent."""
    _write_overlay(kit_target, "code-paths:\n")
    _write_owning_agent(kit_target, "alpha", ["<code-paths>"])
    _write_owning_agent(kit_target, "beta", ["<code-paths>"])

    assert _ownership_diagnoses(kit_target) == []


def test_owns_nesting_within_one_agent_is_not_flagged(kit_target: Path) -> None:
    """An agent legitimately owns a directory and specific paths inside it."""
    _write_overlay(kit_target, "adr-records:\n  - docs/architecture/decisions/\n")
    _write_owning_agent(kit_target, "alpha", ["docs/architecture/", "<adr-records>"])

    assert _ownership_diagnoses(kit_target) == []


def test_owns_equal_paths_across_agents_are_flagged_once(kit_target: Path) -> None:
    _write_owning_agent(kit_target, "alpha", ["docs/"])
    _write_owning_agent(kit_target, "beta", ["docs"])

    diagnoses = _ownership_diagnoses(kit_target)
    assert len(diagnoses) == 1, diagnoses
    assert "'alpha'" in diagnoses[0] and "'beta'" in diagnoses[0]


def test_owns_disjoint_paths_across_agents_are_clean(kit_target: Path) -> None:
    _write_owning_agent(kit_target, "alpha", ["docs/"])
    _write_owning_agent(kit_target, "beta", ["src/"])

    assert _ownership_diagnoses(kit_target) == []


def test_owns_shadowed_same_name_agent_is_not_a_second_owner(kit_target: Path) -> None:
    """Name-collision precedence deploys one agent per name, so the shadowed
    source is not a second owner of its paths."""
    _write_owning_agent(kit_target, "dup", ["docs/"], namespace="core")
    _write_owning_agent(kit_target, "dup", ["docs/adr/"], namespace="project")

    assert _ownership_diagnoses(kit_target) == []


def test_owns_placeholder_keeps_forward_and_backward_checks_clean(kit_target: Path) -> None:
    """Resolution must not make a correct agent newly fail the citation checks."""
    _write_overlay(kit_target, "code-paths:\n  - src/app/\n")
    _write_owning_agent(kit_target, "alpha", ["<code-paths>"])

    issues = refs.validate_corpus(kit_target)
    assert issues == [], [i.diagnosis for i in issues]


# --- CLI wiring for new subcommands ---------------------------------


def test_cli_refs_rot_clean(kit_target: Path) -> None:
    runner = CliRunner()
    result = runner.invoke(main, ["refs", "rot"])
    assert result.exit_code == 0
    assert "no rotten references" in result.output


def test_cli_refs_rename_modifies_files(kit_target: Path) -> None:
    body = """---
name: skill-a
description: t
reads:
  records: [COR-001]
---
# A
Per COR-001.
"""
    _write_skill(kit_target, "core", "skill-a", body)
    runner = CliRunner()
    result = runner.invoke(main, ["refs", "rename", "COR-001", "COR-099"])
    assert result.exit_code == 0
    assert "modified 1 file" in result.output


def test_cli_refs_rename_dry_run(kit_target: Path) -> None:
    body = (
        "---\nname: skill-a\ndescription: t\nreads:\n  records: [COR-001]\n---\n# A\nPer COR-001.\n"
    )
    skill = _write_skill(kit_target, "core", "skill-a", body)
    before = skill.read_text()
    runner = CliRunner()
    result = runner.invoke(main, ["refs", "rename", "COR-001", "COR-099", "--dry-run"])
    assert result.exit_code == 0
    assert "would modify" in result.output
    assert skill.read_text() == before


@pytest.mark.parametrize("old, new", [("", "COR-099"), ("COR-001", "")])
def test_cli_refs_rename_refuses_an_empty_value(kit_target: Path, old: str, new: str) -> None:
    # The refusal is a message, not a traceback: the module once raised
    # `click.ClickException` without importing click, so this was a NameError.
    result = CliRunner().invoke(main, ["refs", "rename", old, new])
    assert result.exit_code == 1
    assert "both old and new values must be non-empty" in result.output
    assert not isinstance(result.exception, NameError)


def test_cli_refs_graph_dot_format(kit_target: Path) -> None:
    body = "---\nname: skill-a\ndescription: t\n---\n# A\n"
    _write_skill(kit_target, "core", "skill-a", body)
    runner = CliRunner()
    result = runner.invoke(main, ["refs", "graph", "--format", "dot"])
    assert result.exit_code == 0
    assert result.output.startswith("digraph refs") or "digraph refs" in result.output


def test_cli_hooks_who_needs_lists_agents(kit_target: Path) -> None:
    agent_body = """---
name: consumer
description: consumes
needs: [workflow.do-thing]
answers: []
---
# C
Calls workflow.do-thing.
"""
    _write_agent(kit_target, "project", "consumer", agent_body)
    runner = CliRunner()
    result = runner.invoke(main, ["hooks", "who-needs", "workflow.do-thing"])
    assert result.exit_code == 0
    assert "consumer" in result.output


# --- which definition is the agent (ADR-087 point 3) -------------------------------------


def _picked_agent(root: Path, place: str, name: str, *, front_name: str | None = None) -> Path:
    """A definition of *name* at *place*: `core`, `project` or a capability's name."""
    folder = (
        root / ".pkit" / "agents" / place
        if place in ("core", "project")
        else root / ".pkit" / "capabilities" / place / "agents"
    )
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{name}.md"
    path.write_text(
        f"---\nname: {front_name or name}\ndescription: t\n---\n\n# {name}\n", encoding="utf-8"
    )
    return path


def _findings(root: Path, kind: str) -> list[tuple[str, str]]:
    return [(i.location, i.diagnosis) for i in refs.validate_corpus(root) if i.kind == kind]


def test_a_collision_no_choice_settles_is_a_warning(kit_target: Path) -> None:
    register_capabilities(kit_target, "beta", "alpha")
    _picked_agent(kit_target, "alpha", "twin")
    _picked_agent(kit_target, "beta", "twin")

    found = _findings(kit_target, refs.AGENT_CHOICE)

    assert len(found) == 1
    assert found[0][0] == ".pkit/manifest.yaml"
    assert "shipped by capabilities alpha, beta" in found[0][1]
    assert "capability alpha's is, the first by name" in found[0][1]
    assert refs.AGENT_CHOICE in refs.WARNING_KINDS


def test_a_choice_that_decides_nothing_is_a_warning(kit_target: Path) -> None:
    register_capabilities(kit_target, "alpha")
    path = kit_target / ".pkit" / "manifest.yaml"
    path.write_text(path.read_text(encoding="utf-8") + "agent_choices:\n  ghost: alpha\n", "utf-8")
    _picked_agent(kit_target, "alpha", "real")

    found = _findings(kit_target, refs.AGENT_CHOICE)

    assert [diagnosis for _, diagnosis in found] == [
        "the project's choice of capability alpha for agent 'ghost' decides nothing: "
        "capability alpha ships no agent named ghost (COR-017). Record another with "
        "`pkit agents choose`, or remove the entry under `agent_choices`."
    ]


def test_a_winning_place_holding_both_layouts_is_an_error(kit_target: Path) -> None:
    _picked_agent(kit_target, "project", "twice")
    folder = kit_target / ".pkit" / "agents" / "project" / "twice"
    folder.mkdir()
    (folder / "twice.md").write_text("---\nname: twice\ndescription: t\n---\n", "utf-8")

    found = _findings(kit_target, refs.AGENT_DEFINITION)

    assert [location for location, _ in found] == [".pkit/agents/project/twice.md"]
    assert "the project ships two texts of it" in found[0][1]


def test_a_definition_naming_another_agent_is_an_error(kit_target: Path) -> None:
    _picked_agent(kit_target, "core", "named", front_name="other")

    found = _findings(kit_target, refs.AGENT_DEFINITION)

    assert [location for location, _ in found] == [".pkit/agents/core/named.md"]
    assert "its front matter names the agent 'other', not 'named'" in found[0][1]


def test_a_name_the_picker_cannot_tell_is_an_error(kit_target: Path) -> None:
    register_capabilities(kit_target, "alpha")
    broken = kit_target / ".pkit" / "capabilities" / "alpha" / "project" / "manifest.yaml"
    broken.parent.mkdir(parents=True)
    broken.write_text("backend_state: [\n", encoding="utf-8")
    _picked_agent(kit_target, "alpha", "from-cap")
    _picked_agent(kit_target, "core", "from-core")

    found = _findings(kit_target, refs.AGENT_DEFINITION)

    assert [location for location, _ in found] == [".pkit/capabilities/alpha/agents/from-cap.md"]
    assert "cannot tell which is the agent" in found[0][1]


def test_a_picker_the_command_cannot_reach_is_an_error(kit_target: Path) -> None:
    (kit_target / ".pkit" / "agents" / "definition_source.py").unlink()
    _picked_agent(kit_target, "core", "lonely")

    found = _findings(kit_target, refs.AGENT_DEFINITION)

    assert [location for location, _ in found] == [".pkit/agents/definition_source.py"]
    assert "run `pkit sync`" in found[0][1]
