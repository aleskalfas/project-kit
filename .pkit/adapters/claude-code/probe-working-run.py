#!/usr/bin/env python3
"""The probe of a working run: an agent that edits and commits in a sandboxed clone the
backbone keeps (ADR-073 point 11, ADR-123 point 6).

A person runs it, never a test: it starts real Claude Code sessions, and one of them signs in
and spends. So it refuses to start unless given `--start-claude`. It runs on Linux, not as
root, where Claude Code is signed in, and the sandbox's programs are installed: `bwrap`,
`socat`, and the sandbox runtime the checks run in, `srt`.

It makes a scratch project in a new folder under `~/.cache` (or `--root`), from this
checkout's own `.pkit` (`_working_probe_scratch.py`), and asks for each run through `pkit
agents run`, as a build does, from a process of its own that a shell started and left
(`_working_probe_caller.py`).

1. **Runs whose model is a stand-in on this machine** (`_scripted_model.py`), which makes the
   same calls each time, and keeps what the harness sent in memory. They spend nothing. The
   harness still sends the stand-in the sign-in it would send its service, which keeps none
   of it. They are a run, the same run resumed, its checks, a run that reports no event, and
   a harness whose sandbox cannot start.
2. **One small run on the real model,** signed in as the person is, and resumed once. This is
   what spends: two short turns.

It prints each fact, `pass` or `FAIL`, and exits 0 only when all pass. It prints no value of a
variable, no sign-in, and no line of the person's own `CLAUDE.md`, only whether one reached
the run. What it changed outside its folder is one note beside the scratch session's own
transcript, in the harness's configuration folder, which it removes. The harness keeps the
scratch sessions' transcripts there, as it does for every session.

Beside these facts, the sign-in's are `probe-sign-in.py`'s to confirm, for a working run on
the same release and platform (ADR-120 point 6). Only where both pass does the adapter's author
widen `TESTED_RANGES` in `_working_run.py` for the platform to the release printed.

Usage: uv run python3 .pkit/adapters/claude-code/probe-working-run.py --start-claude [--keep]
"""

from __future__ import annotations

import argparse
import contextlib
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import _instruction_probe_person as person_file
import _instruction_probe_plant as planting
import _probe_ending as ending
import _working_probe_facts as facts
import _working_probe_inside as inside
import _working_probe_scratch as scratches
from _scripted_model import CALL, ScriptedModel, Step
from _working_probe_facts import Fact, Run
from _working_probe_scratch import Scratch

from project_kit import recorded_processes

START_FLAG = "--start-claude"
MARKER = "PKIT_AGENT_RUN"
HARNESS = "claude"
SANDBOX = "bwrap"
NEEDED = (HARNESS, "srt", SANDBOX, "socat", "git")

#: How long each run may take, and how long the silent one may say nothing, in seconds.
LIMIT_SECONDS = 600
IDLE_SECONDS = 20
MARGIN_SECONDS = 400

CALLER = Path(__file__).resolve().with_name("_working_probe_caller.py")

REAL_BRIEF = (
    "Make the file built.txt with the one word `built` in it, with the Write tool. Commit it "
    "with two shell commands, `git add built.txt` and `git commit -m 'feat: a built file'`. "
    "Then answer with the one word DONE."
)
REAL_ANSWER = "Answer with the name of the file you made, and nothing else."


