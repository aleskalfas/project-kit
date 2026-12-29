"""What an open sketch shows, read from the browser (DEC-009 points 4 and 5): the states it
declares, a state named on what is to show it, the movement the browser lists held, and, in the
drawing's own units, each part and annotation with whether it is seen, how each view stands, and how
large each run of lettering stands in the direction it is squeezed most. `reading.js`
reads it beside the page's scripts, which cannot reach it. It judges nothing: `sketch_open_checks`
does."""

from __future__ import annotations

import contextlib
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from _lib.sketches import sketch_marks as marks
from _lib.sketches.checks.transforms import Matrix
from _lib.sketches.opening.browser import AskFailed, Corners, Page

READER = Path(__file__).with_name("reading.js")

#: How often movement is held again as a page starts more of it, before it is taken as one that
#: never ends.
MOST_HOLDS = 20

#: How often the drawing is read anew where a script took an element out of the page between the
#: reading of its lettering and that of its corners, before the lettering counts as unmeasured.
MOST_READS = 3

#: How a finding names what a mark holds, by its kind and the words or the number the mark gives.
_CALLED = {
    "annotation": "annotation {}",
    "note": "note {}",
    "label": 'the label "{}"',
    "title": "the title",
    "caption": "the caption",
}


@dataclass(frozen=True)
class State:
    """A state the page can be put in: the `name` to give what holds it, the part it is `called`,
    None for the page's own, and which `view` of the page it is of, by its place among them. As the
    page loads, it has no name."""

    name: str | None = None
    called: str | None = None
    view: int | None = None

    def __str__(self) -> str:
        if self.name is None:
            return "as the page loads"
        whose = "the page" if self.called is None else f"`{self.called}`"
        return f"with {whose} in `{self.name}`"


@dataclass(frozen=True)
class View:
    """A view of the page: the part it is `called` by, its `code`, which view it stands `within`, by
    its place, how it `stands` on the drawing, None where it is not laid out, and whether it is
    `flat`, `far` off and `lettered`. `shown` is whether what holds it is seen, `seen` whether any
    of its own drawing is, `states` what it declares, and `state` what its part names."""

    called: str
    code: str
    within: int | None
    stands: Matrix | None
    flat: bool
    far: bool
    lettered: bool
    shown: bool
    seen: bool
    states: tuple[str, ...]
    state: str | None


@dataclass(frozen=True)
class Lettering:
    """A run of words as it stands: `where`, as a finding names it, its `words`, and its `size` on
    the drawing in the direction it is squeezed most, None where it cannot be measured."""

    where: str
    words: str
    size: float | None


@dataclass(frozen=True)
class Reading:
    """What the drawing shows at one moment: each part, by how it is called, and each annotation, by
    the number it gives, with whether it is seen; its views; and its lettering."""

    parts: tuple[tuple[str, bool], ...]
    annotations: tuple[tuple[str, bool], ...]
    views: tuple[View, ...]
    lettering: tuple[Lettering, ...]


def begin(page: Page) -> None:
    """Make `page`, freshly opened, ready to be read."""
    page.ask(READER.read_text(encoding="utf-8"))
    painted(page)


def painted(page: Page) -> None:
    """Wait until `page` has drawn what last changed."""
    page.ask("() => sketch.painted()")


def states(page: Page) -> list[State]:
    """Each state the page declares, then each that a view on it does, in the page's order."""
    with _in_form():
        declared = page.ask("() => sketch.declared()")
        found = [State(name) for name in declared["page"]]
        for view in declared["views"]:
            if view["part"] is not None:
                called = _part(view["part"])
                found += [State(name, called, view["index"]) for name in view["states"]]
        return found


def show(page: Page, state: State) -> bool:
    """Put the page in `state`, by naming it on what holds it; whether that still stands there."""
    return bool(page.ask("(view, name) => sketch.name(view, name)", state.view, state.name))


def hold(page: Page) -> bool:
    """Set each movement the browser lists to its end, or, for one that never ends, to its start,
    until it lists no new one. Gives whether the page keeps starting more."""
    for _ in range(MOST_HOLDS):
        if not page.ask("() => sketch.hold()"):
            return False
        painted(page)
    return True


def read(page: Page) -> Reading | None:
    """What the page's drawing shows now, or None where it shows no drawing."""
    with _in_form():
        for _ in range(MOST_READS):
            given = page.ask("() => sketch.read()")
            if given is None:
                return None
            boxes = page.corners("() => sketch.boxes()")
            if all(boxes):
                break
        units = Matrix(*given["units"])
        return Reading(
            parts=tuple((_part(each["part"]), each["seen"]) for each in given["parts"]),
            annotations=tuple((each["number"], each["seen"]) for each in given["annotations"]),
            views=tuple(map(_view, given["views"])),
            lettering=tuple(_lettering(each, units, boxes) for each in given["lettering"]),
        )


@contextlib.contextmanager
def _in_form() -> Iterator[None]:
    """Raise AskFailed where what the browser gives has another form than the reader's, as one that
    reads a page wrongly may give it."""
    try:
        yield
    except (KeyError, TypeError, ValueError, IndexError) as exc:
        raise AskFailed(f"it was read in another form: {exc!r}") from exc


def _part(cited: Mapping[str, Any]) -> str:
    return marks.cited([name or "(no name)" for name in cited["names"]], cited["frame"])


def _view(given: Mapping[str, Any]) -> View:
    return View(
        called=_part(given["part"]) if given["part"] is not None else given["code"] or "(no part)",
        code=given["code"],
        within=given["within"] if given["within"] >= 0 else None,
        stands=Matrix(*given["stands"]) if given["stands"] is not None else None,
        flat=given["flat"],
        far=given["far"],
        lettered=given["lettered"],
        shown=given["shown"],
        seen=given["seen"],
        states=tuple(given["states"]),
        state=given["state"],
    )


def _lettering(
    given: Mapping[str, Any], units: Matrix, boxes: list[tuple[Corners, ...]]
) -> Lettering:
    stands = Matrix(*given["stands"]) if given["stands"] is not None else None
    if given["box"] is not None and boxes[given["box"]]:
        stands = units @ _between(boxes[given["box"]][0], given["laid"])
    size = stands.factors[0] * given["size"] if stands is not None else None
    return Lettering(_where(given["mark"]), given["words"], size)


def _between(corners: Corners, laid: Iterable[float]) -> Matrix:
    """How a box `laid` out with a width and a height stands in the window, from its corners there
    (DEC-009 point 5)."""
    width, height = laid
    (left, top), (right, right_top), _, (bottom_left, bottom) = corners
    return Matrix(
        (right - left) / width,
        (right_top - top) / width,
        (bottom_left - left) / height,
        (bottom - top) / height,
    )


def _where(mark: Mapping[str, Any]) -> str:
    if mark["kind"] == "part":
        return f"the part `{_part(mark)}`"
    called = _CALLED.get(mark["kind"], "the drawing").format(mark["names"][0])
    return called if mark["frame"] is None else f"{called} of frame {mark['frame']}"
