#!/usr/bin/env python3
"""The probe of the session a command runs in and of a recorded process (ADR-100 point 11, its
first three items).

A clone's register of runs counts a run as the agent's where the command finds the harness
session whose shell runs it, and names processes to tell when they end (ADR-100 points 6 and 9).
Before it rests on that, this probe confirms on each platform, from where `pkit` runs there,
that:

- the adapter's declaration, `session.yaml`, finds the session from the session's shell and from
  a helper's, and none from a person's terminal, and the process it names ends with the session;
- a process's name, as the backbone gives it, tells a process that goes on from one that ended,
  from another that took its id, and from one in another process space, and two processes that
  read one process give one name;
- a command can show that the process declared is its session's by more than its id, by the
  draft in `_session_probe_processes.py` (ADR-125 point 3).

The third item, a lock released when its holder is killed, is `probe-run-lock.py`'s, which
`--run-lock` runs in the session this probe starts.

One command needs no session, and starts no agent:

    python3 probe-session.py names

The others share a folder and may start in any order. The first two run in one session, the
second by a helper it starts, and the third in a terminal of the person's own:

    python3 probe-session.py read --as session
    python3 probe-session.py read --as helper
    python3 probe-session.py watch

`read --as session` goes on until the terminal has read it. `watch --until-end` then waits for
the person to end that session. `watch --start-claude` needs no session: it starts a short one of
its own, which signs in and spends, has it run both readings, and sees it end.

The results are printed and kept in `results.md` or `names.md`, under
`.agent-workspace/session-probe/` of this checkout, or under `--root`. A command exits 0 only
where each fact it reads holds. No result holds a path, an address or a value of the environment
but the harness's release.
"""

from __future__ import annotations

import argparse
import os
import shlex
import shutil
import subprocess
import sys
import time
import uuid
from pathlib import Path
from typing import Any

import _session_probe_start as own_session
from _probe_ending import cleared_up
from _probe_places import (
    CHECKOUT,
    FAIL,
    NOT_READ,
    PASS,
    RELEASE_ENV,
    SESSION_ENV,
    Fact,
    confinement,
    default_pkit,
    machine_line,
    read_json,
    table,
    wait_for,
    write_json,
)
from _session_probe_names import judge_names
from _session_probe_processes import (
    PROCESS_ENV,
    PROGRAM_ENV,
    ancestors,
    compared,
    descent,
    name_of,
    session_document,
    state_of,
)

HERE = Path(__file__).resolve()
RUN_LOCK = HERE.with_name("probe-run-lock.py")
DEFAULT_ROOT = CHECKOUT / ".agent-workspace" / "session-probe"

#: The places a reading comes from.
SESSION, HELPER, TERMINAL = "session", "helper", "terminal"
#: Each place's reading, and what the session and the terminal read of each other.
READINGS = {place: f"{place}.json" for place in (SESSION, HELPER, TERMINAL)}
OF_TERMINAL, OF_SESSION = "session-reads-terminal.json", "terminal-reads-session.json"

#: The marker of an agent's run (ADR-066 point 8), in which no session is started.
RUN_MARKER = "PKIT_AGENT_RUN"
START_FLAG = "--start-claude"


# ---- the readings --------------------------------------------------------------------------


def reading(place: str, pkit: list[str]) -> dict[str, Any]:
    """What this command finds of the session it runs in, and its own process's name."""
    document = session_document(pkit)
    value = os.environ.get(PROCESS_ENV, "")
    declared = int(value) if value.isdigit() else None
    shown, shown_why = descent(declared, os.environ.get(PROGRAM_ENV))
    own, own_why = name_of(pkit, os.getpid())
    return {
        "place": place,
        "in_session": SESSION_ENV in os.environ,
        "harness": os.environ.get(RELEASE_ENV),
        "confinement": confinement(),
        "found": document["found"],
        "why": document["why"],
        "declared": declared,
        "process": document["process"],
        "process_why": document["process_why"],
        "shown": shown,
        "shown_why": shown_why,
        "own": own,
        "own_why": own_why,
        "id": uuid.uuid4().hex,
    }


def of_reader(path: Path, reader: dict[str, Any]) -> dict[str, Any] | None:
    """The answer at `path`, once it is of this reading and not of an earlier one."""
    answer = read_json(path)
    return answer if answer is not None and answer["of"] == reader["id"] else None


