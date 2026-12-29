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
"""
)

WAITING = """
import time
from pathlib import Path


def test_waits(tmp_path):
    sealed = tmp_path / "sealed"
    (sealed / "inside").mkdir(parents=True)
    sealed.chmod(0)
    (Path(__file__).parent / "waits").write_text("x")
    time.sleep(600)
"""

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


@pytest.mark.parametrize("workers", ["0", "2"])
def test_a_failing_run_keeps_its_failed_tests_folders(
    start: Start, temp_root: Path, workers: str
) -> None:
    assert _ended(start(FAILING, "-n", workers)) == pytest.ExitCode.TESTS_FAILED
    [run] = _kept(temp_root)
    assert sorted(p.name for p in run.rglob("look-here*")) == ["look-here", "look-here-too"]
    assert list(run.rglob("kept")) == []
    assert list(run.rglob(leftovers.TEMPLATES)) == []


def test_a_run_asked_to_keep_every_folder_keeps_them(start: Start, temp_root: Path) -> None:
    assert _ended(start(PASSING, "-o", "tmp_path_retention_policy=all")) == pytest.ExitCode.OK
    [run] = _kept(temp_root)
    folders = [p for p in run.glob("test_passes*") if not p.is_symlink()]
    assert [(p / "kept").is_file() for p in folders] == [True] * 4


def test_a_killed_run_is_cleared_by_the_next_and_a_running_one_never(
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
        running.send_signal(signal.SIGKILL)
        running.communicate()

    assert (folder / leftovers.PYTEST_LOCK).is_file()
    assert _ended(start(PASSING)) == pytest.ExitCode.OK
    assert _kept(temp_root) == []


def test_a_killed_session_whose_worker_still_runs_is_kept(tmp_path: Path) -> None:
    run = tmp_path / "pytest-7"
    (run / "popen-gw0").mkdir(parents=True)
    (run / leftovers.PYTEST_LOCK).write_text("1", encoding="utf-8")
    leftovers.hold(run).close()
    worker = leftovers.hold(run / "popen-gw0")

    leftovers.clear_killed(tmp_path)
    assert run.is_dir()

    worker.close()
    leftovers.clear_killed(tmp_path)
    assert not run.exists()


def test_a_folder_of_no_run_of_this_suite_is_left_alone(tmp_path: Path) -> None:
    """Another project's run, or an earlier suite's, whose processes nothing tells."""
    run = tmp_path / "pytest-7"
    run.mkdir()
    (run / leftovers.PYTEST_LOCK).write_text("1", encoding="utf-8")
    leftovers.clear_killed(tmp_path)
    assert run.is_dir()
