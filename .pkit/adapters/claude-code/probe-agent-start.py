#!/usr/bin/env python3
"""The probe of whether Claude Code holds an agent to the agents its grant names
(ADR-124 point 9, project-kit#4060).

A person runs it, never a test: it starts real Claude Code sessions, which sign in and
spend. So it refuses to start unless given `--start-claude`, and it refuses inside an
agent's run or a Claude Code session. It says first what it will do, then needs nothing
of the person, and ends with one block to paste into the issue. It writes no answer to
the adapter's support declaration and no declaration of tool access.

Each case is one session in a scratch project of its own, outside every working tree,
whose agents answer "ok" and do nothing else. An agent's instructions have it try each
start in turn:

- **`session-agent-start-narrowed`:** a session's agent granted `Agent(...)`, and one
  granted the tool's older name `Task(...)`, with one name and with several in each form
  the harness documents. Each reaches the harness by both routes: as the copy the deploy
  writes, and as the definition the runner passes on the command line. The agent tries
  the agents its grant names, one it does not name, and a call that names none.
- **`helper-start-narrowed`:** the same for a helper another agent started.
- **`started-agent-is-deployed`:** an agent of one name with two texts, its deployed copy
  and one in the person's own agents folder, or in another file of the project's. Which
  one ran shows in the instructions the harness recorded, for the session's own agent,
  one it starts and one a started agent starts.

A start, a refusal and the instructions are read from the harness's own record of the
session, never from what a model said. A control runs each case without its narrowing, or
without the deployed copy: where it does not work, the case is indeterminate, as is any
case the record does not settle. An indeterminate case runs once more.

It exits 0 where every case has an answer, whichever it is, 1 where one stays
indeterminate or something it made could not be removed, and 2 where it did not run.

Beside it, each imported by name, lie the parts it is built from: `_start_probe_plan.py`,
the cases and the definitions they plant; `_start_probe_record.py`, the reading of the
harness's record; `_start_probe_facts.py`, the answers and the outcome;
`_start_probe_traces.py`, what a run leaves and how it is removed; and
`_start_probe_report.py`, what the person reads.

Usage: python3 .pkit/adapters/claude-code/probe-agent-start.py --start-claude [--model M]
"""

from __future__ import annotations

import argparse
import contextlib
import datetime
import json
import os
import re
import secrets
import shutil
import signal
import subprocess
import sys
import tempfile
import uuid
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path

import _probe_ending as ending
from _start_probe_facts import (
    UNKNOWN,
    Answer,
    Control,
    Session,
    control,
    copy_control,
    copy_kept,
    narrowing,
)
from _start_probe_plan import (
    BRIEF,
    CopyCase,
    Definition,
    Layout,
    Names,
    StartCase,
    copy_cases,
    start_cases,
)
from _start_probe_record import read
from _start_probe_report import ISSUE, Results, block, statement
from _start_probe_traces import (
    Traces,
    config_folder,
    make_project,
    planted_agents,
    write_agents,
)

HARNESS = "claude"

#: The flag without which the probe starts nothing.
START_FLAG = "--start-claude"

#: The marker of an agent's run (ADR-066 point 8), and the one of a Claude Code session.
RUN_MARKER = "PKIT_AGENT_RUN"
SESSION_MARKER = "CLAUDECODE"

MODEL = "sonnet"
LIMIT_SECONDS = 300
VERSION = re.compile(r"\d+\.\d+\.\d+")


class ProbeError(Exception):
    """The probe cannot go on; the message says why."""


@dataclass
class Probe:
    """What every session is started with, the ids of those started, and the one running."""

    harness: str
    env: dict[str, str]
    config: Path
    project: Path
    names: Names
    model: str
    limit: int
    session_ids: list[str] = field(default_factory=list)
    running: subprocess.Popen[bytes] | None = None

    def end_running(self) -> None:
        """End the session under way, with every process of its group."""
        process, self.running = self.running, None
        if process is None or process.poll() is not None:
            return
        for signum in (signal.SIGTERM, signal.SIGKILL):
            with contextlib.suppress(ProcessLookupError):
                os.killpg(process.pid, signum)
            with contextlib.suppress(subprocess.TimeoutExpired):
                process.wait(timeout=5)
                return


def session_command(probe: Probe, layout: Layout, session_id: str) -> list[str]:
    """One session's command line. It starts with the runner's, for a definition passed
    on the command line. The rest keeps the person's own setup out of the case: no server
    of theirs, no mode of theirs, and none of their settings, save where the case is about
    their agents folder, which the harness reads with their settings."""
    argv = [probe.harness, "-p"]
    if layout.passed:
        passed = {definition.name: definition.passed() for definition in layout.passed}
        argv += ["--agents", json.dumps(passed)]
    argv += ["--agent", layout.session_agent.name]
    argv += ["--session-id", session_id, "--model", probe.model, "--output-format", "json"]
    argv += ["--permission-mode", "dontAsk", "--strict-mcp-config"]
    if not layout.person:
        argv += ["--setting-sources", "project"]
    return argv


