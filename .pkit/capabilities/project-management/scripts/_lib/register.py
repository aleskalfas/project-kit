"""A clone's register of the runs that take its slots ([pkit:ADR-100] points 5 to 8;
[pkit:ADR-106]; [pkit:ADR-125] points 1 to 3; [project-management:DEC-082] point 7).

The register is the entries in the clone's runtime folder, beside its identity: one for
each run of the review or the drift command on the agent's call, and one for each helper a
lead dispatches. A person's run is entered nowhere, and whose call a run is, its command
tells before it comes here.

- :func:`count` counts the slots held, and removes what has ended.
- :func:`enter_run` counts and enters a run of the review command, within the pace, or
  within the share of the helper whose entry it is given.
- :func:`enter_uncounted` enters a run of the drift command, which the cap passed holds.
- :func:`enter_helper` counts and enters a helper with its share, and :func:`end_helper`
  ends its entry.

Each reads and writes under the register's lock, so of two commands at the last slot one
starts. Under it no tracker is read and no run waited on: the caller reads the pace first.
Nothing starts where :class:`Full` or `register_files.Unsafe` is raised.

What it reads here steers only counts and refusals. It ends no process, and the files it
writes and removes are the ones `register_entries` names, in the folder alone.
"""

from __future__ import annotations

import functools
import os
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from _lib import instance_identity, processes, register_count, register_files
from _lib import register_entries as entries
from _lib.entered_run import EnteredRun
from _lib.register_count import Count, Lock
from _lib.register_files import Folder

Boot = Callable[[], processes.Given]


class Full(Exception):
    """No slot is free for what was asked. ``count`` is the register as counted, and
    ``helper`` the live helper whose share is used up, None where the pace is."""

    def __init__(self, count: Count, free: int, helper: entries.HelperEntry | None = None) -> None:
        super().__init__("no slot is free")
        self.count = count
        self.free = free
        self.helper = helper


@dataclass(frozen=True)
class Entered:
    """A run entered: its entry, the ``count`` it was entered on, and the live ``helper``
    it runs within, None where it counts against the pace."""

    run: EnteredRun
    count: Count
    helper: entries.HelperEntry | None = None


def folder_of(capability_root: Path) -> Path:
    """The folder of the clone's register: its runtime folder."""
    return instance_identity.runtime_folder(capability_root)


# ---- counting ----------------------------------------------------------------------


def count(path: Path, *, run: processes.Runner | None = None) -> Count:
    """The slots held in the register at ``path``. Removes each entry whose processes all
    ended, and each run's lock that is free and has no entry."""
    with register_files.locked(path, entries.REGISTER_LOCK, create=False) as folder:
        return _counted(folder, _boot_once(run), run) if folder is not None else Count()


def _boot_once(run: processes.Runner | None) -> Boot:
    return functools.cache(functools.partial(processes.boot, run=run))


def _counted(folder: Folder, boot: Boot, run: processes.Runner | None) -> Count:
    found, unreadable = _entries(folder)
    names = dict.fromkeys(
        process.name for entry in found for process in entry.processes if process.name is not None
    )
    read = dict(zip(names, processes.read(list(names), run=run), strict=True))
    standings: list[register_count.Standing] = []
    for entry in found:
        readings = register_count.readings_of(entry, read)
        lock = None
        if isinstance(entry, entries.RunEntry) and register_count.needs_lock(entry, readings):
            lock = _tried(folder, entry, boot)
        standing = register_count.standing(entry, readings, lock)
        if standing.ended:
            folder.remove(entries.file_of(entry.name))
        else:
            standings.append(standing)
    _remove_locks_left(folder)
    return Count(tuple(standings), tuple(unreadable))


def _entries(folder: Folder) -> tuple[list[entries.Entry], list[str]]:
    """The entries that lie in the folder, and why each file that cannot be read as one
    cannot, which names the file and echoes nothing of it."""
    found: list[entries.Entry] = []
    unreadable: list[str] = []
    for file in folder.names():
        name = entries.entry_named_by(file)
        if name is None:
            continue
        try:
            held = folder.read(file)
            if held is not None:
                found.append(entries.read(name, held))
        except register_files.Unsafe as exc:
            unreadable.append(str(exc))
        except entries.Unreadable:
            unreadable.append(f"{folder.path / file} is no entry this code writes")
    return found, unreadable


def _tried(folder: Folder, entry: entries.RunEntry, boot: Boot) -> Lock:
    """What the lock of a run's entry tells, tried without waiting and let go at once. A
    missing one is not made."""
    file = entries.lock_of(entry.name)
    try:
        descriptor = folder.lock(file)
    except register_files.Unsafe as exc:
        return Lock(register_count.UNTOLD, str(exc))
    if descriptor is None:
        return Lock(register_count.UNTOLD, "the lock of its run is gone")
    try:
        if not register_files.take(descriptor):
            return Lock(register_count.TAKEN)
    except OSError:
        return Lock(register_count.UNTOLD, "the lock of its run cannot be tried")
    finally:
        os.close(descriptor)
    here = boot()
    if here.text is None:
        return Lock(register_count.UNTOLD, f"this system's boot cannot be read: {here.why}")
    if entry.boot != here.text:
        return Lock(
            register_count.UNTOLD,
            "it was entered in another boot, or on another system, so its lock does not tell",
        )
    return Lock(register_count.FREE)


