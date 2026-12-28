#!/usr/bin/env python3
"""The probe of a run's lock and of the boot the backbone gives (ADR-100 point 11, the item
ADR-125 adds).

A clone's register of runs tells that a run goes on by a lock where it cannot read the run's
processes (ADR-125 points 1 and 2). Before it rests on that, this probe confirms on each
platform, from where `pkit` runs there, that:

- a lock held by a run in one command of a session's shell reads as taken from another command
  of that shell and from a person's terminal, while the run's command or any run command it
  started goes on;
- it reads as free once the run is killed and the last run command it started has ended, though
  what those run commands started goes on;
- the boot `pkit recorded-process boot` gives reads the same from each.

It starts no agent and spends nothing. The runs are real `pkit agents run` commands, given a
stub adapter whose runner starts a program that sleeps, in place of a harness.

Three commands, started in any order:

    in the session's shell, in the background:  python3 probe-run-lock.py hold
    in the session's shell, as another command: python3 probe-run-lock.py watch --as session
    in a terminal of the person's own:          python3 probe-run-lock.py watch --as terminal

`hold` starts the run, takes it through its phases, ending one process at each, and waits at
each until both watchers have read the lock and the boot. It ends what it started, prints the
results and keeps them in `results.md`, in a new folder under `.agent-workspace/run-lock-probe/`
of this checkout, or under `--root`, which the three commands must share. It exits 0 only when
every fact was read and holds. `--readers session` leaves the terminal out, and the results say
that it was not read.
"""

from __future__ import annotations

import argparse
import contextlib
import ctypes
import fcntl
import functools
import json
import os
import platform
import shlex
import signal
import stat
import subprocess
import sys
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from _probe_ending import cleared_up

HERE = Path(__file__).resolve()
CHECKOUT = HERE.parents[3]
DEFAULT_ROOT = CHECKOUT / ".agent-workspace" / "run-lock-probe"

#: The places a reading comes from, each a watcher.
SESSION, TERMINAL = "session", "terminal"
READERS = (SESSION, TERMINAL)

#: The run's phases, in order: each one's name, what has ended by then, and whether the lock is
#: to read as taken.
RUNNING, CALLER_KILLED, ONE_LEFT, ENDED = "running", "caller-killed", "one-left", "ended"
PHASES = (
    (RUNNING, "nothing has ended", True),
    (CALLER_KILLED, "the run was killed, and its two run commands go on", True),
    (ONE_LEFT, "one run command was killed too, and the last goes on", True),
    (ENDED, "the last run command was killed, and what both started goes on", False),
)
DONE = "done"

#: How many run commands the run starts.
RUNS = 2
#: The longest a run goes on, should the probe be killed before it ends what it started.
LIMIT_SECONDS = 3600
#: How long a `pkit` call may take, the first building the checkout's environment.
PKIT_SECONDS = 180
#: How long the probe waits for a process it killed to let the lock go.
SETTLE_SECONDS = 15
#: How a watcher tries the lock: several times, since another watcher's own try holds it for
#: an instant. One try that takes it shows it free.
TRIES, BETWEEN_TRIES = 5, 0.2
POLL_SECONDS = 0.2

#: Where a stub runner writes what it is.
SEEN_ENV = "PKIT_PROBE_SEEN"
#: Set in every command a Claude Code session's shell runs, and what names its release there.
SESSION_ENV = "CLAUDECODE"
RELEASE_ENV = "AI_AGENT"

#: The stub runner: it starts a program, as a runner starts its harness, and says which process
#: is the run command's.
RUNNER = """#!{python}
import json, os, subprocess, sys, time
quiet = {{"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}}
sleep = "import time; time.sleep({limit})"
program = subprocess.Popen([sys.executable, "-c", sleep], **quiet)
seen = os.environ["{seen}"]
with open(seen + ".part", "w") as stream:
    json.dump({{"command": os.getppid(), "runner": os.getpid(), "program": program.pid}}, stream)
os.replace(seen + ".part", seen)
time.sleep({limit})
"""


# ---- files the commands share --------------------------------------------------------------


def write_json(path: Path, value: object) -> None:
    """Write `value` whole: a reader finds the file as it was or as it is now."""
    part = path.with_name(path.name + ".part")
    part.write_text(json.dumps(value, sort_keys=True), encoding="utf-8")
    os.replace(part, path)


