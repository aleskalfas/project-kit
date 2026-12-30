"""Giving ids that are never given again (DEC-002 point 6). The location's `numbering.yaml` keeps,
one line for each numbering, the highest number given in it, since a deleted record leaves no file;
a new id takes the larger of the number kept and the highest its files hold, plus one, so a file
lost, or merged by hand to a lower number, gives no number twice. A command reads, gives and writes
under the capability's lock, an exclusive `flock` on the capability's own folder, so two commands at
once never give one number."""

from __future__ import annotations

import fcntl
import os
from collections.abc import Callable, Iterable, Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path

from _lib.common import ids, layout
from _lib.common.model import Holdings
from _lib.common.reading import as_mapping
from _lib.common.root import CAPABILITY_DIR
from _lib.common.writes import Files


@contextmanager
def locked(root: Path, waits: Callable[[], None] | None = None) -> Iterator[None]:
    """Hold the capability's lock for as long as the block runs, once whoever holds it lets it go,
    however long that takes. `waits` is called first where another holds it."""
    handle = os.open(root / CAPABILITY_DIR, os.O_RDONLY)
    try:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            if waits is not None:
                waits()
            fcntl.flock(handle, fcntl.LOCK_EX)
        yield
    finally:
        os.close(handle)


def kept(held: Holdings) -> dict[str, int]:
    """The highest number the location's `numbering.yaml` keeps for each numbering; a value that is
    no whole number above nought is read as none."""
    if held.numbering is None:
        return {}
    highest = as_mapping(held.numbering.data.get("highest"))
    return {
        str(name): number
        for name, number in highest.items()
        if isinstance(number, int) and not isinstance(number, bool) and number > 0
    }


def next_number(
    kept_numbers: Mapping[str, int], numbered: Iterable[ids.Numbered], numbering: str
) -> int:
    """The number to give next in `numbering`: one past the larger of the number kept and the
    highest the files hold."""
    in_files = (each.number for each in numbered if each.numbering == numbering)
    return max(kept_numbers.get(numbering, 0), *in_files, 0) + 1


def given(held: Holdings, numbering: str, number: int) -> dict[str, object]:
    """The content of `numbering.yaml` once `number` is given in `numbering`, every other line
    kept."""
    return given_all(held, {numbering: number})


def given_all(held: Holdings, numbers: Mapping[str, int]) -> dict[str, object]:
    """The content of `numbering.yaml` once the highest number of each numbering `numbers` names is
    given, every other line kept."""
    highest = {**kept(held), **numbers}
    return {
        "pkit_schema": layout.NUMBERED,
        "schema_version": 1,
        "highest": dict(sorted(highest.items())),
    }


def give(files: Files, held: Holdings, numbering: str, count: int = 1) -> int:
    """Give the next `count` numbers in `numbering`, one after another, putting `numbering.yaml`
    with them given into `files`. Returns the first. Call under `locked`."""
    first = next_number(kept(held), held.numbered(), numbering)
    files.put(layout.numbering_path(files.location), given(held, numbering, first + count - 1))
    return first
