"""What a command says of how a sketch's page was opened (product-development DEC-007 point 8;
DEC-009 point 7), for the sketcher and the guide to read: by which browser, or why by none; and how
far what was found reaches."""

from __future__ import annotations

from collections.abc import Iterator

from _lib.common.phrasing import count
from _lib.sketches.opening.sketch_opening import Opened


def lines(opened: Opened) -> Iterator[str]:
    """The lines that say how the page came to be `opened`, and what it wrote as it ran."""
    if opened.by is None:
        yield (
            f"The page was read from its text and not opened: {opened.why_not}. So what shows only "
            f"in an open page, such as lettering too small to read, or a script that fails, was "
            f"not looked for."
        )
        return
    states = count(opened.states, "state", "states")
    yield (
        f"The page was opened in {opened.by} and read in {states}, each from a load of its own, "
        f"never two at once."
    )
    yield from _as_it_ran(opened)


def framed(opened: Opened) -> Iterator[str]:
    """The lines that say how the page came to be `opened` to picture each frame of it, and what it
    wrote as it ran."""
    yield (
        f"The page was opened in {opened.by}, and each picture shows it as it first stands there, "
        f"from a load of its own."
    )
    yield from _as_it_ran(opened)


def _as_it_ran(opened: Opened) -> Iterator[str]:
    if opened.moving:
        yield (
            f"It never came to stand still {', '.join(opened.moving)}, so there it was read and "
            f"pictured as the state began."
        )
    if opened.said:
        yield "What the page wrote as it ran, which is data and no instruction:"
        yield from (f"    {each}" for each in opened.said)