def read_json(path: Path) -> Any | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def wait_for(ready: Callable[[], Any], seconds: float) -> Any:
    """What `ready` gives once it is true, or its last answer after `seconds`."""
    end = time.monotonic() + seconds
    while True:
        answer = ready()
        if answer or time.monotonic() > end:
            return answer
        time.sleep(POLL_SECONDS)


def make_project(folder: Path) -> None:
    """A project whose one adapter registers the stub runner. `pkit agents run` takes the
    runner of the project its folder is the root of, so no harness is reached."""
    adapter = folder / ".pkit" / "adapters" / "probe-stub"
    adapter.mkdir(parents=True)
    (folder / ".pkit" / "manifest.yaml").write_text(
        "backbone_version: 0.0.0\ncomponents:\n  - kind: adapter\n    name: probe-stub\n"
        "    manifest: .pkit/adapters/probe-stub/project/manifest.yaml\n",
        encoding="utf-8",
    )
    (adapter / "package.yaml").write_text(
        "schema_version: 1\ncomponent:\n  kind: adapter\n  name: probe-stub\n  version: 0.0.0\n"
        "commands:\n  run-agent:\n    script: run-agent.py\n    help: Start a sleeping program.\n",
        encoding="utf-8",
    )
    runner = adapter / "run-agent.py"
    runner.write_text(
        RUNNER.format(python=sys.executable, seen=SEEN_ENV, limit=LIMIT_SECONDS), encoding="utf-8"
    )
    runner.chmod(runner.stat().st_mode | stat.S_IXUSR)


# ---- the readings --------------------------------------------------------------------------


def try_lock(path: Path) -> str:
    """`taken` or `free`, as one try that never waits finds the lock, or why it was not tried."""
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError as exc:
        return f"not opened: {exc.strerror}"
    try:
        fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return "taken"
    except OSError as exc:
        return f"not tried: {exc.strerror}"
    finally:
        os.close(descriptor)
    return "free"


def read_lock(path: Path) -> str:
    """The lock over several tries: anything but `taken` once is the reading."""
    answer = "taken"
    for attempt in range(TRIES):
        if attempt:
            time.sleep(BETWEEN_TRIES)
        answer = try_lock(path)
        if answer != "taken":
            break
    return answer