def _remove_locks_left(folder: Folder) -> None:
    """Remove each run's lock with no entry that no run holds. One this code would not
    write is left where it is, since it holds no slot."""
    there = set(folder.names())
    for file in there:
        run = entries.run_locked_by(file)
        if run is None or entries.file_of(run) in there:
            continue
        try:
            descriptor = folder.lock(file)
        except register_files.Unsafe:
            continue
        if descriptor is None:
            continue
        try:
            if register_files.take(descriptor):
                folder.remove(file)
        finally:
            os.close(descriptor)


# ---- entering a run ----------------------------------------------------------------


def enter_run(
    path: Path,
    what: str,
    *,
    wanted: int,
    cap: int | None,
    pace: int | None,
    helper: str | None = None,
    run: processes.Runner | None = None,
) -> Entered:
    """Enter a run of ``wanted`` reviewers, ``what`` it is, with as many slots as are free
    and no more than ``cap``. ``pace`` is the slots the pace allows, None for no bound. In
    the live entry of ``helper``, the slots are its share's, and count nothing against the
    pace. Raises :class:`Full` where none is free."""
    boot = _boot_once(run)
    boot()
    command = _this_command(run)
    with register_files.locked(path, entries.REGISTER_LOCK, create=True) as folder:
        assert folder is not None  # it is made where it is missing
        counted = _counted(folder, boot, run)
        within = counted.helper(helper)
        free = counted.free(pace) if within is None else counted.free_within(within)
        if free is not None and free < 1:
            raise Full(counted, free, within)
        slots = min(n for n in (wanted, cap, free) if n is not None)
        entry = _run_entry(what, slots, command, boot(), within)
        return Entered(_start(folder, entry, wanted, run), counted, within)


def enter_uncounted(
    path: Path,
    what: str,
    *,
    wanted: int,
    cap: int | None,
    helper: str | None = None,
    run: processes.Runner | None = None,
) -> Entered:
    """Enter a run of the drift command, of ``wanted`` fixers, within ``cap``. It counts no
    slot, so nothing here refuses it, and the entry of ``helper`` is looked for and not
    judged: a run within one whose helper ended counts against the pace at every count."""
    boot, command = processes.boot(run=run), _this_command(run)
    with register_files.locked(path, entries.REGISTER_LOCK, create=True) as folder:
        assert folder is not None  # it is made where it is missing
        within = _helper_there(folder, helper) if helper is not None else None
        slots = min(n for n in (wanted, cap) if n is not None)
        entry = _run_entry(what, slots, command, boot, within)
        return Entered(_start(folder, entry, wanted, run), Count(), within)


def _this_command(run: processes.Runner | None) -> entries.Process:
    named = processes.name(os.getpid(), run=run)
    return entries.Process("the command", os.getpid(), named.text, named.why)


def _run_entry(
    what: str,
    slots: int,
    command: entries.Process,
    boot: processes.Given,
    helper: entries.HelperEntry | None,
) -> entries.RunEntry:
    return entries.RunEntry(
        name=entries.new_run(),
        what=what,
        slots=slots,
        command=command,
        boot=boot.text,
        entered=_now(),
        helper=helper.name if helper is not None else None,
    )


def _start(
    folder: Folder, entry: entries.RunEntry, wanted: int, run: processes.Runner | None
) -> EnteredRun:
    """Make the entry's lock, take it, and write the entry, under the register's lock."""
    file = entries.lock_of(entry.name)
    if not folder.make(file):
        raise register_files.Unsafe(f"{folder.path / file} is there already")
    descriptor = folder.lock(file)
    if descriptor is None:
        raise register_files.Unsafe(f"{folder.path / file} is gone as soon as it was made")
    try:
        if not register_files.take(descriptor):
            raise register_files.Unsafe(f"{folder.path / file} is held as soon as it was made")
        folder.write(entries.file_of(entry.name), entries.written(entry))
    except BaseException:
        os.close(descriptor)
        folder.remove(file)
        raise
    return EnteredRun(folder.path, entry, descriptor, wanted, run=run)


# ---- a helper's entry --------------------------------------------------------------


def enter_helper(
    path: Path,
    called: str,
    *,
    share: int,
    pace: int | None,
    session: processes.Session,
    run: processes.Runner | None = None,
) -> tuple[entries.HelperEntry, Count]:
    """Enter a helper its lead ``called`` so, with ``share`` slots held whole. ``session``
    is the lead's, whose process bounds the entry where the backbone names it. Raises
    :class:`Full` where fewer slots than ``share`` are free."""
    entry = entries.HelperEntry(
        name=entries.new_helper(),
        called=called,
        share=share,
        session=entries.Process("the session", None, session.process, session.process_why),
        entered=_now(),
    )
    with register_files.locked(path, entries.REGISTER_LOCK, create=True) as folder:
        assert folder is not None  # it is made where it is missing
        counted = _counted(folder, _boot_once(run), run)
        free = counted.free(pace)
        if free is not None and free < share:
            raise Full(counted, free)
        folder.write(entries.file_of(entry.name), entries.written(entry))
    return entry, counted


def end_helper(path: Path, name: str) -> bool:
    """End the helper's entry ``name``. False where none stands under that name."""
    with register_files.locked(path, entries.REGISTER_LOCK, create=False) as folder:
        if folder is None or entries.file_of(name) not in folder.names():
            return False
        folder.remove(entries.file_of(name))
    return True


def _helper_there(folder: Folder, name: str) -> entries.HelperEntry | None:
    """The helper's entry ``name`` where it lies in the folder, whether or not it lives."""
    if not entries.is_helper(name):
        return None
    try:
        held = folder.read(entries.file_of(name))
        found = entries.read(name, held) if held is not None else None
    except (register_files.Unsafe, entries.Unreadable):
        return None
    return found if isinstance(found, entries.HelperEntry) else None


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")
