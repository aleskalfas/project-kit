"""Tests for a command a slot's entry names, and the means that runs it (#3645;
COR-052 point 8; ADR-111): the marks a slot's schema carries and the one form
that requires them; the judgement of each entry in resolution — a capability's
entry it refuses making its filler inert, a project's set aside alone, still
holding its id; and `pkit connections run`, which resolves the point, refuses
what validation reports, runs the entry's command under the query policy and
the longer of the entry's bound and the consumer's, passes its standard error
through, and prints one envelope."""

from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import pytest
from click.testing import CliRunner
from ruamel.yaml import YAML

from project_kit import command_runner, validators
from project_kit import data_points as dp
from project_kit import slot_commands as sc
from project_kit.cli import main
from project_kit.manifest import (
    ComponentRegistryEntry,
    read_backbone_manifest,
    write_backbone_manifest,
)
from tests.adopter_repo import AdopterRepo, MakeAdopterRepo

ROLE = "pkit::checks"
BUNDLES = f"{ROLE}:bundles"
FILLER = "docs/pkit/fillers/pkit/checks/bundles.yaml"
DEFINER = "floor"
BUNDLE = "bundle-py"

MARKS = {
    "command": "run",
    "file": "file",
    "declaration": "query-contract",
    "bound": "bound",
    "project-files": True,
}


def _entry_schema(marks: dict[str, Any] | None = None, **changes: Any) -> dict[str, Any]:
    """The schema of an entry in the one form that requires the marked fields."""
    marks = MARKS if marks is None else marks
    branches: list[dict[str, Any]] = [{"required": [marks["command"]]}]
    if marks["project-files"]:
        branches.append({"required": [marks["file"], marks["declaration"]]})
    schema: dict[str, Any] = {
        "type": "object",
        "required": ["id", marks["bound"]],
        "properties": {
            "id": {"type": "string"},
            marks["command"]: {"type": "string"},
            marks["file"]: {"type": "string"},
            marks["declaration"]: {"type": "boolean"},
            marks["bound"]: {"type": "number", "exclusiveMinimum": 0, "maximum": 3600},
        },
        "additionalProperties": False,
        "oneOf": branches,
        sc.MARKS_KEY: marks,
    }
    schema.update(changes)
    return schema


def _schema(entry: dict[str, Any] | None = None) -> dict[str, Any]:
    return {"type": "array", "items": _entry_schema() if entry is None else entry}


# --- staging ------------------------------------------------------------------


@pytest.fixture
def repo(make_adopter_repo: MakeAdopterRepo) -> AdopterRepo:
    return make_adopter_repo()


def _stage(
    repo: AdopterRepo,
    name: str,
    connections: dict[str, Any],
    *,
    commands: dict[str, Any] | None = None,
    schema: dict[str, Any] | None = None,
) -> Path:
    """A synthetic capability registered as incubated, with the point's schema."""
    cap_dir = repo.pkit / "capabilities" / name
    (cap_dir / "schemas").mkdir(parents=True, exist_ok=True)
    (cap_dir / "schemas" / "bundles.schema.json").write_text(
        json.dumps(schema or _schema()), encoding="utf-8"
    )
    package: dict[str, Any] = {
        "schema_version": 2,
        "component": {"kind": "capability", "name": name, "version": "0.1.0"},
        "description": f"Synthetic {name}.",
        "requires_backbone": ">=0.0.0",
        "connections": connections,
    }
    if commands is not None:
        package["commands"] = commands
    with (cap_dir / "package.yaml").open("w", encoding="utf-8") as handle:
        YAML().dump(package, handle)
    backbone = read_backbone_manifest(repo.root)
    assert backbone is not None
    if not any(e.name == name for e in backbone.components):
        backbone.components.append(
            ComponentRegistryEntry(
                kind="capability",
                name=name,
                manifest=f".pkit/capabilities/{name}/project/manifest.yaml",
                origin="incubated-in-repo",
            )
        )
        write_backbone_manifest(repo.root, backbone)
    return cap_dir


