"""The numbers on a field picture, on each page that shows it large (DEC-013 point 2): one on each
place a thing lies at, and the same one on its line, each leading to the other. Such a page runs no
script, so each end is a link to the other, and the style lights the end a link led to. What is less
sure looks different on both. The `anchor` of a picture names both ends on the page, and no two
pictures of a page share one."""

from __future__ import annotations

from collections.abc import Iterable
from html import escape

from _lib import picture_description as form
from _lib.kept_pictures import File
from _lib.picture_things import Thing


def on_picture(anchor: str, things: Iterable[Thing]) -> str:
    """The numbers to stand on the picture `anchor` names, over it."""
    return "".join(_places(anchor, each) for each in things if each.number)


def framed(file: File, shown: str) -> str:
    """`shown`, the picture of `file` with what stands over it, in a frame of the picture's own
    shape, so that each number stays on its place however large the picture stands."""
    return f'<div class="shown" style="--width:{file.width};--height:{file.height}">{shown}</div>'


def line(anchor: str, thing: Thing, beside: str, *, leads: bool) -> str:
    """The line of `thing` among those of the picture `anchor` names, with the markup `beside` under
    it. It `leads` to its number on the picture where that has one."""
    how = f"<span>{escape(thing.how)}</span>" if thing.how else ""
    words = f'<span class="words"><b dir="auto">{escape(thing.name)}</b> {how}</span>'
    if thing.number is None:
        return f'<li><span class="row"><span class="no-number"></span>{words}</span>{beside}</li>'
    number = f'<span class="number{_look(thing)}">{thing.number}</span> {words}'
    if not leads:
        return f'<li><span class="row">{number}</span>{beside}</li>'
    return (
        f'<li id="{_line_id(anchor, thing)}">'
        f'<a class="row" href="#{_place_id(anchor, thing)}">{number}</a>{beside}</li>'
    )


def _places(anchor: str, thing: Thing) -> str:
    """The number of `thing` on each of its places, in one part the thing's line leads to."""
    name = f"{thing.number}: {thing.name}" + ("" if thing.clear else f", {thing.how}")
    links = "".join(
        f'<a class="number{_look(thing)}" href="#{_line_id(anchor, thing)}" '
        f'aria-label="{escape(name)}" style="--across:{_share(across)};--down:{_share(down)}">'
        f"{thing.number}</a>"
        for across, down in thing.points
    )
    return f'<span class="places" id="{_place_id(anchor, thing)}">{links}</span>'


def _look(thing: Thing) -> str:
    return "" if thing.clear else " unsure"


def _share(place: float) -> str:
    """How far `place` lies along the picture, as the style reads it."""
    return f"{100 * place / form.FULL:g}%"


def _line_id(anchor: str, thing: Thing) -> str:
    return f"{anchor}-line-{thing.number}"


def _place_id(anchor: str, thing: Thing) -> str:
    return f"{anchor}-place-{thing.number}"
