"""`pkit agents` names each deployed copy out of date with the overlay, and each
overlay path an agent reads that matches no file (COR-075 point 7, ADR-110 point 5,
#3580). `pkit status` reports both from the same function; its own tests are in
`tests/test_status.py`.
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import pytest
from click.testing import CliRunner

from project_kit import agents as agent_files
from project_kit import agents_overlay as ao
from project_kit import write_categories as wcat
from project_kit.cli import main
from tests.adopter_repo import MakeAdopterRepo

REPO = Path(__file__).resolve().parent.parent

MARKER = "# managed-by: project-kit (deploy-agents.sh) — do not edit; regenerated on sync"
STYLE = "house-style"


@pytest.fixture
def root(make_adopter_repo: MakeAdopterRepo) -> Path:
    """An installed project, with no copy deployed and the overlay the install wrote."""
    return make_adopter_repo().root


def _define(root: Path, name: str, front: str) -> None:
    """A project agent `name` whose front matter holds `front` beside its name."""
    path = root / ".pkit" / "agents" / "project" / f"{name}.md"
    path.write_text(f"---\nname: {name}\n{front}---\nbody\n", encoding="utf-8")


def _reads(root: Path, name: str, category: str = STYLE, *, field: str = "patterns") -> None:
    """A project agent that reads `category` through `reads.<field>`."""
    _define(root, name, f"reads:\n  {field}:\n    - <{category}>\n")


def _overlay_gains(root: Path, text: str) -> None:
    """The overlay the install wrote, with `text` after it."""
    overlay = root / ".pkit" / "agents" / "project" / "overlay.yaml"
    overlay.write_text(overlay.read_text(encoding="utf-8") + text, encoding="utf-8")


def _copy(root: Path, name: str, recorded: object | None) -> None:
    """A deployed copy of `name`, its mark recording the mapping `recorded`, or no
    overlay line where None, as a copy deployed before the statement."""
    lines = [
        "---",
        MARKER,
        "# pkit-definition: project",
        "# pkit-digest: sha256:0",
        "# pkit-tool-access: none",
    ]
    if recorded is not None:
        text = recorded if isinstance(recorded, str) else json.dumps(recorded)
        lines.append(f"{agent_files.MARK_OVERLAY}{text}")
    lines += [f"name: {name}", "---", "body", ""]
    path = root / ".claude" / "agents" / f"{name}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def _agents_output(*arguments: str) -> str:
    result = CliRunner().invoke(main, ["--color", "never", "agents", *arguments])
    assert result.exit_code == 0, result.output
    return result.output


# --- the mark's overlay line -------------------------------------------------


def test_the_backbone_reads_the_marks_lines_by_the_resolvers_prefixes() -> None:
    """The backbone's read of the mark's two lines of outcomes, the overlay's (ADR-110
    point 4) and the agent categories' (ADR-124 point 5), holds the prefixes the resolver
    writes, and reads as many lines as it does."""
    resolver = (REPO / ".pkit" / "adapters" / "claude-code" / "_resolve_agent.py").read_text(
        encoding="utf-8"
    )
    for name in ("MARK_OVERLAY", "MARK_AGENT_CATEGORIES"):
        prefix = re.search(rf'(?m)^{name} = "([^"]*)"', resolver)
        assert prefix is not None, name
        assert prefix.group(1) == getattr(agent_files, name)
    lines = re.search(r"(?m)^MARK_LINES = (\d+)", resolver)
    assert lines is not None
    assert int(lines.group(1)) == agent_files.MARK_LINES


# --- copies out of date with the overlay -------------------------------------


def test_a_current_copy_is_not_named(root: Path) -> None:
    _reads(root, "reader")
    _overlay_gains(root, f"{STYLE}:\n  - CLAUDE.md\n")
    _copy(root, "reader", {STYLE: ["CLAUDE.md"]})
    assert ao.agent_findings(root).stale == ()


def test_a_copy_the_overlay_has_moved_on_from_names_each_category_that_differs(
    root: Path,
) -> None:
    _define(root, "reader", "reads:\n  patterns:\n    - <house-style>\n    - <glossary>\n")
    _overlay_gains(root, f"{STYLE}:\n  - docs/new.md\nglossary: []\n")
    _copy(root, "reader", {STYLE: ["docs/old.md"], "glossary": []})
    (stale,) = ao.agent_findings(root).stale
    assert stale.agent == "reader"
    assert stale.differing == (STYLE,)
    assert stale.reason == f"the overlay now gives <{STYLE}> otherwise than the copy states"


def test_a_copy_recording_a_category_the_overlay_now_names_nothing_for_is_named(
    root: Path,
) -> None:
    _reads(root, "reader")
    _copy(root, "reader", {STYLE: ["docs/old.md"]})
    (stale,) = ao.agent_findings(root).stale
    assert stale.differing == (STYLE,)


def test_a_copy_with_no_statement_is_named_as_deployed_before_it(root: Path) -> None:
    _reads(root, "reader")
    _overlay_gains(root, f"{STYLE}:\n  - CLAUDE.md\n")
    _copy(root, "reader", None)
    (stale,) = ao.agent_findings(root).stale
    assert stale.reason == ao.BEFORE_STATEMENT


def test_a_copy_with_no_statement_whose_definition_names_no_category_is_not_named(
    root: Path,
) -> None:
    _define(root, "plain", "")
    _copy(root, "plain", None)
    assert ao.agent_findings(root).stale == ()


def test_a_copy_whose_record_does_not_read_is_named(root: Path) -> None:
    _reads(root, "reader")
    _overlay_gains(root, f"{STYLE}:\n  - CLAUDE.md\n")
    _copy(root, "reader", "[not a mapping")
    (stale,) = ao.agent_findings(root).stale
    assert stale.reason == ao.UNREADABLE_RECORD


def test_a_copy_the_project_wrote_is_not_read(root: Path) -> None:
    """A file without the deploy's mark is the project's own: no report reads its
    lines as a statement."""
    _reads(root, "reader")
    path = root / ".claude" / "agents" / "reader.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("---\nname: reader\n---\nmine\n", encoding="utf-8")
    assert ao.agent_findings(root).stale == ()


# --- paths that match no file -------------------------------------------------


def _layout(root: Path) -> None:
    """Files, folders and links the cases below name."""
    (root / "docs" / "guides").mkdir(parents=True)
    (root / "docs" / "guides" / "style.md").write_text("style\n", encoding="utf-8")
    (root / "docs" / "notes.txt").write_text("notes\n", encoding="utf-8")
    (root / "empty").mkdir()
    (root / "local.md").write_text("ignored\n", encoding="utf-8")
    (root / ".gitignore").write_text("local.md\n", encoding="utf-8")
    (root / "to-style.md").symlink_to("docs/guides/style.md")
    (root / "to-nothing.md").symlink_to("docs/gone.md")


@pytest.mark.parametrize(
    ("path", "why"),
    [
        pytest.param("docs/guides/style.md", None, id="a-file"),
        pytest.param("docs/missing.md", ao.NO_FILE, id="a-file-not-there"),
        pytest.param("docs/guides", None, id="a-folder"),
        pytest.param("empty", None, id="an-empty-folder"),
        pytest.param("docs/guides/", None, id="a-trailing-slash"),
        pytest.param("docs/notes.txt/", None, id="a-trailing-slash-on-a-file"),
        pytest.param("missing/", ao.NO_FILE, id="a-folder-not-there"),
        pytest.param("./docs/../docs/guides", None, id="dot-segments"),
        pytest.param("docs/guides/*.md", None, id="a-glob"),
        pytest.param("docs/*.rst", ao.NO_GLOB_MATCH, id="a-glob-matching-nothing-yet"),
        pytest.param("docs/**/style.md", None, id="a-double-star"),
        pytest.param("**/*.md", None, id="a-double-star-from-the-root"),
        pytest.param("docs/**/*.rst", ao.NO_GLOB_MATCH, id="a-double-star-matching-nothing"),
        pytest.param("local.md", None, id="a-file-git-ignores"),
        pytest.param("../elsewhere.md", ao.OUTSIDE, id="outside-by-dots"),
        pytest.param("/etc/hosts", ao.OUTSIDE, id="outside-absolute"),
        pytest.param("to-style.md", None, id="a-link-to-a-file"),
        pytest.param("to-nothing.md", ao.DANGLING_LINK, id="a-link-to-nothing"),
        pytest.param("to-sty*.md", None, id="a-glob-matching-a-link-to-a-file"),
        pytest.param("to-noth*.md", ao.NO_GLOB_MATCH, id="a-glob-matching-only-a-link-to-nothing"),
    ],
)
def test_what_matches_no_file(root: Path, path: str, why: str | None) -> None:
    """Each case the CLI reference states, under "`agents` / `agents status`"."""
    _layout(root)
    _reads(root, "reader")
    _overlay_gains(root, f"{STYLE}:\n  - {json.dumps(path)}\n")
    found = ao.agent_findings(root).unmatched
    if why is None:
        assert found == ()
        return
    assert found == (ao.UnmatchedPath(STYLE, path, why, ("reader",)),)


def test_an_absolute_path_inside_the_repository_is_read_as_its_relative_form(
    root: Path,
) -> None:
    _layout(root)
    _reads(root, "reader")
    _overlay_gains(root, f"{STYLE}:\n  - {json.dumps(str(root / 'docs' / 'guides'))}\n")
    assert ao.agent_findings(root).unmatched == ()


def test_a_path_read_through_reads_paths_is_checked(root: Path) -> None:
    _reads(root, "reader", field="paths")
    _overlay_gains(root, f"{STYLE}:\n  - docs/missing.md\n")
    (found,) = ao.agent_findings(root).unmatched
    assert found.path == "docs/missing.md"


def test_each_path_names_every_agent_it_reaches_and_an_override_its_own(root: Path) -> None:
    _reads(root, "producer")
    _reads(root, "reviewer")
    _reads(root, "outlier")
    _overlay_gains(
        root,
        f"{STYLE}:\n  - docs/missing.md\n"
        f"overrides:\n  outlier:\n    {STYLE}:\n      - docs/other.md\n",
    )
    assert ao.agent_findings(root).unmatched == (
        ao.UnmatchedPath(STYLE, "docs/missing.md", ao.NO_FILE, ("producer", "reviewer")),
        ao.UnmatchedPath(STYLE, "docs/other.md", ao.NO_FILE, ("outlier",)),
    )


def test_a_write_grant_is_not_named(root: Path) -> None:
    """A category an agent writes may name a folder not written yet: it is not named,
    for that agent or for another that only reads it."""
    _define(root, "writer", f"reads:\n  patterns:\n    - <{STYLE}>\nowns:\n  - <{STYLE}>\n")
    _reads(root, "reader")
    _overlay_gains(root, f"{STYLE}:\n  - docs/not-written-yet/\n")
    assert ao.agent_findings(root).unmatched == ()


def test_a_record_id_and_a_hook_name_are_not_named(root: Path) -> None:
    _define(
        root,
        "reader",
        "reads:\n  records:\n    - <style-records>\nneeds:\n  - <style-hooks>\n",
    )
    _overlay_gains(root, "style-records:\n  - PRJ-999\nstyle-hooks:\n  - project.render\n")
    assert ao.agent_findings(root).unmatched == ()


def test_a_fresh_project_shows_no_finding(root: Path) -> None:
    """The overlay the install writes names folders not written yet, such as the ADR
    folder, which the architect writes: neither report names one."""
    assert not (root / "docs" / "architecture" / "decisions").exists()
    assert ao.agent_findings(root) == ao.AgentFindings()
    output = _agents_output()
    assert "OUT OF DATE" not in output
    assert "MATCH NO FILE" not in output


# --- the report --------------------------------------------------------------


def test_pkit_agents_names_both_findings_and_agents_status_prints_the_same(root: Path) -> None:
    _reads(root, "reader")
    _overlay_gains(root, f"{STYLE}:\n  - docs/missing.md\n")
    _copy(root, "reader", {STYLE: ["docs/old.md"]})

    output = _agents_output()
    assert output == _agents_output("status")
    assert "OUT OF DATE WITH THE OVERLAY" in output
    assert ao.STALE_REMEDY in output
    assert f"the overlay now gives <{STYLE}> otherwise than the copy states" in output
    assert "PATHS THAT MATCH NO FILE" in output
    row = next(line for line in output.splitlines() if "docs/missing.md" in line)
    assert row.split() == ["⚠", "docs/missing.md", f"<{STYLE}>", *ao.NO_FILE.split(), "reader"]


def test_pkit_agents_names_a_copy_deployed_before_the_statement(root: Path) -> None:
    _reads(root, "reader")
    _overlay_gains(root, f"{STYLE}:\n  - CLAUDE.md\n")
    (root / "CLAUDE.md").write_text("instructions\n", encoding="utf-8")
    _copy(root, "reader", None)
    output = _agents_output()
    assert ao.BEFORE_STATEMENT in output
    assert "MATCH NO FILE" not in output


def test_an_overlay_that_does_not_read_is_told_and_fails_nothing(root: Path) -> None:
    _reads(root, "reader")
    _copy(root, "reader", {STYLE: ["docs/old.md"]})
    _overlay_gains(root, "not: [closed\n")
    findings = ao.agent_findings(root)
    assert findings.stale == () and findings.unmatched == ()
    assert findings.unread is not None and "does not parse" in findings.unread
    assert "does not read" in _agents_output()


def test_the_findings_ask_no_capabilitys_query_and_start_no_process(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """`pkit status` calls the function as it is (#3580): it runs no default query and
    starts no process, `pkit` or other."""
    _reads(root, "reader")
    _overlay_gains(root, f"{STYLE}:\n  - docs/missing.md\n")
    _copy(root, "reader", {STYLE: ["docs/old.md"]})

    def refuse(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("the findings started a process or asked a query")

    monkeypatch.setattr(subprocess, "run", refuse)
    monkeypatch.setattr(subprocess, "Popen", refuse)
    monkeypatch.setattr(wcat, "ask", refuse)
    findings = ao.agent_findings(root)
    assert [s.agent for s in findings.stale] == ["reader"]
    assert [u.path for u in findings.unmatched] == ["docs/missing.md"]