def _definer(
    repo: AdopterRepo,
    *,
    schema: dict[str, Any] | None = None,
    combination: str = "union",
    inert: str = "fail",
) -> None:
    point = {
        "schema_version": 1,
        "schema": "bundles.schema.json",
        "description": "The bundles of checks.",
        "combination": combination,
        "inert": inert,
    }
    _stage(
        repo,
        DEFINER,
        {"roles": [ROLE], "extension-points": {"accepts": {BUNDLES: point}}},
        schema=schema,
    )


def _script(path: Path, body: str, *, executable: bool = True) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("#!/usr/bin/env python3\n" + body, encoding="utf-8")
    if executable:
        path.chmod(0o755)
    return path


def _log(repo: AdopterRepo) -> Path:
    """Where the commands record each run (git never lists `.git/`)."""
    return repo.root / ".git" / "entry-runs.log"


def _recording(repo: AdopterRepo, then: str) -> str:
    """A body that records its arguments, its input and two variables, then runs `then`."""
    return (
        "import json, os, sys, time\n"
        "data = sys.stdin.read()\n"
        f"with open({str(_log(repo))!r}, 'a') as log:\n"
        "    log.write(json.dumps([sys.argv[1:], data, os.environ.get('PKIT_OFFLINE'),"
        " os.environ.get('PKIT_CHECK_BASE')]) + '\\n')\n" + then
    )


ANSWERS = (
    "sys.stderr.write('checking \\x1b[31mred\\x1b[0m files\\nhalf a line')\n"
    "sys.stderr.flush()\n"
    "print(json.dumps({'findings': [], 'echo': json.loads(data)}))\n"
)


def _bundle(
    repo: AdopterRepo,
    entries: list[dict[str, Any]],
    *,
    body: str = ANSWERS,
    contract: bool = True,
    name: str = BUNDLE,
) -> None:
    """A capability contributing `entries`, registering the command `check`."""
    leaf: dict[str, Any] = {"script": "scripts/check.py", "help": "Check."}
    if contract:
        leaf["query-contract"] = True
    cap_dir = _stage(
        repo,
        name,
        {
            "extensions": {
                "contributes": [{"point": BUNDLES, "schema_version": 1, "value": entries}]
            }
        },
        commands={"check": leaf},
    )
    _script(cap_dir / "scripts" / "check.py", _recording(repo, body))


def _filler(
    repo: AdopterRepo, entries: list[dict[str, Any]], remove: list[dict[str, str]] | None = None
) -> None:
    document: dict[str, Any] = {"schema_version": 1, "value": entries}
    if remove is not None:
        document["remove"] = remove
    repo.write({FILLER: json.dumps(document)})


def _project_file(repo: AdopterRepo, path: str, body: str, *, track: bool = True) -> None:
    _script(repo.root / path, body)
    if track:
        repo.git("add", "--", path)


def _run(
    entry: str, data: str = "{}", *, bound: str | None = None
) -> tuple[int, dict[str, Any] | None, str]:
    """`pkit connections run`: its exit, its envelope (None when it printed none),
    and what it wrote on standard error."""
    args = ["connections", "run", BUNDLES, entry, *(["--bound", bound] if bound else [])]
    result = CliRunner().invoke(main, args, input=data)
    envelope = json.loads(result.stdout) if result.stdout.strip() else None
    return result.exit_code, envelope, result.stderr


def _point(repo: AdopterRepo) -> dp.ResolvedPoint:
    point = dp.resolve_data_points(repo.root).point(BUNDLES)
    assert point is not None
    return point


def _resolve_json(repo: AdopterRepo) -> dict[str, Any]:
    result = CliRunner().invoke(main, ["connections", "resolve", BUNDLES, "--json"])
    return json.loads(result.stdout)


PY = {"id": "py", "run": "check", "bound": 10}

# The means runs an entry's command as a process of its own: how it starts, what
# it is given and how its run ends are what these tests check.
RUNS = pytest.mark.process("the means runs the entry's command: its run is the point")


# --- the marks and the one form ---------------------------------------------------


