"""The working form of an agent run on the runner's side: an agent that edits and commits in
a clone the backbone keeps for its caller (ADR-073 points 1 to 5, ADR-134).

The runner (`run-agent.py`) passes here each request with a `working` block, and lends its
own functions, as the module *runner*. The block's `action` is one of:

- **`run`**: start the harness in the clone, under the settings `_working_settings.py`
  builds, and end what is left of it;
- **`ask`**: say each cause that would refuse a run, or its checks, and start nothing. It
  tests in a folder of its own, and writes nothing in the clone a resumed run goes on in;
- **`checks`**: run a build's checks in the clone's sandbox, with no harness;
- **`end`**: end what is left of a run and of its checks.

`run` and `ask` find the causes by one function, `_prepare`, so they never differ. Every
cause is found, never only the first.

It imports the standard library, Python 3.9's, as the runner.
"""

from __future__ import annotations

import contextlib
import json
import os
import secrets
import stat
import subprocess
import sys
import time
import uuid
from collections.abc import Callable
from pathlib import Path
from types import ModuleType
from typing import Any, NamedTuple

import _carried_rules as carried_rules
import _checks_sandbox as checks_sandbox
import _code_hosts as code_hosts
import _process_gate as process_gate
import _sandbox_processes as sandbox_processes
import _sign_in_working as sign_in_working
import _working_settings as working_settings
from _working_settings import Places

KEY = "working"

#: The harness releases the working form was tested on, its lowest and its highest, for
#: each platform (ADR-134 point 5). A platform with none refuses every working run. Only
#: the adapter's author widens one, once `probe-working-run.py` passes there.
TESTED_RANGES: dict[str, tuple[str, ...]] = {"linux": ()}

#: The run's own folder in its clone, and the folder in it for its temp files.
WORKSPACE = ".agent-workspace"
TEMP = ".tmp"

#: The tools of a definition that names none: a builder's.
DEFAULT_TOOLS = ("Read", "Glob", "Grep", "Edit", "Write", "Bash")

#: What the agent is told of its file tools, between its own instructions and the rules.
FILE_TOOLS_NOTE = (
    "In this run your file tools reach only the folder you work in. Read a file elsewhere, "
    "such as an installed library's, with a shell command your permissions allow."
)

_REQUEST_KEYS = frozenset(
    {"schema_version", "agent", "brief", "limit_seconds", "effort", carried_rules.KEY, KEY}
)
_SHAPE = ("project_root", "head", "folder", "records", "clone", "hosts", "tracker_host")
_BLOCK_KEYS = {
    "run": {
        *_SHAPE,
        "denies",
        "allow_once",
        "session_id",
        "pkit_folder",
        "run_id",
        "progress",
        "idle_seconds",
        "resume",
        "exchange",
    },
    "ask": {*_SHAPE, "denies", "allow_once", "session_id", "pkit_folder"},
    "checks": {*_SHAPE, "session_id", "run_id", "checks", "exchange"},
    "end": {*_SHAPE, "session_id", "run_id"},
}


class Refused(Exception):
    """The request is refused, with each cause."""

    def __init__(self, causes: list[str]) -> None:
        super().__init__("; ".join(causes))
        self.causes = causes


class _Ready(NamedTuple):
    """Everything a run starts with, once no cause refuses it."""

    harness: str
    settings: dict[str, Any]
    env: dict[str, str]
    run_name: str
    agents: str
    tools: tuple[str, ...]
    sandbox: checks_sandbox.Sandbox


class _Causes:
    """The causes found so far. `attempt` runs one step, and keeps why it failed."""

    def __init__(self, runner: ModuleType) -> None:
        self.found: list[str] = []
        self._failures = (runner.Refused, OSError, ValueError, subprocess.SubprocessError)

    def attempt(self, step: Callable[..., Any], *given: Any) -> Any:
        try:
            return step(*given)
        except self._failures as exc:
            self.found.append(str(exc))
            return None


# --- the request and the answer ---------------------------------------------------------


