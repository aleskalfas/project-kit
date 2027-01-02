"""A saved sketch's page, read back from its text (product-development DEC-007 points 2 and 6;
DEC-002 point 11): what its sketcher drew, without what the save put in; its parts and annotations,
as the sketch's data file keeps them; and what its text loads or names outside itself. The save
takes them from here, and the check of the location holds each data file to them, so a page and its
data are read one way. It opens no page."""

from __future__ import annotations

import functools
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from _lib.common import layout, markup
from _lib.common.markup import Tag
from _lib.common.model import Record
from _lib.sketches import sketch_marks, sketches
from _lib.sketches.checks import sketch_outside_checks, sketch_part_checks
from _lib.sketches.checks.sketch_faults import Fault
from _lib.sketches.requests import sketch_requests as requests
from _lib.sketches.saving import sketch_page
from _lib.sketches.sketch_marks import Marks
from _lib.sketches.sketches import Part


@dataclass(frozen=True)
class Saved:
    """A saved page as it reads: what its drawing marks, and what is wrong with its text whatever it
    was asked to show."""

    marked: Marks
    faults: tuple[Fault, ...]


def page_of(root: Path, record: Record, version: Mapping[str, Any]) -> str:
    """Where the page of `version`, one of the sketch `record`, lies: under the version's own number
    where a later one was saved since, or was being saved when that was cut short, and else as the
    sketch's latest."""
    own = layout.sketch_page_path(record.rel, version.get(requests.NUMBER))
    latest = sketches.latest(record.data)
    earlier = version.get(requests.NUMBER) != latest.get(requests.NUMBER)
    return own if earlier or (root / own).is_file() else layout.sketch_page_path(record.rel)


def text(root: Path, rel: str) -> str:
    """The text of the page `rel`, each line's end read alike."""
    return (root / rel).read_bytes().decode("utf-8").replace("\r\n", "\n")


@functools.lru_cache(maxsize=1024)
def read(text: str) -> Saved:
    """The saved page `text`, read once however often it is asked for, since a write is held as the
    files stand and as it would leave them. Raises `sketch_page.Unfit` where it holds no drawing, or
    not what a save puts in."""
    page = markup.read(sketch_page.apart(text))
    drawings = sketch_marks.drawings(page)
    if not drawings:
        raise sketch_page.Unfit("it has no drawing")
    return Saved(sketch_marks.read(page, drawings[0]), tuple(sketch_outside_checks.faults(page)))


def parts(marked: Marks) -> list[Part]:
    """Each part the page marks, in its order, those a view holds after the part that holds the
    view."""
    return [_part(each) for each in marked.parts]


def _part(part: Tag) -> Part:
    frame = sketch_marks.frame_of(part)
    view = sketch_marks.view_in(part)
    *within, name = sketch_marks.names(part)
    return Part(
        name=name,
        element=sketch_marks.shown(part),
        within=tuple(within),
        frame=sketch_marks.number(frame.get(sketch_marks.FRAME)) if frame is not None else None,
        view=view.get(sketch_marks.VIEW) if view is not None else None,
        beside=sketch_part_checks.marks_beside(part),
        grouped_in=tuple(sketch_marks.grouped_in(part)),
    )


def annotations(marked: Marks) -> list[int]:
    """The number of each annotation the page draws, once, in its order."""
    given = (sketch_marks.number(each.get(sketch_marks.ANNOTATION)) for each in marked.annotations)
    return list(dict.fromkeys(number for number in given if number is not None))
