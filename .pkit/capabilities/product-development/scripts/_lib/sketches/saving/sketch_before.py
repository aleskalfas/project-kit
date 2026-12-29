"""The version of a sketch that a request draws again, read from its saved page (product-development
DEC-008 points 4 and 7): each view it places, by its code, with its drawing and what it stands
inside. Which of them the new version may not carry is `sketch_asked`'s to say. The page is data,
read from its text."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from _lib.common.markup import Tag
from _lib.common.model import Record
from _lib.common.writes import Refused
from _lib.sketches import sketch_marks as marks
from _lib.sketches import sketches
from _lib.sketches.requests import sketch_requests as requests
from _lib.sketches.saving import sketch_page, sketch_saved
from _lib.sketches.sketch_marks import Marks


@dataclass(frozen=True)
class Placed:
    """A view the version places: its code; its element's number; its drawing, whatever size it
    stands at; and, for each place it stands, the codes of the views around it."""

    code: str
    element: int | None
    drawing: tuple[dict[str, str], str]
    inside: tuple[frozenset[str], ...]


@dataclass(frozen=True)
class Before:
    """The version redrawn: its number, what its page marks, and each view it places, by its
    code."""

    version: int
    marked: Marks
    views: dict[str, Placed]


def read(root: Path, sketch: Record) -> Before:
    """The latest version of `sketch`, as its page shows it. Raises Refused where the page cannot be
    read, or is not as a save wrote it."""
    latest = sketches.latest(sketch.data)
    rel = sketch_saved.page_of(root, sketch, latest)
    try:
        marked = sketch_saved.read(sketch_saved.text(root, rel)).marked
    except (OSError, UnicodeDecodeError, sketch_page.Unfit) as exc:
        raise Refused(
            f"the page of the version to draw again, `{rel}`, cannot be read as a save wrote it: "
            f"{exc}"
        ) from exc
    found: dict[str, list[Tag]] = {}
    for view in marked.views:
        found.setdefault(view.get(marks.VIEW) or "", []).append(view)
    return Before(
        version=latest[requests.NUMBER],
        marked=marked,
        views={code: _placed(marked, code, placed) for code, placed in found.items()},
    )


def _placed(marked: Marks, code: str, placed: list[Tag]) -> Placed:
    return Placed(
        code=code,
        element=marks.element_of(placed[0]),
        drawing=marks.drawing_of(marked.page, placed[0]),
        inside=tuple(
            frozenset(
                around.get(marks.VIEW) or "" for around in each.holders() if around.has(marks.VIEW)
            )
            for each in placed
        ),
    )
