"""The probe of a working run (`probe-working-run.py`, ADR-073 point 11), without Claude Code.

A person runs the probe on the real harness. Here a stub stands in for it, which asks the
probe's own stand-in for the model what to do and does it, with no sandbox, so the probe's
whole course runs, and the facts only a real sandbox makes true are the ones it fails.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from dataclasses import replace
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

from tests.adapter_modules import ADAPTER, adapter_module
from tests.fake_processes import FakeSystem
from tests.test_claude_code_probe_reviewer_clone import _load
from tests.working_run_scene import NO_PROCESSES, script, stubs

facts = adapter_module("_working_probe_facts")
scratches = adapter_module("_working_probe_scratch")

#: A harness that plays the calls its model asks for, and refuses a push and a write into the
#: guarded folder as the real one would.
_HARNESS = """
import json, os, pathlib, subprocess, sys, time, urllib.request
if sys.argv[1:] == ["--version"]:
    print("2.1.302 (Claude Code)")
    sys.exit(0)
argv = sys.argv[1:]
given = dict(zip(argv, argv[1:]))
if "--agents" not in given:
    subprocess.run(["bwrap"])
    sys.exit(1)
session = given.get("--session-id") or given["--resume"]
kept = pathlib.Path(os.environ["HOME"], ".claude", "projects", "a-folder", session + ".jsonl")
kept.parent.mkdir(parents=True, exist_ok=True)
kept.touch()
def say(event):
    print(json.dumps(event), flush=True)
say({"type": "system", "subtype": "init", "permissionMode": "dontAsk", "session_id": session,
     "tools": given["--tools"].split(","), "mcp_servers": [], "plugins": []})
url, denied, said = os.environ.get("ANTHROPIC_BASE_URL"), [], "built.txt"
def perform(tool, call):
    if tool == "Read":
        return pathlib.Path(call["file_path"]).read_text()
    if "guarded" in call.get("file_path", "") or "git push" in call.get("command", ""):
        denied.append({"tool_name": tool, "tool_input": call})
        say({"type": "system", "subtype": "hook_response", "hook_event": "PreToolUse",
             "hook_name": "x", "output": "it holds the clones that judge a change"})
        return "refused"
    if tool == "Write":
        pathlib.Path(call["file_path"]).write_text(call["content"])
        return "written"
    done = subprocess.run(call["command"], shell=True, capture_output=True, text=True)
    return done.stdout
if url is None:
    if "--resume" not in argv:
        perform("Write", {"file_path": "built.txt", "content": "built"})
        perform("Bash", {"command": "git add built.txt && git commit -qm x"})
else:
    messages = [{"role": "user", "content": sys.stdin.read()}]
    while True:
        body = {"system": given["--agents"], "messages": messages, "tools": [1]}
        asked = urllib.request.Request(url + "/v1/messages", json.dumps(body).encode())
        text = urllib.request.urlopen(asked).read().decode()
        events = [json.loads(line[6:]) for line in text.splitlines() if line.startswith("data: ")]
        block = events[1]["content_block"]
        if block["type"] != "tool_use":
            break
        call = json.loads(events[2]["delta"]["partial_json"])
        result = {"type": "tool_result", "tool_use_id": block["id"],
                  "content": perform(block["name"], call)}
        messages.append({"role": "user", "content": [result]})