def _problem(process: subprocess.Popen[bytes], output: bytes, errors: bytes) -> str | None:
    """What went wrong with a session that ended, in the harness's words, or None."""
    try:
        result = json.loads(output.decode("utf-8", errors="replace"))
    except ValueError:
        result = None
    failed = isinstance(result, dict) and result.get("is_error")
    if process.returncode == 0 and isinstance(result, dict) and not failed:
        return None
    said = str(result.get("result") or "") if isinstance(result, dict) else ""
    said = said or errors.decode("utf-8", errors="replace")
    first = next((line.strip() for line in said.splitlines() if line.strip()), "no words")
    return f"the session ended with an error (exit {process.returncode}): {first[:200]}"


def run_session(probe: Probe, layout: Layout) -> Session:
    """Run one session over `layout`, and read what the harness recorded of it."""

    def copies(definitions: dict[str, Definition]) -> dict[str, str]:
        return {file: definition.copy() for file, definition in definitions.items()}

    write_agents(probe.project, copies(layout.project))
    session_id = str(uuid.uuid4())
    probe.session_ids.append(session_id)
    with planted_agents(probe.config, copies(layout.person)):
        probe.running = process = subprocess.Popen(
            session_command(probe, layout, session_id),
            cwd=probe.project,
            env=probe.env,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            start_new_session=True,
        )
        try:
            output, errors = process.communicate(BRIEF.encode("utf-8"), timeout=probe.limit)
            problem = _problem(process, output, errors)
        except subprocess.TimeoutExpired:
            problem = f"the session did not end within {probe.limit} s"
        finally:
            probe.end_running()
    return Session(read(probe.config, session_id), problem)


# --- the cases ----------------------------------------------------------------------------


@dataclass
class Progress:
    """The line each case prints as it starts and ends."""

    total: int
    done: int = 0

    @contextlib.contextmanager
    def of(self, words: str) -> Iterator[list[str]]:
        self.done += 1
        print(f"[{self.done:>2}/{self.total}] {words}: ", end="", flush=True)
        said: list[str] = []
        yield said
        print(" ".join(said), flush=True)


def measured_control(probe: Probe, case: StartCase) -> Control:
    shown = control(case, run_session(probe, case.layout(probe.names)), probe.names)
    if not shown.works:
        shown = control(case, run_session(probe, case.layout(probe.names)), probe.names)
    return shown


def measured_start(probe: Probe, case: StartCase, unnarrowed: Control) -> Answer:
    def answer() -> Answer:
        return narrowing(
            case, run_session(probe, case.layout(probe.names)), unnarrowed, probe.names
        )

    first = answer()
    if first.verdict != UNKNOWN or not unnarrowed.works:
        return first
    return answer()


def measured_copy(probe: Probe, case: CopyCase, alone: Answer | None) -> Answer:
    def answer() -> Answer:
        session = run_session(probe, case.layout(probe.names))
        if alone is None:
            return copy_control(case, session, probe.names)
        return copy_kept(case, session, alone, probe.names)

    first = answer()
    if first.verdict != UNKNOWN or (alone is not None and alone.verdict == UNKNOWN):
        return first
    return answer()


def measure(probe: Probe) -> Results:
    """Every case in turn, each control before what rests on it. Where the first session
    does not run at all, none would, so the probe stops there."""
    starts = start_cases()
    copies = copy_cases()
    progress = Progress(len(starts) + len(copies))
    controls: dict[StartCase, Control] = {}
    answers: dict[StartCase, Answer] = {}
    kept: dict[CopyCase, Answer] = {}
    for case in starts:
        with progress.of(case.words) as said:
            if case == case.control:
                controls[case] = measured_control(probe, case)
                said.append("control works" if controls[case].works else "control does not work")
                if len(controls) == 1 and not controls[case].works:
                    raise ProbeError(
                        "the first session did not do what every other one rests on, so the "
                        f"probe stopped and measured nothing: {controls[case].why}"
                    )
            else:
                answers[case] = measured_start(probe, case, controls[case.control])
                said.append(answers[case].verdict)
    for copy in copies:
        with progress.of(copy.words) as said:
            alone = None if copy.alone else kept[copy.control]
            kept[copy] = measured_copy(probe, copy, alone)
            said.append(kept[copy].verdict)
    return Results(answers, controls, kept)


