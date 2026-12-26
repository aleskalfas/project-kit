"""The version of a sketch that a request draws again, read from its saved page (product-development
DEC-008 points 4 and 7): each view it places, by its code, with its drawing, what it shows and what
it stands inside; and which of them the new version may not carry. Of each view of its page, the
request asks one of three things: it stands unchanged, it is drawn anew since the person asked for a
change of what it shows, or it is drawn anew since it holds an element retired or no longer inside
what holds it. The page is data, read from its text."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from _lib import ids, sketch_page, sketch_saved, sketches
from _lib import sketch_marks as marks
from _lib import sketch_requests as requests
from _lib.markup import Tag
from _lib.model import Record
from _lib.sketch_asked import Asked
from _lib.sketch_marks import Marks
from _lib.writes import Refused


@dataclass(frozen=True)
class Placed:
    """A view the version places: its code; its element's number; its drawing, whatever size it
    stands at; each part it holds at any depth, as the number of the element it shows after that of
    the element whose view the part stands right in; and, for each place it stands, the codes of the
    views around it."""

    code: str
    element: int | None
    drawing: tuple[dict[str, str], str]
    holds: frozenset[tuple[int | None, int | None]]
    inside: tuple[frozenset[str], ...]

    def shows(self, number: int) -> bool:
        """Whether it, or a part it holds, shows the element numbered `number`."""
        return number == self.element or any(number == shown for _, shown in self.holds)


@dataclass(frozen=True)
class Before:
    """The version redrawn: its number, what its page marks, and each view it places, by its
    code."""

    version: int
    marked: Marks
    views: dict[str, Placed]

    def why_not_carried(self, code: str, asked: Asked) -> str | None:
        """Why the view `code` may not be carried into the version `asked` asks for, as a finding
        says it, or None where it may."""
        view = self.views[code]
        redraw = asked.redraw
        for number in sorted(redraw.anew if redraw is not None else ()):
            if view.shows(number):
                named = asked.held.get(number) or ids.drawn_number(number)
                return f"it shows `{named}`, which the request asks to be drawn anew"
        for around, shown in sorted(view.holds, key=str):
            element, holder = asked.held.get(shown or 0), asked.held.get(around or 0)
            if element is None or element.retired:
                return f"it shows `{element or ids.drawn_number(shown or 0)}`, which is retired"
            if holder is None or element.number not in holder.branch:
                return f"it shows `{element}`, which `{holder}` contains no longer"
        return None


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
    view = placed[0]
    parts = [each for each in view.all() if each.has(marks.PART)]
    return Placed(
        code=code,
        element=marks.element_of(view),
        drawing=marks.drawing_of(marked.page, view),
        holds=frozenset((_element_around(part), marks.shown(part)) for part in parts),
        inside=tuple(
            frozenset(
                around.get(marks.VIEW) or "" for around in each.holders() if around.has(marks.VIEW)
            )
            for each in placed
        ),
    )


def _element_around(part: Tag) -> int | None:
    """The number of the element whose view `part` stands right in."""
    view = part.around(marks.VIEW)
    return marks.element_of(view) if view is not None else None
