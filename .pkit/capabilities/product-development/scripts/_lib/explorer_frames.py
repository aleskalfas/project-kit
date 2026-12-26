"""The drawings the sketch explorer shows, each as the page of a frame of its own, held apart from
the page around it (product-development DEC-007 points 1 and 6; DEC-008 point 6): a saved version of
a sketch, as its file holds it; and a view, taken as it stands from a saved page and placed alone on
a page under the same policy, with the style and the script a save puts into every sketch, so it
plays and names its states as it does there. That page adds only `relay.js`, which carries a state
over the frame's edge."""

from __future__ import annotations

import html
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from _lib import layout, sketch_alone, sketch_page, sketch_saved
from _lib import sketch_marks as marks
from _lib.model import Record
from _lib.sketch_alone import Alone

RELAY = Path(__file__).resolve().parents[2] / "explorer" / "relay.js"

#: The part's attribute that names the state of the view it holds (the README, "The markup").
STATE = "data-state"

#: The room around a view in its frame, in the drawing's units.
AIR = 20

#: How a view's frame differs from a sketch's page: the explorer lists the view's states and parts
#: beside it, so the outline's button would only hide a piece of the drawing.
_LOOK = (
    "<style>.sketch-outline-button{display:none}:root{--sketch-top:0px!important;"
    "background:#fafafa}:root body{overflow:hidden}</style>"
)


@dataclass(frozen=True)
class View:
    """A view as a saved page places it first: its code, the element its part shows, as the page
    writes it, the states it declares, the state its part names there, the width of its frame by
    its height, and its frame's page."""

    code: str
    element: str
    states: tuple[str, ...]
    state: str
    ratio: float
    page: str


def saved_page(root: Path, sketch: Record, earlier: int | None) -> str | None:
    """The text of the latest page of `sketch`, or of its version `earlier`, or None where no such
    page can be read."""
    try:
        data = (root / layout.sketch_page_path(sketch.rel, earlier)).read_bytes()
        return data.decode("utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def views(saved: str) -> Iterator[View]:
    """Each view the saved page `saved` places, a view inside another among them, once; none where
    the page is not as a save wrote it, which the check names."""
    try:
        marked = sketch_saved.read(saved).marked
    except sketch_page.Unfit:
        return
    first: dict[str, str] = {}
    for view in marked.views:
        holder = view.around(marks.PART)
        state = holder.get(STATE) if holder is not None else None
        first.setdefault(view.get(marks.VIEW) or "", state or "")
    for alone in sketch_alone.views(marked, list(first)):
        state = first[alone.code]
        wide, high = alone.width + 2 * AIR, alone.height + 2 * AIR
        yield View(
            code=alone.code,
            element=alone.element,
            states=alone.states,
            state=state,
            ratio=round(wide / high, 4),
            page=_page(alone, state),
        )


def _page(view: Alone, state: str) -> str:
    box = (view.left - AIR, view.top - AIR, view.width + 2 * AIR, view.height + 2 * AIR)
    placed = {marks.PART: view.called, marks.ELEMENT: view.element, STATE: state}
    part = "".join(f' {name}="{html.escape(value)}"' for name, value in placed.items() if value)
    return (
        '<!DOCTYPE html>\n<html lang="en"><head>'
        f'<meta http-equiv="Content-Security-Policy" content="{sketch_page.POLICY}">'
        '<meta charset="utf-8"><title>A view</title></head><body>'
        f'<svg {marks.DRAWING} viewBox="{" ".join(f"{each:g}" for each in box)}">'
        f"<g{part}>{view.source}</g></svg>\n{sketch_page.shipped()}{_LOOK}\n"
        f"<script>\n{RELAY.read_text(encoding='utf-8')}</script></body></html>"
    )
