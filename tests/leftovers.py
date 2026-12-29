"""What a run of the suite leaves on the disk, and the clearing of what a killed run left
(tests/README.md, "What a run leaves on the disk").

pytest makes each run a numbered folder, `pytest-<N>`, and `pyproject.toml` sets it to
remove a passing test's `tmp_path` as the test ends. This module does what pytest's
settings do not:

- **A run that passed removes its whole folder, once it has let go of its lock.** pytest
  would remove the folder first. The next run could then take the number, and lose its
  own lock to the first run's exit.
- **A failing run keeps its failed tests' folders,** a test whose setting-up failed
  included, and not the adopter templates, which every test holds a copy of.
- **A killed run's folder is removed by the next run to end.** pytest takes a lock a
  killed run left for a live one's for three days. So each process of a run also holds
  an `flock` lock on a file in its folder, which the operating system frees however the
  process ends, and a run none of whose processes holds its own was killed.
- **A folder pytest marked as garbage is removed,** opened up first where a killed test
  left a folder in it sealed, on which pytest's own removal fails every time.

A run given `--basetemp`, or another `tmp_path_retention_policy`, keeps what it asked for.
"""

from __future__ import annotations

import atexit
import contextlib
import fcntl
import os
import uuid
from collections.abc import Generator
from pathlib import Path
from typing import IO, Any

import pytest
from _pytest.tmpdir import tmppath_result_key

from project_kit.agent_confinement import remove_tree

#: The folder of the session's adopter templates, in the run's own.
TEMPLATES = "adopter-templates"

#: The file a process of a run holds locked while it runs, in the run's own folder or in
#: a pytest-xdist worker's inside it.
RUNNING = ".running"

#: pytest's own mark on a run's folder, a file it removes as the run exits.
PYTEST_LOCK = ".lock"

#: Held by the one run that clears, so no two remove the same folders at once.
CLEARING_LOCK = ".clearing"

#: How a run ends that leaves no failure to look into.
NOTHING_FAILED = (pytest.ExitCode.OK, pytest.ExitCode.NO_TESTS_COLLECTED)


def configure(config: pytest.Config) -> None:
    """Hand pytest the plugin. Its last step is registered here, before pytest makes the
    run's folder and registers its own, so it runs after pytest let go of the lock."""
    plugin = Leftovers(config)
    config.pluginmanager.register(plugin, "pkit-leftovers")
    atexit.register(plugin.last_step)


class Leftovers:
    """One process of a run: the one that runs the session, or a pytest-xdist worker."""

    def __init__(self, config: pytest.Config) -> None:
        self._is_worker = hasattr(config, "workerinput")
        self._numbered = config.getoption("basetemp") is None
        self._keeps_failed = config.getini("tmp_path_retention_policy") == "failed"
        self._pid = os.getpid()
        self._folder: Path | None = None
        self._running: IO[str] | None = None
        self._nothing_failed = False

    def pytest_sessionstart(self, session: pytest.Session) -> None:
        if self._is_worker or self._numbered:
            folder: Path = _factory(session).getbasetemp()
            self._folder, self._running = folder, hold(folder)

    def pytest_collection_modifyitems(self, items: list[pytest.Item]) -> None:
        """Set each test's `tmp_path` up before its other fixtures, so it is removed after
        them, once `monkeypatch` has undone what the test patched: a removal calls
        `os.scandir` and `os.unlink`, and tests stand in for both."""
        for item in items:
            if isinstance(item, pytest.Function) and "tmp_path" in item.fixturenames:
                others = [name for name in item.fixturenames if name != "tmp_path"]
                item.fixturenames = ["tmp_path", *others]

    @pytest.hookimpl(wrapper=True)
    def pytest_runtest_makereport(
        self, item: pytest.Item
    ) -> Generator[None, pytest.TestReport, pytest.TestReport]:
        """A test whose setting-up failed counts as failed: pytest reads only the test's
        own call, and would remove the folder."""
        report = yield
        if report.when == "setup" and report.failed:
            item.stash.setdefault(tmppath_result_key, {})["call"] = False
        return report

    @pytest.hookimpl(tryfirst=True)
    def pytest_sessionfinish(self, session: pytest.Session, exitstatus: int) -> None:
        self._nothing_failed = exitstatus in NOTHING_FAILED
        if not self._is_worker and self._numbered:
            _factory(session)._retention_policy = "all"  # the last step removes the folder

    def last_step(self) -> None:
        """Remove what this run leaves, then what killed ones left. Run as the process
        exits, after the summary is out; a process a test forked does nothing."""
        if self._is_worker or self._folder is None or os.getpid() != self._pid:
            return
        if self._keeps_failed:
            remove_tree(self._folder if self._nothing_failed else self._folder / TEMPLATES)
        clear_killed(self._folder.parent)


def _factory(session: pytest.Session) -> Any:
    """The session's `tmp_path_factory`, which pytest gives no hook another way to reach."""
    return getattr(session.config, "_tmp_path_factory")  # noqa: B009


def hold(folder: Path) -> IO[str]:
    """`folder` held as a running process's, until what this returns is closed or the
    process ends. The file takes its name once it is locked, so no other run finds it free
    before."""
    unlocked = folder / f"{RUNNING}-{uuid.uuid4()}"
    running = unlocked.open("w", encoding="utf-8")
    fcntl.flock(running, fcntl.LOCK_EX)
    unlocked.rename(folder / RUNNING)
    return running


def clear_killed(root: Path) -> None:
    """Remove from `root`, the folder of every run, what killed runs left. It leaves it
    to the run that clears already, where one does."""
    with (root / CLEARING_LOCK).open("a", encoding="utf-8") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            return
        for run in root.glob("pytest-*"):
            if not run.is_symlink() and _was_killed(run):
                # Renamed first, as pytest does, so a removal cut short is garbage to
                # the next run, never a run's folder that lost its files.
                with contextlib.suppress(OSError):
                    run.rename(root / f"garbage-{uuid.uuid4()}")
        for garbage in root.glob("garbage-*"):
            remove_tree(garbage)


def _was_killed(run: Path) -> bool:
    """Whether `run` still bears pytest's mark though none of its processes runs. A worker
    outlives a killed session for some seconds, so each worker's file is read too. A
    folder without the session's own file is no run of this suite's, and is left alone."""
    held = [run / RUNNING, *run.glob(f"popen-*/{RUNNING}")]
    try:
        return (run / PYTEST_LOCK).is_file() and all(_is_free(file) for file in held)
    except OSError:
        return False


def _is_free(running: Path) -> bool:
    """Whether no process holds the lock on `running`, a file that must exist."""
    with running.open(encoding="utf-8") as file:
        try:
            fcntl.flock(file, fcntl.LOCK_SH | fcntl.LOCK_NB)
        except BlockingIOError:
            return False
        return True
