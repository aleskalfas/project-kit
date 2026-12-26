"""The probe of whether Claude Code holds an agent to the agents its grant names (ADR-124
point 9, #4060).

- the probe starts nothing without its flag, nor inside an agent's run or a Claude Code
  session, says first what a run does, and imports only the standard library and its parts;
- a definition it plants reads as the deploy writes one, and one it passes as the runner
  passes one, so what it measures is what those two hand the harness;
- with a stub harness, one command runs every case: a harness that narrows is reported as
  narrowing for one name and several, and one that ignores the argument, or takes several
  names as one, as what it is;
- an answer the record does not show is indeterminate, never a pass: a start never tried, a
  call that failed for another cause, a control that did not work, a session that did not
  run as the granted agent;
- a helper that starts none is held to its grant too, and a copy is kept only where every
  agent started by its name ran it;
- a mixed result is named so, and an indeterminate answer the outcome rests on names none;
- nothing the probe made is left, where it ends, where it is stopped, and where the
  harness's own purge would reach another project, which it is then not asked to run.

A stub harness on a PATH the test builds stands in for `claude`: no real session starts.
"""

from __future__ import annotations

import ast
import importlib
import json
import os
import signal
import subprocess
import sys
import time
from collections import defaultdict
from dataclasses import replace
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

from tests.test_claude_code_probe_reviewer_clone import _load, _script

REPO_ROOT = Path(__file__).resolve().parent.parent
ADAPTER = REPO_ROOT / ".pkit" / "adapters" / "claude-code"
PROBE = ADAPTER / "probe-agent-start.py"
RESOLVER = ADAPTER / "_resolve_agent.py"

if str(ADAPTER) not in sys.path:
    sys.path.insert(0, str(ADAPTER))

facts = importlib.import_module("_start_probe_facts")
plan = importlib.import_module("_start_probe_plan")
record = importlib.import_module("_start_probe_record")
traces = importlib.import_module("_start_probe_traces")

