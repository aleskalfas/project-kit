"""The ground a page file carries on below and beside its pages on a screen (visual-communication
DEC-102 point 4).

It is the pages' own: the fill of the first box that covers the whole page, at its plain colour,
so beside a gradient a faint edge may show. The browser's ground stays where a page has no such
box, where any of its fill lets what lies under it show, glass among it, and where the pages
differ in it. It fills the window, and the gap between two pages keeps the browser's ground, so
they do not merge.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from _lib import glass, gradients
from _lib.plugins.html_declaration import DECLARATION, MARKS
from _lib.scene_walk import walk
from _lib.svg_text import number

#: The custom property of the document's root that holds the ground in each mode.
AROUND = "--_around"

#: What stands between two pages that carry their ground on, where the browser's ground shows.
GAP = f'<div {MARKS["gap"]}=""></div>'

#: The rules of a file that carries a ground on. The gap's element lies in the room the page
#: after it leaves above itself, so no page moves. A page lies over it, so it covers no text.
GROUND_SHEET = (
    f"@media screen and (forced-colors:none){{html{{background:var({AROUND},Canvas)}}"
    f"[{MARKS['gap']}]{{height:{number(DECLARATION['pages']['gap'])}px;"
    f"margin-bottom:-{number(DECLARATION['pages']['gap'])}px;background:Canvas}}}}"
)


def ground(
    pages: Iterable[Mapping[str, Any]], colours: Mapping[str, Mapping[str, Any] | None]
) -> Mapping[str, Any] | None:
    """The colour `pages` share as their ground in the colours `colours`, by the name a paint
    takes; None where the browser's ground stays."""
    found = [_opaque(colours.get(_covering_fill(page) or "")) for page in pages]
    first = found[0] if found else None
    same = first is not None and all(
        each is not None and each["components"] == first["components"] for each in found
    )
    return first if same else None


def _covering_fill(page: Mapping[str, Any]) -> str | None:
    """The paint of the first box that covers `page` from edge to edge; None where none does."""
    width, height = float(page["width"]), float(page["height"])
    for element, x, y in walk(page.get("children", [])):
        if element.get("type") != "box" or element.get("fill") is None or element.get("rx"):
            continue
        left, top = x + float(element["x"]), y + float(element["y"])
        right, bottom = left + float(element["width"]), top + float(element["height"])
        if left <= 0 and top <= 0 and right >= width and bottom >= height:
            return str(element["fill"])
    return None


def _opaque(colour: Mapping[str, Any] | None) -> Mapping[str, Any] | None:
    """`colour` where all of it hides what lies under it, and None otherwise."""
    if colour is None or glass.of(colour) is not None:
        return None
    return colour if float(colour.get("alpha", 1)) >= 1 and gradients.opaque(colour) else None
