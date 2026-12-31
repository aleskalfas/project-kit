"""The pictures of a saved sketch, as the run that judges them is given them (product-development
DEC-015 point 6): each frame of a storyboard by itself, as the page first shows it, or a sketch
without frames in each state its page declares. They are made anew from the saved page each time, as
`pkit product pictures` makes them, in a browser the person already has, so none is of an earlier
drawing. Past the most one run is given, the first go, and the rest are named."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from _lib.sketches.checks.sketch_faults import STOPS
from _lib.sketches.opening import sketch_framed, sketch_opening
from _lib.sketches.opening.sketch_pictures import Picture
from _lib.sketches.saving import sketch_saved

#: Why pictures were not reviewed where none could be made.
NO_PICTURE = "no-picture"


class NoPicture(Exception):
    """That no picture of a sketch could be made: why, in words a file of the project may keep, and
    what is `told` on this computer alone."""

    def __init__(self, words: str, told: str = "") -> None:
        super().__init__(words)
        self.told = told


@dataclass(frozen=True)
class Finished:
    """The `pictures` of a sketch that the run is given, one at least, and each part of it that is
    `not_seen`, with why, in the command's words."""

    pictures: tuple[Picture, ...]
    not_seen: tuple[str, ...]


def of_page(root: Path, text: str, most: int) -> Finished:
    """The pictures of the saved page `text`, in the project at `root`, `most` of them at the most.
    Raises NoPicture where none can be made."""
    by_frame = bool(sketch_saved.read(text).marked.frames)
    opened = (
        sketch_framed.framed(root, text).opened if by_frame else sketch_opening.opened(root, text)
    )
    if opened.by is None:
        raise NoPicture(f"no picture could be made: {opened.why_not_kept}", opened.why_not)
    if not opened.pictures:
        raise NoPicture("no picture could be made of the page a browser opened")
    not_seen = [f"{each.of}, past the {most} one run looks at" for each in opened.pictures[most:]]
    if any(each.label == STOPS for each in opened.faults):
        parts = "frame" if by_frame else "state"
        not_seen.append(f"not every {parts} of it could be pictured")
    return Finished(opened.pictures[:most], tuple(not_seen))