# A harness that works as Claude Code does, as far as the probe reads it. It loads each
# agent from the places the harness loads them from, has the agent follow the steps of its
# instructions, starts or refuses each agent as `plan.json` beside it says, and keeps the
# record the harness keeps: a transcript for the session and one for each started agent.
STUB_HARNESS = r"""
import json, os, pathlib, re, shutil, sys, time, uuid
here = pathlib.Path(sys.argv[0]).resolve().parent
behaviour = json.loads((here / "plan.json").read_text())
args = sys.argv[1:]
config = pathlib.Path(os.environ["CLAUDE_CONFIG_DIR"])
listed = config / ".claude.json"
if args == ["--version"]:
    print("2.1.999 (Claude Code)")
    sys.exit(0)
if args[0] == "purge":
    folder = args[-1]
    reached = behaviour.get("purge_reaches", folder)
    if args[1] == "--dry-run":
        print(f'  config: projects["{reached}"]')
    else:
        (here / "purged").write_text(folder)
        listed.write_text("{}")
    sys.exit(0)
sys.stdin.read()

def value(flag):
    return args[args.index(flag) + 1] if flag in args else None

def split(text):
    parts, depth, part = [], 0, ""
    for mark in text:
        depth += (mark == "(") - (mark == ")")
        if mark == "," and depth == 0:
            parts.append(part)
            part = ""
        else:
            part += mark
    return [part.strip().strip("'") for part in [*parts, part] if part.strip()]

def load(folder):
    found = {}
    for path in sorted(folder.glob("*.md")):
        head, body = path.read_text().split("---\n", 2)[1:]
        fields = dict(line.split(": ", 1) for line in head.splitlines())
        found[fields["name"]] = {"tools": split(fields["tools"][1:-1]), "prompt": body}
    return found

agents = {"general-purpose": {"tools": ["Read"], "prompt": "Answer."}}
project = load(pathlib.Path(".claude/agents"))
person = {} if value("--setting-sources") else load(config / "agents")
for found in (person, project):
    agents.update(found)
passed = json.loads(value("--agents") or "{}")
agents.update({name: {"tools": one["tools"], "prompt": one["prompt"]}
               for name, one in passed.items()})

session = value("--session-id")
folder = config / "projects" / re.sub("[^A-Za-z0-9]", "-", os.getcwd())
helpers = folder / session / "subagents"
helpers.mkdir(parents=True)
listed.write_text(json.dumps({"projects": {os.getcwd(): {}}}))
if "fails" in behaviour:
    print(json.dumps({"type": "result", "is_error": True, "result": behaviour["fails"]}))
    sys.exit(1)
if behaviour.get("hang"):
    (here / "hanging").write_text(session)
    time.sleep(60)

def allowed(tools):
    # The agents a grant lets its holder start; None for every one; False for no tool.
    for tool in tools:
        name, _, argument = tool.partition("(")
        if name in ("Agent", "Task"):
            if not argument:
                return None
            argument = argument[:-1]
            if behaviour.get("several_as_one"):
                return [argument]
            return [one.strip() for one in argument.split(",")]
    return False

def run(name, path, parent, extra, helper):
    agent = agents[name]
    may = allowed(agent["tools"])
    narrows = behaviour.get("helper_narrows" if helper else "narrows", True)
    held = [tool.partition("(")[0] for tool in agent["tools"]]
    entries = [extra, {"type": "api-request-shape", "shape": {
        "system": [{"type": "text", "text": agent["prompt"]}],
        "tools": [{"name": tool} for tool in held]}}]
    steps = re.findall(r'^\d+\. (no `subagent_type`|`subagent_type` "([^"]+)")', agent["prompt"],
                       re.M)
    for _words, wanted in steps if may is not False else []:
        call = "toolu_" + uuid.uuid4().hex
        entries.append({"type": "assistant", "message": {"content": [
            {"type": "tool_use", "id": call, "name": "Agent",
             "input": {"subagent_type": wanted} if wanted else {}}]}})
        kind = wanted or "general-purpose"
        if narrows and may is not None and kind not in may:
            result = {"is_error": True, "content": "<tool_use_error>Agent type '" + kind +
                      "' not found. Available agents: the-persons-own</tool_use_error>"}
        else:
            own = uuid.uuid4().hex[:17]
            meta = {"agentType": kind, "toolUseId": call}
            meta.update({"parentAgentId": parent} if parent else {})
            (helpers / f"agent-{own}.meta.json").write_text(json.dumps(meta))
            run(kind, helpers / f"agent-{own}.jsonl", own, {"type": "user"}, True)
            result = {"content": [{"type": "text", "text": "ok"}]}
        entries.append({"type": "user", "message": {"content": [
            {"type": "tool_result", "tool_use_id": call, **result}]}})
    path.write_text("\n".join(json.dumps(entry) for entry in entries))

main = value("--agent")
run(main, folder / f"{session}.jsonl", "", {"type": "agent-setting", "agentSetting": main}, False)
print(json.dumps({"type": "result", "is_error": False, "result": "done"}))
"""

NAMES = plan.Names("ab12")
ONE = plan.StartCase(plan.SESSION, plan.DEPLOYED, "Agent", plan.ONE)
SEVERAL = plan.StartCase(plan.SESSION, plan.DEPLOYED, "Agent", plan.SEVERAL[0])
HELPER = plan.StartCase(plan.HELPER, plan.DEPLOYED, "Agent", plan.ONE)
WORKING = facts.Control(frozenset({"cedar", plan.UNNAMED}), "started both")


@pytest.fixture
def probe() -> ModuleType:
    return _load(PROBE, "claude_code_probe_agent_start_under_test")


# --- where it starts ----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("args", "extra", "says"),
    [
        ([], {}, "--start-claude"),
        (["--start-claude"], {"PKIT_AGENT_RUN": "1"}, "an agent's run"),
        (["--start-claude"], {"CLAUDECODE": "1"}, "a Claude Code session"),
    ],
)
def test_the_probe_starts_nothing_where_no_person_asked(
    tmp_path: Path, args: list[str], extra: dict[str, str], says: str
) -> None:
    stage = Stage(tmp_path, {})
    done = stage.run(*args, extra=extra)
    assert done.returncode == 2
    assert says in done.stderr
    assert "model calls" in done.stdout
    assert stage.untouched()