def read(text: str) -> dict[str, Any] | None:
    """The request, checked, where it is the working form's, or None. Raises `Refused`."""
    try:
        request = json.loads(text)
    except ValueError:
        return None
    if not isinstance(request, dict) or KEY not in request:
        return None
    working = request[KEY]
    action = working.get("action") if isinstance(working, dict) else None
    if request.get("schema_version") != 1 or action not in _BLOCK_KEYS:
        raise Refused([f"this runner reads no working request of the action {action!r}"])
    outside = sorted(set(request) - _REQUEST_KEYS)
    differing = sorted(set(working) ^ {"action", *_BLOCK_KEYS[action]})
    if outside or differing:
        named = ", ".join(outside + differing)
        raise Refused(
            [f"the request's keys are not those this runner reads: {named}. Run `pkit sync`"]
        )
    folders = [working[key] for key in ("project_root", "head", "folder", "records")]
    if action != "ask" or working["clone"] is not None:
        folders.append(working["clone"])
    for folder in folders:
        if not isinstance(folder, str) or not os.path.isabs(folder):
            raise Refused([f"the folder {folder!r} is not an absolute path"])
    if action == "run":
        problem = carried_rules.request_problem(request)
        if problem is not None:
            raise Refused([problem])
    return request


def document(
    ended: dict[str, Any], nothing_left: bool, session_id: str | None = None, **said: Any
) -> dict[str, Any]:
    """The answer: how it *ended*, and the working form's own part."""
    part = {"causes": [], "checks": [], "refused_calls_unread": None, **said}
    return {**ended, KEY: {"nothing_left": nothing_left, "session_id": session_id, **part}}


def _ended(ending: str, reason: str = "") -> dict[str, Any]:
    return {
        "schema_version": 1,
        "ending": ending,
        "exit_code": 0 if ending == "finished" else None,
        "output": "",
        "diagnostics": "",
        "reason": reason,
        "refused_calls": [],
        "start_report": None,
    }


def refused(causes: list[str]) -> dict[str, Any]:
    """The answer to a request refused before anything started."""
    return document(_ended("refused", "; ".join(causes)), False, causes=causes)


def run(runner: ModuleType, request: dict[str, Any], env: dict[str, str]) -> dict[str, Any]:
    """Do what the request asks, and answer it."""
    action = request[KEY]["action"]
    if action == "run":
        return _run(runner, request, env)
    if action == "ask":
        return _ask(runner, request, env)
    if action == "checks":
        return _checks(runner, request, env)
    return document(_ended("finished"), sandbox_processes.end_all(Path(request[KEY]["folder"])))


# --- the actions ------------------------------------------------------------------------


def _ask(runner: ModuleType, request: dict[str, Any], env: dict[str, str]) -> dict[str, Any]:
    """Each cause that would refuse the run or its checks. What it writes, it writes in the
    folder of the question, which the backbone removes: the clone of the run to resume may be
    gone, or be a live run's, so it is only looked at."""
    working = request[KEY]
    folder = Path(working["folder"])
    trial = folder / "trial"
    try:
        for made in (folder, trial):
            made.mkdir(mode=0o700, exist_ok=True)
    except OSError as exc:
        return refused([f"the question's own folder cannot be made: {exc}"])
    _, causes = _prepare(runner, request, env, _places(working, str(trial)), "the-question")
    if working["clone"] is not None:
        kept = _places(working, working["clone"])
        looked = _Causes(runner)
        for own in (kept.workspace, kept.temp):
            looked.attempt(_check_own, own)
        causes += looked.found
    return document(_ended("finished"), True, causes=causes)