def test_the_marks_are_read_from_the_schema_of_an_entry_inline_or_through_defs() -> None:
    expected = sc.Marks("run", "file", "query-contract", "bound", True)
    assert sc.read_marks(_schema()) == (expected, None)
    by_reference = {
        "type": "array",
        "items": {"$ref": "#/$defs/bundle"},
        "$defs": {"bundle": _entry_schema()},
    }
    assert sc.read_marks(by_reference) == (expected, None)
    assert sc.read_marks({"type": "array", "items": {"type": "object"}}) == (None, None)


@pytest.mark.parametrize(
    ("schema", "problem"),
    [
        ({**_schema(), sc.MARKS_KEY: MARKS}, "it belongs in the schema of an entry"),
        ({"type": "object", sc.MARKS_KEY: MARKS}, "is an array whose `items`"),
        (_schema(_entry_schema(required=["id"])), "lists the bound's field 'bound' in `required`"),
        (
            _schema(
                _entry_schema(
                    properties={"bound": {"type": "number", "exclusiveMinimum": 0}},
                )
            ),
            "typed `type: number` with `exclusiveMinimum: 0` and a `maximum`",
        ),
        (
            _schema(
                _entry_schema(
                    oneOf=[{"required": ["file", "query-contract"]}, {"required": ["run"]}]
                )
            ),
            "in that order",
        ),
        (
            _schema(_entry_schema(oneOf=[{"required": ["run"]}])),
            "the command fields sit in a `oneOf`",
        ),
        (
            _schema(
                _entry_schema(
                    oneOf=[
                        {"required": ["run"], "properties": {}},
                        {"required": ["file", "query-contract"]},
                    ]
                )
            ),
            "each branch `required` alone",
        ),
        (_schema(_entry_schema(anyOf=[], oneOf=None)), "the command fields sit in a `oneOf`"),
        (
            _schema(_entry_schema({**MARKS, "bound": "run"})),
            "names one field for two marks",
        ),
        (_schema(_entry_schema({**MARKS, "extra": "x"})), "which it does not know"),
    ],
    ids=[
        "at-the-root",
        "not-a-list",
        "bound-not-required",
        "bound-without-maximum",
        "branches-out-of-order",
        "file-branch-missing",
        "branch-says-more",
        "no-one-of",
        "one-field-two-marks",
        "unknown-mark",
    ],
)
def test_marks_without_the_fields_required_in_the_one_form_are_a_problem(
    schema: dict[str, Any], problem: str
) -> None:
    marks, found = sc.read_marks(schema)
    assert marks is None and found is not None and problem in found, found


def test_a_schema_that_marks_without_requiring_leaves_its_point_unresolved(
    repo: AdopterRepo,
) -> None:
    _definer(repo, schema=_schema(_entry_schema(required=["id"])))
    _bundle(repo, [PY])
    resolution = dp.resolve_data_points(repo.root)
    point = resolution.point(BUNDLES)
    assert point is not None and point.outcome is dp.Outcome.DEFINER_DEFECT
    (finding,) = [f for f in resolution.findings if "marks the fields" in f.message]
    assert finding.location.startswith(f".pkit/capabilities/{DEFINER}/package.yaml")
    assert finding.location.endswith("/schema")
    code, envelope, _ = _run("py")
    assert code == 1 and envelope is not None
    assert (envelope["ending"], envelope["refusal"]) == ("refused", "point-unresolved")
    assert envelope["read"] is None and envelope["output"] is None


def test_a_single_point_with_marks_does_not_resolve(repo: AdopterRepo) -> None:
    _definer(repo, combination="single")
    point = _point(repo)
    assert point.outcome is dp.Outcome.DEFINER_DEFECT
    assert "has no entries to name commands" in point.why


# --- the means: a capability's registered command ----------------------------------