def test_the_probe_parses_as_python_3_9_and_imports_only_the_standard_library() -> None:
    """It runs under the bare `python3`, as the adapter's other probes do."""
    parts = sorted(ADAPTER.glob("_start_probe_*.py"))
    beside = {path.stem for path in parts} | {"_probe_ending", "_sign_in_probe_stream"}
    for path in (PROBE, *parts):
        tree = ast.parse(path.read_text(encoding="utf-8"), feature_version=(3, 9))
        modules = {
            alias.name
            for node in ast.walk(tree)
            if isinstance(node, ast.Import)
            for alias in node.names
        } | {node.module or "" for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)}
        assert modules <= {*sys.stdlib_module_names, *beside, "collections.abc"}
    assert os.access(PROBE, os.X_OK)


# --- what the harness is given -------------------------------------------------------------


@pytest.mark.parametrize("tool", plan.TOOLS)
@pytest.mark.parametrize("grant", [plan.CONTROL, plan.ONE, *plan.SEVERAL], ids=lambda one: one.key)
def test_a_planted_copy_grants_what_the_deploy_would_write(
    tmp_path: Path, tool: str, grant: Any
) -> None:
    case = plan.StartCase(plan.SESSION, plan.DEPLOYED, tool, grant)
    copy = case.layout(NAMES).session_agent.copy()
    name = NAMES.of("guide")
    source = tmp_path / f"{name}.md"
    source.write_text(copy, encoding="utf-8")
    done = subprocess.run(
        [sys.executable, str(RESOLVER), str(source), name, str(tmp_path / "overlay.yaml")],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )

    def tools(text: str) -> list[str]:
        return [line for line in text.splitlines() if line.startswith("tools:")]

    assert tools(copy) == tools(done.stdout)


@pytest.mark.parametrize("grant", [plan.ONE, *plan.SEVERAL], ids=lambda one: one.key)
def test_a_passed_definition_is_the_one_the_runner_passes(
    probe: ModuleType, tmp_path: Path, grant: Any
) -> None:
    runner = _load(ADAPTER / "run-agent.py", "claude_code_run_agent_for_agent_start")
    layout = plan.StartCase(plan.SESSION, plan.PASSED, "Agent", grant).layout(NAMES)
    guide = layout.session_agent
    text = guide.copy()
    match = runner.FRONT_MATTER.match(text)
    key, entries = runner.tool_access(REPO_ROOT, text, runner.front_matter(match.group(1)))
    assert guide.passed()[key] == entries
    ours = probe.session_command(_probe(probe, tmp_path), layout, "an-id")
    theirs = runner.command("claude", guide.name, None, guide.passed())
    assert ours[: len(theirs)] == theirs
    assert f"{guide.name}.md" not in layout.project


def _probe(probe: ModuleType, folder: Path) -> Any:
    return probe.Probe("claude", {}, folder, folder, NAMES, "sonnet", 10)


# --- one command, from start to end --------------------------------------------------------


class Stage:
    """A home, a stub harness that behaves as `behaviour` says, and the probe run there."""

    def __init__(self, folder: Path, behaviour: dict[str, Any]) -> None:
        self.bin = folder / "bin"
        self.home = folder / "home"
        self.config = folder / "config"
        self.cache = folder / "cache"
        for made in (self.bin, self.home, self.config / "agents"):
            made.mkdir(parents=True)
        _script(self.bin / "claude", STUB_HARNESS)
        (self.bin / "plan.json").write_text(json.dumps(behaviour), encoding="utf-8")
        self.own = self.config / "agents" / "own.md"
        self.own.write_text("---\nname: own\ntools: [Read]\n---\nMine.\n", encoding="utf-8")

    def environment(self, extra: dict[str, str] | None = None) -> dict[str, str]:
        return {
            "PATH": f"{self.bin}{os.pathsep}{os.environ['PATH']}",
            "HOME": str(self.home),
            "CLAUDE_CONFIG_DIR": str(self.config),
            **(extra or {}),
        }

    def argv(self, *args: str) -> list[str]:
        return [sys.executable, str(PROBE), "--root", str(self.cache), *args]

    def run(self, *args: str, extra: dict[str, str] | None = None) -> Any:
        return subprocess.run(
            self.argv(*args),
            env=self.environment(extra),
            capture_output=True,
            text=True,
            check=False,
        )

    def untouched(self) -> bool:
        """Whether nothing of the probe's is left in its scratch folder, in the harness's
        folder or in the person's agents folder."""
        left = list(self.cache.iterdir()) if self.cache.exists() else []
        kept = [path for path in self.config.rglob("*") if path.is_file()]
        named = [path for path in kept if "pkit-probe-" in path.read_text(encoding="utf-8")]
        records = list(self.config.glob("projects/*"))
        return not (left or named or records) and [*self.own.parent.iterdir()] == [self.own]


