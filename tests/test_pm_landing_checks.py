"""Tests for `_lib/landing_checks.py`, the landing command's side of the point for checks
at the landing ([project-management:DEC-089-landing-checks-slot]).

The point is read through `pkit connections resolve --json`, each check runs through
`pkit connections run`, and the envelope is read here, its output validated against the
point's schema. These tests stand in for the backbone with the documents it prints. What
the landing command makes of a result, the ready stop and the digest an authorisation
names, is tested with the command (`tests/test_pm_land_work.py`); the floor's entry, run
by the real means, with the floor (`tests/test_software_engineering_floor.py`).
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
from jsonschema import Draft202012Validator
from ruamel.yaml import YAML

from project_kit import slot_commands as sc

REPO_ROOT = Path(__file__).resolve().parent.parent
PM = REPO_ROOT / ".pkit" / "capabilities" / "project-management"
SCRIPTS_DIR = PM / "scripts"

sys.path.insert(0, str(SCRIPTS_DIR))
from _lib import landing_checks as lc  # noqa: E402

BASE = "b" * 40
HEAD = "a" * 40
FLOOR = lc.Check(
    "software-engineering.floor",
    "software-engineering",
    {
        "id": "software-engineering.floor",
        "name": "the floor of checks",
        "command": "landing-check",
        "bound": 900,
    },
)
OWN = lc.Check(
    "project.licences",
    "project filler",
    {
        "id": "project.licences",
        "name": "licence headers",
        "file": "checks/licences.py",
        "query-contract": True,
        "bound": 60,
    },
)


def _schema() -> dict[str, Any]:
    return json.loads((PM / "schemas" / "landing-checks.schema.json").read_text("utf-8"))


def _finding(**fields: Any) -> dict[str, Any]:
    finding: dict[str, Any] = {
        "part": "python",
        "tool": "ruff",
        "rule": "F401",
        "file": "src/a.py",
        "line": 1,
        "message": "`os` imported but unused",
        "standing": "new",
    }
    finding.update(fields)
    return {key: value for key, value in finding.items() if value is not ...}


def _envelope(check: lc.Check = FLOOR, **fields: Any) -> dict[str, Any]:
    """The envelope the means prints for `check`, answered with no finding unless `fields`
    say otherwise."""
    value = check.value
    envelope: dict[str, Any] = {
        "schema_version": 1,
        "point": lc.POINT,
        "entry": check.id,
        "passed_bound": None,
        "read": {
            "bound": float(value["bound"]),
            "command": (
                {"capability": check.origin, "reference": value["command"]}
                if "command" in value
                else None
            ),
            "file": value.get("file"),
        },
        "bound": {"seconds": float(value["bound"]), "source": "entry"},
        "ending": "answered",
        "refusal": None,
        "exit_code": 0,
        "output": json.dumps({"findings": []}),
        "stderr_tail": "",
        "why": "",
    }
    envelope.update(fields)
    return envelope


def _answered(*findings: dict[str, Any], check: lc.Check = FLOOR) -> lc.Result:
    return lc.read_envelope(check, _envelope(check, output=json.dumps({"findings": findings})))


# --- the point's declaration ------------------------------------------------------------


def test_the_capability_defines_the_point_under_its_role() -> None:
    package = YAML(typ="safe").load((PM / "package.yaml").read_text("utf-8"))
    point = package["connections"]["extension-points"]["accepts"][lc.POINT]
    assert {k: point[k] for k in ("schema_version", "schema", "combination", "inert")} == {
        "schema_version": 1,
        "schema": "landing-checks.schema.json",
        "combination": "additive",
        "inert": "fail",
    }
    assert "default" not in point


def test_the_backbone_reads_the_marks_of_the_command_a_check_names() -> None:
    marks, problem = sc.read_marks(_schema())
    assert problem is None
    assert marks == sc.Marks(
        command="command",
        file="file",
        declaration="query-contract",
        bound="bound",
        project_files=True,
        project_prefix="project.",
    )


def test_the_schema_admits_a_capabilitys_check_and_a_projects_own() -> None:
    schema = _schema()
    validator = Draft202012Validator(schema)
    assert list(validator.iter_errors([dict(FLOOR.value), dict(OWN.value)])) == []
    # A check names one command and declares its bound.
    nameless = {k: v for k, v in FLOOR.value.items() if k != "name"}
    unbound = {k: v for k, v in FLOOR.value.items() if k != "bound"}
    both = {**FLOOR.value, "file": "checks/x.py", "query-contract": True}
    for refused in (nameless, unbound, both):
        assert list(validator.iter_errors([refused])), refused


# --- reading the point ---------------------------------------------------------------------


def _resolved(**fields: Any) -> dict[str, Any]:
    document: dict[str, Any] = {
        "schema_version": 1,
        "address": lc.POINT,
        "defined": True,
        "resolved": True,
        "outcome": "resolved",
        "why": "",
        "entries": [{"id": FLOOR.id, "origin": FLOOR.origin, "value": dict(FLOOR.value)}],
        "removals": [],
        "set_aside": [],
        "fillers": [
            {
                "source": "contribution",
                "name": "software-engineering",
                "supplies": "value",
                "state": "taken",
                "reason": "",
            }
        ],
    }
    document.update(fields)
    return document


class _Runner:
    """Stands in for `backbone.run`: prints `document` and records each call."""

    def __init__(self, document: Any, returncode: int) -> None:
        self.document = document
        self.returncode = returncode
        self.calls: list[tuple[list[str], dict[str, Any]]] = []

    def __call__(self, argv: list[str], **options: Any) -> subprocess.CompletedProcess[str]:
        self.calls.append((list(argv), options))
        document = self.document
        out = document if isinstance(document, str) else json.dumps(document)
        return subprocess.CompletedProcess(argv, self.returncode, out, "")


def _runner(document: Any, returncode: int = 0) -> _Runner:
    return _Runner(document, returncode)


def test_a_point_nothing_fills_holds_no_check() -> None:
    document = _resolved(resolved=False, outcome="unfilled", entries=[], fillers=[])
    point = lc.read_point(_runner(document, 1))
    assert point == lc.Point(resolved=True)
    assert not point.holds_a_check
    assert lc.no_check(point).line == (
        "landing checks: none to run — no capability or project file asks for one"
    )


def test_a_point_that_resolves_holds_its_checks() -> None:
    run = _runner(_resolved())
    point = lc.read_point(run)
    assert point.resolved and point.checks == (FLOOR,)
    assert point.fillers == ("software-engineering",)
    assert run.calls[0][0] == ["pkit", "connections", "resolve", lc.POINT, "--json"]


def test_a_removal_takes_a_check_out_and_the_line_says_so() -> None:
    removal = {
        "id": FLOOR.id,
        "reason": "our gate runs it",
        "removed_from": ["software-engineering"],
    }
    point = lc.read_point(_runner(_resolved(entries=[], removals=[removal])))
    assert point.checks == ()
    assert lc.no_check(point).line == (
        "landing checks: none to run — the project removed software-engineering.floor "
        "(our gate runs it)"
    )


def test_a_point_that_does_not_resolve_names_the_filler_that_failed() -> None:
    inert = {
        "source": "contribution",
        "name": "software-engineering",
        "supplies": "value",
        "state": "inert",
        "reason": "its output is invalid",
    }
    document = _resolved(
        resolved=False,
        outcome="inert-fail",
        why="inert-fail: a filler failed",
        entries=[],
        fillers=[inert],
    )
    point = lc.read_point(_runner(document, 1))
    assert not point.resolved
    assert point.failed == ("software-engineering",)
    assert point.holds_a_check


@pytest.mark.parametrize(
    "document",
    ["not json", {"schema_version": 2, "defined": True}, _resolved(entries=[{"id": "x"}])],
)
def test_a_document_that_cannot_be_read_is_a_point_that_does_not_resolve(document: Any) -> None:
    point = lc.read_point(_runner(document))
    assert not point.resolved and point.why


def test_a_set_aside_entry_is_a_check_with_no_answer() -> None:
    point = lc.read_point(
        _runner(_resolved(set_aside=[{"id": "project.x", "reason": "its file is untracked"}]))
    )
    assert point.holds_a_check
    (result,) = lc.set_aside_results(point)
    assert (result.check.id, result.ending) == ("project.x", "refused")
    assert "its file is untracked" in result.why


def test_the_projects_longer_bound_is_read_from_its_configuration() -> None:
    config = {"landing_checks": {"bounds": {FLOOR.id: 1800, "bad": 0, "worse": "x"}}}
    assert lc.bounds(config) == {FLOOR.id: 1800.0}
    assert lc.bounds({}) == {}


# --- a check's run -------------------------------------------------------------------------


def test_a_check_runs_through_the_means_with_the_two_commits_and_the_longer_bound() -> None:
    run = _runner(_envelope())
    result = lc.run_check(FLOOR, BASE, HEAD, bound=1800, run=run)
    assert result.answered and result.findings == ()
    ((argv, options),) = run.calls
    assert argv == ["pkit", "connections", "run", lc.POINT, FLOOR.id, "--bound", "1800"]
    assert json.loads(options["input"]) == {"base": BASE, "head": HEAD}
    # The means' standard error is let through, so a person sees the check run.
    assert options["stdout"] == subprocess.PIPE
    assert "stderr" not in options and "capture_output" not in options


def test_the_input_is_one_the_schema_admits() -> None:
    schema = _schema()
    validator = Draft202012Validator({"$defs": schema["$defs"], "$ref": "#/$defs/input"})
    assert list(validator.iter_errors({"base": BASE, "head": HEAD})) == []
    assert list(validator.iter_errors({"base": BASE, "head": HEAD, "pr": 3}))


def test_an_answer_with_findings_is_read_whole() -> None:
    new = _finding()
    held = _finding(rule="E501", standing="held")
    whole = _finding(part=None, tool=None, rule="changeset", file=..., line=..., message="none")
    result = _answered(new, held, whole)
    assert result.answered
    assert result.standing("new") == [new, whole]
    assert result.standing("held") == [held]


@pytest.mark.parametrize(
    ("fields", "ending"),
    [
        ({"ending": "refused", "refusal": "entry-refused", "output": None}, "refused"),
        ({"ending": "not-started", "output": None}, "not-started"),
        ({"ending": "exited", "exit_code": 3, "output": None}, "exited"),
        ({"ending": "overran", "output": None}, "overran"),
        ({"ending": "unreadable", "output": None}, "unreadable"),
        ({"ending": "a-new-one", "output": None}, "a-new-one"),
    ],
)
def test_every_ending_but_answered_is_no_answer(fields: dict[str, Any], ending: str) -> None:
    result = lc.read_envelope(FLOOR, _envelope(why="it did not answer", **fields))
    assert not result.answered
    assert result.ending == ending
    assert result.findings == ()


def test_no_envelope_is_no_answer() -> None:
    result = lc.run_check(FLOOR, BASE, HEAD, run=_runner("", 1))
    assert (result.answered, result.ending) == (False, lc.NO_ENVELOPE)
    result = lc.run_check(FLOOR, BASE, HEAD, run=_runner({"schema_version": 2}))
    assert (result.answered, result.ending) == (False, lc.NO_ENVELOPE)


@pytest.mark.parametrize(
    "read",
    [
        {
            "bound": 300.0,
            "command": {"capability": "software-engineering", "reference": "landing-check"},
            "file": None,
        },
        {
            "bound": 900.0,
            "command": {"capability": "software-engineering", "reference": "check"},
            "file": None,
        },
        {
            "bound": 900.0,
            "command": {"capability": "another", "reference": "landing-check"},
            "file": None,
        },
        {"bound": 900.0, "command": None, "file": "checks/x.py"},
        None,
    ],
)
def test_an_envelope_showing_another_entry_is_no_answer(read: Any) -> None:
    result = lc.read_envelope(FLOOR, _envelope(read=read))
    assert (result.answered, result.ending) == (False, lc.ANOTHER_ENTRY)


def test_a_projects_own_check_is_compared_by_its_file() -> None:
    assert lc.read_envelope(OWN, _envelope(OWN)).answered


@pytest.mark.parametrize(
    "output",
    [
        "not json",
        json.dumps([]),
        json.dumps({"findings": [], "passed": True}),
        json.dumps({"findings": [{"rule": "x", "message": "y"}]}),
        json.dumps({"findings": [_finding(standing="failing")]}),
        json.dumps({"findings": [_finding(line=0)]}),
    ],
)
def test_an_answer_the_schema_does_not_admit_is_no_answer(output: str) -> None:
    result = lc.read_envelope(FLOOR, _envelope(output=output))
    assert (result.answered, result.ending) == (False, lc.NOT_ADMITTED)


# --- the digest ----------------------------------------------------------------------------

RESOLVED = lc.Point(resolved=True, checks=(FLOOR,))


def test_nothing_failing_has_no_digest() -> None:
    result = _answered(_finding(standing="held"), _finding(standing="reported"))
    assert lc.digest([result], RESOLVED) == ""


def test_the_digest_is_short_and_fixed() -> None:
    code = lc.digest([_answered(_finding())], RESOLVED)
    assert len(code) == lc.DIGEST_LENGTH
    assert int(code, 16) >= 0


def test_the_digest_ignores_messages_order_held_reported_and_passed_checks() -> None:
    one, two = _finding(), _finding(file="src/b.py", line=4)
    code = lc.digest([_answered(one, two)], RESOLVED)
    reworded = _answered(
        _finding(file="src/b.py", line=4, message="other words"),
        _finding(message="again"),
        _finding(standing="held"),
        _finding(standing="reported"),
    )
    passed = _answered(check=OWN)
    assert lc.digest([passed, reworded], RESOLVED) == code


def test_the_digest_changes_with_one_more_failure() -> None:
    code = lc.digest([_answered(_finding())], RESOLVED)
    assert lc.digest([_answered(_finding(), _finding())], RESOLVED) != code
    assert lc.digest([_answered(_finding(), _finding(line=9))], RESOLVED) != code
    silent = lc.not_run(OWN, "not named")
    assert lc.digest([_answered(_finding()), silent], RESOLVED) != code


def test_a_check_with_no_answer_and_an_unresolved_point_have_digests_of_their_own() -> None:
    overran = lc.read_envelope(FLOOR, _envelope(ending="overran", output=None))
    exited = lc.read_envelope(FLOOR, _envelope(ending="exited", output=None))
    assert lc.digest([overran], RESOLVED) != lc.digest([exited], RESOLVED) != ""
    broken = lc.Point(resolved=False, why="inert-fail", failed=("software-engineering",))
    assert lc.digest([], broken) != ""


def test_a_limit_findings_key_holds_its_measure_item_and_value() -> None:
    over = _finding(rule="limit", measure="function-lines", limit=80, value=120, item="f")
    grown = _finding(rule="limit", measure="function-lines", limit=80, value=130, item="f")
    assert lc.digest([_answered(over)], RESOLVED) != lc.digest([_answered(grown)], RESOLVED)


# --- the warning ---------------------------------------------------------------------------

TREE = lc.Tree("/home/me/project", "c" * 40)


def test_every_check_passing_is_one_line_and_no_warning() -> None:
    landing = lc.warned([_answered(_finding(standing="held"))], RESOLVED, TREE, head=HEAD)
    assert (
        landing.line == f"landing checks: passed on {HEAD[:7]} — the floor of checks ({FLOOR.id})"
    )
    assert landing.warning == () and landing.digest == "" and landing.phrase() == ""


def test_a_warning_shows_every_failing_finding_whole_and_says_it_only_slows_the_merge() -> None:
    result = _answered(
        _finding(message="bad\x1b[31m"),
        _finding(part=None, tool=None, rule="changeset", file=..., line=..., message="none"),
        _finding(rule="limit", measure="function-lines", limit=80, value=120, item="f"),
        _finding(standing="held"),
        _finding(standing="reported"),
        _finding(standing="reported"),
    )
    landing = lc.warned([result], RESOLVED, TREE, head=HEAD)
    assert landing.digest == lc.digest([result], RESOLVED)
    assert landing.line.startswith(f"landing checks: a warning, {landing.digest} — 3 failing")
    assert landing.warning == (
        f"  Checks at the landing, read from /home/me/project at {'c' * 7}:",
        f"  the floor of checks ({FLOOR.id}): 3 failing (1 the base already had, 2 only stated):",
        "    [python]  src/a.py:1  ruff F401  bad\\x1b[31m",
        "    changeset  none",
        "    [python]  src/a.py:1  ruff limit  `os` imported but unused  "
        "(function-lines 120 over 80, f)",
        "  The checks ran with what is installed in /home/me/project, which can differ from "
        "what the head asks for, so a failing finding can come from that difference rather "
        "than from the change.",
        f"  {lc.GAP}",
    )
    assert landing.phrase() == f", a warning of the checks at the landing above ({landing.digest})"


def test_a_check_with_no_answer_is_warned_of_with_how_it_ended_and_the_gap() -> None:
    overran = lc.read_envelope(
        FLOOR,
        _envelope(
            ending="overran",
            output=None,
            why="it ran past its bound",
            bound={"seconds": 900.0, "source": "entry"},
        ),
    )
    landing = lc.warned([overran], RESOLVED, TREE, head=HEAD)
    (_, line, gap) = landing.warning
    assert line == (
        f"  the floor of checks ({FLOOR.id}): gave no answer — overran: it ran past its bound; "
        "it ran under 900 s, the entry's bound. A longer one is "
        f"`landing_checks.bounds.{FLOOR.id}` in {lc.CONFIG_FILE}"
    )
    # No failing finding, so no line on what one may come from; the gap is said always.
    assert gap == f"  {lc.GAP}"


def test_a_point_that_does_not_resolve_is_warned_of_naming_the_filler_and_the_fix() -> None:
    broken = lc.Point(
        resolved=False, why="inert-fail: one failed", failed=("software-engineering",)
    )
    landing = lc.warned([], broken, TREE, head=HEAD)
    assert landing.digest
    assert landing.warning[1] == (
        "  The checks at the landing do not resolve: inert-fail: one failed. "
        "software-engineering could not answer: update it, pin it, or uninstall it"
    )
    assert landing.warning[-1] == f"  {lc.GAP}"


def test_the_first_line_says_where_the_tree_holds_uncommitted_changes() -> None:
    tree = lc.Tree("/p", "c" * 40, ("checks/licences.py",))
    landing = lc.warned([lc.not_run(OWN, "x")], RESOLVED, tree, head=HEAD)
    assert landing.warning[0] == (
        f"  Checks at the landing, read from /p at {'c' * 7}, which holds changes not "
        "committed to checks/licences.py: they apply though no review read them:"
    )


def test_a_dry_run_names_each_check_it_would_run() -> None:
    point = lc.Point(resolved=True, checks=(FLOOR, OWN))
    assert lc.would_run(point).line == (
        f"landing checks: (dry-run) would run the floor of checks ({FLOOR.id}), "
        f"licence headers ({OWN.id})"
    )


def _git_repo(root: Path) -> Any:
    def git(*argv: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(["git", *argv], cwd=root, capture_output=True, text=True, check=False)

    git("init", "-q", "-b", "main")
    git("config", "user.email", "t@example.com")
    git("config", "user.name", "T")
    git("config", "commit.gpgsign", "false")
    return git


def test_the_tree_names_uncommitted_changes_to_the_points_files_only(tmp_path: Path) -> None:
    git = _git_repo(tmp_path)
    package = tmp_path / ".pkit" / "capabilities" / "software-engineering" / "package.yaml"
    filler = (
        tmp_path / "docs" / "pkit" / "fillers" / "pkit" / "work-tracking" / "landing-checks.yaml"
    )
    own = tmp_path / "checks" / "licences.py"
    other = tmp_path / "README.md"
    for path in (package, filler, own, other):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("one\n", encoding="utf-8")
    git("add", "-A")
    git("commit", "-q", "-m", "start")
    point = lc.Point(resolved=True, checks=(FLOOR, OWN), fillers=("software-engineering",))
    tree = lc.read_tree(point, git)
    assert (tree.path, tree.uncommitted) == (str(tmp_path.resolve()), ())
    assert tree.commit == git("rev-parse", "HEAD").stdout.strip()
    for path in (package, filler, own, other):
        path.write_text("two\n", encoding="utf-8")
    (tmp_path / "new.txt").write_text("x", encoding="utf-8")
    assert lc.read_tree(point, git).uncommitted == (
        ".pkit/capabilities/software-engineering/package.yaml",
        "checks/licences.py",
        "docs/pkit/fillers/pkit/work-tracking/landing-checks.yaml",
    )


def test_nothing_here_reads_the_hosts_branch_protection() -> None:
    """The step reads no protection, rulesets or required checks (DEC-089 point 6): it
    asks the host nothing at all."""
    source = (SCRIPTS_DIR / "_lib" / "landing_checks.py").read_text("utf-8")
    assert "gh_run" not in source and "import gh" not in source and '"gh"' not in source
    assert "rulesets" not in source and "required_status" not in source
