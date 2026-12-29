"""The drawings the sketch explorer shows, each as the page of a frame of its own, held apart from
the page around it (product-development DEC-007 points 1 and 6; DEC-008 point 6): a saved version of
a sketch, as its file holds it; and a view, taken as it stands from a saved page, or a kept one from
its own, and placed alone on a page under the same policy, with the style and the script a save puts
into every sketch, so it plays and names its states as it does there. That page adds only
`relay.js`, which carries a state over the frame's edge."""

from __future__ import annotations

import html
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from _lib.common import layout
from _lib.common.model import Record
from _lib.common.writes import Refused
from _lib.sketches import sketch_marks as marks
from _lib.sketches.kept_views import kept_view_page
from _lib.sketches.kept_views.kept_pages import KeptPages
from _lib.sketches.opening import sketch_alone
from _lib.sketches.opening.sketch_alone import Alone
from _lib.sketches.saving import sketch_page, sketch_saved

#: The script that carries a state over the frame's edge.
RELAY = Path(__file__).with_name("relay.js")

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
    """A view as a saved page places it first, or as it was kept: its code, the states it declares,
    the state its part names there, the width of its frame by its height, and its frame's page."""

    code: str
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
        yield _framed(alone, first[alone.code])


def kept(pages: KeptPages, code: str) -> View | None:
    """The view `code` as its own page among `pages` keeps it, or None where that cannot be read,
    which the check names."""
    try:
        marked = pages.marked(code)
    except Refused:
        return None
    return _framed(kept_view_page.alone(marked), "") if marked is not None else None


def _framed(view: Alone, state: str) -> View:
    wide, high = view.width + 2 * AIR, view.height + 2 * AIR
    return View(view.code, view.states, state, round(wide / high, 4), _page(view, state))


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
