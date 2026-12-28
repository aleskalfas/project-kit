"""How near each ready Task stands to the Task whose work freed a slot
([project-management:DEC-082-pace-of-subagents] point 5).

``next-task --after N`` ranks the Tasks the pool offers (``_lib/task_pool``) by
what they share with N: its Feature, else its EPIC, else its Milestone, else
nothing. Within each, the pool's own order stands, by priority, then by number.
Nothing here says which Task is ready: the pool reckons that once
([project-management:DEC-025-parallelization-primitive]). Nor does it move this
clone's own Tasks, which lie outside the pool and still come before it
(``task_pool.ordered``), the nearest first among themselves.

A Task's Feature and EPIC are its ancestors of those types, at any depth, found
through the run's one reader (``waits.Reader.ancestors``), which walks the
containment seam. So where an issue's native parent and its first line disagree,
both count, and an Umbrella between a Task and its EPIC is walked through. An
ancestor whose type cannot be told is neither. A Task's Milestone is its native
field, as for the pools ([pkit:ADR-072] point 4).
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from enum import IntEnum

from _lib import containment, task_pool, waits


class Level(IntEnum):
    """What a ready Task shares with the Task whose work freed the slot, the
    nearest first."""

    FEATURE = 0
    EPIC = 1
    MILESTONE = 2
    REST = 3


_SHARED = {Level.FEATURE: "Feature", Level.EPIC: "EPIC", Level.MILESTONE: "Milestone"}


@dataclass(frozen=True)
class Place:
    """Where a Task stands: the Features and EPICs above it, and its Milestone."""

    features: frozenset[int] = frozenset()
    epics: frozenset[int] = frozenset()
    milestone: int | None = None

    def level(self, other: Place) -> Level:
        """The nearest thing this place shares with ``other``."""
        if self.features & other.features:
            return Level.FEATURE
        if self.epics & other.epics:
            return Level.EPIC
        if self.milestone is not None and self.milestone == other.milestone:
            return Level.MILESTONE
        return Level.REST


@dataclass(frozen=True)
class Nearness:
    """How near each ready Task stands to Task ``after``, by number. A Task
    ``levels`` leaves out shares nothing with it, and ``unread`` says what could
    not be read."""

    after: int
    levels: Mapping[int, Level]
    unread: tuple[str, ...] = ()

    def ranked(self, ready: Sequence[task_pool.Candidate]) -> list[task_pool.Candidate]:
        """``ready``, as :func:`task_pool.candidates` ranks it, with the nearest
        first."""
        return sorted(ready, key=lambda c: self.levels.get(c.number, Level.REST))

    def said(self, number: int) -> str:
        """What Task ``number`` shares with ``after``, to end a line that names it."""
        shared = _SHARED.get(self.levels.get(number, Level.REST))
        return "" if shared is None else f", in the {shared} of #{self.after}"


def no_task(reader: waits.Reader, number: int) -> str | None:
    """Why ``number`` names no Task, or None where it does, or where that cannot
    be told."""
    record = reader.record(number)
    if isinstance(record, containment.UnreadIssue):
        return record.detail if record.not_issue else None
    kind = reader.kind(record.issue)
    return None if kind in (None, "task") else f"#{number} is no Task but of type {kind}"


def read(reader: waits.Reader, after: int, ready: Iterable[int]) -> Nearness:
    """How near each Task numbered in ``ready`` stands to Task ``after``. A Task
    whose place is read only in part ranks by the part that was."""
    freed, unread = _place(reader, after)
    if freed is None:
        return Nearness(after, {}, (*unread, "the Tasks rank as with no --after"))
    if freed == Place():
        return Nearness(after, {}, unread)
    levels: dict[int, Level] = {}
    for number in ready:
        place, why = _place(reader, number)
        levels[number] = Level.REST if place is None else freed.level(place)
        unread += why
    return Nearness(after, levels, tuple(dict.fromkeys(unread)))


def _place(reader: waits.Reader, number: int) -> tuple[Place | None, tuple[str, ...]]:
    """Where Task ``number`` stands, None where its record could not be read, and
    why any part of it could not be."""
    above, unread = reader.ancestors(number)
    record = reader.record(number)
    if isinstance(record, containment.UnreadIssue):
        return None, unread
    kinds = {parent: reader.kind(held.issue) for parent, held in above}
    return (
        Place(
            features=frozenset(n for n, kind in kinds.items() if kind == "feature"),
            epics=frozenset(n for n, kind in kinds.items() if kind == "epic"),
            milestone=task_pool.native_milestone(record.issue),
        ),
        unread,
    )
