"""A project in which a working run can be asked for through the command line, with stub
programs in place of the harness and the sandbox (`test_working_runs.py`).

The run's runner, its settings and its hook come from the default branch's head, so the
scene commits them there: the shipped ones, with the releases of the stubs declared as
tested and confirmed. Every home and every sign-in file is made up.
"""

from __future__ import annotations

import json
import os
import socket
import stat
import subprocess
import sys
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, cast

from click.testing import CliRunner, Result

from project_kit.cli import main
from tests.adopter_repo import AdopterRepo

TASK = "77"
BRANCH = "feat/77-thing"
RULES_OF = "project-management:build-task"
AGENT = "builder"
ADAPTER = Path(".pkit/adapters/claude-code")

#: The stub harness: it prints its version, or runs the scene's `act.py` in the clone with
#: the run's brief, then prints the events that leaves in `EVENTS`.
_HARNESS = """
import json, os, pathlib, sys, time
here = pathlib.Path(__file__).parent
if sys.argv[1:] == ["--version"]:
    print("2.1.302 (Claude Code)")
    sys.exit(0)
argv = sys.argv[1:]
given = dict(zip(argv, argv[1:]))
brief = sys.stdin.read()
settings = json.loads(pathlib.Path(given["--settings"]).read_text())
(here / "harness.json").write_text(json.dumps(
    {"argv": argv, "env": dict(os.environ), "cwd": os.getcwd(), "brief": brief,
     "settings": settings, "pid": os.getpid()}))
START = {"type": "system", "subtype": "init", "permissionMode": "dontAsk",
         "session_id": given.get("--session-id") or given["--resume"],
         "tools": given["--tools"].split(","), "mcp_servers": [], "plugins": []}
RESULT = {"type": "result", "result": "done", "permission_denials": []}
EVENTS = [START, RESULT]
exec((here / "act.py").read_text())
for event in EVENTS:
    print(json.dumps(event), flush=True)
"""

#: The stub sandbox runtime: it runs the command, or, told to, fails to start.
_RUNTIME = """
import os, pathlib, sys
here = pathlib.Path(__file__).parent
if sys.argv[1:] == ["--version"]:
    print("0.0.84")
    sys.exit(0)
if (here / "broken").exists():
    print("bwrap: no permission to make a namespace", file=sys.stderr)
    sys.exit(0)
(here / "runtime-settings.json").write_text(pathlib.Path(sys.argv[2]).read_text())
os.execvp(sys.argv[4], sys.argv[4:])
"""

_CONFIRMED = """

DECLARATION = tuple(
    Declared(
        one.route,
        one.means,
        tuple(
            Confirmation(release, platform, KINDS, root)
            for release in ("2.1.302", "0.0.84")
            for platform in PLATFORMS
            for root in (False, True)
        ),
    )
    for one in DECLARATION
)
"""

#: Where the system has no `/proc`, nothing can be confirmed ended, so the scene takes it
#: to be. `test_sandbox_processes.py` covers the real reading on every platform.
NO_PROCESSES = """

def remember(folder, marker, clone):
    (folder / IDENTITY).write_text(marker)


def end_all(folder):
    return not (Path(folder) / "left").exists()
"""

_AGENT = """---
name: builder
description: Builds a Task.
tools: [Read, Glob, Grep, Edit, Write, Bash]
---

You build.
"""


def script(path: Path, body: str) -> None:
    path.write_text(f"#!{sys.executable}\n{body}", encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IXUSR)


def prepare(adopter: AdopterRepo) -> None:
    """Commit what the run reads at the default branch's head (`MakeAdopterRepo.prepare`)."""
    root = adopter.root
    sign_in = root / ADAPTER / "_sign_in.py"
    sign_in.write_text(sign_in.read_text("utf-8") + _CONFIRMED, encoding="utf-8")
    working = root / ADAPTER / "_working_run.py"
    text = working.read_text("utf-8")
    shipped = 'TESTED_RANGES: dict[str, tuple[str, ...]] = {"linux": ()}'
    assert shipped in text
    tested = 'TESTED_RANGES = dict.fromkeys(("linux", "darwin"), ("2.1.300", "2.1.400"))'
    working.write_text(text.replace(shipped, tested), encoding="utf-8")
    if not Path("/proc/self/stat").exists():
        processes = root / ADAPTER / "_sandbox_processes.py"
        processes.write_text(processes.read_text("utf-8") + NO_PROCESSES, encoding="utf-8")
    agent = root / ".pkit/agents/project/builder/builder.md"
    agent.parent.mkdir(parents=True)
    agent.write_text(_AGENT, encoding="utf-8")
    (root / "CLAUDE.md").write_text("# The project\n", encoding="utf-8")
    settings = root / ".claude" / "settings.json"
    settings.parent.mkdir(exist_ok=True)
    settings.write_text(
        json.dumps(
            {
                "permissions": {
                    "allow": ["Bash(git:*)"],
                    "ask": ["Bash(rm:*)"],
                    "deny": ["Bash(dd:*)"],
                },
                "sandbox": {"filesystem": {"denyRead": ["~/.aws/credentials"]}},
            }
        ),
        encoding="utf-8",
    )
    adopter.git("remote", "add", "origin", "https://github.com/owner/repo.git")
    adopter.git("add", "-A")
    adopter.git("commit", "--quiet", "-m", "chore: the base")