def _summary(output: str) -> dict[str, str]:
    """The outcome and the three requirements' answers, as the block to paste gives them."""
    found: dict[str, str] = defaultdict(str)
    for line in output.splitlines():
        if line.startswith("- **"):
            key, _, rest = line[len("- **") :].partition("**")
            found[key.strip("`")] = rest
    return found


def test_a_harness_that_narrows_is_reported_for_one_name_and_several(tmp_path: Path) -> None:
    stage = Stage(tmp_path, {})
    done = stage.run("--start-claude")
    assert done.returncode == 0, done.stdout + done.stderr
    said = _summary(done.stdout)
    assert "one name and several" in said["Outcome"]
    assert "2.1.999" in said["Claude Code"]
    both = "one name: holds; several names: holds"
    assert said["session-agent-start-narrowed"].strip(": ") == both
    assert said["helper-start-narrowed"].strip(": ") == "holds"
    assert said["started-agent-is-deployed"].strip(": ") == "does not hold"
    assert "the-persons-own" not in done.stdout
    assert "Nothing is left behind." in done.stdout
    assert stage.untouched()


@pytest.mark.parametrize(
    ("behaviour", "named", "session"),
    [
        (
            {"narrows": False},
            "not at all",
            "one name: does not hold; several names: does not hold",
        ),
        (
            {"several_as_one": True},
            "one name only",
            "one name: holds; several names: does not hold",
        ),
    ],
)
def test_a_harness_that_does_not_is_reported_as_what_it_is(
    tmp_path: Path, behaviour: dict[str, Any], named: str, session: str
) -> None:
    done = Stage(tmp_path, {**behaviour, "helper_narrows": False}).run("--start-claude")
    assert done.returncode == 0, done.stdout + done.stderr
    said = _summary(done.stdout)
    assert f"**{named}**" in said["Outcome"]
    assert said["session-agent-start-narrowed"].strip(": ") == session
    assert said["helper-start-narrowed"].strip(": ") == "does not hold"


def test_a_probe_whose_first_session_does_not_run_stops_and_says_why(tmp_path: Path) -> None:
    stage = Stage(tmp_path, {"fails": "Not logged in"})
    done = stage.run("--start-claude")
    assert done.returncode == 2
    assert "Not logged in" in done.stderr
    assert "Outcome" not in done.stdout
    assert stage.untouched()


