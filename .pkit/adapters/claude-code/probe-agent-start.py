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

Two sessions in a row that fail end the run, since a usage limit or an expired sign-in
would fail every one after them. However a run ends early, Ctrl-C included, it prints the
block with what it measured until then, marked as cut short.

It exits 0 where every case has an answer, whichever it is, 1 where one stays
indeterminate or something it made could not be removed, and 2 where it did not run, or
stopped by itself before its end.

Beside it, each imported by name, lie the parts it is built from: `_start_probe_plan.py`,
the cases and the definitions they plant; `_start_probe_record.py`, the reading of the
harness's record; `_start_probe_facts.py`, the answers and the outcome;
`_start_probe_traces.py`, what a run leaves and how it is removed; and
`_start_probe_report.py`, what the person reads.

Usage: python3 .pkit/adapters/claude-code/probe-agent-start.py --start-claude [--model M]
[--keep]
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

#: What the harness calls itself where it prints its version.
HARNESS_TITLE = "Claude Code"

#: The flag without which the probe starts nothing.
START_FLAG = "--start-claude"

#: The marker of an agent's run (ADR-066 point 8), and the one of a Claude Code session.
RUN_MARKER = "PKIT_AGENT_RUN"
SESSION_MARKER = "CLAUDECODE"

MODEL = "sonnet"
LIMIT_SECONDS = 300

#: How many sessions in a row may fail before the probe stops.
FAILURES = 2

VERSION = re.compile(r"\d+\.\d+\.\d+")


class ProbeError(Exception):
    """The probe cannot go on; the message says why."""


@dataclass
class Probe:
    """What every session is started with, the ids of those started, the one running, the
    harness's versions that ran, and what went wrong with each since one last ended well."""

    harness: str
    env: dict[str, str]
    config: Path
    project: Path
    names: Names
    model: str
    limit: int
    session_ids: list[str] = field(default_factory=list)
    running: subprocess.Popen[bytes] | None = None
    versions: set[str] = field(default_factory=set)
    problems: list[str] = field(default_factory=list)

    def ended(self, session: Session) -> None:
        """Take in how a session ended, for those after it."""
        self.versions |= session.record.versions if session.record else set()
        if session.problem is None:
            self.problems.clear()
        else:
            self.problems.append(session.problem)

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
    their agents folder, which the harness reads with their settings.

    The mode is `dontAsk`, which denies only a call that would otherwise ask the person. By
    the harness's documentation, starting an agent asks nothing, so the mode refuses no
    start by itself. The first control shows it on the version that runs: under this mode, a
    grant of the bare tool must start an agent, or the probe stops there. The tool is not
    allowed beforehand by a flag, since such an allowance names the tool the grant narrows,
    and the case would then measure both."""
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
    """Run one session over `layout`, and read what the harness recorded of it. It starts
    none where the last ones all failed."""
    if len(probe.problems) >= FAILURES:
        raise ProbeError(f"{FAILURES} sessions in a row failed, the last so: {probe.problems[-1]}")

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
    session = Session(read(probe.config, session_id), problem)
    probe.ended(session)
    return session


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
        said = ["not measured"]
        try:
            yield said
        finally:
            print(shown_home(said[-1]), flush=True)


def measured_control(probe: Probe, case: StartCase) -> Control:
    """What the control shows, from a second session where the first did not work; of two
    that did not, the one that started more."""
    first = control(case, run_session(probe, case.layout(probe.names)), probe.names)
    if first.works:
        return first
    second = control(case, run_session(probe, case.layout(probe.names)), probe.names)
    return second if second.works or len(second.started) >= len(first.started) else first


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


def measure(probe: Probe, results: Results) -> None:
    """Every case in turn, each control before what rests on it, into `results`. Where the
    first control starts no agent, none would, so the probe stops there."""
    starts = start_cases()
    copies = copy_cases()
    progress = Progress(len(starts) + len(copies))
    for case in starts:
        with progress.of(case.words) as said:
            if case == case.control:
                shown = measured_control(probe, case)
                verdict = "control works" if shown.works else "control does not work"
                said.append(f"{verdict}. {shown.why}")
                if not results.controls and "cedar" not in shown.started:
                    raise ProbeError(
                        "the first case did not do what every other one rests on, so the "
                        f"probe stopped and measured nothing: {shown.why}"
                    )
                results.controls[case] = shown
            else:
                answer = measured_start(probe, case, results.controls[case.control])
                results.starts[case] = answer
                said.append(f"{answer.verdict}. {answer.why}")
    for copy in copies:
        with progress.of(copy.words) as said:
            alone = None if copy.alone else results.copies[copy.control]
            answer = measured_copy(probe, copy, alone)
            results.copies[copy] = answer
            said.append(f"{answer.verdict}. {answer.why}")


# --- the run ------------------------------------------------------------------------------


def harness_version(harness: str, env: dict[str, str]) -> str:
    """The version `harness` prints, where it says that it is Claude Code."""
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
    if found is None or HARNESS_TITLE not in done.stdout:
        raise ProbeError(f"`{HARNESS} --version` gave no version of {HARNESS_TITLE}")
    return found.group(0)


def pinned(harness: str, env: dict[str, str]) -> tuple[str, str]:
    """The file every session runs, and its version. An update moves the command on the
    PATH to another file, so it is the file the command stands for now, save where that one,
    run under its own name, is not Claude Code, as a version manager's is not."""
    file = os.path.realpath(harness)
    with contextlib.suppress(ProbeError):
        return file, harness_version(file, env)
    return harness, harness_version(harness, env)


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


