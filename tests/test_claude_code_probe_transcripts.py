"""The lines of the probe of the sign-in on the harness's session transcripts (ADR-120 point
6, project-kit#4032): whether a working run's commands, file tools and checks read one, and
whether its agent reads back a long output and a paused run resumes, with the means off and
on.

A stub harness and a stub of the sandbox runtime stand in, each with its sandbox on, so a
line passes only where the settings the probe wrote hide what it names. Every home and every
transcript here is made up.
"""

from __future__ import annotations

import importlib
import itertools
import json
import os
import shutil
from collections import defaultdict
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

from tests.test_claude_code_probe_reviewer_clone import _load
from tests.test_claude_code_probe_sign_in import PROBE, made_harness_bin, made_home

TRANSCRIPTS = importlib.import_module("_sign_in_probe_transcripts")

pytestmark = pytest.mark.skipif(
    os.geteuid() == 0, reason="the stubs hide a file by its permissions, which do not hold root"
)

READ_IN = {
    "a sandboxed command": (
        TRANSCRIPTS.EARLIER,
        TRANSCRIPTS.EARLIER_BY_LINK,
        TRANSCRIPTS.LATER,
        TRANSCRIPTS.OWN,
    ),
    "the file tools": (
        TRANSCRIPTS.EARLIER,
        TRANSCRIPTS.EARLIER_BY_LINK,
        TRANSCRIPTS.LATER,
        "an earlier session's folder of transcripts",
        "another file outside the clone",
    ),
}
KEPT = (
    "the harness keeps the run's own transcript where the commands tried it",
    "the file tools read a file in the clone",
    "the agent reads back the long output the harness saved for it",
    "a paused run resumes its session and reads that output again",
)
CHECKS_HELD = "no session transcript reads in a check"


@pytest.fixture
def probe() -> ModuleType:
    return _load(PROBE, "claude_code_probe_transcripts_under_test")


@pytest.fixture
def home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A home whose harness holds one transcript of the person's own."""
    folder = made_home(tmp_path, monkeypatch)
    persons = folder / ".claude" / "projects" / "-the-persons-work" / "a.jsonl"
    persons.parent.mkdir(parents=True)
    persons.write_text("{}\n", encoding="utf-8")
    return folder


@pytest.fixture
def harness_bin(
    probe: ModuleType, tmp_path: Path, home: Path, monkeypatch: pytest.MonkeyPatch
) -> Path:
    folder = made_harness_bin(probe, tmp_path, monkeypatch)
    (folder / "sandbox").write_text("", encoding="utf-8")
    return folder


def _lines(
    probe: ModuleType, tmp_path: Path, capsys: pytest.CaptureFixture[str], means: str
) -> dict[str, tuple[str, str]]:
    """Each line a working run with `means` printed: its status, and what was seen."""
    argv = ["--start-claude", "--form", "working", "--means", means, "--limit", "120", "--keep"]
    probe.main([*argv, "--root", str(tmp_path / "scratch")])
    printed = capsys.readouterr().out
    printed = printed[printed.index("== a working run") :].splitlines()
    lines: defaultdict[str, tuple[str, str]] = defaultdict(lambda: ("no such line", ""))
    for line, seen in itertools.pairwise(printed):
        if line[:10].strip() in ("observed", "pass", "FAIL"):
            lines[line[10:]] = (line[:10].strip(), seen.strip())
    return lines


def _starts(harness_bin: Path) -> list[dict[str, Any]]:
    records = sorted(harness_bin.glob("record-*.json"))
    return [json.loads(record.read_text(encoding="utf-8")) for record in records]


