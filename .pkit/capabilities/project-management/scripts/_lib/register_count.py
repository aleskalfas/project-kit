"""Which entries of a clone's register hold slots, and how many ([pkit:ADR-100] points 5
and 6; [pkit:ADR-106] point 1; [pkit:ADR-125] points 2 and 3).

:func:`standing` judges one entry from the backbone's reading of each process it names
and, for a run, from what its lock tells:

- a process that reads as running or as ended stands as read
- one that reads neither, or has no name, goes on where the run's lock is taken, and has
  ended where the lock is free in the boot the run was entered in
- one that nothing tells of counts as one that lives

An entry whose processes all ended holds nothing (``ended``). One whose processes none
tells to go on, while nothing tells that they ended, is a *hold*: it keeps its slots, and
is shown apart. A run whose command ended holds one slot for each reviewer or fixer not
known to have ended. A helper's entry holds its share whole.

:class:`Count` adds them up. A run within a live helper's entry counts within its share,
and a file that cannot be read as an entry holds every slot.

A later kind of entry is one more judgement here that gives a :class:`Standing`: what a
count adds up, and what each command does with it, read only that.

Pure: it reads no file, no process and no lock.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from _lib.processes import CANNOT_TELL, ENDED, RUNNING, Reading
from _lib.register_entries import Entry, HelperEntry, Process, RunEntry

#: What a run's lock tells of the processes that cannot be read.
TAKEN = "taken"
FREE = "free"
UNTOLD = "untold"


@dataclass(frozen=True)
class Lock:
    """What trying a run's lock told: TAKEN, FREE in the boot the run was entered in, or
    UNTOLD with why."""

    state: str
    why: str = ""


@dataclass(frozen=True)
class Standing:
    """How one entry stands: the ``slots`` it holds, whether it is a ``hold``, whether all
    it names ``ended``, and why each process that nothing tells of cannot be told."""

    entry: Entry
    slots: int
    hold: bool = False
    ended: bool = False
    untold: tuple[tuple[Process, str], ...] = ()


def readings_of(entry: Entry, read: Mapping[str, Reading]) -> tuple[Reading, ...]:
    """The reading of each process of ``entry``, from the readings ``read`` by name. One
    with no name cannot be told of."""
    return tuple(
        read[process.name]
        if process.name is not None
        else Reading(CANNOT_TELL, f"it has no name: {process.why or 'none was given'}")
        for process in entry.processes
    )


def needs_lock(entry: Entry, readings: Sequence[Reading]) -> bool:
    """Whether the entry's lock is tried: a run's, where a process cannot be read."""
    return isinstance(entry, RunEntry) and any(r.state == CANNOT_TELL for r in readings)


def standing(entry: Entry, readings: Sequence[Reading], lock: Lock | None = None) -> Standing:
    """How ``entry`` stands, by the reading of each of its processes, in their order, and
    by what its lock told, None where it was not tried."""
    states = [_state(reading, lock) for reading in readings]
    if all(state == ENDED for state in states):
        return Standing(entry, 0, ended=True)
    if isinstance(entry, HelperEntry):
        slots = entry.share
    elif states[0] != ENDED:
        slots = entry.slots
    else:
        slots = sum(state != ENDED for state in states[1:])
    if RUNNING in states:
        return Standing(entry, slots)
    said = f"; {lock.why}" if lock is not None and lock.why else ""
    untold = tuple(
        (process, f"{reading.why}{said}")
        for process, reading, state in zip(entry.processes, readings, states, strict=True)
        if state == CANNOT_TELL
    )
    return Standing(entry, slots, hold=True, untold=untold)


def _state(reading: Reading, lock: Lock | None) -> str:
    """Whether a process goes on, by its reading, else by the run's lock."""
    if reading.state != CANNOT_TELL or lock is None or lock.state == UNTOLD:
        return reading.state
    return RUNNING if lock.state == TAKEN else ENDED


@dataclass(frozen=True)
class Count:
    """The entries that hold slots, in the order of their names, and each file that lies
    where an entry does and cannot be read as one, with what it is."""

    standings: tuple[Standing, ...] = ()
    unreadable: tuple[str, ...] = ()

    @property
    def holds(self) -> tuple[Standing, ...]:
        return tuple(one for one in self.standings if one.hold)

    @property
    def taken(self) -> int:
        """The slots held against the pace: a helper's share whole, and a run's own where
        it runs within no live helper's entry."""
        return sum(
            one.slots
            for one in self.standings
            if isinstance(one.entry, HelperEntry) or self.helper(one.entry.helper) is None
        )

    def helper(self, name: str | None) -> HelperEntry | None:
        """The live helper's entry ``name``, or None."""
        for one in self.standings:
            if isinstance(one.entry, HelperEntry) and one.entry.name == name:
                return one.entry
        return None

    def free(self, slots: int | None) -> int | None:
        """The slots free at a pace of ``slots``, None for no bound. A file that cannot be
        read holds every slot, at any pace."""
        if self.unreadable:
            return 0
        return None if slots is None else max(0, slots - self.taken)

    def free_within(self, helper: HelperEntry) -> int:
        """The slots of a live helper's share that no run within it holds."""
        if self.unreadable:
            return 0
        held = sum(
            one.slots
            for one in self.standings
            if isinstance(one.entry, RunEntry) and one.entry.helper == helper.name
        )
        return max(0, helper.share - held)