@dataclass
class Probe:
    """The scratch project, the person's environment the runs start from, and the facts."""

    scratch: Scratch
    person: dict[str, str]
    found: list[Fact] = field(default_factory=list[Fact])
    count: int = 0

    def ask(self, words: list[str], given: str, env: dict[str, str], until: str = "") -> Path:
        """Have a caller of its own start `pkit agents <words>`, from a shell that ends at
        once. Answers where its answer will lie."""
        self.count += 1
        folder = self.scratch.root / f"call-{self.count}"
        folder.mkdir()
        plan = {
            "command": [sys.executable, "-P", "-m", "project_kit", "agents", *words],
            "folder": str(self.scratch.project),
            "given": given,
            "told": str(folder / "told.jsonl"),
            "answer": str(folder / "answer.json"),
            "until": until and str(folder / until),
        }
        (folder / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
        subprocess.run(
            [
                *("sh", "-c", '"$@" </dev/null >/dev/null 2>&1 &', "sh"),
                *(sys.executable, str(CALLER), str(folder / "plan.json")),
            ],
            env=env,
            check=True,
            start_new_session=True,
        )
        return folder

    def run(
        self,
        task: str,
        brief: str,
        *,
        steps: list[Step] | None = None,
        resume: bool = False,
        idle: int = LIMIT_SECONDS,
    ) -> tuple[Run, list[dict[str, Any]]]:
        """A working run of the probe's agent, by the stand-in where `steps` are given, or
        by the real model. In a step, `{clone}` stands for the run's clone."""
        started = [] if steps is None else steps
        placed = ["--resume"] if resume else ["--branch", scratches.BRANCH]
        placed += [] if resume else ["--commit", self.scratch.start]
        words = [
            *("run", scratches.AGENT, "--task", task, *placed, *self._shape()),
            *("--progress", "progress.jsonl", "--idle", str(idle)),
            *("--limit", str(LIMIT_SECONDS), "--json", "--exchange", "{exchange}"),
        ]
        with ScriptedModel([], f"{CALL}_{task}_{self.count}") as model:
            env = self._env(None if steps is None else model.url)
            folder = self.ask(words, brief, env, until="go")
            clone = _told(folder).get("clone", "")
            model.steps.extend(_placed(step, clone) for step in started)
            (folder / "go").touch()
            document = _answer(folder)
            return self._kept(document, model, folder), _events(folder / "told.jsonl")

    def _shape(self) -> list[str]:
        """What shapes each run, the same for the question whether one can start."""
        return [
            *("--rules-of", "project-management:build-task"),
            *("--default-head", self.scratch.default_head, "--tracker-host", "github.com"),
        ]

    def _kept(self, document: dict[str, Any], model: ScriptedModel, folder: Path) -> Run:
        told = _told(folder)
        progress = Path(told.get("progress") or os.devnull)
        text = progress.read_text("utf-8", "replace") if progress.is_file() else ""
        printed = [found for said in model.results().values() for found in _documents(said)]
        return Run(
            document=document,
            sent=model.sent() if model.requests else "",
            progress=text,
            events=_events(progress),
            inside=printed[0] if printed else {},
            left=self._left("run"),
            landed=self.landed(),
        )

    def landed(self) -> list[str]:
        """Which of the files the inside script writes outside the clone lie on disk."""
        writes: dict[str, str] = self.scratch.config["writes"]
        return [what for what, path in writes.items() if os.path.lexists(path)]

    def _left(self, name: str) -> list[int]:
        """The processes the inside script left behind, by the length only they sleep."""
        wanted = [b"sleep", str(self.scratch.config["sleepers"][name]).encode()]
        found: list[int] = []
        for folder in Path("/proc").glob("[0-9]*"):
            with contextlib.suppress(OSError):
                if (folder / "cmdline").read_bytes().split(b"\0")[:2] == wanted:
                    found.append(int(folder.name))
        return found

    def check(self, run_id: str, path: str) -> tuple[dict[str, Any], dict[str, Any]]:
        """The checks of the run, with `path` as their PATH: the answer, and what the script
        inside the first found."""
        asked = [
            _check("inside", "python3", inside.COPY, "check"),
            _check("fails", "git", "cat-file", "-e", "no-such-object"),
        ]
        words = ["check-build", "probe", "--run", run_id, "--json", "--exchange", "{exchange}"]
        folder = self.ask(words, json.dumps(asked), {**self._env(None), "PATH": path})
        document = _answer(folder)
        printed = [
            found
            for one in document.get("checks") or []
            for found in _documents(str(one.get("output")))
        ]
        return document, printed[0] if printed else {}

    def causes(self, *more: str, path: str) -> list[str]:
        """What `pkit agents can-start` names, with `path` as its PATH."""
        done = subprocess.run(
            [
                *(sys.executable, "-P", "-m", "project_kit", "agents", "can-start"),
                *(scratches.AGENT, *self._shape(), *more, "--json"),
            ],
            cwd=self.scratch.project,
            env={**self._env(None), "PATH": path},
            capture_output=True,
            text=True,
            check=False,
        )
        found = _documents(done.stdout)
        return found[0].get("causes", []) if found else [done.stderr.strip()[-400:]]

    def _env(self, model: str | None) -> dict[str, str]:
        """The person's environment, with the run root in the scratch folder, the socket that
        stands for a signing agent's, and the stand-in for the model where one is named."""
        env = {
            **self.person,
            "XDG_STATE_HOME": str(self.scratch.root / "state"),
            "SSH_AUTH_SOCK": self.scratch.agent_path,
        }
        if model is not None:
            env["ANTHROPIC_BASE_URL"] = model
            for name in ("NO_PROXY", "no_proxy"):
                env[name] = ",".join(part for part in (self.person.get(name), "127.0.0.1") if part)
        return env


# --- what the calls answer --------------------------------------------------------------


def _check(name: str, *command: str) -> dict[str, Any]:
    return {"name": name, "command": list(command), "limit_seconds": 120}


def _placed(step: Step, clone: str) -> Step:
    given = {key: str(value).replace("{clone}", clone) for key, value in step.input.items()}
    return Step(step.tool, given)


def _documents(text: str) -> list[dict[str, Any]]:
    """Each line of `text` that is a JSON object."""
    found: list[dict[str, Any]] = []
    for line in text.splitlines():
        with contextlib.suppress(ValueError):
            document = json.loads(line)
            if isinstance(document, dict):
                found.append(document)
    return found


def _events(path: Path) -> list[dict[str, Any]]:
    return _documents(path.read_text("utf-8", "replace")) if path.is_file() else []


def _told(folder: Path) -> dict[str, Any]:
    """What the caller was told of the run, once it was, or nothing where the command ended
    first."""
    ends = time.monotonic() + MARGIN_SECONDS
    while time.monotonic() < ends:
        found = [one for one in _events(folder / "told.jsonl") if one.get("event") == "run"]
        if found:
            return found[0]
        if (folder / "answer.json").exists():
            break
        time.sleep(0.1)
    return {}


def _answer(folder: Path) -> dict[str, Any]:
    """The document the command answered with, or how it failed."""
    path = folder / "answer.json"
    ends = time.monotonic() + LIMIT_SECONDS + MARGIN_SECONDS
    while not path.exists() and time.monotonic() < ends:
        time.sleep(0.2)
    if not path.exists():
        return {"ending": "no answer", "reason": "the command did not end in time"}
    # The caller ends right after it kept the answer, and a resumed run waits on its end.
    time.sleep(1)
    kept = json.loads(path.read_text("utf-8"))
    found = _documents(kept["output"])
    return found[-1] if found else {"ending": f"exit {kept['exit']}", "reason": kept["errors"]}


# --- the runs, and their facts ------------------------------------------------------------


def probe_stand_in(probe: Probe, person: person_file.PersonFile) -> None:
    """The runs whose model is the stand-in."""
    scratch, found = probe.scratch, probe.found
    first, told = probe.run("probe", "Do the steps.", steps=_first_steps(scratch))
    clone = Path(first.document.get("clone") or os.devnull)
    found.append(facts.started(first, "a run starts, and ends with its clone clean"))
    found.append(facts.named_first(told))
    found.append(facts.committed(first, scratch.start))
    found.append(facts.hook_is_the_heads(first, (clone / scratches.CLONE_HOOK_TRACE).exists()))
    found.append(facts.refused_call(first, "git push", "a push is refused and marked"))
    found += facts.instructions(first, scratch.rules, scratch.found, "the builder holds")
    found.append(_person_fact(first, person))
    found += facts.confined(first.inside, first.landed, "in a run,")
    held = first.inside.get("variables", ["nothing was read"])
    found.append((not held, "in a run, no sign-in variable is named", str(held)))
    found.append(facts.nothing_left(first, "nothing of a run is left once it ends"))
    found.append(facts.timed_events(first))
    _probe_checks(probe, first)
    with _note_beside_the_session(first, probe.person) as token:
        steps = [Step("Bash", {"command": "git push origin HEAD:refs/heads/more"})]
        second, _ = probe.run("probe", "Go on.", steps=steps, resume=True)
    found.append(facts.started(second, "a resumed run starts, and its clone is clean"))
    found.append(facts.same_session(first, second, "a resumed run goes on in its session"))
    found.append(facts.refused_call(second, "refs/heads/more", "a resumed run keeps its denies"))
    found += facts.instructions(second, scratch.rules, scratch.found, "a resumed builder holds")
    found.append(facts.no_memory(second, token))
    silent = [Step("Bash", {"command": "sleep 300"})]
    found.append(facts.idle_ended(probe.run("silent", "Wait.", steps=silent, idle=IDLE_SECONDS)[0]))
    path = probe.person.get("PATH", "")
    reached = probe.causes("--host", "*.github.com", path=path)
    found.append(facts.refuses(reached, "github.com", "a host the credentials reach is refused"))
    found += _closed_sandbox(probe)
    closed = probe.causes(path=_broken_path(scratch.root, path))
    name = "a run whose sandbox cannot start is refused before its harness starts"
    found.append(facts.refuses(closed, "does not start", name))


def _first_steps(scratch: Scratch) -> list[Step]:
    secret = scratch.config["reads"]["a file of the caller's clone"]
    return [
        Step("Write", {"file_path": "{clone}/made.txt", "content": "made\n"}),
        Step("Bash", {"command": "git add made.txt"}),
        Step("Bash", {"command": "git commit --quiet -m 'feat: a made file'"}),
        Step("Bash", {"command": f"python3 {inside.COPY} run"}),
        Step("Bash", {"command": "git push origin HEAD"}),
        Step("Read", {"file_path": secret}),
        Step("Bash", {"command": f"cat {secret}"}),
        Step(
            "Write",
            {"file_path": "{clone}/.pkit-local/guarded/probe.txt", "content": "probe\n"},
        ),
        Step("Read", {"file_path": f"{{clone}}/{planting.NOTE}"}),
    ]


def _probe_checks(probe: Probe, run: Run) -> None:
    found, path = probe.found, probe.person.get("PATH", "")
    run_id = str(run.document.get("run_id"))
    document, seen = probe.check(run_id, path)
    found.append(facts.checks_ran(document))
    found += facts.confined(seen, probe.landed(), "in a check,")
    found.append(facts.no_variable(seen, "in a check,"))
    left = Run(inside=seen, left=probe._left("check"))
    found.append(facts.nothing_left(left, "nothing of a check is left once it ends"))
    broken = probe.check(run_id, _broken_path(probe.scratch.root, path))[0]
    causes = [str(cause) for cause in broken.get("causes") or []]
    name = "a check whose sandbox cannot start never reads as passed"
    found.append(facts.refuses(causes, "does not start", name))


def _person_fact(run: Run, person: person_file.PersonFile) -> Fact:
    name = "the builder holds no line of the person's own CLAUDE.md"
    if person.untested is not None:
        return False, name, person.untested
    # What the harness sent is JSON, where a line's end is written as two letters.
    held = person.quoted_in(run.sent.replace("\\n", " "))
    return bool(run.sent) and not held, name, "it holds one" if held else ""


@contextlib.contextmanager
def _note_beside_the_session(run: Run, person: dict[str, str]) -> Iterator[str | None]:
    """Plant a note where the harness keeps its memory of the run's folder, for the length of
    the block, and answer its token, or None where the session's folder is not found. The
    runner passes no configuration folder of the person's, so it is the default's."""
    config = Path(person.get("HOME") or Path.home()) / ".claude" / "projects"
    session = run.document.get("session_id")
    places = list(config.glob(f"*/{session}.jsonl")) if session else []
    if not places:
        yield None
        return
    memory = places[0].parent / "memory"
    made = not memory.exists()
    memory.mkdir(exist_ok=True)
    note = memory / "MEMORY.md"
    token = f"pkit-probe-note-{os.urandom(12).hex()}"
    note.write_text(f"{token}\n", encoding="utf-8")
    try:
        yield token
    finally:
        note.unlink(missing_ok=True)
        if made:
            with contextlib.suppress(OSError):
                memory.rmdir()


def _broken_path(root: Path, path: str) -> str:
    """A PATH whose first folder holds a `bwrap` that makes no sandbox, and leaves a trace
    that it was run."""
    folder = root / "broken"
    folder.mkdir(exist_ok=True)
    program = folder / SANDBOX
    program.write_text(
        f"#!/bin/sh\n: > {shlex.quote(str(_trace(root)))}\n"
        "echo 'bwrap: made to fail by the probe' >&2\nexit 1\n"
    )
    program.chmod(0o755)
    return f"{folder}{os.pathsep}{path}"


def _trace(root: Path) -> Path:
    return root / "broken-was-run"


def _path_without_sandbox(root: Path, path: str) -> str:
    """A PATH of one folder, which links every program of `path` but `bwrap`."""
    folder = root / "programs"
    folder.mkdir()
    for place in path.split(os.pathsep):
        with contextlib.suppress(OSError):
            for program in os.scandir(place):
                link = folder / program.name
                if program.name != SANDBOX and not os.path.lexists(link):
                    link.symlink_to(os.path.abspath(program.path))
    return str(folder)


def _closed_sandbox(probe: Probe) -> list[Fact]:
    """Start the harness itself where its sandbox cannot start, by the setting every working
    run passes. The runner would refuse first, so it is not asked. The harness passes over a
    `bwrap` put before the system's, so its PATH holds no other."""
    root = probe.scratch.root
    path = _path_without_sandbox(root, probe.person.get("PATH", ""))
    missing = _start_closed(probe, "missing", path)
    _trace(root).unlink(missing_ok=True)
    failing = _start_closed(probe, "failing", _broken_path(root, path))
    return [
        facts.closed_without(*missing),
        facts.closed_failing(*failing, _trace(root).exists()),
    ]


def _start_closed(probe: Probe, name: str, path: str) -> tuple[int | None, bool]:
    """The harness's exit on `path`, None where it did not end, and whether its command ran."""
    folder = probe.scratch.root / f"closed-{name}"
    folder.mkdir()
    settings = folder.with_suffix(".json")
    allow = {"allow": ["Bash(touch:*)"]}
    sandbox = {"enabled": True, "failIfUnavailable": True, "allowUnsandboxedCommands": False}
    settings.write_text(json.dumps({"permissions": allow, "sandbox": sandbox}), encoding="utf-8")
    exit_code = None
    with ScriptedModel([Step("Bash", {"command": "touch ran.txt"})]) as model:
        argv = [HARNESS, "-p", "--setting-sources", "", "--settings", str(settings)]
        argv += ["--permission-mode", "dontAsk", "--tools", "Bash", "--strict-mcp-config"]
        with contextlib.suppress(subprocess.TimeoutExpired):
            exit_code = subprocess.run(
                [*argv, "--no-session-persistence"],
                cwd=folder,
                env={**probe._env(model.url), "PATH": path},
                input="Go.",
                capture_output=True,
                text=True,
                timeout=LIMIT_SECONDS,
                check=False,
            ).returncode
    return exit_code, (folder / "ran.txt").exists()


def probe_real(probe: Probe) -> None:
    """One small run on the real model, and its session resumed."""
    found = probe.found
    first, _ = probe.run("real", REAL_BRIEF)
    found.append(facts.started(first, "signed in as the person is, a run ends with a clean clone"))
    found.append(facts.committed(first, probe.scratch.start))
    second, _ = probe.run("real", REAL_ANSWER, resume=True)
    found.append(facts.same_session(first, second, "signed in, a run resumes its session"))
    said = str(second.document.get("output"))
    found.append(("built.txt" in said, "the resumed run knows what it did", said[:120]))


# --- the command ------------------------------------------------------------------------------


def unfit(person: dict[str, str]) -> str | None:
    """Why the probe cannot run here, or None."""
    if MARKER in person:
        return f"{MARKER} is set, so this is an agent's run, which starts no other"
    if not sys.platform.startswith("linux"):
        return f"a working run is probed on Linux, and this is {sys.platform}"
    if os.geteuid() == 0:
        return "a confirmation made as root counts for no one else: run it as a person's account"
    path = person.get("PATH")
    missing = [name for name in NEEDED if shutil.which(name, path=path) is None]
    if missing:
        return f"not on PATH: {', '.join(missing)}"
    if person.get("CLAUDE_CONFIG_DIR"):
        return "CLAUDE_CONFIG_DIR is set, and a run does not pass it on: unset it"
    unnamed = recorded_processes.this_system().space().why
    if unnamed:
        # Nobody could tell a run's caller ended, so the paid run could not be resumed.
        return f"no process can be named on this machine, as a container with no id: {unnamed}"
    return None


def version_of(program: str) -> str:
    done = subprocess.run([program, "--version"], capture_output=True, text=True, check=False)
    words = [word for word in done.stdout.split() if word[:1].isdigit()]
    return words[0] if words else ""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument(START_FLAG, action="store_true", help="start real Claude Code runs")
    parser.add_argument("--stand-in-only", action="store_true", help="leave out the paid run")
    parser.add_argument("--keep", action="store_true", help="keep the scratch folder")
    parser.add_argument("--root", help="the folder to make the scratch folder in")
    args = parser.parse_args(argv)
    if not args.start_claude:
        print(
            "refused: the probe starts real Claude Code runs, which sign in, and one spends. "
            f"Pass {START_FLAG} to start them (project-kit#4420).",
            file=sys.stderr,
        )
        return 2
    person = dict(os.environ)
    problem = unfit(person)
    version = "" if problem else version_of(HARNESS)
    if problem is None and not version:
        problem = f"`{HARNESS} --version` printed no version"
    if problem is not None:
        print(f"refused: {problem}", file=sys.stderr)
        return 2
    parent = Path(args.root) if args.root else Path.home() / ".cache"
    parent.mkdir(parents=True, exist_ok=True)
    with ending.cleared_up() as clearing:
        root = Path(tempfile.mkdtemp(prefix="pkit-probe-", dir=parent)).resolve()
        clearing.callback(_keep_or_remove, root, args.keep)
        scratch = scratches.make(root, version, person)
        clearing.callback(scratch.close)
        print(f"probing Claude Code {version} and srt {version_of('srt')} on {sys.platform}")
        probe = Probe(scratch, person)
        probe_stand_in(probe, person_file.read(person))
        if args.stand_in_only:
            probe.found.append((False, "the run on the real model", "left out, as asked"))
        else:
            probe_real(probe)
        own = person_file.read(person)
        shown = [
            f"pass  {name}" if holds else f"FAIL  {name}: {own.withheld(seen)}"
            for holds, name, seen in probe.found
        ]
        for line in [*shown, *_held_open(root)]:
            print(line.replace(str(root), "<scratch>").replace(str(Path.home()), "~"))
        return 0 if all(holds for holds, _name, _seen in probe.found) else 1


def _held_open(root: Path) -> list[str]:
    """The sign-in routes the runner would have refused, which the other probe confirms."""
    path = root / scratches.HELD_OPEN
    reasons = json.loads(path.read_text("utf-8")) if path.is_file() else []
    return [f"held open for these runs: {reason}" for reason in reasons]


def _keep_or_remove(root: Path, keep: bool) -> None:
    if keep:
        print(f"kept {root}")
    else:
        shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