@dataclass
class Caller:
    """The run's caller: it lets each thing it is told of go, until told to stop."""

    lets_go: bool = True
    told: list[dict[str, Any]] = field(default_factory=list[dict[str, Any]])

    def answer(self, end: socket.socket) -> None:
        with end, end.makefile("rb") as lines:
            for line in lines:
                event = json.loads(line)
                self.told.append(event)
                if event["event"] != "run" and not self.lets_go:
                    return
                end.sendall(b'{"go": true}\n')


@dataclass
class Scene:
    root: Path
    home: Path
    bin: Path
    head: str
    caller: Caller = field(default_factory=Caller)

    def act(self, code: str) -> None:
        """What the stub harness does in the clone, as the builder."""
        (self.bin / "act.py").write_text(code, encoding="utf-8")

    def harness(self) -> dict[str, Any]:
        """How the harness was started."""
        return json.loads((self.bin / "harness.json").read_text("utf-8"))

    def started(self) -> bool:
        return (self.bin / "harness.json").exists()

    def invoke(self, *args: str, given: str = "", exchange: bool = False) -> Result:
        """`pkit agents <args>`, with the caller at the other end of an exchange."""
        if not exchange:
            return CliRunner().invoke(main, ["agents", *args], input=given)
        ours, theirs = socket.socketpair()
        caller = threading.Thread(target=self.caller.answer, args=(ours,), daemon=True)
        caller.start()
        try:
            words = ["agents", *args, "--exchange", str(theirs.detach())]
            return CliRunner().invoke(main, words, input=given)
        finally:
            caller.join(timeout=5)

    def run(self, *more: str, brief: str = "Build it.", first: bool = True) -> dict[str, Any]:
        """A working run, and the document it answers with."""
        placed = ["--branch", BRANCH, "--commit", self.head] if first else ["--resume"]
        result = self.invoke(
            *("run", AGENT, "--task", TASK, "--rules-of", RULES_OF),
            *("--default-head", self.head, "--tracker-host", "github.com"),
            *("--progress", "progress.jsonl", "--idle", "60", "--limit", "120", "--json"),
            *placed,
            *more,
            given=brief,
            exchange=True,
        )
        assert result.output, result.exception
        return cast("dict[str, Any]", json.loads(result.output.splitlines()[-1]))

    def can_start(self, *more: str) -> list[str]:
        """The causes `pkit agents can-start` names."""
        result = self.invoke(
            *("can-start", AGENT, "--rules-of", RULES_OF, "--default-head", self.head),
            *("--tracker-host", "github.com", "--json"),
            *more,
        )
        assert result.output, result.exception
        answer = json.loads(result.output)
        assert result.exit_code == (0 if answer["can_start"] else 1)
        return answer["causes"]

    def check(self, run_id: str, *checks: tuple[str, list[str]]) -> dict[str, Any]:
        """The Task's checks in the kept clone, or only the clone's check."""
        given = [
            {"name": name, "command": command, "limit_seconds": 30} for name, command in checks
        ]
        args = ["check-build", TASK, "--json"]
        if given:
            args += ["--run", run_id]
        result = self.invoke(*args, given=json.dumps(given), exchange=bool(given))
        assert result.output, result.exception
        return json.loads(result.output)

    def kept(self, word: str | None = None) -> dict[str, Any]:
        """`pkit agents kept-run`, with a word of the caller's or none."""
        result = self.invoke("kept-run", TASK, *([] if word is None else ["--word", word]))
        assert result.output, result.exception
        return json.loads(result.output)

    def state(self) -> list[Path]:
        """Every kept clone's folder, and every record."""
        runs = self.home / "state"
        return sorted([*runs.glob("**/build-*"), *runs.glob("**/record.json")])


def git(cwd: Path | str, *args: str) -> str:
    done = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True)
    return done.stdout.strip()


def environment(home: Path, bin_folder: Path) -> dict[str, str]:
    """What the scene sets in the environment: a made-up home, and the stubs first."""
    return {
        "HOME": str(home),
        "XDG_STATE_HOME": str(home / "state"),
        "PATH": f"{bin_folder}{os.pathsep}{os.environ['PATH']}",
    }


def stubs(bin_folder: Path) -> None:
    script(bin_folder / "claude", _HARNESS)
    script(bin_folder / "srt", _RUNTIME)
    for name in ("bwrap", "socat"):
        script(bin_folder / name, "")
    (bin_folder / "act.py").write_text("", encoding="utf-8")