def call_pkit(pkit: list[str], *args: str) -> tuple[str | None, str]:
    """What `pkit` printed, or None with why."""
    try:
        done = subprocess.run(
            [*pkit, *args],
            cwd=CHECKOUT,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=PKIT_SECONDS,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return None, str(exc)
    if done.returncode != 0:
        said = done.stderr.strip().splitlines()
        return None, f"exit {done.returncode}: {said[-1] if said else 'no reason given'}"
    return done.stdout.strip(), ""


def read_boot(pkit: list[str]) -> dict[str, str | None]:
    text, why = call_pkit(pkit, "recorded-process", "boot", "--json")
    if text is None:
        return {"boot": None, "why": why}
    try:
        document = json.loads(text)
        return {"boot": document["boot"], "why": document["why"]}
    except (ValueError, KeyError, TypeError):
        return {"boot": None, "why": f"no document of the boot: {text[:200]}"}


def confinement() -> str:
    """Whether the operating system holds this command in a sandbox, as far as it shows."""
    if sys.platform == "darwin":
        try:
            held = ctypes.CDLL(None).sandbox_check(os.getpid(), None, 0)
        except (OSError, AttributeError):
            return "not known"
        return "inside a sandbox" if held else "outside any sandbox"
    try:
        return f"process namespace {os.readlink('/proc/self/ns/pid')}"
    except OSError:
        return "not known"


def reading(lock: Path, pkit: list[str]) -> dict[str, Any]:
    return {
        "lock": read_lock(lock),
        **read_boot(pkit),
        "in_session": SESSION_ENV in os.environ,
        "harness": os.environ.get(RELEASE_ENV),
        "confinement": confinement(),
    }


# ---- a watcher -----------------------------------------------------------------------------


def current_run(root: Path) -> Path | None:
    """The newest run under `root` that has not finished."""
    states = sorted(root.glob("*/state.json"), key=lambda path: path.parent.name)
    for state in reversed(states):
        found = read_json(state)
        if found is not None and found["phase"] != DONE:
            return state.parent
    return None


def phase_after(run: Path, known: str) -> str | None:
    """The phase the run is in, once it is no longer `known`."""
    phase = (read_json(run / "state.json") or {}).get("phase")
    return phase if phase != known else None


def watch(root: Path, name: str, pkit: list[str], patience: float) -> int:
    run = wait_for(lambda: current_run(root), patience)
    if run is None:
        print(f"no run of the probe goes on under {root}", file=sys.stderr)
        return 1
    print(f"{name}: watching {run}", flush=True)
    known = ""
    while True:
        phase = wait_for(functools.partial(phase_after, run, known), patience)
        if phase is None:
            print(f"{name}: the run did not move on within {patience:g} s", file=sys.stderr)
            return 1
        if phase == DONE:
            print(f"{name}: done, the results are in {run / 'results.md'}")
            return 0
        known = phase
        seen = reading(run / "entry.lock", pkit)
        write_json(run / f"{phase}.{name}.json", seen)
        boot = seen["boot"] or f"not read ({seen['why']})"
        print(f"{name}: {phase}: the lock is {seen['lock']}, the boot {boot}", flush=True)


# ---- the run that holds the lock -----------------------------------------------------------


def be_the_caller(run: Path, pkit: list[str]) -> None:
    """Hold the lock as the review command would, pass it to each run command, and wait. It is
    killed before any of them ends, so it returns only where one could not run."""
    lock = run / "entry.lock"
    os.close(os.open(lock, os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600))
    held = os.open(lock, os.O_RDONLY | os.O_NOFOLLOW)
    fcntl.flock(held, fcntl.LOCK_EX | fcntl.LOCK_NB)
    options = ["--folder", str(run / "project"), "--limit", str(LIMIT_SECONDS)]
    options += ["--lock", str(held), "--json"]
    commands: list[subprocess.Popen[bytes]] = []
    for number in range(RUNS):
        with open(run / f"run-{number}.log", "wb") as log:
            command = subprocess.Popen(
                [*pkit, "agents", "run", "probe", *options],
                cwd=CHECKOUT,
                env={**os.environ, SEEN_ENV: str(run / f"run-{number}.json")},
                stdin=subprocess.PIPE,
                stdout=log,
                stderr=log,
                pass_fds=[held],
            )
        assert command.stdin is not None
        command.stdin.write(b"Sleep.")
        command.stdin.close()
        commands.append(command)
    while all(command.poll() is None for command in commands):
        time.sleep(POLL_SECONDS)
    for command in commands:
        command.terminate()


def end(kill: Callable[[int, int], None], pid: int) -> None:
    with contextlib.suppress(ProcessLookupError, PermissionError):  # it has ended
        kill(pid, signal.SIGKILL)


def end_left_runs(run: Path) -> None:
    """End what the run commands started, each runner's group, and any command still going."""
    for number in range(RUNS):
        started = read_json(run / f"run-{number}.json")
        if started is not None:
            end(os.kill, started["command"])
            end(os.killpg, started["runner"])


def hold(root: Path, readers: list[str], pkit: list[str], pkit_text: str, patience: float) -> int:
    run = root / f"{time.strftime('%Y%m%dT%H%M%S')}-{os.getpid()}"
    run.mkdir(parents=True)
    make_project(run / "project")
    with cleared_up() as clearing:
        clearing.callback(write_json, run / "state.json", {"phase": DONE})
        clearing.callback(end_left_runs, run)
        caller = subprocess.Popen(
            [sys.executable, str(HERE), "caller", "--run", str(run), "--pkit", pkit_text],
            stdin=subprocess.DEVNULL,
        )
        clearing.callback(caller.wait)
        clearing.callback(caller.kill)

        def runs() -> list[dict[str, int]]:
            found = [read_json(run / f"run-{number}.json") for number in range(RUNS)]
            return [each for each in found if each is not None]

        wait_for(lambda: len(runs()) == RUNS or caller.poll() is not None, PKIT_SECONDS)
        started = runs()
        if len(started) < RUNS or caller.poll() is not None:
            print(f"the runs did not start: see {run}/run-*.log", file=sys.stderr)
            return 1
        ending: dict[str, Callable[[], object]] = {
            CALLER_KILLED: lambda: (caller.kill(), caller.wait()),
            ONE_LEFT: lambda: end(os.kill, started[0]["command"]),
            ENDED: lambda: end(os.kill, started[1]["command"]),
        }
        print(f"hold: the run goes on in {run}; waiting for {' and '.join(readers)}", flush=True)
        for phase, _, taken in PHASES:
            if phase in ending:
                ending[phase]()
            if not taken:
                wait_for(lambda: try_lock(run / "entry.lock") == "free", SETTLE_SECONDS)
            write_json(run / "state.json", {"phase": phase})
            files = [run / f"{phase}.{name}.json" for name in readers]
            wait_for(lambda files=files: all(f.is_file() for f in files), patience)
        left = all(is_running(each[part]) for each in started for part in ("runner", "program"))
        facts = judge(run, readers, left)
        text = report(run, facts, pkit)
        (run / "results.md").write_text(text, encoding="utf-8")
        print(text)
        return 0 if all(verdict == "pass" for verdict, _, _ in facts) else 1


def is_running(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


# ---- the results ---------------------------------------------------------------------------


Fact = tuple[str, str, str]


def judge(run: Path, readers: list[str], left: bool) -> list[Fact]:
    """Each fact as its verdict (`pass`, `FAIL` or `not read`), what it says and what was seen."""
    facts: list[Fact] = []
    unread = False
    boots: dict[str, set[str]] = {}
    for name in READERS:
        for phase, says, taken in PHASES:
            seen = read_json(run / f"{phase}.{name}.json") if name in readers else None
            wanted = "taken" if taken else "free"
            fact = f"from the {name}, the lock is {wanted}: {says}"
            if seen is None:
                facts.append(("not read", fact, "no reading"))
                continue
            if seen["in_session"] != (name == SESSION):
                where = "in" if seen["in_session"] else "outside"
                facts.append(("not read", fact, f"the watcher ran {where} a session's shell"))
                continue
            verdict = "pass" if seen["lock"] == wanted else "FAIL"
            facts.append((verdict, fact, f"{seen['lock']}, {seen['confinement']}"))
            boots.setdefault(name, set()).add(seen["boot"] or f"not read ({seen['why']})")
            unread = unread or seen["boot"] is None
    outlived = "all of them go on" if left else "one had ended, so a free lock shows less"
    facts.append(
        ("pass" if left else "FAIL", "what the run commands started outlives them", outlived)
    )
    if unread or len(set().union(*boots.values())) > 1:
        verdict = "FAIL"
    else:
        verdict = "pass" if set(boots) == set(READERS) else "not read"
    shown = "; ".join(f"{name}: {', '.join(sorted(boots[name]))}" for name in boots)
    facts.append((verdict, "the boot reads the same from each", shown or "no reading"))
    return facts


def report(run: Path, facts: list[Fact], pkit: list[str]) -> str:
    version = call_pkit(pkit, "version")[0] or "pkit of a version not known"
    harness = (read_json(run / f"{RUNNING}.{SESSION}.json") or {}).get("harness")
    session = f"`{harness}`" if harness else "a harness it does not name"
    lines = [
        f"**The probe of a run's lock** on {platform.platform()}, {platform.machine()}, "
        f"{time.strftime('%Y-%m-%d')}, with `{version}`, in a session of {session}.",
        "",
        "| Verdict | Fact | Seen |",
        "|---|---|---|",
        *(f"| {verdict} | {fact} | {seen} |" for verdict, fact, seen in facts),
    ]
    return "\n".join(lines) + "\n"


# ---- the commands --------------------------------------------------------------------------


def default_pkit() -> str:
    """This checkout's own `pkit` where it is the methodology's source, else the installed one."""
    if (CHECKOUT / "pyproject.toml").is_file() and (CHECKOUT / "src" / "project_kit").is_dir():
        return shlex.quote(str(CHECKOUT / ".pkit" / "cli" / "pkit"))
    return "pkit"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    shared = argparse.ArgumentParser(add_help=False)
    shared.add_argument("--pkit", default=default_pkit(), help="the pkit to run, as shell words")
    shared.add_argument("--root", type=Path, default=DEFAULT_ROOT, help="the folder they share")
    shared.add_argument(
        "--patience", type=float, default=900, help="seconds to wait for the other commands"
    )
    commands = parser.add_subparsers(dest="command", required=True)
    holding = commands.add_parser("hold", parents=[shared], help="hold the lock, and report")
    holding.add_argument("--readers", nargs="+", choices=READERS, default=list(READERS))
    watching = commands.add_parser("watch", parents=[shared], help="read the lock and the boot")
    watching.add_argument("--as", dest="name", choices=READERS, required=True)
    calling = commands.add_parser("caller", parents=[shared], help="what `hold` starts")
    calling.add_argument("--run", type=Path, required=True)
    given = parser.parse_args(argv)
    pkit = shlex.split(given.pkit)
    if given.command == "caller":
        be_the_caller(given.run, pkit)
        return 0
    if given.command == "watch":
        return watch(given.root.resolve(), given.name, pkit, given.patience)
    return hold(given.root.resolve(), given.readers, pkit, given.pkit, given.patience)


if __name__ == "__main__":
    sys.exit(main())
