"""The probe of the session a command runs in and of a recorded process (ADR-100 point 11, its
first three items).

- one command starts a session, has it and its helper read, sees it end, and probes a run's lock
  in it; the same readings are taken in a session that goes on already;
- a process's name tells a process that goes on from one that ended;
- a fact passes only on the reading that shows it, from the place it names;
- no session is started from an agent's run or a session's own shell.

No agent starts: a stand-in for the harness runs the shell commands its brief gives it, in the
environment Claude Code gives a command.
"""

from __future__ import annotations

import json
import os
import shlex
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

ADAPTER = Path(__file__).resolve().parent.parent / ".pkit" / "adapters" / "claude-code"
PROBE = ADAPTER / "probe-session.py"
PKIT = shlex.join([sys.executable, "-P", "-m", "project_kit"])
#: What a session sets for its commands, cleared so a test runs as from a person's terminal.
SESSION_VARIABLES = ("CLAUDECODE", "CLAUDE_PID", "CLAUDE_CODE_EXECPATH", "AI_AGENT")

HARNESS = f"""#!{sys.executable}
import json, os, re, subprocess, sys
sys.path.insert(0, {str(ADAPTER)!r})
sys.dont_write_bytecode = True
from _session_probe_processes import program_of
os.environ.update(CLAUDECODE="1", CLAUDE_PID=str(os.getpid()), AI_AGENT="stand-in")
os.environ["CLAUDE_CODE_EXECPATH"] = program_of(os.getpid())
background = []
for line in sys.stdin:
    for command in re.findall("`([^`]*probe-[^`]*)`", line):
        if "in the background" in line:
            background.append(subprocess.Popen(command, shell=True, stdout=2))
        else:
            subprocess.run(command, shell=True, stdout=2)
for process in background:
    process.wait()
print(json.dumps({{"num_turns": 3, "total_cost_usd": 0.0123, "result": "a private answer"}}))
"""


@pytest.fixture
def harness(tmp_path: Path) -> Path:
    path = tmp_path / "bin" / "claude"
    path.parent.mkdir()
    path.write_text(HARNESS, encoding="utf-8")
    path.chmod(0o755)
    return path


def _env(harness: Path, **added: str) -> dict[str, str]:
    env = {name: value for name, value in os.environ.items() if name not in SESSION_VARIABLES}
    env["PATH"] = os.pathsep.join([str(harness.parent), env["PATH"]])
    return {**env, **added}


def _command(command: str, root: Path, *options: str) -> list[str]:
    return [sys.executable, str(PROBE), command, *options, "--root", str(root), "--pkit", PKIT]


@pytest.mark.process("a session of its own, whose shell and helper read, and which ends")
def test_one_command_probes_a_session_from_its_start_to_its_end(
    tmp_path: Path, harness: Path
) -> None:
    root = tmp_path / "probe"
    done = subprocess.run(
        _command("watch", root, "--start-claude", "--run-lock", "--patience", "60"),
        env=_env(harness),
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=180,
    )
    assert done.returncode == 0, done.stdout + done.stderr
    # The probe of a run's lock ran in the same session, its two places read.
    assert done.stdout.count("| pass |") == 20
    [results] = root.glob("*/results.md")
    held = results.read_text(encoding="utf-8")
    assert held.count("| pass |") == 10
    assert "3 turns and $0.0123" in held
    assert "a private answer" not in done.stdout + done.stderr


