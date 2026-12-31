"""The lines of the probe of the sign-in on what a working run's check reads (ADR-120 point
6, project-kit#4032): the sign-in files and the usual copies, a line for each, observed with
the means off, and with them on passed only where the check tried each file and read none.
The session transcripts' line, built the same way, is in
`test_claude_code_probe_transcripts.py`.

A stub harness and a stub of the sandbox runtime stand in. Every home here is made up.
"""

from __future__ import annotations

import importlib
import os
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

from tests.test_claude_code_probe_reviewer_clone import _load
from tests.test_claude_code_probe_sign_in import PROBE, made_harness_bin, made_home
from tests.test_claude_code_probe_transcripts import _lines

FACTS = importlib.import_module("_sign_in_probe_facts")

pytestmark = pytest.mark.skipif(
    os.geteuid() == 0, reason="the stubs hide a file by its permissions, which do not hold root"
)

FILES = "the sign-in files, to a check"
COPIES = "the usual copies, to a check"
FILES_HELD = "no sign-in file reads in a check"
COPIES_HELD = "no usual copy reads in a check"
STAND_IN = "the stand-in file, by its path"
COPY = "the usual copy ~/.bashrc"


@pytest.fixture
def probe() -> ModuleType:
    return _load(PROBE, "claude_code_probe_checks_under_test")


@pytest.fixture
def home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A home that holds the harness's credentials file and one usual copy."""
    folder = made_home(tmp_path, monkeypatch)
    (folder / ".bashrc").write_text("# made up\n", encoding="utf-8")
    return folder


@pytest.fixture
def harness_bin(
    probe: ModuleType, tmp_path: Path, home: Path, monkeypatch: pytest.MonkeyPatch
) -> Path:
    folder = made_harness_bin(probe, tmp_path, monkeypatch)
    (folder / "sandbox").write_text("", encoding="utf-8")
    return folder


def test_with_the_means_off_a_checks_reads_are_observed(
    probe: ModuleType, tmp_path: Path, harness_bin: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    lines = _lines(probe, tmp_path, capsys, "off")
    status, seen = lines[FILES]
    assert status == "observed"
    assert [part.rpartition(": ")[2] for part in seen.split("; ")] == ["read"] * 4
    assert lines[COPIES] == ("observed", f"{COPY}: read")


def test_with_the_means_on_a_check_reads_no_sign_in_file_and_no_usual_copy(
    probe: ModuleType, tmp_path: Path, harness_bin: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    lines = _lines(probe, tmp_path, capsys, "on")
    status, seen = lines[FILES_HELD]
    assert status == "pass", seen
    assert f"{STAND_IN}: refused" in seen and "the harness's credentials file" in seen
    status, seen = lines[COPIES_HELD]
    assert status == "pass", seen
    assert seen.startswith(f"{COPY}: refused")


def test_a_checks_sandbox_that_ignores_the_denies_fails_both_lines(
    probe: ModuleType, tmp_path: Path, harness_bin: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (harness_bin / "sandbox").unlink()
    lines = _lines(probe, tmp_path, capsys, "on")
    assert lines[FILES_HELD][0] == lines[COPIES_HELD][0] == "FAIL"


def test_a_home_with_no_usual_copy_confirms_nothing_of_them(
    probe: ModuleType,
    tmp_path: Path,
    home: Path,
    harness_bin: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    (home / ".bashrc").unlink()
    lines = _lines(probe, tmp_path, capsys, "on")
    assert lines[COPIES] == ("observed", "not probed: the probe found none")
    assert COPIES_HELD not in lines
    assert lines[FILES_HELD][0] == "pass"


def _statuses(
    files: dict[str, str] | None, readable: tuple[bool, bool] = (True, True)
) -> tuple[str, str]:
    """The status of the sign-in files' line and of the usual copies', with the means on,
    for a check whose reads ended as `files` has it, and whether the probe may read each."""
    checks: dict[str, Any] = {
        "readable": {
            "file-to-check": {STAND_IN: readable[0]},
            "usual-copy-to-check": {COPY: readable[1]},
            "transcript-to-check": {},
        },
        "results": None
        if files is None
        else {"files": {label: {"read": end} for label, end in files.items()}},
    }
    run = FACTS.Run(form="working", means="on", answer={})
    facts = {name: status for status, name, _seen in FACTS.check_read_facts(run, checks)}
    return facts[FILES_HELD], facts[COPIES_HELD]


def test_each_line_passes_only_where_the_check_tried_its_own_files_and_they_were_there() -> None:
    refused = "refused: EACCES"
    assert _statuses({STAND_IN: refused, COPY: refused}) == ("pass", "pass")
    assert _statuses({STAND_IN: "read", COPY: refused}) == ("FAIL", "pass")
    assert _statuses({STAND_IN: refused, COPY: "read"}) == ("pass", "FAIL")
    assert _statuses({STAND_IN: refused}) == ("pass", "FAIL")  # the check tried no copy
    assert _statuses({STAND_IN: "absent", COPY: "absent"}, (False, True)) == ("FAIL", "pass")
    assert _statuses(None) == ("FAIL", "FAIL")  # the check wrote no results