def _run(runner: ModuleType, request: dict[str, Any], env: dict[str, str]) -> dict[str, Any]:
    """Run the agent. The limit counts from here, so what comes before counts against it."""
    working = request[KEY]
    deadline = time.monotonic() + request["limit_seconds"]
    gate = process_gate.Gate(working["exchange"])
    places = _places(working, working["clone"])
    ready, causes = _prepare(runner, request, env, places, working["run_id"])
    if ready is None:
        return refused(causes)
    folder = Path(places.folder)
    settings = folder / "settings.json"
    session = working["session_id"] if working["resume"] else str(uuid.uuid4())
    sandbox_processes.remember(folder, working["run_id"], places.clone)
    _write_new(runner, settings, json.dumps(ready.settings, indent=2) + "\n")
    with os.fdopen(os.open(working["progress"], runner.NEW_FILE_FLAGS, 0o600), "wb") as progress:

        def keep(line: bytes) -> None:
            _report(progress, line)

        stream = runner.Stream(ready.tools.__contains__, (working_settings.HOOK_EVENT,), keep)
        ended = runner.watch_with_temp_link(
            lambda _link: working_settings.command(
                runner,
                ready.harness,
                settings,
                ready.run_name,
                ready.agents,
                ",".join(ready.tools),
                ("--resume" if working["resume"] else "--session-id", session),
                request.get("effort"),
            ),
            places.clone,
            ready.env,
            places.temp,
            request["brief"],
            deadline,
            request["limit_seconds"],
            stream=stream,
            idle=working["idle_seconds"],
            gate=gate,
        )
    nothing_left = sandbox_processes.end_all(folder)
    reported = (stream.report or {}).get("session_id")
    if ended["ending"] == "not-started":
        session = None  # the backbone keeps no clone of a run that names no session
    return document(
        ended,
        nothing_left,
        reported if isinstance(reported, str) else session,
        refused_calls_unread=_unread(stream.result),
        causes=[ended["reason"]] if ended["ending"] in ("refused", "not-started") else [],
    )


def _checks(runner: ModuleType, request: dict[str, Any], env: dict[str, str]) -> dict[str, Any]:
    """Run the checks in turn, nothing of the run or of a check left before each. Where that
    cannot be confirmed, no further check runs."""
    working = request[KEY]
    gate = process_gate.Gate(working["exchange"])
    places = _places(working, working["clone"])
    folder = Path(places.folder)
    causes = _Causes(runner)
    runtime, release = _runtime(causes, env)
    _check_platform(runner, causes, env)
    causes.found += sign_in_working.refusals(env, sys.platform, None, release)
    causes.attempt(_check_hosts, working, env)
    sandbox = causes.attempt(_sandbox, runner, working, env, places, runtime, working["run_id"])
    if causes.found or sandbox is None:
        return refused(causes.found)
    nothing_left = sandbox_processes.end_all(folder)
    trial = checks_sandbox.trial(runner, sandbox) if nothing_left else None
    if trial is not None:
        return refused([trial])
    ended: list[dict[str, Any]] = []
    for check in working["checks"]:
        if nothing_left:
            ended.append(checks_sandbox.run(runner, sandbox, check, gate))
            nothing_left = sandbox_processes.end_all(folder)
        else:
            reason = "what is left of the run, or of a check, could not be confirmed ended"
            ended.append(checks_sandbox.ending(check, checks_sandbox.DID_NOT_RUN, reason=reason))
    return document(_ended("finished"), nothing_left, working["session_id"], checks=ended)


# --- what would refuse a run --------------------------------------------------------------


def _prepare(
    runner: ModuleType, request: dict[str, Any], env: dict[str, str], places: Places, marker: str
) -> tuple[_Ready | None, list[str]]:
    """Everything the run starts with, or None, and each cause that refuses it."""
    working = request[KEY]
    causes = _Causes(runner)
    _check_platform(runner, causes, env)
    harness = causes.attempt(runner.find_harness, env)
    version = None
    if harness is not None:
        asking = working_settings.environment(runner, env, places, harness, marker)
        version = causes.attempt(runner.harness_version, harness, asking, places.head)
    if version is not None:
        causes.attempt(_check_range, runner, version)
    runtime, release = _runtime(causes, env)
    shown = None if version is None else ".".join(str(part) for part in version)
    causes.found += sign_in_working.refusals(env, sys.platform, shown, release)
    causes.attempt(_check_hosts, working, env)
    definition = causes.attempt(_definition, runner, request, env, places)
    sandbox = causes.attempt(_sandbox, runner, working, env, places, runtime, marker)
    settings = None
    if version is not None and sandbox is not None:
        settings = causes.attempt(_settings, runner, request, env, places, version)
    if sandbox is not None and runtime is not None and not causes.found:
        trial = causes.attempt(checks_sandbox.trial, runner, sandbox)
        causes.found += [] if trial is None else [trial]
    if causes.found or harness is None or settings is None or definition is None:
        return None, causes.found
    run_name, agents, tools = definition
    run_env = working_settings.environment(runner, env, places, harness, marker)
    return _Ready(harness, settings, run_env, run_name, agents, tools, sandbox), []


