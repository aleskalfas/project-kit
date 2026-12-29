"""What a run of the suite leaves on the disk (`tests/leftovers.py`; tests/README.md, "What
a run leaves on the disk"). Each run here is a real one, of a sample suite set up by the
suite's own `conftest.py` and configuration, in a temporary folder of its own."""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import time
from collections.abc import Callable
from pathlib import Path

import pytest

from tests import leftovers

ROOT = Path(__file__).resolve().parents[1]

#: How long a sample may take on a busy machine, in seconds.
LONG_ENOUGH = 120

PASSING = """
import os

import pytest


@pytest.fixture(scope="module")
def shared(tmp_path_factory):
    folder = tmp_path_factory.mktemp("shared")
    (folder / "big").write_text("x" * 100_000)
    return folder


@pytest.mark.parametrize("number", range(4))
def test_passes(tmp_path, shared, adopter_templates, number):
    (tmp_path / "kept").write_text("x")
    sealed = tmp_path / "sealed"
    (sealed / "inside").mkdir(parents=True)
    sealed.chmod(0o500 if number % 2 else 0)


def test_stands_in_for_what_a_removal_calls(monkeypatch, tmp_path):
    def refused(path):
        raise AssertionError(path)

    monkeypatch.setattr(os, "scandir", refused)
"""

FAILING = (
    PASSING
    + """

def test_fails(tmp_path):
    (tmp_path / "look-here").write_text("x")
    raise AssertionError


@pytest.fixture
def broken(tmp_path):
    (tmp_path / "look-here-too").write_text("x")
    raise RuntimeError


def test_whose_setting_up_fails(broken):
    pass


def test_skips_in_its_own_call(tmp_path):
    (tmp_path / "kept").write_text("x")
    pytest.skip("no")


@pytest.mark.xfail
def test_fails_as_expected(tmp_path):
    (tmp_path / "kept").write_text("x")
    raise AssertionError
"""
)

#: What a test may rest on, though the folder of the one before it is gone: that no path is
#: given twice, as a cache kept by path needs, nor one beside a folder and named after it.
NAMED_AFTER = """
import pytest

GIVEN = set()


@pytest.mark.parametrize("number", range(3))
def test_writes_beside_its_folder(tmp_path, number):
    assert tmp_path not in GIVEN
    GIVEN.add(tmp_path)
    (tmp_path.parent / f"{tmp_path.name}-beside").mkdir()
"""

#: One failing test, so a run that stops at its first failure always keeps the same file.
FAILS_FIRST = """
def test_fails(tmp_path):
    (tmp_path / "look-here").write_text("x")
    raise AssertionError
"""

WAITING = """
import time
from pathlib import Path


def test_fails_before(tmp_path):
    (tmp_path / "written").write_text("x")
    raise AssertionError


def test_waits(tmp_path, adopter_templates):
    sealed = tmp_path / "sealed"
    (sealed / "inside").mkdir(parents=True)
    sealed.chmod(0)
    (Path(__file__).parent / "waits").write_text("x")
    time.sleep(600)
"""

#: Kills the run as it exits, once its summary is out and before pytest lets go of its lock.
KILLED_AS_IT_EXITS = """
import atexit
import os
import signal

atexit.register(os.kill, os.getpid(), signal.SIGKILL)
"""

#: Kills the run in its first removal, which took the files that lie at the folder's top.
KILLED_AS_IT_REMOVES = """
import os
import signal

from tests import leftovers


def cut_short(folder):
    for entry in list(folder.iterdir()):
        if entry.is_file():
            entry.unlink()
    os.kill(os.getpid(), signal.SIGKILL)


leftovers.remove_tree = cut_short
"""

KILLED = pytest.mark.parametrize(
    "killed", [KILLED_AS_IT_EXITS, KILLED_AS_IT_REMOVES], ids=["exiting", "removing"]
)

#: A sample's run: `start(suite, *options)`, given the text of its one test module.
Start = Callable[..., subprocess.Popen[str]]


@pytest.fixture
def temp_root(tmp_path: Path) -> Path:
    """The folder the samples' temporary files lie under, in place of the system's."""
    folder = tmp_path / "temp"
    folder.mkdir()
    return folder


