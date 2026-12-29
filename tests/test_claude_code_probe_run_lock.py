"""The probe of a run's lock and of the boot (ADR-100 point 11, the item ADR-125 adds).

- its three commands together take a run through its phases, with the backbone's own run
  command, and read the lock and the boot at each; nothing it started is left;
- a run command that refuses ends it at once, with no result;
- a fact passes only on the reading that shows it, from the place it names.

No agent starts: the probe's own stub runner stands in for a harness.
"""

from __future__ import annotations

import json
import os
import shlex
import subprocess
import sys
from pathlib import Path

import pytest

ADAPTER = Path(__file__).resolve().parent.parent / ".pkit" / "adapters" / "claude-code"
PROBE = ADAPTER / "probe-run-lock.py"
PKIT = shlex.join([sys.executable, "-P", "-m", "project_kit"])


def _start(command: str, root: Path, *options: str, session: bool) -> subprocess.Popen[str]:
    env = {name: value for name, value in os.environ.items() if name != "CLAUDECODE"}
    if session:
        env["CLAUDECODE"] = "1"
    shared = ["--root", str(root), "--pkit", PKIT, "--patience", "60"]
    return subprocess.Popen(
        [sys.executable, str(PROBE), command, *shared, *options],
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )


def _is_running(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


@pytest.mark.process("a lock held by one command and read from others, as its processes are killed")
def test_the_three_commands_read_a_run_through_its_end(tmp_path: Path) -> None:
    watchers = [
        _start("watch", tmp_path, "--as", "session", session=True),
        _start("watch", tmp_path, "--as", "terminal", session=False),
    ]
    holder = _start("hold", tmp_path, session=True)
    printed, said = holder.communicate(timeout=120)
    assert holder.returncode == 0, printed + said
    for watcher in watchers:
        watcher.communicate(timeout=60)
        assert watcher.returncode == 0
    assert printed.count("| pass |") == 10
    [results] = tmp_path.glob("*/results.md")
    assert results.read_text(encoding="utf-8") in printed
    for started in tmp_path.glob("*/run-?.json"):
        assert not any(map(_is_running, json.loads(started.read_text(encoding="utf-8")).values()))


@pytest.mark.process("a run command that refuses, started by the probe's own caller")
def test_a_run_command_that_refuses_ends_the_probe(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("PKIT_AGENT_RUN", "1")
    holder = _start("hold", tmp_path, session=True)
    printed, said = holder.communicate(timeout=60)
    assert holder.returncode == 1
    assert "the runs did not start" in said
    assert "pass" not in printed


def _judged(run: Path, readers: tuple[str, ...], **changed: dict[str, object]) -> list[str]:
    """The verdicts on a run whose every reading holds but for `changed`, by its file's name."""
    phases = ("running", "caller-killed", "one-left", "ended")
    for name in readers:
        for phase in phases:
            seen: dict[str, object] = {
                "lock": "free" if phase == "ended" else "taken",
                "boot": "boot-1",
                "why": None,
                "in_session": name == "session",
                "confinement": "outside any sandbox",
            }
            key = f"{phase}_{name}".replace("-", "_")
            seen.update(changed.get(key, {}))
            (run / f"{phase}.{name}.json").write_text(json.dumps(seen), encoding="utf-8")
    script = (
        "import importlib, json, pathlib, sys; probe = importlib.import_module('probe-run-lock'); "
        "facts = probe.judge(pathlib.Path(sys.argv[1]), json.loads(sys.argv[2]), True); "
        "print(json.dumps([verdict for verdict, _, _ in facts]))"
    )
    done = subprocess.run(
        [sys.executable, "-c", script, str(run), json.dumps(readers)],
        cwd=ADAPTER,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(done.stdout)


BOTH = ("session", "terminal")


def test_a_fact_passes_only_on_the_reading_that_shows_it(tmp_path: Path) -> None:
    session, terminal, left, boot = slice(0, 4), slice(4, 8), 8, 9
    held = _judged(tmp_path, BOTH)
    assert held == ["pass"] * 10

    early = _judged(tmp_path, BOTH, caller_killed_session={"lock": "free"})
    assert early[session] == ["pass", "FAIL", "pass", "pass"]
    kept = _judged(tmp_path, BOTH, ended_terminal={"lock": "taken"})
    assert kept[terminal] == ["pass", "pass", "pass", "FAIL"]
    assert kept[left] == "pass"

    assert _judged(tmp_path, BOTH, running_terminal={"boot": "boot-2"})[boot] == "FAIL"
    unread = _judged(tmp_path, BOTH, running_terminal={"boot": None, "why": "refused"})
    assert unread[boot] == "FAIL"


def test_a_place_that_was_not_read_never_passes(tmp_path: Path) -> None:
    alone = _judged(tmp_path, ("session",))
    assert alone[4:8] == ["not read"] * 4
    assert alone[9] == "not read"
    # A watcher named the terminal, started from the session's shell.
    elsewhere = _judged(tmp_path, BOTH, running_terminal={"in_session": True})
    assert elsewhere[4] == "not read"