def read_here(root: Path, place: str, pkit: list[str], patience: float) -> int:
    """A reading from the session's shell or a helper's. The session's then goes on, so the
    terminal reads a process that lives, until each has read the other."""
    seen = reading(place, pkit)
    print(f"{place}: {found_text(seen)}", flush=True)
    if place == HELPER:
        write_json(root / READINGS[HELPER], seen)
        return 0
    with cleared_up() as clearing:
        clearing.callback((root / READINGS[SESSION]).unlink, missing_ok=True)
        write_json(root / READINGS[SESSION], seen)
        print("session: waiting for the terminal", flush=True)
        terminal = wait_for(lambda: read_json(root / READINGS[TERMINAL]), patience)
        if terminal is None:
            print("session: no terminal read it in time", file=sys.stderr)
            return 1
        write_json(root / OF_TERMINAL, {"of": terminal["id"], **read_other(terminal, pkit)})
        if wait_for(lambda: of_reader(root / OF_SESSION, seen), patience) is None:
            print("session: the terminal did not read it in time", file=sys.stderr)
            return 1
        print("session: done")
        return 0


def read_other(other: dict[str, Any], pkit: list[str]) -> dict[str, str]:
    """How the process of another place's command, which goes on, reads from here."""
    if other["own"] is None:
        return {"state": "not read", "why": other["own_why"] or "it has no name"}
    state, why = state_of(pkit, other["own"])
    return {"state": state, "why": why}


def found_text(seen: dict[str, Any]) -> str:
    if not seen["found"]:
        return f"no session found: {seen['why']}"
    return f"a session found, its process {seen['declared']}, {seen['confinement']}"


# ---- the terminal --------------------------------------------------------------------------


def watch(root: Path, pkit: list[str], pkit_text: str, given: argparse.Namespace) -> int:
    """The terminal's reading, and the verdict on each fact."""
    if given.start_claude:
        root = root / f"{time.strftime('%Y%m%dT%H%M%S')}-{os.getpid()}"
        root.mkdir()
    here = reading(TERMINAL, pkit)
    print(f"terminal: {found_text(here)}", flush=True)
    if here["own"] is None:
        print(f"the backbone names no process here: {here['own_why']}", file=sys.stderr)
        return 1
    with cleared_up() as clearing:
        clearing.callback((root / READINGS[TERMINAL]).unlink, missing_ok=True)
        write_json(root / READINGS[TERMINAL], here)
        started = lock = None
        if given.start_claude:
            if given.run_lock:
                lock = watch_run_lock(root, pkit_text)
                clearing.callback(end_process, lock)
            started = own_session.start(
                given.harness,
                root,
                session_commands(root, pkit_text, given.run_lock),
                [HERE, RUN_LOCK],
            )
            clearing.callback(end_process, started)
        print("terminal: waiting for the session", flush=True)

        def session_reading() -> dict[str, Any] | None:
            return read_json(root / READINGS[SESSION])

        wait_for(
            lambda: session_reading() or (started is not None and started.poll() is not None),
            given.patience,
        )
        session = session_reading()
        if session is None:
            where = f": see {root / own_session.ANSWER}" if started else ""
            print(f"no session was read{where}", file=sys.stderr)
            return 1
        seen = read_session(session, pkit, started)
        write_json(root / OF_SESSION, {"of": session["id"], **seen["other"]})
        seen["from_session"] = wait_for(lambda: of_reader(root / OF_TERMINAL, here), given.patience)
        print("terminal: waiting for the helper", flush=True)
        helper = wait_for(
            lambda: (
                helper_of(root, session) or (started is not None and started.poll() is not None)
            ),
            given.patience,
        )
        if not isinstance(helper, dict):
            helper = read_json(root / READINGS[HELPER])
        ended = started is not None and has_ended(started)
        seen["end"] = read_end(seen, pkit, given, ended)
        facts = judge({SESSION: session, HELPER: helper, TERMINAL: here}, seen)
        text = report(facts, session, pkit, own_session.cost(root) if started else None)
        (root / "results.md").write_text(text, encoding="utf-8")
        print(f"\n{text}\nkept in {root / 'results.md'}")
        if lock is not None:
            has_ended(lock)
            print_run_lock(root)
        return 0 if all(verdict == PASS for verdict, _, _ in facts) else 1


def helper_of(root: Path, session: dict[str, Any]) -> dict[str, Any] | None:
    """The helper's reading, once it is of this session and not of one read earlier."""
    helper = read_json(root / READINGS[HELPER])
    return helper if helper is not None and helper["declared"] == session["declared"] else None


