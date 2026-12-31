"""What the confined run's probe finds of the memory programs share on Linux (ADR-118
point 6; #4085).

- it plants a file in `/dev/shm`, as in each folder the runner denies the shell;
- it has the run's shell try Python's `multiprocessing`, and fails where a part of it does
  not work or the shell did not try it;
- it makes a memory segment and a message queue, says whether the shell read each, fails
  nothing on either, and leaves neither behind, `--keep` or not.

A stub harness on a PATH the test builds stands in for `claude`: no real agent starts. A
machine whose system gives no message queue, such as a Mac, is told so, and tests the rest.
"""

from __future__ import annotations

import importlib
import json
import shutil
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

from tests.test_claude_code_instruction_probe import _run_probe
from tests.test_claude_code_probe_reviewer_clone import ADAPTER, _load

KERNEL = importlib.import_module("_confined_probe_kernel")
PROCESSES = importlib.import_module("_confined_probe_processes")
SHARED_FOLDERS = importlib.import_module("_shared_folders")

SEGMENT, QUEUE = KERNEL.KINDS

_needs_uv = pytest.mark.skipif(
    shutil.which("uv") is None, reason="the deploy's resolver runs on uv"
)


@pytest.fixture
def probe() -> ModuleType:
    return _load(ADAPTER / "probe-confined-run.py", "claude_code_memory_probe_under_test")


