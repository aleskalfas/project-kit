"""Tests for a command a slot's entry names that reads over the network (#3990;
COR-077; ADR-122): the declaration's two values on each kind of command; a
slot's acceptance and whether a person's decision rests on it; the judgement's
refusal of a networked command on a slot that does not accept it, read from a
project's entry whatever type the slot's schema gives its declaration field;
the means, which starts a networked command without the part of the offline
marker a command reads, save in a call held offline, where it starts nothing;
a confined agent run held offline; and what the status report, `pkit
connections resolve` and the install plan show."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

import pytest
from click.testing import CliRunner

from project_kit import capability_plans as cp
from project_kit import connections as cx
from project_kit import data_points as dp
from project_kit import friction_discovery as fd
from project_kit import package_validate as pv
from project_kit import provisioning, run_rules, validators, write_categories
from project_kit import slot_commands as sc
from project_kit.backbone_schemas import load_backbone_schema
from project_kit.cli import main
from tests import test_slot_commands as sl
from tests.adopter_repo import AdopterRepo, MakeAdopterRepo

REPO = Path(__file__).resolve().parent.parent
BUNDLES = sl.BUNDLES
MORE = f"{sl.ROLE}:more"
BUNDLE = sl.BUNDLE
ACCEPTS = {"person-decision": False}

# The means runs an entry's command as a process of its own: how it starts, with
# which environment, and whether it starts at all, are what these tests check.
RUNS = pytest.mark.process("the means runs the entry's command: its environment is the point")


@pytest.fixture
def repo(make_adopter_repo: MakeAdopterRepo, monkeypatch: pytest.MonkeyPatch) -> AdopterRepo:
    monkeypatch.delenv("PKIT_OFFLINE", raising=False)
    monkeypatch.delenv("UV_OFFLINE", raising=False)
    return make_adopter_repo()


# --- staging ------------------------------------------------------------------


def _definer(
    repo: AdopterRepo,
    *,
    networked: dict[str, Any] | None = None,
    schema: dict[str, Any] | None = None,
    inert: str = "fail",
    name: str = sl.DEFINER,
    points: tuple[str, ...] = (BUNDLES,),
) -> None:
    """The slot's definer: each point at version 1, union, accepting networked
    commands where `networked` says so."""
    declared: dict[str, Any] = {}
    for address in points:
        point: dict[str, Any] = {
            "schema_version": 1,
            "schema": "bundles.schema.json",
            "description": "The bundles of checks.",
            "combination": "union",
            "inert": inert,
        }
        if networked is not None:
            point["networked"] = networked
        declared[address] = point
    sl._stage(
        repo,
        name,
        {"roles": [sl.ROLE], "extension-points": {"accepts": declared}},
        schema=schema,
    )


def _log(repo: AdopterRepo) -> Path:
    return repo.root / ".git" / "networked-runs.log"


def _recording(repo: AdopterRepo, then: str = "print('[]')\n") -> str:
    """A body that records the two parts of the offline marker it was started with."""
    return (
        "import json, os, subprocess, sys\n"
        "sys.stdin.read()\n"
        f"with open({str(_log(repo))!r}, 'a') as log:\n"
        "    log.write(json.dumps([os.environ.get('PKIT_OFFLINE'),"
        " os.environ.get('UV_OFFLINE')]) + '\\n')\n" + then
    )


def _bundle(
    repo: AdopterRepo,
    entries: list[dict[str, Any]],
    *,
    commands: dict[str, tuple[object, str]] | None = None,
    name: str = BUNDLE,
    points: tuple[str, ...] = (BUNDLES,),
) -> Path:
    """A capability contributing `entries` to each point, registering each command
    as `{name: (declaration, body)}`: by default `check`, declared networked."""
    commands = commands if commands is not None else {"check": ("networked", "print('[]')\n")}
    leaves: dict[str, Any] = {}
    for command, (declaration, _body) in commands.items():
        leaf: dict[str, Any] = {"script": f"scripts/{command}.py", "help": command}
        if declaration is not None:
            leaf["query-contract"] = declaration
        leaves[command] = leaf
    cap_dir = sl._stage(
        repo,
        name,
        {
            "extensions": {
                "contributes": [
                    {"point": point, "schema_version": 1, "value": entries} for point in points
                ]
            }
        },
        commands=leaves,
    )
    for command, (_declaration, body) in commands.items():
        sl._script(cap_dir / "scripts" / f"{command}.py", _recording(repo, body))
    return cap_dir


def _calling(address: str, entry: str, out: Path, then: str = "print('[]')\n") -> str:
    """A body that calls the means on `address`'s `entry` and keeps its envelope."""
    return (
        f"means = subprocess.run([{sys.executable!r}, '-m', 'project_kit', 'connections', "
        f"'run', {address!r}, {entry!r}], input=b'{{}}', capture_output=True)\n"
        f"open({str(out)!r}, 'a').write(json.dumps({{'envelope': json.loads(means.stdout),"
        f" 'stderr': means.stderr.decode()}}) + '\\n')\n" + then
    )