@pytest.mark.process("a session that goes on already, read from its shell, a helper's and outside")
@pytest.mark.parametrize("terminal_first", [True, False])
def test_the_parts_start_in_any_order(tmp_path: Path, harness: Path, terminal_first: bool) -> None:
    root = tmp_path / "probe"
    patience = ("--patience", "60")
    helper = shlex.join(_command("read", root, "--as", "helper"))
    session = shlex.join(_command("read", root, "--as", "session", *patience))
    starts = [
        (_command("watch", root, "--until-end", *patience), ""),
        ([str(harness)], f"`{helper}`\n`{session}`\n"),
    ]
    running: list[subprocess.Popen[str]] = []
    for command, given in starts if terminal_first else reversed(starts):
        process = subprocess.Popen(
            command,
            env=_env(harness),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        assert process.stdin is not None
        process.stdin.write(given)
        process.stdin.close()
        process.stdin = None
        running.append(process)
    said = [process.communicate(timeout=120)[0] for process in running]
    assert [process.returncode for process in running] == [0, 0], said
    assert (root / "results.md").read_text(encoding="utf-8").count("| pass |") == 10


@pytest.mark.process("processes named, ended and read by the backbone's own commands")
def test_a_name_tells_a_process_that_goes_on_from_one_that_ended(tmp_path: Path) -> None:
    # Looking for a process given the ended one's id takes minutes, so none is looked for.
    done = subprocess.run(
        _command("names", tmp_path, "--seconds", "0"), capture_output=True, text=True, timeout=120
    )
    assert done.returncode == 1, done.stderr
    held = (tmp_path / "names.md").read_text(encoding="utf-8")
    assert held in done.stdout
    assert held.count("| pass |") == 3
    assert held.count("| not read |") == 1


@pytest.mark.parametrize(
    ("added", "why"),
    [({"PKIT_AGENT_RUN": "1"}, "an agent's run"), ({"CLAUDECODE": "1"}, "a session's shell")],
)
def test_no_session_starts_from_an_agents_run_or_a_sessions_shell(
    tmp_path: Path, harness: Path, added: dict[str, str], why: str
) -> None:
    done = subprocess.run(
        _command("watch", tmp_path / "probe", "--start-claude"),
        env=_env(harness, **added),
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert done.returncode == 2
    assert why in done.stderr
    assert not (tmp_path / "probe").exists()


# ---- the verdicts --------------------------------------------------------------------------

SPACES = {"one": ("same", "same"), "two": ("process namespace 1", "process namespace 2")}


def _judged(spaces: str, **changed: dict[str, Any]) -> dict[str, str]:
    """The verdict on each fact, on Linux, where every reading holds but for `changed`."""
    inside, outside = SPACES[spaces]
    one = spaces == "one"

    def place(in_session: bool) -> dict[str, Any]:
        return {
            "in_session": in_session,
            "confinement": inside if in_session else outside,
            "found": in_session,
            "why": None,
            "declared": 40 if in_session else None,
            "process": "a name" if in_session and one else None,
            "process_why": None,
            "shown": in_session and one,
            "shown_why": "",
        }

    other = {"state": "running" if one else "cannot-tell", "why": ""}
    places = {"session": place(True), "helper": place(True), "terminal": place(False)}
    seen: dict[str, Any] = {
        "alive": ["running", ""],
        "end": ["ended", ""],
        "other": other,
        "from_session": other,
        "same": ["one", ""] if one else None,
        "is_started": True,
    }
    for name, values in changed.items():
        (seen if name == "seen" else places[name]).update(values)
    script = (
        "import importlib, json, sys; probe = importlib.import_module('probe-session'); "
        "sys.platform = 'linux'; facts = probe.judge(*json.loads(sys.argv[1])); "
        "print(json.dumps({says: verdict for verdict, says, _ in facts}))"
    )
    done = subprocess.run(
        [sys.executable, "-c", script, json.dumps([places, seen])],
        cwd=ADAPTER,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(done.stdout)


def _not_passed(verdicts: dict[str, str]) -> list[str]:
    return [verdict for verdict in verdicts.values() if verdict != "pass"]


@pytest.mark.parametrize("spaces", ["one", "two"])
def test_every_fact_passes_where_every_reading_holds(spaces: str) -> None:
    assert set(_judged(spaces).values()) == {"pass"}


@pytest.mark.parametrize(
    ("spaces", "changed"),
    [
        ("one", {"session": {"found": False}}),
        ("one", {"seen": {"is_started": False}}),
        ("one", {"helper": {"declared": 41}}),
        ("one", {"terminal": {"found": True}}),
        ("one", {"seen": {"alive": ["ended", ""]}}),
        ("one", {"seen": {"end": ["running", ""]}}),
        ("one", {"seen": {"same": ["two", ""]}}),
        ("one", {"helper": {"shown": False}}),
        ("two", {"session": {"shown": True}}),
        ("two", {"seen": {"other": {"state": "ended", "why": ""}}}),
        ("two", {"seen": {"from_session": {"state": "ended", "why": ""}}}),
    ],
)
def test_a_reading_that_shows_otherwise_fails_its_fact_alone(
    spaces: str, changed: dict[str, Any]
) -> None:
    assert _not_passed(_judged(spaces, **changed)) == ["FAIL"]


@pytest.mark.parametrize(
    "changed",
    [
        {"terminal": {"in_session": True}},
        {"helper": {"in_session": False}},
        {"seen": {"end": None}},
        {"seen": {"from_session": None}},
        {"session": {"shown": None}},
    ],
)
def test_what_was_not_read_from_its_place_never_passes(changed: dict[str, Any]) -> None:
    assert _not_passed(_judged("one", **changed)) == ["not read"]
