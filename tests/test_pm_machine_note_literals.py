"""Every hidden pkit literal is registered, and written in the library alone
([pkit:ADR-119] points 3 and 6).

The guards scan every capability's scripts, agent definitions and prompts. Until a
reader or a writer moves onto the library, its module keeps its own literals and
is named in `OUTSIDE`; the change that moves it takes its entry out.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from ruamel.yaml import YAML

from tests.machine_note_scan import (
    CAPABILITIES,
    PROJECT_MANAGEMENT,
    Composed,
    Literals,
    composed,
    literals,
    opened_in,
    permission_asked,
    scanned,
)

SCRIPTS = PROJECT_MANAGEMENT / "scripts"
LIBRARY = SCRIPTS / "_lib/machine_notes"
FACILITY = "_lib/audit_log.py"
REGISTRY: dict[str, Any] = YAML(typ="safe").load(
    (PROJECT_MANAGEMENT / "schemas/machine-notes.yaml").read_text(encoding="utf-8")
)
EVENTS: dict[str, Any] = YAML(typ="safe").load(
    (PROJECT_MANAGEMENT / "schemas/audit-log.yaml").read_text(encoding="utf-8")
)["events"]

#: Names that open no note, each with what it is.
NO_NOTE = {
    "pkit:contents": "living-docs marks a page's table of contents in the page's own file",
    "pkit:hint": "software-analysis writes a hint into an artefact's own file",
    "pkit:not-a-citation": "software-analysis reads it in an artefact's own file",
    "pkit:not-the-term": "software-analysis reads it in an artefact's own file",
    "pkit:overview": "software-analysis reads it in an overview's own file",
}
#: Strings of project-management that start as a note's name does and are none.
NO_PREFIX = {
    "pkit-clone-cleanup-": "a temporary file",
    "pkit-data-": "the fence around words a fixer is handed",
    "pkit-drift-": "a temporary folder",
    "pkit-fixer-": "a temporary folder",
    "pkit-friction-answers-": "a temporary folder",
    "pkit-self-test": "the milestone of the self-test",
}

_OWNER = {
    "pkit:instance-owner-mirror:begin",
    "pkit:instance-owner-mirror:end",
    "pkit:owner-summary",
    "pkit:seat",
}
_STATE = {"pkit:state-holder", "pkit:state-issue", "pkit:state-view:begin", "pkit:state-view:end"}
_PROVENANCE = {"pkit-provenance:end", "pkit-provenance:start"}
_ANSWERS = {"pkit-friction-answers:end", "pkit-friction-answers:start"}

#: Each file outside the library that holds a note's literal, with each it holds.
OUTSIDE: dict[str, set[str]] = {
    # A reader or a writer that has not moved onto the library yet (DEC-101 point 3).
    "project-management/scripts/_lib/agent_verdicts.py": {
        "pkit-incomplete-verdict",
        "pkit-verdict",
    },
    "project-management/scripts/_lib/audit.py": {"pkit-audit", "pkit-audit-key"},
    "project-management/scripts/_lib/clashes.py": {
        "pkit-clash-",
        "pkit-clash-ahead",
        "pkit-clash-go-on",
    },
    "project-management/scripts/_lib/comment.py": {"pkit-freeform", "pkit:posted-by"},
    "project-management/scripts/_lib/containment.py": {"pkit:children-view"},
    "project-management/scripts/_lib/friction_answers.py": _ANSWERS,
    "project-management/scripts/_lib/hooks.py": {"pkit-hook"},
    "project-management/scripts/_lib/idle_changes.py": {"pkit-idle-return"},
    "project-management/scripts/_lib/idle_gate.py": {"pkit-idle-bypass"},
    "project-management/scripts/_lib/instance_ownership.py": _OWNER,
    "project-management/scripts/_lib/judged_blocks.py": {"pkit-judged-block"},
    "project-management/scripts/_lib/pools.py": {"pkit-hook"},
    "project-management/scripts/_lib/provenance.py": {*_PROVENANCE, "pkit-provenance:filing"},
    "project-management/scripts/_lib/state_issues.py": _STATE,
    "project-management/scripts/done-work.py": {"pkit-hook"},
    "project-management/scripts/edit-issue.py": {"pkit-hook"},
    "project-management/scripts/handoff-issue.py": {"pkit-hook"},
    "project-management/scripts/merge-pr.py": {"pkit-hook"},
    # A prompt that names a marker for the agent that reads it or ends its words with it.
    "project-management/agents/pm-reviewer.md": {"pkit-verdict"},
    "project-management/scripts/review-pr.py": {"pkit-audit", "pkit-judged-block"},
    "software-engineering/agents/code-reviewer.md": {"pkit-incomplete-verdict", "pkit-verdict"},
    "software-engineering/agents/docs-reviewer.md": {"pkit-verdict"},
    "software-engineering/agents/security-reviewer.md": {"pkit-verdict"},
    # A schema that declares its own seam's spelling or a comment's template.
    "project-management/schemas/audit-log.yaml": {"pkit-", "pkit:audit", "pkit:instance-owner"},
    "project-management/schemas/body-format.yaml": _PROVENANCE | _ANSWERS,
    "project-management/schemas/state-issues.yaml": _STATE - {"pkit:state-holder"},
    "project-management/schemas/validation-severity.yaml": {"pkit-audit"},
}


def _registered() -> set[str]:
    """The name that opens each form, each comment kind's marker and each event's."""
    spelled = [
        form["spelling"] for kind in REGISTRY["kinds"].values() for form in kind["forms"].values()
    ]
    spelled += [kind["marker"] for kind in REGISTRY["comment_kinds"].values()]
    spelled += [f"<!-- pkit-{event} -->" for event in EVENTS]
    return {name for spelling in spelled for name in opened_in(spelling)}


NAMES = _registered()


def _known(name: str) -> bool:
    """Whether ``name`` opens a registered note, or starts the name of one."""
    return name in NAMES or (name[-1] in "-:" and any(one.startswith(name) for one in NAMES))


def unregistered(held: Literals, *, note_keeper: bool) -> set[str]:
    """The literals of one file the registry lacks. A string that only could be a
    prefix counts in project-management, the one capability that keeps notes."""
    names = held.opened | (held.prefixes if note_keeper else frozenset())
    return {name for name in names if not _known(name) and name not in {*NO_NOTE, *NO_PREFIX}}


def _of_notes(held: Literals) -> set[str]:
    return {name for name in held.opened | held.prefixes if _known(name) and name not in NO_PREFIX}


def _where(path: Path) -> str:
    return path.relative_to(CAPABILITIES).as_posix()


SCANNED = {
    path: literals(path)
    for path in scanned()
    if not path.is_relative_to(LIBRARY) and path.name != "machine-notes.yaml"
}


def test_every_hidden_literal_and_matched_prefix_is_registered() -> None:
    missing = {
        _where(path): names
        for path, held in SCANNED.items()
        if (names := unregistered(held, note_keeper=path.is_relative_to(PROJECT_MANAGEMENT)))
    }
    assert not missing, "register each in schemas/machine-notes.yaml"


def test_no_literal_is_written_outside_the_library_save_the_named_exceptions() -> None:
    outside = {_where(path): names for path, held in SCANNED.items() if (names := _of_notes(held))}
    assert outside == OUTSIDE


@pytest.mark.parametrize(
    ("source", "missing"),
    [
        ('MARK = "<!-- pkit-build-start v=1 -->"', {"pkit-build-start"}),
        ('found = re.compile(r"<!--\\s*pkit:build\\s+v=1")', {"pkit:build"}),
        ('PREFIX = "pkit:build"\nline = f"<!-- {PREFIX} v=1 -->"', {"pkit:build"}),
        ('line.startswith("<!-- pkit-build-")', {"pkit-build-"}),
        ('mark = f"(pkit:stuck={name})"', {"pkit:stuck"}),
        ('"""It reads `<!-- pkit-build-start -->`."""', set()),
        ('MARK = "<!-- pkit-audit -->"', set()),
    ],
)
def test_the_guard_finds_a_literal_the_registry_lacks(source: str, missing: set[str]) -> None:
    held = literals(Path("new_note.py"), source)
    assert unregistered(held, note_keeper=True) == missing


def test_the_guard_finds_a_registered_literal_written_outside_the_library() -> None:
    held = literals(Path("new_writer.py"), 'f"<!-- pkit-clash-ahead of={n} -->"')
    assert _of_notes(held) == {"pkit-clash-ahead"}


# ---- kinds a seam owns -----------------------------------------------------------------


def _owned() -> dict[str, dict[str, set[str]]]:
    """Each kind a seam owns: its seams, the literals that open it and the library's
    writers of it."""
    return {
        name: {
            "seams": {seam["module"] for seam in kind["seams"]},
            "literals": {n for form in kind["forms"].values() for n in opened_in(form["spelling"])},
            "writers": {form["writer"] for form in kind["forms"].values() if "writer" in form},
        }
        for name, kind in REGISTRY["kinds"].items()
        if "seams" in kind
    }


OWNED = _owned()
SEAM_OF_FAMILY = {seam["events"]: seam["module"] for seam in REGISTRY["kinds"]["audit"]["seams"]}


def composed_outside(module: str, held: Literals, uses: set[Composed]) -> set[str]:
    """Each kind a seam owns that ``module``, a path under `scripts/`, composes though
    it is not the kind's seam. The audit-log facility builds the audit stamp for both
    of its seams."""
    found: set[str] = set()
    for name, kind in OWNED.items():
        if module in kind["seams"] or (name == "audit" and module == FACILITY):
            continue
        written = {f"writers.{writer}" for writer in kind["writers"]}
        if kind["literals"] & (held.opened | held.prefixes) or written & {u.called for u in uses}:
            found.add(name)
    for use in uses:
        if not use.called.startswith("audit_log."):
            continue
        family = EVENTS.get(use.event, {}).get("family")
        seams = {SEAM_OF_FAMILY[family]} if family else set(SEAM_OF_FAMILY.values())
        if module not in seams:
            found.add("audit")
    return found


def test_no_kind_a_seam_owns_is_composed_outside_its_seam() -> None:
    outside = {
        module: kinds
        for path in sorted(SCRIPTS.rglob("*.py"))
        if not path.is_relative_to(LIBRARY) and "__pycache__" not in path.parts
        if (module := path.relative_to(SCRIPTS).as_posix())
        if (
            kinds := composed_outside(
                module, literals(path), composed(path.read_text(encoding="utf-8"))
            )
        )
    }
    assert not outside


@pytest.mark.parametrize(
    ("module", "source", "kinds"),
    [
        ("land-work.py", 'writers.state_issue("seat", "a")', {"state-issue"}),
        ("land-work.py", "from _lib.machine_notes.writers import owner_summary", {"owner-summary"}),
        ("land-work.py", 'machine_notes.writers.audit("claim", ())', {"audit"}),
        ("land-work.py", 'audit_log.build(audit_log.event("claim", instance=1))', {"audit"}),
        ("land-work.py", "from _lib.audit_log import stamp", {"audit"}),
        ("land-work.py", 'mark = "<!-- pkit:state-view:begin -->"', {"state-view"}),
        ("_lib/state_issues.py", 'audit_log.event("claim", instance=1)', {"audit"}),
        ("_lib/state_issues.py", 'audit_log.event("state-claim", key="a")', set()),
        ("_lib/instance_ownership.py", "writers.owner_summary(seat)", set()),
        ("land-work.py", 'writers.clash_ahead(3, "a")', set()),
        ("land-work.py", "run.writers.logins", set()),
    ],
)
def test_the_guard_finds_a_kind_composed_outside_its_seam(
    module: str, source: str, kinds: set[str]
) -> None:
    held = literals(Path(module), source)
    assert composed_outside(module, held, composed(source)) == kinds


# ---- an account's permission on the repository -------------------------------------------


def test_only_the_write_check_asks_github_for_an_accounts_permission() -> None:
    """Every reader that asks whether an account may write asks the one check of it
    (ADR-119 point 6)."""
    asking = {_where(path) for path in scanned() if permission_asked(path)}
    assert asking == {_where(LIBRARY / "write_check.py")}


@pytest.mark.parametrize(
    ("name", "source", "asks"),
    [
        ("new.py", 'argv = ["gh", "api", f"repos/o/r/collaborators/{login}/permission"]', True),
        ("new.py", 'url = "repos/o/r/collaborators/" + login + "/permission"', True),
        ("new.py", 'url = "repos/o/r/collaborators/%s/permission" % login', True),
        ("new.sh", 'gh api "repos/$repo/collaborators/$login/permission"', True),
        ("new.md", "Run `gh api repos/{owner}/{repo}/collaborators/<login>/permission`.", True),
        ("new.py", '"""It never asks `repos/o/r/collaborators/x/permission`."""', False),
        ("new.py", 'said = "a repository\'s collaborators may comment"', False),
    ],
)
def test_the_guard_finds_a_call_of_the_permission_endpoint(
    name: str, source: str, asks: bool
) -> None:
    assert permission_asked(Path(name), source) is asks