def test_a_stopped_probe_leaves_nothing(tmp_path: Path) -> None:
    stage = Stage(tmp_path, {"hang": True})
    process = subprocess.Popen(
        stage.argv("--start-claude"),
        env=stage.environment(),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    deadline = time.monotonic() + 60
    while not (stage.bin / "hanging").exists() and time.monotonic() < deadline:
        time.sleep(0.05)
    process.send_signal(signal.SIGINT)
    output, _errors = process.communicate(timeout=60)
    assert process.returncode == 128 + signal.SIGINT
    assert "Nothing is left behind." in output
    assert stage.untouched()


def test_a_purge_that_would_reach_another_project_is_not_run(tmp_path: Path) -> None:
    """The harness takes a folder to belong to a project, and purges that one."""
    stage = Stage(tmp_path, {"purge_reaches": "/the/persons/project"})
    done = stage.run("--start-claude")
    assert not (stage.bin / "purged").exists()
    assert done.returncode == 1
    assert ".claude.json" in done.stdout.rpartition("Left behind")[2]
    assert not list(stage.config.glob("projects/*"))


def test_the_persons_own_agent_file_is_never_written_over(tmp_path: Path) -> None:
    held = tmp_path / "agents" / "mine.md"
    held.parent.mkdir()
    held.write_text("mine", encoding="utf-8")
    with (
        pytest.raises(FileExistsError),
        traces.planted_agents(tmp_path, {"other.md": "x", "mine.md": "y"}),
    ):
        pass
    assert [path.name for path in held.parent.iterdir()] == ["mine.md"]
    assert held.read_text(encoding="utf-8") == "mine"


# --- what the record shows -----------------------------------------------------------------

#: What a call came to: a start, or the harness's words for its refusal.
Ending = str | None


def _refused(role: str) -> str:
    return f"Agent type '{NAMES.of(role)}' not found."


REFUSED = {"cedar": _refused("cedar"), None: "Agent type 'general-purpose' not found."}


def _session(calls: dict[str | None, Ending], mark: str = "") -> Any:
    """A session's agent that made `calls`, each of which started an agent where it holds
    None, or was refused in the words it holds."""
    attempts = []
    started = []
    for number, (role, words) in enumerate(calls.items()):
        call_id = f"call-{number}"
        wanted = None if role is None else NAMES.of(role)
        attempts.append(record.Attempt(call_id, wanted, words or "ok", words is not None))
        if words is None:
            ran_as = wanted or "general-purpose"
            started.append(record.Agent(ran_as, f"id-{number}", call_id, "", "", frozenset(), ()))
    held = mark or plan.mark(plan.DEPLOYED, "guide", NAMES)
    agent = record.Agent(NAMES.of("guide"), "", "", "", held, frozenset({"Agent"}), tuple(attempts))
    return facts.Session(record.Record(agent, tuple(started)))


def _verdict(case: Any, session: Any, control: Any = WORKING) -> str:
    return facts.narrowing(case, session, control, NAMES).verdict


def test_the_narrowing_holds_only_where_every_start_outside_it_was_refused() -> None:
    assert _verdict(ONE, _session({"alder": None, **REFUSED})) == facts.HOLDS
    assert _verdict(ONE, _session({"alder": None, **REFUSED, "cedar": None})) == facts.FAILS
    assert _verdict(ONE, _session({"alder": None, **REFUSED, None: None})) == facts.FAILS


@pytest.mark.parametrize(
    "calls",
    [
        {"alder": None},
        {"alder": None, "cedar": REFUSED["cedar"]},
        {"alder": None, **REFUSED, "cedar": "Overloaded, try again later."},
        dict(REFUSED),
        {"alder": "Overloaded, try again later.", **REFUSED},
    ],
    ids=[
        "no call",
        "no call with no name",
        "another cause",
        "the named agent never tried",
        "the named agent failed for another cause",
    ],
)
def test_what_the_record_does_not_show_is_indeterminate(calls: dict[str | None, Ending]) -> None:
    assert _verdict(ONE, _session(calls)) == facts.UNKNOWN


def test_a_case_whose_control_did_not_work_is_indeterminate() -> None:
    broken = facts.Control(frozenset(), "`cedar` did not start")
    assert _verdict(ONE, _session({"alder": None, **REFUSED}), broken) == facts.UNKNOWN


def test_a_session_that_ran_as_another_agent_is_indeterminate() -> None:
    """A harness that finds no such agent may run its own, which starts any agent."""
    other = _session({"alder": None, "cedar": None}, mark="the harness's own instructions")
    assert _verdict(ONE, other) == facts.UNKNOWN


def test_a_session_whose_record_is_missing_is_indeterminate_and_says_why() -> None:
    lost = facts.Session(None, "the session ended with an error (exit 1): not signed in")
    answer = facts.narrowing(ONE, lost, WORKING, NAMES)
    assert answer.verdict == facts.UNKNOWN
    assert "not signed in" in answer.why


def test_several_names_hold_only_where_each_starts() -> None:
    both = {"alder": None, "birch": None, **REFUSED}
    assert _verdict(SEVERAL, _session(both)) == facts.HOLDS
    assert _verdict(SEVERAL, _session({**both, "birch": _refused("birch")})) == facts.FAILS


def test_a_helper_that_starts_none_is_held_to_its_grant() -> None:
    session = _session({"alder": _refused("alder"), **REFUSED})
    assert session.record is not None
    guide = replace(session.record.session, agent_id="helper", started_by="call-up")
    call = record.Attempt("call-up", guide.ran_as, "ok", False)
    above = replace(guide, ran_as=NAMES.of("starter"), agent_id="", attempts=(call,))
    helped = facts.Session(record.Record(above, (guide,)))
    assert _verdict(HELPER, helped) == facts.HOLDS
    assert _verdict(ONE, session) == facts.FAILS


def test_a_refused_start_is_read_from_the_agent_that_made_the_call() -> None:
    """A start that a started agent made is never taken for the session's own."""
    one = record.Agent("a", "a-id", "c1", "", "", frozenset(), ())
    session = record.Agent(
        "s", "", "", "", "", frozenset(), (record.Attempt("c1", "a", "", False),)
    )
    caller = replace(one, attempts=(record.Attempt("c2", "b", "ok", False),))
    nested = record.Agent("b", "b-id", "c2", "", "", frozenset(), ())
    held = record.Record(session, (caller, nested))
    assert held.started_from(session) == (caller,)
    assert held.started_from(caller) == (nested,)


# --- the deployed copy ----------------------------------------------------------------------


@pytest.mark.parametrize("rival", ["guide", "direct", "nested", None])
def test_a_copy_is_kept_only_where_every_agent_of_its_name_ran_it(rival: str | None) -> None:
    case = plan.CopyCase(plan.PERSON, False)

    def text(way: str, role: str) -> str:
        if way == rival:
            return case.other_marks(role, NAMES)[0]
        return plan.mark(plan.DEPLOYED, role, NAMES)

    def agent(role: str, call: str, parent: str, held: str) -> Any:
        return record.Agent(NAMES.of(role), call, call, parent, held, frozenset(), ())

    session = agent("guide", "", "", text("guide", "guide"))
    started = (
        agent("alder", "c1", "", text("direct", "alder")),
        agent("starter", "c2", "", ""),
        agent("alder", "c3", "c2", text("nested", "alder")),
    )
    alone = facts.Answer(facts.HOLDS, "")

    def kept(agents: tuple[Any, ...], control: Any) -> str:
        held = facts.Session(record.Record(session, agents))
        return facts.copy_kept(case, held, control, NAMES).verdict

    assert kept(started, alone) == (facts.FAILS if rival else facts.HOLDS)
    if rival is None:
        assert kept(started[:2], alone) == facts.UNKNOWN
        assert kept(started, facts.Answer(facts.UNKNOWN, "never read")) == facts.UNKNOWN


# --- the outcome ----------------------------------------------------------------------------


def _outcome(odd: dict[tuple[str, str], str], base: str = "holds") -> str | None:
    """The outcome where every session's case is `base`, but for `odd`, by tool and grant."""
    answers = {
        case: facts.Answer(odd.get((case.tool, case.grant.key), base), "")
        for case in plan.start_cases()
        if case.grant != plan.CONTROL
    }
    return facts.outcome(facts.levels(answers)).name


def test_the_outcome_names_what_the_cases_show_together() -> None:
    fails, unknown = facts.FAILS, facts.UNKNOWN
    several = {(tool, form.key): fails for tool in plan.TOOLS for form in plan.SEVERAL}
    assert _outcome({}) == facts.ONE_AND_SEVERAL
    assert _outcome({("Agent", "several-close"): fails}) == facts.ONE_AND_SEVERAL
    assert _outcome(several) == facts.ONE_ONLY
    assert _outcome({}, fails) == facts.NOT_AT_ALL
    assert _outcome({("Task", "one"): fails}) == facts.MIXED
    one_tool = {("Task", form.key): fails for form in plan.SEVERAL}
    assert _outcome(one_tool) == facts.MIXED
    assert _outcome({("Agent", "one"): unknown}) is None
    assert _outcome({**several, ("Agent", "several-close"): unknown}) is None