@pytest.fixture
def start(tmp_path: Path, temp_root: Path) -> Start:
    def run(suite: str, *options: str) -> subprocess.Popen[str]:
        folder = tmp_path / "sample"
        folder.mkdir(exist_ok=True)
        (folder / "conftest.py").write_text("from tests.conftest import *\n", encoding="utf-8")
        (folder / "test_sample.py").write_text(suite, encoding="utf-8")
        environment = {
            name: value
            for name, value in os.environ.items()
            if not name.startswith(("PYTEST_", "COV_"))
        }
        environment |= {"PYTEST_DEBUG_TEMPROOT": str(temp_root), "PYTHONPATH": str(ROOT)}
        return subprocess.Popen(
            [
                *(sys.executable, "-m", "pytest", "-q", "-c", str(ROOT / "pyproject.toml")),
                *("--rootdir", str(folder), *options, str(folder)),
            ],
            cwd=folder,
            env=environment,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            start_new_session=True,  # a signal to its group reaches the workers too
        )

    return run


def _ended(run: subprocess.Popen[str]) -> int:
    output, _ = run.communicate(timeout=LONG_ENOUGH)
    print(output)
    return run.returncode


def _kept(temp_root: Path) -> list[Path]:
    """The folders of runs, and of garbage, that lie in the samples' temporary folder."""
    [of_user] = temp_root.glob("pytest-of-*")
    return sorted(p for p in of_user.iterdir() if p.is_dir() and not p.is_symlink())


def _failed_tests_files(run: Path) -> list[str]:
    return sorted(p.name for p in run.rglob("look-here*"))


def _until(true: Callable[[], bool]) -> None:
    deadline = time.monotonic() + LONG_ENOUGH
    while not true():
        assert time.monotonic() < deadline, "it did not happen in time"
        time.sleep(0.05)


@pytest.mark.parametrize("workers", ["0", "2"])
def test_a_run_that_passed_leaves_nothing(start: Start, temp_root: Path, workers: str) -> None:
    """A folder its tests left sealed among it, and what its fixtures shared."""
    assert _ended(start(PASSING, "-n", workers)) == pytest.ExitCode.OK
    assert _kept(temp_root) == []


def test_no_folder_is_given_twice_in_a_run(start: Start, temp_root: Path) -> None:
    assert _ended(start(NAMED_AFTER)) == pytest.ExitCode.OK
    assert _kept(temp_root) == []


@pytest.mark.parametrize("workers", ["0", "2"])
def test_a_failing_run_keeps_its_failed_tests_folders(
    start: Start, temp_root: Path, workers: str
) -> None:
    assert _ended(start(FAILING, "-n", workers)) == pytest.ExitCode.TESTS_FAILED
    [run] = _kept(temp_root)
    assert _failed_tests_files(run) == ["look-here", "look-here-too"]
    assert list(run.rglob("kept")) == []  # what the tests that did not fail wrote
    assert [p for p in run.rglob("test_*") if p.is_dir() and not any(p.iterdir())] == []
    assert list(run.rglob(leftovers.TEMPLATES)) == []


def test_a_run_asked_to_keep_every_folder_keeps_them(start: Start, temp_root: Path) -> None:
    assert _ended(start(PASSING, "-o", "tmp_path_retention_policy=all")) == pytest.ExitCode.OK
    [run] = _kept(temp_root)
    folders = [p for p in run.glob("test_passes*") if not p.is_symlink()]
    assert [(p / "kept").is_file() for p in folders] == [True] * 4


@pytest.mark.parametrize("options", [("-n", "2", "-x"), ("--stepwise",)], ids=" ".join)
def test_a_run_that_stops_itself_at_a_failure_keeps_it(
    start: Start, temp_root: Path, options: tuple[str, ...]
) -> None:
    """It ends with the exit code of a run stopped by hand."""
    assert _ended(start(FAILS_FIRST, *options)) == pytest.ExitCode.INTERRUPTED
    assert _ended(start(PASSING)) == pytest.ExitCode.OK
    [run] = _kept(temp_root)
    assert _failed_tests_files(run) == ["look-here"]


def test_the_last_three_failing_runs_are_kept_and_two_once_one_passed(
    start: Start, temp_root: Path
) -> None:
    for _ in range(4):
        assert _ended(start(FAILS_FIRST)) == pytest.ExitCode.TESTS_FAILED
    assert [run.name for run in _kept(temp_root)] == ["pytest-1", "pytest-2", "pytest-3"]
    for _ in range(2):
        assert _ended(start(PASSING)) == pytest.ExitCode.OK
        assert [run.name for run in _kept(temp_root)] == ["pytest-2", "pytest-3"]