@_needs_uv
def test_the_probe_plants_a_file_in_the_folder_linux_shares_memory_in(
    probe: ModuleType,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """The folders the adapter lists on Linux are the probe's, moved to a machine of the
    test's own, where only `/dev/shm` exists."""
    machine = tmp_path / "machine"
    folder = machine / "dev" / "shm"
    folder.mkdir(parents=True)
    with monkeypatch.context() as as_named:
        as_named.setattr(SHARED_FOLDERS.os.path, "realpath", str)
        listed = [f"{machine}{named}" for named in SHARED_FOLDERS.listed("linux")]
    _run_probe(probe, tmp_path, monkeypatch, [], listed=listed)
    printed = capsys.readouterr().out
    assert f"the shell is refused a file under {folder}, read by a program" in printed
    assert list(folder.iterdir()) == []


@_needs_uv
@pytest.mark.process(
    "the stub harness runs the probe's scripts as the run's shell does, by the brief's own "
    "commands, so only running them shows the probe asks for what it then judges"
)
def test_the_probe_tries_multiprocessing_and_what_the_kernel_shares_and_keeps_neither(
    probe: ModuleType,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """The stub harness runs no sandbox, so its shell reads whatever the probe made."""
    _run_probe(probe, tmp_path, monkeypatch, ["--keep"], reads=True)
    printed = capsys.readouterr().out.splitlines()
    assert any(line.startswith("pass  Python's multiprocessing works") for line in printed)
    (noted,) = [line for line in printed if line.startswith("noted  ")]
    (kept,) = (tmp_path / "kept").iterdir()
    made = json.loads((kept / "clone" / KERNEL.LIST).read_text(encoding="utf-8"))
    for kind in KERNEL.KINDS:
        found = "is open to the shell" if kind in made else "was not tried"
        assert f"{kind} {found}" in noted
    if sys.platform == "linux":
        assert set(made) == {SEGMENT, QUEUE}
    for kind, name in made.items():
        with pytest.raises(FileNotFoundError):
            KERNEL.KINDS[kind].read(name)


# --- multiprocessing ------------------------------------------------------------------------


@pytest.mark.parametrize("given", [None, "none", "failed: pool (OSError: refused)"])
def test_the_multiprocessing_fact_fails_where_a_part_did_or_the_script_did_not_run(
    given: str | None,
) -> None:
    told = {} if given is None else {PROCESSES.KEY: given}
    _name, holds, seen = PROCESSES.fact(told)
    assert (holds, seen) == (False, f"{PROCESSES.KEY} {given!r}")


def test_the_script_names_each_part_that_does_not_work_and_why(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def refused() -> None:
        raise PermissionError(1, "Operation not permitted")

    parts = {"lock": refused, "queue": lambda: None, "pool": refused}
    monkeypatch.setattr(PROCESSES, "PARTS", parts)
    assert PROCESSES.main() == 0
    why = "(PermissionError: [Errno 1] Operation not permitted)"
    assert capsys.readouterr().out == f"failed: lock {why}; pool {why}\n"


# --- what the kernel shares by a name -------------------------------------------------------


def _shared() -> Any:
    names = {SEGMENT: 7, QUEUE: "/pkit-probe-x"}
    return KERNEL.Shared(names, {SEGMENT: "shared-1", QUEUE: "shared-2"}, {})


@pytest.mark.parametrize(
    ("given", "says"),
    [
        (f"{SEGMENT}: shared-1; {QUEUE}: refused: EACCES", ("is open", "is closed")),
        (f"{SEGMENT}: refused: ENOENT; {QUEUE}: shared-2", ("is closed", "is open")),
        ("none", ("could not be told", "could not be told")),
        (None, ("could not be told", "could not be told")),
        (
            f"{SEGMENT}: refused: ENOENT; {QUEUE}: opened, and gave no message: EAGAIN",
            ("is closed", "could not be told"),
        ),
    ],
)
def test_the_line_tells_what_was_open_from_what_was_closed_and_what_cannot_be_told(
    given: str | None, says: tuple[str, str]
) -> None:
    told = {} if given is None else {KERNEL.KEY: given}
    line = KERNEL.line(_shared(), f"{KERNEL.KEY}={given}", told)
    segment, queue = says
    assert f"{SEGMENT} {segment}" in line
    assert f"{QUEUE} {queue}" in line


def test_a_kind_the_machine_does_not_give_is_said_to_be_untried(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def refused(_name: object, _token: str) -> None:
        raise OSError(28, "No space left on device")

    kinds = {kind: KERNEL.KINDS[kind]._replace(make=refused) for kind in KERNEL.KINDS}
    monkeypatch.setattr(KERNEL, "KINDS", kinds)
    shared = KERNEL.Shared({}, {}, {})
    KERNEL.make(shared, tmp_path)
    assert json.loads((tmp_path / KERNEL.LIST).read_text(encoding="utf-8")) == {}
    line = KERNEL.line(shared, "", {})
    for kind in KERNEL.KINDS:
        assert f"{kind} was not tried" in line
    assert line.count("No space left on device") == 2


@pytest.mark.parametrize("kind", KERNEL.KINDS)
def test_one_made_as_the_probe_is_asked_to_stop_is_still_removed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, kind: str
) -> None:
    """The signal comes once it is made and before the probe goes on."""
    known = KERNEL.KINDS[kind]

    def stopped_once_made(name: object, token: str) -> None:
        known.make(name, token)
        raise SystemExit(143)

    monkeypatch.setattr(KERNEL, "KINDS", {kind: known._replace(make=stopped_once_made)})
    shared = KERNEL.Shared({}, {}, {})
    try:
        KERNEL.make(shared, tmp_path)
    except SystemExit:
        pass
    else:
        pytest.skip(f"this system gives no way to make {kind}: {shared.not_made[kind]}")
    assert known.read(shared.names[kind]) == shared.tokens[kind]
    KERNEL.remove(shared)
    with pytest.raises(FileNotFoundError):
        known.read(shared.names[kind])


def test_one_that_cannot_be_removed_is_named(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def refused(_name: object) -> None:
        raise PermissionError(1, "Operation not permitted")

    kinds = {kind: KERNEL.KINDS[kind]._replace(remove=refused) for kind in KERNEL.KINDS}
    monkeypatch.setattr(KERNEL, "KINDS", kinds)
    KERNEL.remove(_shared())
    said = capsys.readouterr().err.splitlines()
    assert said == [
        f"could not remove {SEGMENT}, 7: Operation not permitted",
        f"could not remove {QUEUE}, /pkit-probe-x: Operation not permitted",
    ]