def _runs(repo: AdopterRepo) -> list[list[str | None]]:
    log = _log(repo)
    return [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []


def _calls(out: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in out.read_text().splitlines()]


PY = {"id": "py", "run": "check", "bound": 10}


# --- the means: started online, or held offline ---------------------------------------


@pytest.mark.parametrize("marker", [None, ""], ids=["no-marker", "empty-marker"])
@RUNS
def test_a_networked_command_on_an_accepting_slot_starts_without_the_marker_a_command_reads(
    repo: AdopterRepo, monkeypatch: pytest.MonkeyPatch, marker: str | None
) -> None:
    if marker is not None:
        monkeypatch.setenv("PKIT_OFFLINE", marker)
    _definer(repo, networked=ACCEPTS)
    _bundle(repo, [PY])
    code, envelope, stderr = sl._run("py")
    assert code == 0 and envelope is not None, envelope
    assert envelope["ending"] == "answered"
    assert envelope["read"]["networked"] is True
    # The part a command reads is removed, the part holding its dependencies kept.
    assert _runs(repo) == [[None, "1"]]
    assert stderr.splitlines()[0].startswith(f"pkit connections run: {BUNDLES} entry 'py' runs")


@pytest.mark.parametrize("value", ["1", "yes"])
def test_under_a_marker_a_person_set_a_networked_command_is_not_started(
    repo: AdopterRepo, monkeypatch: pytest.MonkeyPatch, value: str
) -> None:
    monkeypatch.setenv("PKIT_OFFLINE", value)
    _definer(repo, networked=ACCEPTS)
    _bundle(repo, [PY])
    code, envelope, stderr = sl._run("py")
    assert code == 1 and envelope is not None
    assert (envelope["ending"], envelope["refusal"], envelope["output"]) == (
        "not-started",
        None,
        None,
    )
    assert envelope["read"]["networked"] is True
    assert "PKIT_OFFLINE" in envelope["why"]
    assert stderr == ""  # no line announcing a run
    assert _runs(repo) == []


def test_a_caller_in_the_means_own_process_holds_its_call_offline(repo: AdopterRepo) -> None:
    _definer(repo, networked=ACCEPTS)
    _bundle(repo, [PY])
    run = sc.run_entry(repo.root, BUNDLES, "py", b"{}", held_offline=True)
    assert run.ending is sc.RunEnding.NOT_STARTED
    assert run.runnable is not None and run.runnable.networked
    assert "its caller holds it offline" in run.why
    assert _runs(repo) == []


@RUNS
def test_an_offline_command_on_a_networked_slot_runs_offline_marked(repo: AdopterRepo) -> None:
    _definer(repo, networked=ACCEPTS)
    _bundle(repo, [PY], commands={"check": (True, "print('[]')\n")})
    code, envelope, _ = sl._run("py")
    assert code == 0 and envelope is not None
    assert envelope["read"]["networked"] is False
    assert _runs(repo) == [["1", "1"]]


@RUNS
def test_a_networked_entrys_command_reaches_another_networked_slot_and_an_offline_ones_does_not(
    repo: AdopterRepo,
) -> None:
    out = repo.root / ".git" / "inner.jsonl"
    _definer(repo, networked=ACCEPTS, points=(BUNDLES, MORE))
    _bundle(
        repo,
        [
            PY,
            {"id": "online", "run": "online", "bound": 60},
            {"id": "offline", "run": "offline", "bound": 60},
        ],
        commands={
            "check": ("networked", "print('[]')\n"),
            "online": ("networked", _calling(MORE, "py", out)),
            "offline": (True, _calling(MORE, "py", out)),
        },
        points=(BUNDLES, MORE),
    )
    for entry in ("online", "offline"):
        code, envelope, _ = sl._run(entry)
        assert code == 0 and envelope is not None, envelope
    online, offline = _calls(out)
    assert online["envelope"]["ending"] == "answered"
    assert offline["envelope"]["ending"] == "not-started"
    assert offline["envelope"]["read"]["networked"] is True
    assert offline["stderr"] == ""


# --- the means inside a run held offline ------------------------------------------------

CALLER = "caller"
DATA = "pkit::calling:data"


def _caller(repo: AdopterRepo, body: str) -> Path:
    """A capability whose `call` command, declared offline, runs `body`: named by a
    validator, a command filler of a point it defines, and nothing else."""
    cap_dir = sl._stage(
        repo,
        CALLER,
        {
            "roles": ["pkit::calling"],
            "extension-points": {
                "accepts": {
                    DATA: {
                        "schema_version": 1,
                        "schema": "data.schema.json",
                        "description": "Data.",
                        "combination": "single",
                    }
                }
            },
            "extensions": {
                "contributes": [{"point": DATA, "schema_version": 1, "command": "call"}]
            },
        },
        commands={"call": {"script": "scripts/call.py", "help": "Call.", "query-contract": True}},
    )
    (cap_dir / "schemas" / "data.schema.json").write_text('{"type": "array"}', encoding="utf-8")
    sl._script(cap_dir / "scripts" / "call.py", "import json, subprocess, sys\n" + body)
    return cap_dir


@pytest.mark.parametrize(
    "engine", ["validator", "filler", "resolver", "default-query"], ids=lambda e: e
)
@pytest.mark.process(
    "an engine runs a query that calls the means: the inherited marker is the point"
)
def test_a_networked_call_from_inside_a_query_an_engine_runs_is_not_started(
    repo: AdopterRepo, engine: str
) -> None:
    out = repo.root / ".git" / "inner.jsonl"
    answers = {
        "validator": "print(json.dumps({'summary': [], 'findings': []}))\n",
        "filler": "print(json.dumps({'schema_version': 1, 'value': []}))\n",
        "resolver": "print(json.dumps({'files': []}))\n",
        "default-query": "print(json.dumps({'paths': []}))\n",
    }
    _definer(repo, networked=ACCEPTS)
    _bundle(repo, [PY])
    cap_dir = _caller(repo, _calling(BUNDLES, "py", out, then=answers[engine]))
    if engine == "validator":
        query = validators.QueryCommand(cap_dir / "scripts" / "call.py", "call", True, "here")
        query.run(repo.root)
    elif engine == "filler":
        dp.resolve_data_points(repo.root)
    elif engine == "resolver":
        resolver = fd.ResolverCommand(
            "kind", CALLER, "call", query_contract=True, script=cap_dir / "scripts" / "call.py"
        )
        fd.run_resolver(repo.root, resolver, "value", ())
    else:
        category = write_categories.WriteCategory(
            f"{CALLER}.notes", CALLER, "writer", "call", cap_dir
        )
        write_categories.ask(repo.root, category)
    (call,) = _calls(out)
    assert call["envelope"]["ending"] == "not-started"
    assert call["envelope"]["read"]["networked"] is True
    assert call["stderr"] == ""
    assert _runs(repo) == []


# --- the judgement: a slot that does not accept it ----------------------------------------


def test_a_capabilitys_networked_entry_on_a_slot_that_does_not_accept_it_makes_its_filler_inert(
    repo: AdopterRepo,
) -> None:
    _definer(repo)
    _bundle(repo, [PY])
    resolution = dp.resolve_data_points(repo.root)
    point = resolution.point(BUNDLES)
    assert point is not None and point.outcome is dp.Outcome.INERT_FAIL
    (filler,) = point.fillers
    reason = "carries the declaration's networked value (`query-contract: networked`)"
    assert reason in filler.reason and "accepts no command that reads over" in filler.reason
    (finding,) = resolution.findings
    assert finding.severity is validators.Severity.ERROR
    assert BUNDLES in finding.message and "entry 'py'" in finding.message
    assert "'check'" in finding.message and reason in finding.message
    assert sl._resolve_json(repo)["outcome"] == "inert-fail"
    status = CliRunner().invoke(main, ["connections", "resolve", BUNDLES])
    assert reason in status.stdout
    _code, envelope, _ = sl._run("py")
    assert envelope is not None and envelope["refusal"] == "point-unresolved"
    assert _runs(repo) == []


MINE = "checks/mine.py"


def _mine(declaration: object = "networked", **changes: Any) -> dict[str, Any]:
    return {"id": "mine", "file": MINE, "query-contract": declaration, "bound": 10, **changes}


def test_a_projects_networked_entry_on_a_slot_that_does_not_accept_it_is_set_aside(
    repo: AdopterRepo,
) -> None:
    _definer(repo)
    sl._project_file(repo, MINE, "import sys\nsys.stdin.read()\nprint('[]')\n")
    sl._filler(repo, [_mine()])
    resolution = dp.resolve_data_points(repo.root)
    point = resolution.point(BUNDLES)
    assert point is not None and point.resolved
    (aside,) = point.set_aside
    assert aside.id == "mine"
    assert f"names the file {MINE!r}, whose `query-contract` carries the declaration's" in (
        aside.reason
    )
    (finding,) = resolution.findings
    assert BUNDLES in finding.message and "entry 'mine'" in finding.message
    assert [a["id"] for a in sl._resolve_json(repo)["set_aside"]] == ["mine"]
    _code, envelope, _ = sl._run("mine")
    assert envelope is not None and envelope["refusal"] == "entry-set-aside"


# The shipped slots whose entries name commands, each with a project's entry its
# schema admits, and the address and prefix it is staged under here.
SHIPPED = {
    "landing-checks": (
        REPO / ".pkit/capabilities/project-management/schemas/landing-checks.schema.json",
        {"id": "project.mine", "name": "Mine", "file": MINE, "bound": 10},
    ),
    "code-checks-bundles": (
        REPO / ".pkit/capabilities/software-engineering/schemas/code-checks-bundles.schema.json",
        {
            "id": "project.mine",
            "covers": ["**/*.py"],
            "tools": [{"name": "mine", "reads": "file", "line": None}],
            "file": MINE,
            "bound": 10,
        },
    ),
}


@pytest.mark.parametrize("slot", sorted(SHIPPED))
@pytest.mark.parametrize("accepts", [False, True], ids=["not-accepting", "accepting"])
def test_a_projects_networked_entry_on_a_shipped_slots_schema_reaches_the_judgement(
    repo: AdopterRepo, slot: str, accepts: bool
) -> None:
    schema_file, entry = SHIPPED[slot]
    _definer(
        repo,
        schema=json.loads(schema_file.read_text(encoding="utf-8")),
        networked=ACCEPTS if accepts else None,
    )
    sl._project_file(repo, MINE, "import sys\nsys.stdin.read()\nprint('[]')\n")
    undeclared = {key: value for key, value in entry.items() if key != "file"} | {
        "id": "project.bare",
        "file": MINE,
    }
    sl._filler(repo, [{**entry, "query-contract": "networked"}, undeclared])
    point = sl._point(repo)
    reasons = {aside.id: aside.reason for aside in point.set_aside}
    # The schema still refuses an entry without the declaration field.
    assert "networked" not in reasons.pop("project.bare")
    if accepts:
        assert reasons == {}
        (admitted,) = point.entries
        assert (admitted.id, admitted.networked) == ("project.mine", True)
    else:
        # Reported by the judgement alone, never by the schema's boolean typing.
        assert list(reasons) == ["project.mine"]
        assert "accepts no command that reads over the network" in reasons["project.mine"]
        assert "is not of type 'boolean'" not in reasons["project.mine"]


# --- the definer's declaration ---------------------------------------------------------


@pytest.fixture
def schema() -> dict[str, Any]:
    return load_backbone_schema(REPO, pv.SCHEMA_KIND)


def _component(tmp_path: Path, companion: dict[str, Any]) -> Path:
    root = tmp_path / "demo"
    (root / "scripts").mkdir(parents=True)
    for script in ("check.py", "ask.py"):
        (root / "scripts" / script).write_text("", encoding="utf-8")
    (root / "schemas").mkdir()
    (root / "schemas" / "bundles.schema.json").write_text(json.dumps(companion), encoding="utf-8")
    return root


def _package(point: dict[str, Any], **more: Any) -> dict[str, Any]:
    return {
        "schema_version": 1,
        "component": {"kind": "capability", "name": "demo", "version": "0.1.0"},
        "description": "A demo.",
        "requires_backbone": ">=1.0.0,<2.0.0",
        "commands": {
            "check": {
                "script": "scripts/check.py",
                "help": "Check.",
                "query-contract": "networked",
            },
            "ask": {"script": "scripts/ask.py", "help": "Ask."},
        },
        "connections": {
            "roles": [sl.ROLE],
            "extension-points": {
                "accepts": {
                    BUNDLES: {
                        "schema_version": 1,
                        "schema": "bundles.schema.json",
                        "description": "Bundles.",
                        "combination": "union",
                        **point,
                    }
                }
            },
        },
        **more,
    }


def _validate(
    raw: dict[str, Any], schema: dict[str, Any], component: Path
) -> list[pv.PackageFinding]:
    return pv.validate_package(raw, schema, component_dir=component, expected_name="demo")


def _errors(findings: list[pv.PackageFinding]) -> dict[str, str]:
    return {f.path: f.message for f in findings if f.severity is pv.Severity.ERROR}


ACCEPTED = f"/connections/extension-points/accepts/{BUNDLES.replace('/', '~1')}"


def test_the_package_schema_takes_the_acceptance_and_the_networked_value(
    schema: dict[str, Any], tmp_path: Path
) -> None:
    component = _component(tmp_path, sl._schema())
    raw = _package({"networked": {"person-decision": False}})
    assert _errors(_validate(raw, schema, component)) == {}


def test_the_acceptance_on_a_point_whose_entries_name_no_command_is_an_error(
    schema: dict[str, Any], tmp_path: Path
) -> None:
    component = _component(tmp_path, {"type": "array", "items": {"type": "object"}})
    raw = _package({"networked": {"person-decision": False}})
    errors = _errors(_validate(raw, schema, component))
    assert list(errors) == [f"{ACCEPTED}/networked"]
    assert "marks no command its entries name" in errors[f"{ACCEPTED}/networked"]


def test_a_person_decision_slot_whose_marks_admit_project_files_is_an_error(
    schema: dict[str, Any], tmp_path: Path
) -> None:
    component = _component(tmp_path, sl._schema())
    raw = _package({"networked": {"person-decision": True}})
    errors = _errors(_validate(raw, schema, component))
    assert list(errors) == [f"{ACCEPTED}/networked"]
    assert "admits no project's own file" in errors[f"{ACCEPTED}/networked"]


def test_a_person_decision_slot_whose_marks_admit_project_files_does_not_resolve(
    repo: AdopterRepo,
) -> None:
    _definer(repo, networked={"person-decision": True})
    _bundle(repo, [PY])
    point = sl._point(repo)
    assert point.outcome is dp.Outcome.DEFINER_DEFECT
    assert "a person's decision rests on its answer" in point.why
    _code, envelope, _ = sl._run("py")
    assert envelope is not None and envelope["refusal"] == "point-unresolved"
    assert _runs(repo) == []


def test_a_projects_file_on_a_well_declared_person_decision_slot_is_set_aside(
    repo: AdopterRepo,
) -> None:
    no_files = {**sl.MARKS, "project-files": False}
    _definer(
        repo, networked={"person-decision": True}, schema=sl._schema(sl._entry_schema(no_files))
    )
    _bundle(repo, [PY])
    sl._filler(repo, [{"id": "mine", "run": "check", "file": MINE, "bound": 10}])
    point = sl._point(repo)
    assert point.resolved and [e.id for e in point.entries] == ["py"]
    (aside,) = point.set_aside
    assert "the point admits no project's file" in aside.reason


def test_two_providers_at_one_version_that_disagree_on_the_acceptance_are_reported(
    repo: AdopterRepo,
) -> None:
    _definer(repo, networked=ACCEPTS)
    _definer(repo, name="floor-b", networked={"person-decision": True})
    wiring = cx.resolve_wiring(repo.root)
    found = [f for f in wiring.findings if f.path.endswith("/networked")]
    assert sorted(f.file.parent.name for f in found) == ["floor", "floor-b"]
    for finding in found:
        assert finding.severity is pv.Severity.ERROR
        assert "different acceptances of commands that read over the network" in finding.message
        assert "'floor'" in finding.message and "'floor-b'" in finding.message


# --- the commands that stay offline ---------------------------------------------------


def _offline_kinds(raw: dict[str, Any]) -> dict[str, Any]:
    """`raw` with the networked `check` named by a validator, a command filler, an
    anchor kind's resolver, a write category's default query and a question."""
    raw["validators"] = {"checks": {"command": "check"}}
    raw["connections"]["extensions"] = {
        "contributes": [{"point": BUNDLES, "schema_version": 1, "command": "check"}]
    }
    raw["connections"]["extension-points"]["accepts"][BUNDLES]["question"] = "check"
    raw["friction"] = {"kinds": {"thing": {"command": "check"}}}
    return raw


def test_the_networked_value_is_reported_on_each_command_that_must_stay_offline(
    schema: dict[str, Any], tmp_path: Path
) -> None:
    component = _component(tmp_path, sl._schema())
    raw = _offline_kinds(_package({}))
    errors = _errors(_validate(raw, schema, component))
    networked = "carries the declaration's networked value (`query-contract: networked`)"
    assert networked in errors["/validators/checks/command"]
    assert networked in errors["/connections/extensions/contributes/0/command"]
    assert networked in errors["/friction/kinds/thing/command"]
    assert "(`query-contract: networked`)" in errors[f"{ACCEPTED}/question"]


def test_reads_beside_the_networked_value_is_reported_at_the_leaf(
    schema: dict[str, Any], tmp_path: Path
) -> None:
    component = _component(tmp_path, sl._schema())
    raw = _package({})
    raw["commands"]["check"]["reads"] = ["history"]
    errors = _errors(_validate(raw, schema, component))
    assert "beside the declaration's networked value" in errors["/commands/check/reads"]


def test_each_engine_refuses_a_networked_command_before_it_runs(repo: AdopterRepo) -> None:
    script = repo.root / "never.py"
    validator = validators.QueryCommand(script, "check", False, "here", networked=True)
    (finding,) = validator.run(repo.root).findings
    assert "networked value" in finding.message
    resolver = fd.ResolverCommand("thing", "demo", "check", networked=True, script=script)
    refusal = fd.refuse_resolver_without_query_contract(resolver)
    assert refusal is not None and "networked value" in refusal
    cap_dir = _bundle(repo, [])
    category = write_categories.WriteCategory(f"{BUNDLE}.notes", BUNDLE, "writer", "check", cap_dir)
    answer = write_categories.ask(repo.root, category)
    assert isinstance(answer, write_categories.NoAnswer) and "networked value" in answer.reason
    assert _runs(repo) == []


def test_a_networked_command_is_provisioned_and_left_out_of_an_agent_runs_queries(
    repo: AdopterRepo,
) -> None:
    _bundle(repo, [], commands={"check": ("networked", ""), "plain": (True, "")})
    provisioned = {q.reference for q in provisioning.query_commands(repo.root, component=BUNDLE)}
    assert provisioned == {"check", "plain"}
    words = {q.words for q in run_rules.queries(repo.root, leaving_out="none")}
    assert (BUNDLE, "plain") in words and (BUNDLE, "check") not in words


def test_a_confined_runs_reading_commands_leave_out_the_means() -> None:
    assert ("connections", "run") not in run_rules.READING_COMMANDS
    projected = run_rules.view(REPO, "project-management:fix-drift", "living-docs")
    assert not isinstance(projected, str), projected
    call = ["pkit", "connections", "run", BUNDLES, "py"]
    allowed = [rule["command"] for rule in projected.allow if "command" in rule]
    assert ["pkit", "connections", "resolve"] in allowed
    assert not any(call[: len(command)] == command for command in allowed)


# --- what a person sees -------------------------------------------------------------------


def test_status_and_resolve_name_the_networked_slot_and_each_entrys_command(
    repo: AdopterRepo,
) -> None:
    _definer(repo, networked=ACCEPTS)
    _bundle(
        repo,
        [PY, {"id": "js", "run": "plain", "bound": 10}],
        commands={"check": ("networked", ""), "plain": (True, "")},
    )
    document = sl._resolve_json(repo)
    assert document["networked"] == {"person_decision": False}
    assert {e["id"]: e["networked"] for e in document["entries"]} == {"py": True, "js": False}
    shown = CliRunner().invoke(main, ["connections", "resolve", BUNDLES]).stdout
    assert "accepts commands that read over the network; its answer backs no person's decision" in (
        shown
    )
    assert "py — bundle-py; reads over the network" in shown
    assert "js — bundle-py; needs no network" in shown


@pytest.mark.parametrize(
    ("person_decision", "text"),
    [
        (True, "networked: its answer backs a person's decision"),
        (False, "networked: its answer backs no person's decision"),
    ],
)
def test_a_plan_says_whether_a_networked_slots_answer_backs_a_persons_decision(
    person_decision: bool, text: str
) -> None:
    assert cp._networked_text(cx.Networked(person_decision)) == text


def test_the_install_plan_names_the_networked_slot_its_connections_and_commands(
    repo: AdopterRepo, tmp_path: Path
) -> None:
    _definer(repo, networked=ACCEPTS)
    candidate_dir = tmp_path / BUNDLE
    candidate_dir.mkdir()
    package: dict[str, Any] = {
        "schema_version": 2,
        "component": {"kind": "capability", "name": BUNDLE, "version": "0.1.0"},
        "description": "A bundle.",
        "requires_backbone": ">=0.0.0",
        "commands": {
            "check": {
                "script": "scripts/check.py",
                "help": "Check.",
                "query-contract": "networked",
            },
            "plain": {"script": "scripts/plain.py", "help": "Plain.", "query-contract": True},
        },
        "connections": {
            "extensions": {"contributes": [{"point": BUNDLES, "schema_version": 1, "value": [PY]}]}
        },
    }
    candidate = cp.Candidate(BUNDLE, "incubated-in-repo", False, candidate_dir, package)
    plan = cp.plan_install(repo.root, candidate)
    assert plan.networked_commands == ("check",)
    (made,) = plan.diff.made
    assert made.networked
    text = cp.render_install_plan(plan)
    assert f"{BUNDLE} contributes {BUNDLES} → {sl.DEFINER}, networked:" in text
    assert "check — declares it reads over the network" in text


def test_the_install_plan_names_a_networked_slot_the_candidate_defines(
    repo: AdopterRepo, tmp_path: Path
) -> None:
    candidate_dir = tmp_path / "definer"
    (candidate_dir / "schemas").mkdir(parents=True)
    (candidate_dir / "schemas" / "bundles.schema.json").write_text(json.dumps(sl._schema()))
    package = _package({"networked": {"person-decision": False}})
    package["component"]["name"] = "definer"
    package["commands"] = {}
    candidate = cp.Candidate("definer", "incubated-in-repo", False, candidate_dir, package)
    plan = cp.plan_install(repo.root, candidate)
    (defined,) = plan.diff.points_defined
    assert defined.networked == cx.Networked(False)
    assert "networked: its answer backs no person's decision" in cp.render_install_plan(plan)


@pytest.mark.process("the networked command asks the acting-account reading in a pkit of its own")
def test_a_networked_command_started_online_asks_the_acting_account_reading(
    repo: AdopterRepo, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    asked = tmp_path / "asked"
    bin_dir = tmp_path / "bin"
    sl._script(bin_dir / "gh", f"open({str(asked)!r}, 'w').write('asked')\nraise SystemExit(1)\n")
    monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ['PATH']}")
    out = repo.root / ".git" / "account.json"
    reading = (
        f"read = subprocess.run([{sys.executable!r}, '-m', 'project_kit', 'account', 'read',"
        f" '--json'], capture_output=True)\n"
        f"open({str(out)!r}, 'w').write(read.stdout.decode())\n"
        "print('[]')\n"
    )
    _definer(repo, networked=ACCEPTS)
    _bundle(repo, [PY], commands={"check": ("networked", reading)})
    code, envelope, _ = sl._run("py")
    assert code == 0 and envelope is not None, envelope
    assert asked.exists()  # the reading asked the service, as outside any query
    assert json.loads(out.read_text()).get("cause") != "offline"
