"""What a change adds to a project's packages or moves, from what its language's bundle answers
at the base and at the head ([software-engineering:DEC-016-technology-choices] point 3;
COR-081 point 4). It reads no source and judges nothing."""

from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass

from _lib.libraries_packages import Direct, Locked, Packages


@dataclass(frozen=True)
class Moved:
    """What the change moves in one language's files.

    - `locked`: each package a lock pins otherwise than any lock did at the base: another
      version, source or files. A package the project newly declares is one too, though a lock
      pinned it before.
    - `added`: the names no lock pinned at the base.
    - `direct`: each declared package among `locked`, and each of `unpinned`.
    - `unpinned`: each package a file newly declares, or asks for otherwise than at the base,
      that no lock pins, or whose lock the change leaves as it was: nothing says which
      version such a one becomes.
    - `stale`: each lock the change touches that does not fit what the files ask for, with why:
      an install makes it again, so what it pins is not what is taken.
    - `unread`: each file the change touches whose packages the answer does not hold, with
      why.
    """

    locked: tuple[Locked, ...]
    added: frozenset[str]
    direct: tuple[Direct, ...]
    unpinned: tuple[Direct, ...]
    unread: tuple[tuple[str, str], ...]
    stale: tuple[tuple[str, str], ...]


def moved(base: Packages, head: Packages, touched: Collection[str]) -> Moved:
    """What moves between `base` and `head`, `touched` being the paths the change touches."""
    declared = {(d.package, d.purpose) for d in base.direct}
    newly = {d.package for d in head.direct if (d.package, d.purpose) not in declared}
    pinned = {_pin(p) for p in base.locked}
    locked = tuple(p for p in head.locked if _pin(p) not in pinned or p.package in newly)
    held = {_asking(d) for d in base.direct}
    unpinned = tuple(
        d
        for d in head.direct
        if _asking(d) not in held and (d.lock is None or d.lock not in touched)
    )
    moving = {p.package for p in locked}
    return Moved(
        locked=locked,
        added=frozenset(moving - {p.package for p in base.locked}),
        direct=(*unpinned, *(d for d in head.direct if d.lock and d.package in moving)),
        unpinned=unpinned,
        unread=tuple((file, why) for file, why in head.unread if file in touched),
        stale=tuple((file, why) for file, why in head.stale if file in touched),
    )


def _asking(d: Direct) -> tuple[object, ...]:
    return (d.package, d.purpose, d.requirement, d.lock is None)


def _pin(p: Locked) -> tuple[object, ...]:
    return (p.package, p.version, p.kind, p.address, p.digests)