def read_session(
    session: dict[str, Any], pkit: list[str], started: subprocess.Popen[bytes] | None
) -> dict[str, Any]:
    """What the terminal reads of the session's process and of its command, while both live."""
    declared = session["declared"]
    name, why = name_of(pkit, declared) if declared else (None, "no process is declared")
    seen: dict[str, Any] = {
        "name": name,
        "alive": state_of(pkit, name) if name else ("not read", why or "it has no name"),
        "other": read_other(session, pkit),
        "same": None,
        "is_started": None,
    }
    if name and session["process"]:
        seen["same"] = compared(pkit, name, session["process"])
    if started is not None and declared:
        seen["is_started"] = started.pid in (declared, *(ancestors(declared) or ()))
    return seen


def read_end(
    seen: dict[str, Any], pkit: list[str], given: argparse.Namespace, ended: bool
) -> tuple[str, str] | None:
    """How the session's process reads once the session has ended, or None where nobody waited."""
    name = seen["name"]
    if name is None or not (ended or given.until_end):
        return None
    if not ended:
        print("terminal: every reading is taken. End the session now, by `/exit`.", flush=True)
        wait_for(lambda: state_of(pkit, name)[0] != "running", given.patience)
    return state_of(pkit, name)


def has_ended(process: subprocess.Popen[bytes]) -> bool:
    """Whether a process the probe started ended by itself, waited on for a session's time."""
    try:
        process.wait(timeout=own_session.SESSION_SECONDS)
    except subprocess.TimeoutExpired:
        return False
    return True


def end_process(process: subprocess.Popen[bytes]) -> None:
    process.terminate()
    try:
        process.wait(timeout=30)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()


# ---- the commands of the session the probe starts ------------------------------------------


def session_commands(root: Path, pkit_text: str, run_lock: bool) -> own_session.Commands:
    def command(script: Path, folder: Path, *args: str) -> str:
        shared = ["--root", str(folder), "--pkit", pkit_text]
        return shlex.join([sys.executable, str(script), *args, *shared])

    session = command(HERE, root, "read", "--as", SESSION)
    helper = command(HERE, root, "read", "--as", HELPER)
    if not run_lock:
        return own_session.Commands(session, helper)
    folder = root / "run-lock"
    watching = command(RUN_LOCK, folder, "watch", "--as", SESSION)
    return own_session.Commands(
        session, f"{helper} && {watching}", command(RUN_LOCK, folder, "hold")
    )


def watch_run_lock(root: Path, pkit_text: str) -> subprocess.Popen[bytes]:
    """The run-lock probe's reading from the terminal, beside this one."""
    folder = root / "run-lock"
    folder.mkdir()
    command = [sys.executable, str(RUN_LOCK), "watch", "--as", TERMINAL]
    with open(root / "run-lock.log", "wb") as log:
        return subprocess.Popen(
            [*command, "--root", str(folder), "--pkit", pkit_text],
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=log,
        )


def print_run_lock(root: Path) -> None:
    results = sorted((root / "run-lock").glob("*/results.md"))
    if not results:
        print(f"the probe of a run's lock left no results: see {root / 'run-lock.log'}")
        return
    print(f"\n{results[-1].read_text(encoding='utf-8')}\nkept in {results[-1]}")


# ---- the verdicts --------------------------------------------------------------------------


def judge(places: dict[str, dict[str, Any] | None], seen: dict[str, Any]) -> list[Fact]:
    """Each fact as its verdict (`pass`, `FAIL` or `not read`), what it says and what was seen."""
    session, helper, terminal = places[SESSION], places[HELPER], places[TERMINAL]
    assert session is not None and terminal is not None
    one_space = session["confinement"] == terminal["confinement"] or sys.platform == "darwin"
    facts: list[Fact] = []

    def add(says: str, holds: bool | None, what: str) -> None:
        facts.append((NOT_READ if holds is None else PASS if holds else FAIL, says, what))

    def placed(reader: dict[str, Any], inside: bool, holds: bool) -> bool | None:
        return holds if reader["in_session"] == inside else None

    found = placed(session, True, bool(session["found"] and session["declared"]))
    if found and seen["is_started"] is not None:
        found = seen["is_started"]
    add("a command the session's shell runs finds the session", found, found_text(session))
    says = "a command a helper's shell runs finds the same session"
    if helper is None:
        add(says, None, "no reading")
    else:
        same = bool(helper["found"]) and helper["declared"] == session["declared"]
        add(says, placed(helper, True, same), found_text(helper))
    add(
        "a command in the person's terminal finds none",
        placed(terminal, False, terminal["found"] is False),
        found_text(terminal),
    )
    state, why = seen["alive"]
    add("the session's process reads as running while it goes on", state == "running", why)
    end = seen["end"]
    says = "it reads as ended once the session has ended"
    add(says, end and end[0] == "ended", end[1] if end else "nobody waited for its end")

    from_session = seen["from_session"] or {"state": "not read", "why": "no reading"}
    for reader, other, read in (
        ("terminal", "session's command", seen["other"]),
        ("session", "terminal's command", from_session),
    ):
        where = "in the reader's process space" if one_space else "in another process space"
        wanted = "running" if one_space else "cannot-tell"
        says = f"from the {reader}, the {other}, {where} and going on, reads as {wanted}"
        holds = None if read["state"] == "not read" else read["state"] == wanted
        add(says, holds, f"{read['state']}: {read['why']}")
    if one_space:
        same = seen["same"]
        says = "the session and the terminal give the session's process one name"
        add(says, same and same[0] == "one", same[1] if same else session["process_why"])
    for place, reader in ((SESSION, session), (HELPER, helper)):
        if one_space:
            says = f"from the {place}, the declared process is shown to be the session's"
        else:
            says = f"from the {place}, no process is taken for the session's, in another space"
        if reader is None or reader["shown"] is None:
            add(says, None, reader["shown_why"] if reader else "no reading")
            continue
        named = "names it" if reader["process"] else "gives it no name"
        add(says, reader["shown"] == one_space, f"{reader['shown_why']}; the backbone {named}")
    return facts