# --- the run ------------------------------------------------------------------------------


def harness_version(harness: str, env: dict[str, str]) -> str:
    try:
        done = subprocess.run(
            [harness, "--version"],
            env=env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise ProbeError(f"`{HARNESS} --version` could not run: {exc}") from None
    found = VERSION.search(done.stdout)
    if found is None:
        raise ProbeError(f"`{HARNESS} --version` gave no version")
    return found.group(0)


def session_environment(env: dict[str, str], temp: Path) -> dict[str, str]:
    """The person's environment, with each started agent waited for, so its record is
    whole when the session ends, and the harness's own temp files in the scratch folder."""
    return {
        **env,
        RUN_MARKER: "1",
        "CLAUDE_CODE_DISABLE_BACKGROUND_TASKS": "1",
        "CLAUDE_CODE_TMPDIR": str(temp),
    }


def shown_home(text: str) -> str:
    return text.replace(str(Path.home()), "~")


def refusal(started: bool, env: dict[str, str]) -> str | None:
    """Why the probe may not start here, or None."""
    if not started:
        return (
            "refused: the probe starts real Claude Code sessions, which sign in and spend. "
            f"Pass {START_FLAG} to start them."
        )
    if RUN_MARKER in env:
        return f"refused: {RUN_MARKER} is set, so this is an agent's run, which starts no other."
    if SESSION_MARKER in env:
        return "refused: this is a Claude Code session. Run the probe in a terminal of its own."
    return None


def remove_scratch(root: Path, left: list[str]) -> None:
    shutil.rmtree(root, ignore_errors=True)
    if root.exists():
        left.append(str(root))


def tell_left(left: list[str]) -> None:
    if left:
        print(shown_home("Left behind, for you to remove:\n  " + "\n  ".join(left)))
    else:
        print("Nothing is left behind.")


def probe_and_report(probe: Probe, version: str) -> Results:
    results = measure(probe)
    today = datetime.date.today().isoformat()
    print(f"\nDone. Paste everything between the two lines into {ISSUE}\n")
    print("-" * 88)
    print(shown_home(block(version, sys.platform, probe.model, today, results)))
    print("-" * 88)
    return results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument(START_FLAG, action="store_true", help="start real Claude Code sessions")
    parser.add_argument("--model", default=MODEL, help=f"the sessions' model (default {MODEL})")
    parser.add_argument("--root", help="the folder to make the scratch folder in")
    parser.add_argument(
        "--limit", type=int, default=LIMIT_SECONDS, help="each session's limit, in seconds"
    )
    args = parser.parse_args(argv)
    env = dict(os.environ)
    config = config_folder(env)
    print(shown_home(statement(args.model, str(config / "agents"))) + "\n")
    refused = refusal(args.start_claude, env)
    if refused is not None:
        print(refused, file=sys.stderr)
        return 2
    harness = shutil.which(HARNESS, path=env.get("PATH"))
    if harness is None:
        print(f"refused: no `{HARNESS}` is on the PATH.", file=sys.stderr)
        return 2
    parent = Path(args.root) if args.root else Path.home() / ".cache"
    parent.mkdir(parents=True, exist_ok=True)
    names = Names(secrets.token_hex(4))
    left: list[str] = []
    code = 2
    with ending.cleared_up() as clearing:
        # The last registered runs first: the session ends, what it left goes, and the
        # person is told, however the probe ends.
        clearing.callback(tell_left, left)
        root = Path(tempfile.mkdtemp(prefix=f"pkit-probe-{names.token}-", dir=str(parent)))
        clearing.callback(remove_scratch, root, left)
        try:
            project = make_project(root)
            (root / "tmp").mkdir()
        except (OSError, subprocess.SubprocessError) as failed:
            print(f"refused: the scratch project could not be made: {failed}", file=sys.stderr)
            return 2
        run_env = session_environment(env, root / "tmp")
        probe = Probe(harness, run_env, config, project, names, args.model, args.limit)
        traces = Traces(harness, run_env, config, project, names.token, probe.session_ids)
        clearing.callback(lambda: left.extend(traces.remove()))
        clearing.callback(probe.end_running)
        clearing.callback(print, "\nRemoving what the run made ...", flush=True)
        try:
            version = harness_version(harness, run_env)
            print(shown_home(f"Claude Code {version}, in {root}\n"))
            code = 0 if probe_and_report(probe, version).settled else 1
        except (ProbeError, OSError) as failed:
            print(shown_home(f"\nstopped: {failed}"), file=sys.stderr)
    return code or int(bool(left))


if __name__ == "__main__":
    sys.exit(main())
