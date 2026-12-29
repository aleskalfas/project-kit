"""What a run of the suite leaves on the disk, and the clearing of what earlier runs left
(tests/README.md, "What a run leaves on the disk").

pytest makes each run a numbered folder, `pytest-<N>`, and `pyproject.toml` sets it to
remove a passing test's `tmp_path` as the test ends. This module does the rest, by one
rule: **a run's folder stays while a process of the run lives, or where the run marked it
as kept.** A run marks it as it finishes, where a test failed, so a run that ended in any
other way, such as by Ctrl-C or a kill, left no mark, and the next run to end removes its
folder.

- **Whether a process lives** is told by an `flock` lock each holds on a file in its
  folder, which the operating system frees however the process ends. pytest's own mark
  tells nothing: it outlives a killed run, and is gone after a Ctrl-C.
- **A folder is renamed to `garbage-<id>` before it is removed,** so a removal cut short
  leaves garbage, which any later run removes, never a run's folder that lost its files.
- **A run removes its folder once it has let go of pytest's lock.** pytest would remove it
  first. The next run could then take the number, and lose its own lock to the first
  run's exit.
- **A kept folder loses its adopter templates,** which every test holds a copy of.
- **No test is given a folder another had.** pytest numbers a test's folder one above the
  highest there, so it would give a removed folder's path again, and the later test would
  meet what the earlier wrote beside it, or a cache kept by path. An empty folder holds
  the number until the run ends.

A run given `--basetemp` clears nothing. One whose `tmp_path_retention_policy` is `all`
keeps its folder however its tests ended.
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

#: The mark on the folder of a run that finished and has files to look into.
KEPT = ".kept"

#: pytest's own mark on a run's folder, a file it removes as the run exits.
PYTEST_LOCK = ".lock"

#: Held by the one run that clears, so no two remove the same folders at once.
CLEARING_LOCK = ".clearing"

#: What stops a run by hand. pytest and pytest-xdist stop a run at its first failure with
#: a subclass of KeyboardInterrupt.
BY_HAND = (KeyboardInterrupt, pytest.exit.Exception)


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
        self._policy = config.getini("tmp_path_retention_policy")
        self._pid = os.getpid()
        self._folder: Path | None = None
        self._running: IO[str] | None = None
        self._holding_numbers: list[Path] = []
        self._test_failed = False
        self._stopped_by_hand = False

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

    @pytest.hookimpl(wrapper=True, tryfirst=True)
    def pytest_runtest_makereport(
        self, item: pytest.Item
    ) -> Generator[None, pytest.TestReport, pytest.TestReport]:
        """Tell pytest which folders to keep: a test's whose setting-up or own call failed.
        pytest reads the call alone, and takes a skip and an expected failure in it for a
        failure. Registered after pytest's own hook, this one has the last word."""
        report = yield
        if report.when != "teardown":
            item.stash.setdefault(tmppath_result_key, {})["call"] = not report.failed
        return report

    def pytest_fixture_post_finalizer(self, fixturedef: pytest.FixtureDef[Any]) -> None:
        """Put an empty folder in the place of a `tmp_path` pytest has just removed."""
        if fixturedef.argname != "tmp_path" or fixturedef.cached_result is None:
            return
        folder = fixturedef.cached_result[0]
        if folder is None:  # its setting-up failed
            return
        try:
            folder.mkdir(mode=0o700)
        except (FileExistsError, FileNotFoundError):  # kept, or the root removed by hand
            return
        self._holding_numbers.append(folder)

    def pytest_runtest_logreport(self, report: pytest.TestReport) -> None:
        self._test_failed = self._test_failed or report.failed

    def pytest_keyboard_interrupt(self, excinfo: pytest.ExceptionInfo[BaseException]) -> None:
        self._stopped_by_hand = excinfo.type in BY_HAND

    @pytest.hookimpl(tryfirst=True)
    def pytest_sessionfinish(self, session: pytest.Session) -> None:
        """Mark the folder before the summary is out, so whoever read which tests failed
        finds their files, whatever ends the process then, and no empty folder among them."""
        for folder in self._holding_numbers:
            with contextlib.suppress(OSError):  # written to since, or removed
                folder.rmdir()
        if self._is_worker or self._folder is None:
            return
        failed = self._test_failed and not self._stopped_by_hand
        if self._policy == "all" or (self._policy == "failed" and failed):
            (self._folder / KEPT).touch()
        _factory(session)._retention_policy = "all"  # the last step removes the folder

    def last_step(self) -> None:
        """Remove what this run need not leave, then what earlier ones left. Run as the
        process exits, after the summary is out; a process a test forked does nothing."""
        if self._is_worker or self._folder is None or os.getpid() != self._pid:
            return
        if not self._stopped_by_hand:  # whoever stopped it does not wait for a removal
            remove_unkept(self._folder)
            clear(self._folder.parent)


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


def remove_unkept(run: Path) -> None:
    """Remove the folder of `run`, which has ended, or its templates alone where it is
    marked as kept."""
    garbage = run.with_name(f"garbage-{uuid.uuid4()}")
    with contextlib.suppress(OSError):
        kept = (run / KEPT).is_file()
        if kept:
            # A run killed after its summary leaves pytest's lock, for which pytest would
            # keep the folder past its count.
            (run / PYTEST_LOCK).unlink(missing_ok=True)
        (run / TEMPLATES if kept else run).rename(garbage)
    remove_tree(garbage)


def clear(root: Path) -> None:
    """Remove from `root`, the folder of every run, what the runs that ended need not
    leave. It leaves that to the run that clears already, where one does."""
    if not root.is_dir():  # removed by hand while the run went on
        return
    with (root / CLEARING_LOCK).open("a", encoding="utf-8") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            return
        for run in root.glob("pytest-*"):
            if not run.is_symlink() and _has_ended(run):
                remove_unkept(run)
        for garbage in root.glob("garbage-*"):
            remove_tree(garbage)


def _has_ended(run: Path) -> bool:
    """Whether no process of `run` lives. A worker outlives a killed session for some
    seconds, so each worker's file is read too. A folder without the session's own file is
    no run of this suite's, or one that only starts, and is left alone."""
    held = [run / RUNNING, *run.glob(f"popen-*/{RUNNING}")]
    try:
        return all(_is_free(file) for file in held)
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