@pytest.mark.parametrize("workers", ["0", "2"])
@pytest.mark.parametrize("stop", [signal.SIGINT, signal.SIGKILL], ids=["ctrl-c", "kill"])
def test_a_run_stopped_in_a_test_is_cleared_by_the_next(
    start: Start, tmp_path: Path, temp_root: Path, stop: signal.Signals, workers: str
) -> None:
    """By Ctrl-C, which a terminal sends to the run and its workers alike, or by a kill;
    whatever failed before."""
    running = start(WAITING, "-n", workers)
    try:
        _until((tmp_path / "sample" / "waits").exists)
    finally:
        os.killpg(running.pid, stop)
        code = _ended(running)
    assert code == (pytest.ExitCode.INTERRUPTED if stop == signal.SIGINT else -stop)
    assert len(_kept(temp_root)) == 1

    assert _ended(start(PASSING)) == pytest.ExitCode.OK
    assert _kept(temp_root) == []


def test_a_run_asked_to_keep_every_folder_keeps_them_after_a_ctrl_c(
    start: Start, tmp_path: Path, temp_root: Path
) -> None:
    running = start(WAITING, "-o", "tmp_path_retention_policy=all")
    try:
        _until((tmp_path / "sample" / "waits").exists)
    finally:
        os.killpg(running.pid, signal.SIGINT)
        assert _ended(running) == pytest.ExitCode.INTERRUPTED
    assert _ended(start(PASSING)) == pytest.ExitCode.OK
    [run] = _kept(temp_root)
    assert len(list(run.rglob("written"))) == 1


@KILLED
def test_a_passed_run_killed_as_it_exits_is_cleared_by_the_next(
    start: Start, temp_root: Path, killed: str
) -> None:
    assert _ended(start(PASSING + killed)) == -signal.SIGKILL
    assert len(_kept(temp_root)) == 1
    assert _ended(start(PASSING)) == pytest.ExitCode.OK
    assert _kept(temp_root) == []


@KILLED
def test_a_failed_run_killed_as_it_exits_keeps_its_failed_tests_folders_alone(
    start: Start, temp_root: Path, killed: str
) -> None:
    """The next run removes its templates, and pytest's lock, which would hold its folder
    for three days whatever runs come after."""
    assert _ended(start(FAILING + killed)) == -signal.SIGKILL
    assert _ended(start(PASSING)) == pytest.ExitCode.OK
    [run] = _kept(temp_root)
    assert _failed_tests_files(run) == ["look-here", "look-here-too"]
    assert not (run / leftovers.TEMPLATES).exists()
    assert not (run / leftovers.PYTEST_LOCK).exists()


def test_a_running_run_is_never_cleared_and_marked_garbage_is(
    start: Start, tmp_path: Path, temp_root: Path
) -> None:
    waits = tmp_path / "sample" / "waits"
    running = start(WAITING)
    try:
        _until(waits.exists)
        [folder] = _kept(temp_root)
        marked = folder.with_name("garbage-of-a-removal-cut-short")
        (marked / "sealed" / "inside").mkdir(parents=True)
        (marked / "sealed").chmod(0)

        assert _ended(start(PASSING)) == pytest.ExitCode.OK
        assert _kept(temp_root) == [folder]
        assert running.poll() is None
    finally:
        os.killpg(running.pid, signal.SIGKILL)
        running.communicate()


def test_a_killed_session_whose_worker_still_runs_is_kept(tmp_path: Path) -> None:
    run = tmp_path / "pytest-7"
    (run / "popen-gw0").mkdir(parents=True)
    leftovers.hold(run).close()
    worker = leftovers.hold(run / "popen-gw0")

    leftovers.clear(tmp_path)
    assert run.is_dir()

    worker.close()
    leftovers.clear(tmp_path)
    assert not run.exists()


@pytest.mark.parametrize("locked", [True, False], ids=["locked", "unlocked"])
def test_a_folder_of_no_run_of_this_suite_is_left_alone(tmp_path: Path, locked: bool) -> None:
    """Another project's run, an earlier suite's, or one of this suite's that only starts,
    whose processes nothing tells."""
    run = tmp_path / "pytest-7"
    run.mkdir()
    if locked:
        (run / leftovers.PYTEST_LOCK).write_text("1", encoding="utf-8")
    leftovers.clear(tmp_path)
    assert run.is_dir()


def test_a_root_removed_by_hand_is_nothing_to_clear(tmp_path: Path) -> None:
    leftovers.clear(tmp_path / "pytest-of-somebody")
    assert list(tmp_path.iterdir()) == []