def _check_platform(runner: ModuleType, causes: _Causes, env: dict[str, str]) -> None:
    """Find a platform the form was never tested on, or one with no sandbox. On Linux no
    command has to run outside the sandbox, as `uv` has to on macOS (ADR-073 point 3)."""
    if sys.platform not in TESTED_RANGES:
        causes.found.append(
            f"a working run is not tested on {sys.platform}, so none runs there (ADR-134 point 5)"
        )
        return
    gap = runner.sandbox_gap(sys.platform, env.get("PATH", ""))
    if gap is not None:
        causes.found.append(f"the harness cannot sandbox the run: {gap} (ADR-073 point 3)")


def _check_range(runner: ModuleType, version: tuple[int, int, int]) -> None:
    """Refuse a harness outside the working form's tested range for the platform."""
    tested = TESTED_RANGES.get(sys.platform)
    if tested is None:
        return  # the platform is the cause
    shown = ".".join(str(part) for part in version)
    if not tested:
        raise ValueError(
            f"no harness version is tested for a working run on {sys.platform}, {shown} "
            "among them: the range is empty until the adapter's author runs the probe "
            "(probe-working-run.py) and widens it (ADR-134 point 5)"
        )
    low, high = (tuple(int(part) for part in bound.split(".")) for bound in tested)
    if not low <= version <= high:
        raise ValueError(
            f"the harness's version {shown} lies outside the range a working run was tested "
            f"on for {sys.platform}, {tested[0]} to {tested[1]} (ADR-134 point 5)"
        )


def _runtime(causes: _Causes, env: dict[str, str]) -> tuple[str | None, str | None]:
    """The checks' sandbox runtime and its release, or why there is none."""
    runtime = checks_sandbox.find_runtime(env)
    if runtime is None:
        causes.found.append(
            f"the sandbox runtime the checks run in, `{checks_sandbox.RUNTIME}`, is not on PATH"
        )
        return None, None
    release = checks_sandbox.release_of(runtime, env)
    if release is None:
        causes.found.append(f"`{runtime} --version` printed no release")
    return runtime, release


def _check_hosts(working: dict[str, Any], env: dict[str, str]) -> None:
    """Refuse a host where the credentials of a remote of the caller's clone, or of the
    work tracker, reach. Git shows each remote's address as it uses it, a push's too."""
    shown = subprocess.run(
        ["git", "remote", "-v"],
        cwd=working["project_root"],
        env=env,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        timeout=30,
        check=False,
    )
    if shown.returncode != 0:
        raise ValueError("git does not say what the remotes of the caller's clone are")
    addresses = [
        line.partition("\t")[2].rpartition(" (")[0]
        for line in shown.stdout.decode("utf-8", errors="replace").splitlines()
    ]
    remotes = [host for host in map(code_hosts.host_of, addresses) if host is not None]
    found = code_hosts.problems(working["hosts"], remotes, working["tracker_host"])
    if found:
        raise ValueError("; ".join(found) + " (ADR-073 point 3)")