@dataclass
class Ending:
    """What stays once the probe has ended: what it could not remove, and, with `--keep`,
    what it kept for the person."""

    keep: bool
    left: list[str] = field(default_factory=list)
    kept: list[str] = field(default_factory=list)

    def clear(self, traces: Traces) -> None:
        words = "Keeping what the run recorded" if self.keep else "Removing what the run made"
        # A closed terminal takes no words, and what the run made goes all the same.
        with contextlib.suppress(OSError):
            print(f"\n{words} ...", flush=True)
        if self.keep:
            self.kept += [str(traces.project.parent), *traces.keep()]
        else:
            self.left += traces.remove()

    def remove_scratch(self, root: Path) -> None:
        if str(root) in self.kept:
            return
        shutil.rmtree(root, ignore_errors=True)
        if root.exists():
            self.left.append(str(root))

    def tell(self) -> None:
        if self.kept:
            print(shown_home("Kept, for you to read and then remove:\n  " + "\n  ".join(self.kept)))
        elif self.left:
            print(shown_home("Left behind, for you to remove:\n  " + "\n  ".join(self.left)))
        else:
            print("Nothing is left behind.")


def tell_results(probe: Probe, version: str, results: Results, cut_short: str | None) -> None:
    """Print the block to paste, where the run measured anything."""
    if not results.measured:
        print("\nNothing was measured, so there is nothing to paste.")
        return
    today = datetime.date.today().isoformat()
    ended = "Done" if cut_short is None else "Cut short"
    said = block(probe.versions or {version}, sys.platform, probe.model, today, results, cut_short)
    print(f"\n{ended}. Paste everything between the two lines into {ISSUE}\n")
    print("-" * 88)
    print(shown_home(said))
    print("-" * 88, flush=True)


def probe_and_report(probe: Probe, version: str) -> Results:
    """Measure every case, and print what was measured, however the run ends."""
    results = Results()
    cut_short: str | None = "a fault of the probe ended it"
    try:
        measure(probe, results)
        cut_short = None
    except SystemExit:
        cut_short = "it was stopped"
        raise
    except (ProbeError, OSError) as failed:
        cut_short = str(failed)
        raise
    finally:
        tell_results(probe, version, results, cut_short)
    return results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument(START_FLAG, action="store_true", help="start real Claude Code sessions")
    parser.add_argument("--model", default=MODEL, help=f"the sessions' model (default {MODEL})")
    parser.add_argument("--root", help="the folder to make the scratch folder in")
    parser.add_argument(
        "--limit", type=int, default=LIMIT_SECONDS, help="each session's limit, in seconds"
    )
    parser.add_argument(
        "--keep",
        action="store_true",
        help="leave the scratch folder and the sessions' records, and say where they are",
    )
    args = parser.parse_args(argv)
    env = dict(os.environ)
    config = config_folder(env)
    print(shown_home(statement(args.model, str(config / "agents"), args.keep)) + "\n")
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
    stays = Ending(args.keep)
    code = 2
    with ending.cleared_up() as clearing:
        # The last registered runs first: the session ends, what it left goes, and the
        # person is told, however the probe ends.
        clearing.callback(stays.tell)
        made = tempfile.mkdtemp(prefix=f"pkit-probe-{names.token}-", dir=str(parent))
        # Resolved, as the project's path is, so what is kept is known by one path.
        root = Path(os.path.realpath(made))
        clearing.callback(stays.remove_scratch, root)
        try:
            project = make_project(root)
            (root / "tmp").mkdir()
        except (OSError, subprocess.SubprocessError) as failed:
            print(f"refused: the scratch project could not be made: {failed}", file=sys.stderr)
            return 2
        run_env = session_environment(env, root / "tmp")
        try:
            harness, version = pinned(harness, run_env)
        except ProbeError as failed:
            print(shown_home(f"refused: {failed}"), file=sys.stderr)
            return 2
        probe = Probe(harness, run_env, config, project, names, args.model, args.limit)
        traces = Traces(harness, run_env, config, project, names.token, probe.session_ids)
        clearing.callback(stays.clear, traces)
        clearing.callback(probe.end_running)
        try:
            print(shown_home(f"Claude Code {version}, in {root}\n"))
            code = 0 if probe_and_report(probe, version).settled else 1
        except (ProbeError, OSError) as failed:
            print(shown_home(f"\nstopped: {failed}"), file=sys.stderr)
    return code or int(bool(stays.left))


if __name__ == "__main__":
    sys.exit(main())