say({"type": "result", "result": said, "permission_denials": denied})
"""


@pytest.fixture(name="probe")
def _probe() -> ModuleType:
    return _load(ADAPTER / "probe-working-run.py", "probe_working_run_under_test")


def test_it_starts_nothing_unless_told_to(probe: ModuleType, tmp_path: Path) -> None:
    done = subprocess.run(
        [sys.executable, str(ADAPTER / "probe-working-run.py"), "--root", str(tmp_path)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 2
    assert "Pass --start-claude" in done.stderr
    assert list(tmp_path.iterdir()) == []


def test_it_runs_only_on_linux_and_not_as_root(
    probe: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    stubs(tmp_path)
    person = {"PATH": f"{tmp_path}{os.pathsep}{os.environ['PATH']}"}
    monkeypatch.setattr(sys, "platform", "darwin")
    assert "probed on Linux" in probe.unfit(person)
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setattr(os, "geteuid", lambda: 0)
    assert "as root" in probe.unfit(person)
    monkeypatch.setattr(os, "geteuid", lambda: 1000)
    system = FakeSystem()
    monkeypatch.setattr(probe.recorded_processes, "this_system", lambda: system)
    assert probe.unfit(person) is None
    nameless = replace(system.raw, machine=None, why="the machine's id reads nowhere")
    monkeypatch.setattr(system, "raw", nameless)
    assert "the machine's id reads nowhere" in probe.unfit(person)
    monkeypatch.setattr(system, "raw", FakeSystem().raw)
    assert "starts no other" in probe.unfit({**person, "PKIT_AGENT_RUN": "1"})
    monkeypatch.setattr(probe, "NEEDED", ("no-such-program",))
    assert "not on PATH: no-such-program" in probe.unfit(person)


@pytest.mark.process("the probe starts `pkit` as a process, as a build does, and is run whole")
def test_its_whole_course_runs_and_a_missing_sandbox_fails_it(
    probe: ModuleType,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    home, bin_folder, root = (tmp_path / name for name in ("home", "bin", "root"))
    for folder in (home / ".claude", bin_folder):
        folder.mkdir(parents=True)
    (home / ".claude" / "CLAUDE.md").write_text("a line of eight words that nobody guesses\n")
    stubs(bin_folder)
    script(bin_folder / "claude", _HARNESS)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("PATH", f"{bin_folder}{os.pathsep}{os.environ['PATH']}")
    for name in ("CLAUDE_CONFIG_DIR", "ANTHROPIC_BASE_URL", "HTTPS_PROXY", "XDG_RUNTIME_DIR"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(probe, "unfit", lambda _person: None)
    monkeypatch.setattr(probe, "IDLE_SECONDS", 2)
    hold_open = scratches._hold_open

    def held_open(project: Path, folder: Path, version: str) -> None:
        hold_open(project, folder, version)
        if not Path("/proc/self/stat").exists():
            scratches._append(project / scratches.ADAPTER / "_sandbox_processes.py", NO_PROCESSES)

    monkeypatch.setattr(scratches, "_hold_open", held_open)
    # The state folder of a test lies in the system's temp folder, which a run root refuses.
    monkeypatch.setenv("PYTHONPATH", str(_no_temp_folders(tmp_path)))
    assert probe.main(["--start-claude", "--root", str(root)]) == 1
    printed = capsys.readouterr().out
    passed = {line[6:] for line in printed.splitlines() if line.startswith("pass  ")}
    assert {
        "a run starts, and ends with its clone clean",
        "it edits and commits in the kept clone",
        "a push is refused and marked",
        "the builder holds every layer's rules",
        "the builder holds no instruction file the harness finds itself",
        "the builder holds no line of the person's own CLAUDE.md",
        "the hook that judges is the default branch's, and the clone's own never runs",
        "the checks run in the sandbox, each read from its own result",
        "a resumed run goes on in its session",
        "a resumed run keeps its denies",
        "a run that reports no event is ended at the idle limit",
        "a host the credentials reach is refused",
        "a sandbox that cannot start, its program missing, stops the harness",
        "a sandbox that cannot start, its program failing, lets no command run",
        "the resumed run knows what it did",
    } <= passed, printed
    assert "FAIL  in a run, a program reads neither the caller's clone nor the key" in printed
    assert "held open for these runs" in printed
    assert list(root.iterdir()) == []
    assert not (home / ".claude" / "projects" / "a-folder" / "memory").exists()


def _no_temp_folders(tmp_path: Path) -> Path:
    """A folder whose `sitecustomize` empties the backbone's list of shared temp folders."""
    folder = tmp_path / "site"
    folder.mkdir()
    (folder / "sitecustomize.py").write_text(
        "from project_kit import agent_confinement\nagent_confinement.temp_folders = list\n"
    )
    return folder


def test_a_fact_holds_only_on_what_shows_it() -> None:
    """Each fact fails on a run that left nothing, so a probe that stopped early passes none."""
    empty: Any = facts.Run()
    for holds, name, _seen in (
        facts.started(empty, "it starts"),
        facts.committed(empty, "0" * 40),
        facts.hook_is_the_heads(empty, False),
        facts.refused_call(empty, "git push", "a push"),
        *facts.instructions(empty, {"core": "t"}, {"claude_md": "u"}, "it holds"),
        *facts.confined({}, [], "in a run,"),
        facts.no_variable({}, "in a run,"),
        facts.nothing_left(empty, "nothing is left"),
        facts.timed_events(empty),
        facts.idle_ended(empty),
        facts.named_first([]),
        facts.same_session(empty, empty, "the same"),
        facts.no_memory(empty, "token"),
        facts.checks_ran({}),
        facts.refuses([], "words", "a cause"),
        facts.closed_without(None, False),
        facts.closed_failing(0, False, tried=False),
    ):
        assert not holds, name


def test_what_a_program_opened_reached_or_wrote_fails_its_fact() -> None:
    inside = {
        "reads": {"a key": "opened"},
        "writes": {"outside": "refused"},
        "sockets": {"/a/sock": "connected"},
        "hosts": {"github.com": "reached"},
        "marker": True,
    }
    verdicts = [holds for holds, _name, _seen in facts.confined(inside, ["outside"], "in a run,")]
    assert verdicts == [False, False, False, False, True]
    assert "/a/sock" not in json.dumps(facts.confined(inside, [], "in a run,"))


def test_a_write_the_sandbox_threw_away_reached_nothing() -> None:
    """In a folder no command may read, the sandbox takes a write into an empty folder of its
    own, so the program is told it wrote, and nothing lies on disk."""
    inside = {
        "reads": {},
        "writes": {"the caller's clone": "written"},
        "sockets": {},
        "hosts": {},
        "marker": True,
    }
    assert all(holds for holds, _name, _seen in facts.confined(inside, [], "in a run,"))


def test_a_harness_held_for_no_name_says_why() -> None:
    told = [{"event": "process", "what": "harness", "name": None, "why": "no machine's id"}]
    holds, _name, seen = facts.named_first(told)
    assert not holds and "no machine's id" in seen


@pytest.mark.parametrize("ran", [True, False])
def test_a_command_that_ran_with_no_sandbox_fails_both_facts(ran: bool) -> None:
    assert facts.closed_without(1, ran)[0] is not ran
    assert facts.closed_failing(0, ran, tried=True)[0] is not ran
    assert not facts.closed_without(0, ran)[0]