def report(facts: list[Fact], session: dict[str, Any], pkit: list[str], cost: str | None) -> str:
    harness = f"`{session['harness']}`" if session["harness"] else "a harness it does not name"
    title = machine_line("The probe of the session", pkit)
    lines = [f"{title}, in a session of {harness}.", "", *table(facts)]
    if cost is not None:
        lines += ["", f"The probe started the session: {cost}."]
    return "\n".join(lines) + "\n"


def names(root: Path, pkit: list[str], seconds: float) -> int:
    facts = judge_names(pkit, seconds)
    title = machine_line("The probe of a process's name", pkit)
    text = "\n".join([f"{title}, {confinement()}.", "", *table(facts)]) + "\n"
    (root / "names.md").write_text(text, encoding="utf-8")
    print(f"{text}\nkept in {root / 'names.md'}")
    return 0 if all(verdict == PASS for verdict, _, _ in facts) else 1


# ---- the commands --------------------------------------------------------------------------


def refusal(given: argparse.Namespace) -> str | None:
    """Why this command starts no session, or None."""
    if RUN_MARKER in os.environ:
        return "an agent's run starts no session"
    if SESSION_ENV in os.environ:
        return "this is a session's shell; run it in a terminal of your own"
    if given.harness is None:
        return f"no `{own_session.HARNESS}` on the PATH"
    return None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    shared = argparse.ArgumentParser(add_help=False)
    shared.add_argument("--pkit", default=default_pkit(), help="the pkit to run, as shell words")
    shared.add_argument("--root", type=Path, default=DEFAULT_ROOT, help="the folder they share")
    waiting = argparse.ArgumentParser(add_help=False)
    waiting.add_argument(
        "--patience", type=float, default=900, help="seconds to wait for the other commands"
    )
    commands = parser.add_subparsers(dest="command", required=True)
    naming = commands.add_parser("names", parents=[shared], help="tell processes by their names")
    naming.add_argument(
        "--seconds", type=float, default=1200, help="how long to look for an ended process's id"
    )
    here = commands.add_parser("read", parents=[shared, waiting], help="read in a session's shell")
    here.add_argument("--as", dest="place", choices=(SESSION, HELPER), required=True)
    watching = commands.add_parser("watch", parents=[shared, waiting], help="read in a terminal")
    end = watching.add_mutually_exclusive_group()
    end.add_argument("--until-end", action="store_true", help="wait for the session to end too")
    end.add_argument(START_FLAG, action="store_true", help="start a session, which spends")
    watching.add_argument(
        "--run-lock", action="store_true", help=f"with {START_FLAG}, probe a run's lock there too"
    )
    given = parser.parse_args(argv)
    pkit = shlex.split(given.pkit)
    root = given.root.resolve()
    if given.command == "watch":
        if given.run_lock and not given.start_claude:
            parser.error(f"--run-lock needs {START_FLAG}")
        given.harness = shutil.which(own_session.HARNESS)
        why = refusal(given) if given.start_claude else None
        if why is not None:
            print(f"refused: {why}", file=sys.stderr)
            return 2
    root.mkdir(parents=True, exist_ok=True)
    if given.command == "names":
        return names(root, pkit, given.seconds)
    if given.command == "read":
        return read_here(root, given.place, pkit, given.patience)
    return watch(root, pkit, given.pkit, given)


if __name__ == "__main__":
    sys.exit(main())
