"""A run's own entry in its clone's register, from its first reviewer or fixer to its last
([pkit:ADR-100] point 5; [pkit:ADR-106] point 2; [pkit:ADR-125] point 1).

:class:`EnteredRun` is what `_lib/register` gives the review and the drift command once it
wrote their entry. The run holds the entry's lock, and passes it to each run command it
starts. It names each one's process as it starts, and takes it out as it ends, an end it
learned by waiting on it. The slots it holds go down as its last reviewers or fixers end,
never up. As its last act it removes the entry, then the lock, once none is left.

Each write takes the register's lock, and is made whole. One that fails stops nothing that
runs: it is said, and the entry counts as it last stood, or by its lock.
"""

from __future__ import annotations

import functools
import os
import sys
import threading
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from types import TracebackType

from _lib import agent_runs, processes, register_files
from _lib import register_entries as entries


def _warn(line: str) -> None:
    print(line, file=sys.stderr)


class EnteredRun:
    """A run's entry while the run goes on. ``lock`` is the descriptor of its entry's
    lock, held, and ``wanted`` how many reviewers or fixers the run has to run in all."""

    def __init__(
        self,
        path: Path,
        entry: entries.RunEntry,
        lock: int,
        wanted: int,
        *,
        run: processes.Runner | None = None,
        warn: Callable[[str], None] = _warn,
    ) -> None:
        self.lock = lock
        self._path = path
        self._entry = entry
        self._left = wanted
        self._run = run
        self._warn = warn
        # The reviewers and fixers run at once, each on a thread of this process.
        self._guard = threading.Lock()

    @property
    def slots(self) -> int:
        return self._entry.slots

    def part(self, what: str) -> agent_runs.Entry:
        """This entry, as the run command of ``what``, a reviewer or a fixer, reaches it."""
        return agent_runs.Entry(self.lock, functools.partial(self.started, what), self.ended)

    def started(self, what: str, pid: int) -> None:
        """Name the run command ``pid``, which runs ``what``, in the entry."""
        named = processes.name(pid, run=self._run)
        part = entries.Process(what, pid, named.text, named.why)
        self._change(lambda entry: entry.with_part(part))

    def ended(self, pid: int) -> None:
        """Take the run command ``pid``, which this run waited on, out of the entry."""
        self._change(lambda entry: entry.without_part(pid))

    def done(self) -> None:
        """One of the run's reviewers or fixers is over for good, so the entry holds no
        more slots than are left to run."""
        with self._guard:
            self._left -= 1
            left = self._left
        self._change(lambda entry: replace(entry, slots=min(entry.slots, left)))

    def _change(self, change: Callable[[entries.RunEntry], entries.RunEntry]) -> None:
        with self._guard:
            changed = change(self._entry)
            if changed == self._entry:
                return
            self._entry = changed
            try:
                with register_files.locked(
                    self._path, entries.REGISTER_LOCK, create=True
                ) as folder:
                    assert folder is not None  # it is made where it is missing
                    folder.write(entries.file_of(changed.name), entries.written(changed))
            except register_files.Unsafe as exc:
                self._warn(f"warn: this run's entry in the register is out of date: {exc}.")

    def leave(self) -> None:
        """Remove the entry, then its lock, once none of its reviewers or fixers is left,
        and let the lock go. An entry with one left stands, for a later count to judge."""
        with self._guard:
            try:
                if not self._entry.parts:
                    with register_files.locked(
                        self._path, entries.REGISTER_LOCK, create=True
                    ) as folder:
                        assert folder is not None  # it is made where it is missing
                        folder.remove(entries.file_of(self._entry.name))
                        folder.remove(entries.lock_of(self._entry.name))
            except register_files.Unsafe as exc:
                self._warn(
                    f"warn: this run's entry stays in the register until a later count "
                    f"finds it ended: {exc}."
                )
            finally:
                os.close(self.lock)

    def __enter__(self) -> EnteredRun:
        return self

    def __exit__(
        self,
        kind: type[BaseException] | None,
        value: BaseException | None,
        trace: TracebackType | None,
    ) -> None:
        self.leave()