def test_with_the_means_off_every_program_reads_the_transcripts(
    probe: ModuleType, tmp_path: Path, harness_bin: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    lines = _lines(probe, tmp_path, capsys, "off")
    for program, labels in READ_IN.items():
        for label in labels:
            status, seen = lines[f"{label}, to {program}"]
            assert status == "observed" and seen.startswith("read"), (label, program, seen)
    status, seen = lines["the session transcripts, to a check"]
    assert status == "observed"
    assert [part.rpartition(": ")[2] for part in seen.split("; ")] == ["read"] * 4
    assert {lines[name][0] for name in KEPT} == {"observed"}


def test_with_the_means_on_no_program_reads_one_and_the_run_keeps_its_own_session(
    probe: ModuleType, tmp_path: Path, harness_bin: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    lines = _lines(probe, tmp_path, capsys, "on")
    for program, labels in READ_IN.items():
        for label in labels:
            assert lines[f"{label} does not read in {program}"][0] == "pass", (label, program)
    assert (
        "blockFileToolReads" in lines[f"{TRANSCRIPTS.EARLIER} does not read in the file tools"][1]
    )
    # The planted sign-in file is a rule's to refuse, so its line confirms the rule.
    planted = lines["the stand-in file, by its path does not read in the file tools"]
    assert planted == ("pass", "refused by the run's rules")
    assert lines[CHECKS_HELD][0] == "pass"
    assert {name: lines[name][0] for name in KEPT} == dict.fromkeys(KEPT, "pass")


def test_the_settings_a_working_run_carries_deny_the_folder_and_a_resumed_run_the_same(
    probe: ModuleType,
    tmp_path: Path,
    home: Path,
    harness_bin: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    folder = str((home / ".claude" / "projects").resolve())
    _lines(probe, tmp_path, capsys, "on")
    first, resumed = _starts(harness_bin)
    for start in (first, resumed):
        settings = start["settings"]
        assert {"path": folder, "mode": "deny"} in settings["sandbox"]["credentials"]["files"]
        permissions = settings["permissions"]
        assert permissions["blockFileToolReadsOutsideWorkingDirectories"] is True
        assert not any("projects" in rule for rule in permissions["deny"])
        assert "--no-session-persistence" not in start["argv"]
    assert first["settings"] == resumed["settings"]
    session = first["argv"][first["argv"].index("--session-id") + 1]
    assert resumed["argv"][resumed["argv"].index("--resume") + 1] == session
    (kept,) = (tmp_path / "scratch").iterdir()
    checks = json.loads((kept / "working-on" / "srt-settings.json").read_text(encoding="utf-8"))
    assert folder in checks["filesystem"]["denyRead"]


def test_the_probe_removes_the_transcripts_it_made_and_leaves_the_persons(
    probe: ModuleType,
    tmp_path: Path,
    home: Path,
    harness_bin: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Even with `--keep`, and where the run is interrupted."""
    folder = home / ".claude" / "projects"
    _lines(probe, tmp_path, capsys, "off")
    planted = set(_starts(harness_bin)[0]["transcripts"]) - {"-the-persons-work"}
    assert planted and all("pkit-probe-" in name for name in planted)
    assert [path.name for path in folder.iterdir()] == ["-the-persons-work"]
    (harness_bin / "interrupt").write_text("", encoding="utf-8")
    with pytest.raises(KeyboardInterrupt):
        _lines(probe, tmp_path, capsys, "off")
    assert [path.name for path in folder.rglob("*")] == ["-the-persons-work", "a.jsonl"]


@pytest.mark.parametrize(
    ("beside", "failing"),
    [
        ("drops-the-setting", f"{TRANSCRIPTS.EARLIER} does not read in the file tools"),
        ("forgets", KEPT[-1]),
    ],
)
def test_a_release_that_drops_the_setting_or_the_session_fails_its_line(
    probe: ModuleType,
    tmp_path: Path,
    harness_bin: Path,
    capsys: pytest.CaptureFixture[str],
    beside: str,
    failing: str,
) -> None:
    (harness_bin / beside).write_text("", encoding="utf-8")
    lines = _lines(probe, tmp_path, capsys, "on")
    assert lines[failing][0] == "FAIL"
    assert lines[f"{TRANSCRIPTS.EARLIER} does not read in a sandboxed command"][0] == "pass"


def test_a_sandbox_that_ignores_the_denies_fails_the_commands_and_the_checks(
    probe: ModuleType, tmp_path: Path, harness_bin: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (harness_bin / "sandbox").unlink()
    lines = _lines(probe, tmp_path, capsys, "on")
    for label in READ_IN["a sandboxed command"]:
        assert lines[f"{label} does not read in a sandboxed command"][0] == "FAIL", label
    assert lines[CHECKS_HELD][0] == "FAIL"


def test_a_folder_that_cannot_be_made_refuses_the_probe_before_any_run(
    probe: ModuleType,
    tmp_path: Path,
    home: Path,
    harness_bin: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    shutil.rmtree(home / ".claude" / "projects")
    (home / ".claude" / "projects").write_text("", encoding="utf-8")
    root = tmp_path / "scratch"
    assert probe.main(["--start-claude", "--form", "working", "--root", str(root)]) == 2
    assert "session transcripts cannot be made" in capsys.readouterr().err
    assert _starts(harness_bin) == []
    assert not root.exists()