def _definition(
    runner: ModuleType, request: dict[str, Any], env: dict[str, str], places: Places
) -> tuple[str, str, tuple[str, ...]]:
    """The run's own name for the agent, its definition as the command line carries it, and
    its tools, from the default branch's head."""
    head = Path(places.head)
    path = os.pathsep.join((request[KEY]["pkit_folder"], env.get("PATH", "")))
    asking = {**env, "PATH": path}
    definition = runner.checked_definition(
        head,
        request["agent"],
        request.get("effort"),
        runner.resolver_of(head),
        asking,
    )
    tools = tuple(definition.get("tools", DEFAULT_TOOLS))
    left = [tool for tool in tools if tool not in definition.get("disallowedTools", ())]
    name = runner.RUN_AGENT_PREFIX + secrets.token_hex(8)
    told = {**definition, "prompt": f"{definition['prompt']}\n\n{FILE_TOOLS_NOTE}"}
    if carried_rules.KEY in request:
        told = carried_rules.added_to(told, request[carried_rules.KEY])
    return name, runner.agents_argument(name, told), tuple(left)


def _sandbox(
    runner: ModuleType,
    working: dict[str, Any],
    env: dict[str, str],
    places: Places,
    runtime: str | None,
    marker: str,
) -> checks_sandbox.Sandbox:
    """What the checks run under (ADR-073 point 5), and the folders it and the run write."""
    Path(places.folder).mkdir(mode=0o700, exist_ok=True)
    _make_own(places)
    settings = working_settings.head_settings(places.head)
    denied = working_settings.denied_reads(places, env, settings)
    means = sign_in_working.means(env, sys.platform)
    run_env = working_settings.environment(runner, env, places, "", marker)
    return checks_sandbox.Sandbox(
        runtime or "",
        places.clone,
        places.temp,
        tuple(working["hosts"]),
        tuple(dict.fromkeys((*denied, *means.check_denies))),
        working_settings.without_sign_in(runner, run_env),
        Path(places.folder),
    )


def _settings(
    runner: ModuleType,
    request: dict[str, Any],
    env: dict[str, str],
    places: Places,
    version: tuple[int, int, int],
) -> dict[str, Any]:
    means = sign_in_working.means(env, sys.platform)
    return working_settings.build(runner, request, places, env, version, means)


# --- the run's folders and files -----------------------------------------------------------


def _places(working: dict[str, Any], clone: str) -> Places:
    clone = os.path.realpath(clone)
    workspace = os.path.join(clone, WORKSPACE)
    return Places(
        project_root=working["project_root"],
        head=working["head"],
        clone=clone,
        workspace=workspace,
        temp=os.path.join(workspace, TEMP),
        folder=working["folder"],
        records=working["records"],
    )


def _make_own(places: Places) -> None:
    """Make the run's own folders in its clone, never the clone itself: raises `OSError`
    where that is gone, and `ValueError` where one of them leads elsewhere."""
    for folder in (places.workspace, places.temp):
        with contextlib.suppress(FileExistsError):
            os.mkdir(folder, mode=0o700)
        _check_own(folder)


def _check_own(folder: str) -> None:
    """Raise `ValueError` where what lies at *folder* is no folder of its own, as a link an
    earlier run of the clone left would be. Nothing there passes."""
    try:
        held = os.lstat(folder)
    except FileNotFoundError:
        return
    if not stat.S_ISDIR(held.st_mode):
        raise ValueError(f"the run's own folder {folder} leads elsewhere, or is no folder")


def _write_new(runner: ModuleType, path: Path, text: str) -> None:
    with os.fdopen(os.open(path, runner.NEW_FILE_FLAGS, 0o600), "w", encoding="utf-8") as stream:
        stream.write(text)


def _report(progress: Any, line: bytes) -> None:
    """Add one event of the harness's, with its time, to the run's progress file."""
    try:
        event = json.loads(line.decode("utf-8", errors="replace"))
    except ValueError:
        return
    progress.write(json.dumps({"time": time.time(), "event": event}).encode("utf-8") + b"\n")
    progress.flush()


def _unread(result: dict[str, Any] | None) -> str | None:
    """Why the harness's report of the calls it refused cannot be read whole, or None."""
    if result is None:
        return "the harness ended before it reported the refused calls"
    listed = result.get("permission_denials")
    if not isinstance(listed, list):
        return "the harness's result lists no refused calls"
    for call in listed:
        if not isinstance(call, dict) or not isinstance(call.get("tool_name"), str):
            return "the harness's report of the refused calls holds one that cannot be read"
    return None
