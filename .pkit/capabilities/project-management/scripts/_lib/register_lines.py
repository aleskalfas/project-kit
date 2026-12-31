"""What a command says of a clone's register of runs ([pkit:ADR-106] point 1, "Shown
apart"; [pkit:ADR-125] point 3).

Each command that counts the slots lists each hold apart, whether or not a slot is free:
its file, its processes with why no one can tell of them, and the way out. What an entry
holds comes from a folder a sandboxed command writes, so its texts are shown on one line,
as data.

Pure: it reads and prints nothing.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

from _lib import register_entries as entries
from _lib.register_count import Count, Standing
from _lib.topology import shown

#: The command that ends a helper's entry, as its lead runs it.
END_HELPER = "pkit pm end-helper"


def slots(number: int) -> str:
    return f"{number} slot" if number == 1 else f"{number} slots"


def taken(count: Count, pace: int | None) -> str:
    """The slots taken and free at a pace of ``pace`` slots, None for no bound."""
    if count.unreadable:
        return "every slot is held, since the register cannot be read whole"
    if pace is None:
        return f"{slots(count.taken)} taken, and no bound on more"
    return f"{count.taken} of {slots(pace)} taken, {count.free(pace)} free"


def going(count: Count) -> list[str]:
    """A line for each entry that is no hold."""
    return [f"{_what(one)}." for one in count.standings if not one.hold]


def apart(count: Count, folder: Path) -> list[str]:
    """The lines of each hold, and of each file that cannot be read as an entry."""
    lines = [line for one in count.holds for line in _hold(one, folder)]
    for why in count.unreadable:
        lines.append(
            f"unreadable: {why}. It holds every slot, so nothing starts on the agent's call "
            "while it lies there. A person who has looked at it removes it."
        )
    return lines


def _hold(one: Standing, folder: Path) -> Iterator[str]:
    file = folder / entries.file_of(one.entry.name)
    yield f"hold: {_what(one)}. No one can tell whether it has ended. Its entry is {file}"
    for process, why in one.untold:
        pid = f", process {process.pid}" if process.pid is not None else ""
        yield f"  {shown(process.what)}{pid}: {shown(why)}"
    if isinstance(one.entry, entries.HelperEntry):
        yield (
            "  way out: the helper may still be at work, in another session of this clone. "
            f"Its lead ends the entry as it returns, `{END_HELPER} {one.entry.name}`. "
            "Otherwise a person who has confirmed that it ended removes the file."
        )
    else:
        yield (
            "  way out: a later count that can tell, or a person who has confirmed that these "
            "processes ended, who removes the file. The agent removes it only on their word."
        )


def _what(one: Standing) -> str:
    entry = one.entry
    if isinstance(entry, entries.HelperEntry):
        said = f"the helper {shown(repr(entry.called))} ({entry.name})"
    else:
        said = shown(entry.what)
        if entry.helper is not None:
            said += f", within {entry.helper}"
    return f"{said}: {slots(one.slots)}, entered {shown(entry.entered)}"