@RUNS
def test_a_declared_command_answers_within_its_bound_its_output_passed_whole(
    repo: AdopterRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("PKIT_CHECK_BASE", "origin/elsewhere")
    _definer(repo)
    _bundle(repo, [PY])
    code, envelope, stderr = _run("py", '{"files": ["a.py"]}')
    assert code == 0 and envelope is not None
    assert envelope["schema_version"] == sc.ENVELOPE_SCHEMA_VERSION
    assert (envelope["point"], envelope["entry"], envelope["passed_bound"]) == (BUNDLES, "py", None)
    assert envelope["read"] == {
        "bound": 10,
        "networked": False,
        "command": {"capability": BUNDLE, "reference": "check"},
        "file": None,
    }
    assert envelope["bound"] == {"seconds": 10, "source": "entry"}
    assert (envelope["ending"], envelope["refusal"], envelope["exit_code"]) == ("answered", None, 0)
    # The output is the text the command printed, whole and unparsed.
    expected = json.dumps({"findings": [], "echo": {"files": ["a.py"]}}) + "\n"
    assert envelope["output"] == expected
    # `--json` alone, the input on standard input, offline-marked, no base override.
    assert [json.loads(line) for line in _log(repo).read_text().splitlines()] == [
        [["--json"], '{"files": ["a.py"]}', "1", None]
    ]
    # A person sees the run: a line naming it, then the command's standard error,
    # each line stripped of escape sequences, the open last line passed at the end.
    lines = stderr.splitlines()
    assert lines[0].startswith(f"pkit connections run: {BUNDLES} entry 'py' runs")
    assert "under 10 s, the entry's bound" in lines[0]
    assert lines[1:] == ["checking red files", "half a line"]
    assert envelope["stderr_tail"] == "checking red files\nhalf a line"


# Serial: the script must start its grandchild inside the one-second bound, which
# a machine busy with other test workers misses.
@pytest.mark.serial
@RUNS
def test_a_command_that_overruns_its_bound_is_stopped_with_everything_it_started(
    repo: AdopterRepo,
) -> None:
    pid_file = repo.root / ".git" / "grandchild.pid"
    spawn = (
        "import subprocess\n"
        'child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])\n'
        f"open({str(pid_file)!r}, 'w').write(str(child.pid))\n"
        "sys.stderr.write('started\\n'); sys.stderr.flush()\n"
        "print('{\"partial\": true}', flush=True)\n"
        "time.sleep(60)\n"
    )
    _definer(repo)
    _bundle(repo, [{**PY, "bound": 1}], body=spawn)
    started = time.monotonic()
    code, envelope, _stderr = _run("py")
    assert time.monotonic() - started < 15
    assert code == 1 and envelope is not None
    assert (envelope["ending"], envelope["output"]) == ("overran", None)
    assert envelope["bound"] == {"seconds": 1, "source": "entry"}
    assert envelope["stderr_tail"] == "started"
    grandchild = int(pid_file.read_text())
    for _ in range(50):
        try:
            os.kill(grandchild, 0)
        except ProcessLookupError:
            break
        time.sleep(0.1)
    else:
        os.kill(grandchild, signal.SIGKILL)
        pytest.fail("the grandchild survived the overrun")


@pytest.mark.parametrize(
    ("body", "ending", "exit_code", "why"),
    [
        (
            "print('{}'); sys.stderr.write('broke\\n'); sys.exit(3)\n",
            "exited",
            3,
            "exited 3",
        ),
        (
            "sys.stdout.buffer.write(b'\\xff\\xfe'); sys.stdout.flush()\n",
            "unreadable",
            0,
            "not UTF-8",
        ),
    ],
    ids=["exit", "not-utf-8"],
)
@RUNS
def test_a_run_that_did_not_answer_carries_no_output(
    repo: AdopterRepo, body: str, ending: str, exit_code: int, why: str
) -> None:
    _definer(repo)
    _bundle(repo, [PY], body=body)
    code, envelope, _ = _run("py")
    assert code == 1 and envelope is not None
    assert (envelope["ending"], envelope["exit_code"], envelope["output"]) == (
        ending,
        exit_code,
        None,
    )
    assert why in envelope["why"]


@pytest.mark.parametrize(
    ("passed", "seconds", "source"),
    [(None, 10, "entry"), ("5", 10, "entry"), ("10", 10, "entry"), ("20.5", 20.5, "consumer")],
    ids=["none", "shorter", "equal", "longer"],
)
@RUNS
def test_the_longer_of_the_entrys_bound_and_the_consumers_applies(
    repo: AdopterRepo, passed: str | None, seconds: float, source: str
) -> None:
    _definer(repo)
    _bundle(repo, [PY])
    code, envelope, stderr = _run("py", bound=passed)
    assert code == 0 and envelope is not None
    assert envelope["passed_bound"] == (float(passed) if passed else None)
    assert envelope["bound"] == {"seconds": seconds, "source": source}
    phrase = "the entry's bound" if source == "entry" else "the bound its consumer passed"
    assert f"under {seconds:g} s, {phrase}" in stderr.splitlines()[0]


@pytest.mark.parametrize(
    ("data", "bound", "message"),
    [
        ("{}", "0", "not a positive finite number"),
        ("{}", "-1", "not a positive finite number"),
        ("{}", "inf", "not a positive finite number"),
        ("{}", "nan", "not a positive finite number"),
        ("", None, "is empty"),
        ("   \n", None, "is empty"),
        ("not json", None, "not one JSON document"),
        ("{} {}", None, "not one JSON document"),
    ],
)
def test_a_bound_or_an_input_the_means_cannot_take_is_a_usage_error(
    repo: AdopterRepo, data: str, bound: str | None, message: str
) -> None:
    _definer(repo)
    _bundle(repo, [PY])
    code, envelope, stderr = _run("py", data, bound=bound)
    assert (code, envelope) == (2, None)
    assert message in stderr
    assert not _log(repo).exists()  # nothing ran


def test_an_address_that_is_no_point_and_an_undefined_point_are_told_apart(
    repo: AdopterRepo,
) -> None:
    result = CliRunner().invoke(main, ["connections", "run", "not-a-point", "py"], input="{}")
    assert result.exit_code == 2
    code, envelope, _ = _run("py")
    assert code == 1 and envelope is not None
    assert (envelope["ending"], envelope["refusal"]) == ("refused", "point-undefined")


def test_an_entry_the_point_does_not_hold_and_a_point_without_marks_are_refused(
    repo: AdopterRepo,
) -> None:
    _definer(repo)
    _bundle(repo, [PY])
    _code, envelope, _ = _run("js")
    assert envelope is not None and envelope["refusal"] == "entry-absent"
    unmarked = _entry_schema()
    del unmarked[sc.MARKS_KEY]
    _definer(repo, schema=_schema(unmarked))
    _code, envelope, _ = _run("py")
    assert envelope is not None and envelope["refusal"] == "no-command-fields"


# --- the judgement: a capability's entry -----------------------------------------


@pytest.mark.parametrize(
    ("entry", "contract", "reason"),
    [
        (
            {**PY, "run": "absent"},
            True,
            "names the command 'absent', which 'bundle-py' does not register",
        ),
        (PY, False, "lacks the declaration (`query-contract: true`) in 'bundle-py'"),
        (
            {"id": "py", "run": "check", "file": "checks/x.py", "bound": 10},
            True,
            "which is no command 'bundle-py' registers",
        ),
        ({"id": "py", "run": "check"}, True, "'bound' is a required property"),
        ({**PY, "bound": 0}, True, "less than or equal to the minimum of 0"),
        ({"id": "py", "bound": 10}, True, "is not valid under any of the given schemas"),
    ],
    ids=["unregistered", "undeclared", "names-a-file", "no-bound", "zero-bound", "no-command"],
)
def test_a_capabilitys_entry_the_means_would_refuse_makes_its_filler_inert_alike_everywhere(
    repo: AdopterRepo, entry: dict[str, Any], contract: bool, reason: str
) -> None:
    _definer(repo)
    _bundle(repo, [entry], contract=contract)
    resolution = dp.resolve_data_points(repo.root)
    point = resolution.point(BUNDLES)
    assert point is not None and point.outcome is dp.Outcome.INERT_FAIL
    (filler,) = point.fillers
    assert filler.state is dp.FillerState.INERT and reason in filler.reason, filler.reason
    # Validation names the slot, the entry and the command, at the bundle's package.
    (finding,) = resolution.findings
    assert finding.severity is validators.Severity.ERROR
    assert finding.location.startswith(f".pkit/capabilities/{BUNDLE}/package.yaml")
    assert BUNDLES in finding.message and reason in finding.message
    # `pkit connections resolve` and the means read the same answer.
    assert _resolve_json(repo)["outcome"] == "inert-fail"
    _code, envelope, _ = _run("py")
    assert envelope is not None and envelope["refusal"] == "point-unresolved"
    assert not _log(repo).exists()


def test_under_fallback_a_refused_capabilitys_entry_is_absent_and_the_others_run(
    repo: AdopterRepo,
) -> None:
    _definer(repo, inert="fallback")
    _bundle(repo, [{**PY, "run": "absent"}])
    _bundle(repo, [{"id": "js", "run": "check", "bound": 10}], name="bundle-js")
    point = _point(repo)
    assert point.resolved and [e.id for e in point.entries] == ["js"]
    _code, envelope, _ = _run("py")
    assert envelope is not None and envelope["refusal"] == "entry-absent"


def test_a_capabilitys_entry_with_the_project_prefix_makes_its_filler_inert(
    repo: AdopterRepo,
) -> None:
    _definer(repo, schema=_schema(_entry_schema({**MARKS, "project-id-prefix": "project."})))
    _bundle(repo, [{**PY, "id": "project.py"}])
    (filler,) = _point(repo).fillers
    assert "has an id with the prefix 'project.'" in filler.reason


# --- the judgement and the means: a project's entry -----------------------------------


MINE = "checks/mine.py"
PROJECT_PREFIXED = {**MARKS, "project-id-prefix": "project."}


def _mine(**changes: Any) -> dict[str, Any]:
    return {"id": "project.mine", "file": MINE, "query-contract": True, "bound": 10, **changes}


@RUNS
def test_a_projects_file_runs_as_the_working_tree_holds_it(repo: AdopterRepo) -> None:
    _definer(repo, schema=_schema(_entry_schema(PROJECT_PREFIXED)))
    _project_file(repo, MINE, "print('committed')\n")
    repo.git("commit", "-q", "-m", "a check of the project's own")
    _script(repo.root / MINE, "import sys\nsys.stdin.read()\nprint('[\"as the tree holds it\"]')\n")
    _filler(repo, [_mine()])
    code, envelope, stderr = _run("project.mine", bound="20")
    assert code == 0 and envelope is not None
    assert envelope["read"] == {"bound": 10, "networked": False, "command": None, "file": MINE}
    assert envelope["bound"] == {"seconds": 20, "source": "consumer"}
    assert envelope["output"] == '["as the tree holds it"]\n'
    assert f"runs the project's file '{MINE}'" in stderr.splitlines()[0]


def _outside(repo: AdopterRepo) -> dict[str, Any]:
    outside = _script(repo.root.parent / "outside.py", "print('{}')\n")
    (repo.root / "checks").mkdir(exist_ok=True)
    (repo.root / "checks" / "link.py").symlink_to(outside)
    repo.git("add", "--", "checks/link.py")
    return _mine(file="checks/link.py")


@pytest.mark.parametrize(
    ("setup", "reason"),
    [
        (lambda repo: _mine(file="checks/missing.py"), "which does not exist"),
        (
            lambda repo: (
                _project_file(repo, "checks/new.py", "print(1)\n", track=False),
                _mine(file="checks/new.py"),
            )[1],
            "which the repository's version control does not track",
        ),
        (
            lambda repo: (
                _script(repo.root / "checks/plain.py", "print(1)\n", executable=False),
                repo.git("add", "--", "checks/plain.py"),
                _mine(file="checks/plain.py"),
            )[2],
            "which is not executable",
        ),
        (
            lambda repo: (
                (repo.root / "checks").mkdir(exist_ok=True),
                (repo.root / "checks/bare.py").write_text("print(1)\n"),
                (repo.root / "checks/bare.py").chmod(0o755),
                repo.git("add", "--", "checks/bare.py"),
                _mine(file="checks/bare.py"),
            )[4],
            "which does not start with a `#!` line",
        ),
        (_outside, "which lies outside the repository once links are followed"),
        (
            lambda repo: _mine(file=".pkit/lifecycle/ownership.py"),
            "which the core or a capability owns, not the project",
        ),
        (
            lambda repo: _mine(file="checks/good.py", **{"query-contract": False}),
            "without the declaration",
        ),
        (lambda repo: _mine(id="mine"), "has an id without the prefix 'project.'"),
        (
            lambda repo: {"id": "project.mine", "run": "check", "bound": 10},
            "names the registered command 'check'",
        ),
        (lambda repo: _mine(bound=-1), "less than or equal to the minimum of 0"),
    ],
    ids=[
        "missing",
        "untracked",
        "not-executable",
        "no-interpreter-line",
        "outside",
        "core-owned",
        "undeclared",
        "no-prefix",
        "registered-command",
        "negative-bound",
    ],
)
def test_a_broken_projects_entry_is_set_aside_alone(
    repo: AdopterRepo, setup: Any, reason: str
) -> None:
    _definer(repo, schema=_schema(_entry_schema(PROJECT_PREFIXED)))
    _bundle(repo, [PY, {"id": "js", "run": "check", "bound": 10}])
    _project_file(repo, "checks/good.py", "import sys\nsys.stdin.read()\nprint('[]')\n")
    broken = setup(repo)
    good = _mine(id="project.good", file="checks/good.py")
    _filler(repo, [broken, good], remove=[{"id": "js", "reason": "not ours"}])
    resolution = dp.resolve_data_points(repo.root)
    point = resolution.point(BUNDLES)
    # The slot stays as it was: the other entry and the removal override stand.
    assert point is not None and point.resolved
    assert [e.id for e in point.entries] == ["project.good", "py"]
    assert [r.id for r in point.removals] == ["js"]
    (aside,) = point.set_aside
    assert aside.id == broken["id"] and reason in aside.reason, aside.reason
    (finding,) = resolution.findings
    assert (finding.location, finding.severity) == (f"{FILLER}:/value/0", validators.Severity.ERROR)
    assert reason in finding.message and BUNDLES in finding.message
    # Listed by `pkit connections resolve` and the status report.
    document = _resolve_json(repo)
    assert document["outcome"] == "resolved"
    assert [a["id"] for a in document["set_aside"]] == [broken["id"]]
    status = CliRunner().invoke(main, ["connections", "resolve", BUNDLES])
    assert f"set aside {broken['id']} — " in status.stdout
    # The means refuses that entry alone.
    _code, envelope, _ = _run(broken["id"])
    assert envelope is not None
    assert (envelope["ending"], envelope["refusal"]) == ("refused", "entry-set-aside")
    assert reason in envelope["why"]


@pytest.mark.parametrize("combination", ["union", "additive"])
@pytest.mark.parametrize("good_first", [True, False], ids=["good-first", "refused-first"])
def test_an_id_twice_fails_the_projects_file_whichever_entry_the_schema_refused(
    repo: AdopterRepo, combination: str, good_first: bool
) -> None:
    _definer(repo, schema=_schema(_entry_schema(PROJECT_PREFIXED)), combination=combination)
    _bundle(repo, [PY])
    _project_file(repo, "checks/good.py", "import sys\nsys.stdin.read()\nprint('[]')\n")
    good = _mine(id="project.good", file="checks/good.py")
    refused = _mine(id="project.good", file="checks/good.py", bound=-1)
    _filler(repo, [good, refused] if good_first else [refused, good])
    resolution = dp.resolve_data_points(repo.root)
    point = resolution.point(BUNDLES)
    assert point is not None and point.outcome is dp.Outcome.INERT_FAIL
    assert point.set_aside == ()
    assert any("entry id 'project.good' appears twice" in f.message for f in resolution.findings)


def test_a_projects_file_where_the_point_admits_none_is_set_aside(repo: AdopterRepo) -> None:
    no_files = {**MARKS, "project-files": False}
    _definer(repo, schema=_schema(_entry_schema(no_files)))
    _bundle(repo, [PY])
    _filler(repo, [{"id": "mine", "run": "check", "file": MINE, "bound": 10}])
    (aside,) = _point(repo).set_aside
    assert "the point admits no project's file" in aside.reason


def test_a_set_aside_entry_still_hides_the_capabilitys_entry_it_overrides(
    repo: AdopterRepo,
) -> None:
    _definer(repo)
    _bundle(repo, [PY])
    _filler(repo, [_mine(id="py", file="checks/missing.py")])
    point = _point(repo)
    assert point.resolved and point.entries == ()
    assert [a.id for a in point.set_aside] == ["py"]
    _code, envelope, _ = _run("py")
    assert envelope is not None and envelope["refusal"] == "entry-set-aside"
    assert not _log(repo).exists()  # the capability's entry did not come back


def test_in_an_additive_point_a_set_aside_entry_still_collides(repo: AdopterRepo) -> None:
    _definer(repo, combination="additive")
    _bundle(repo, [PY])
    _filler(repo, [_mine(id="py", file="checks/missing.py")])
    point = _point(repo)
    assert point.outcome is dp.Outcome.COLLISION


# --- stopping it ----------------------------------------------------------------


@RUNS
def test_a_request_to_stop_ends_the_entrys_command_with_its_group(repo: AdopterRepo) -> None:
    pid_file = repo.root / ".git" / "grandchild.pid"
    spawn = (
        "import subprocess\n"
        'child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])\n'
        f"open({str(pid_file)!r}, 'w').write(str(child.pid))\n"
        "time.sleep(60)\n"
    )
    _definer(repo)
    _bundle(repo, [{**PY, "bound": 120}], body=spawn)
    means = subprocess.Popen(
        [sys.executable, "-m", "project_kit", "connections", "run", BUNDLES, "py"],
        cwd=repo.root,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    assert means.stdin is not None
    means.stdin.write(b"{}")
    means.stdin.close()
    for _ in range(300):
        if pid_file.is_file() and pid_file.read_text():
            break
        time.sleep(0.1)
    grandchild = int(pid_file.read_text())
    means.send_signal(signal.SIGTERM)
    means.wait(timeout=30)
    assert means.stdout is not None and means.stderr is not None
    stdout = means.stdout.read()
    means.stdout.close()
    means.stderr.close()
    assert means.returncode == 128 + signal.SIGTERM and stdout == b""
    for _ in range(50):
        try:
            os.kill(grandchild, 0)
        except ProcessLookupError:
            return
        time.sleep(0.1)
    os.kill(grandchild, signal.SIGKILL)
    pytest.fail("the grandchild survived the request to stop")


# Serial: the nested bound is what the outer run has left once two interpreters
# have started, which a machine busy with other test workers eats into.
@pytest.mark.serial
@RUNS
def test_a_call_inside_another_run_is_capped_by_the_time_its_caller_has_left(
    repo: AdopterRepo,
) -> None:
    _definer(repo)
    _bundle(repo, [{**PY, "bound": 300}], body="time.sleep(60)\n")
    caller = _script(
        repo.root / ".git" / "caller.py",
        "import subprocess, sys\n"
        f"means = subprocess.run([{sys.executable!r}, '-m', 'project_kit', 'connections', "
        f"'run', {BUNDLES!r}, 'py'], input=b'{{}}', capture_output=True)\n"
        "sys.stdout.write(means.stdout.decode())\n",
    )
    run = command_runner.run_command(caller, [], cwd=repo.root, bound_seconds=8)
    assert run.ending is command_runner.Ending.ANSWERED, run.ending_described
    envelope = run.document
    assert envelope["ending"] == "overran"
    assert envelope["bound"]["source"] == "caller" and envelope["bound"]["seconds"] < 8
    assert "its caller had left" in envelope["why"]
