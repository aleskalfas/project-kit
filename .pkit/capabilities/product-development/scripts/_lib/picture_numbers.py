"""The numbers on a field picture, on the page of a report's pictures (DEC-013 point 2): one on each
place a thing lies at, and the same one on its line, each leading to the other. The page runs no
script, so each end is a link to the other, and the style lights the end a link led to. What is less
sure looks different on both."""

from __future__ import annotations

from collections.abc import Iterable
from html import escape

from _lib import picture_description as form
from _lib.picture_things import Thing


def on_picture(code: str, things: Iterable[Thing]) -> str:
    """The numbers to stand on the picture `code`, over it."""
    return "".join(_places(code, each) for each in things if each.number)


def line(code: str, thing: Thing, *, leads: bool) -> str:
    """The line of `thing` among those of the picture `code`, which `leads` to its number on the
    picture where that has one."""
    how = f"<span>{escape(thing.how)}</span>" if thing.how else ""
    words = f'<span class="words"><b dir="auto">{escape(thing.name)}</b> {how}</span>'
    if thing.number is None:
        return f'<li><span class="row"><span class="no-number"></span>{words}</span></li>'
    number = f'<span class="number{_look(thing)}">{thing.number}</span> {words}'
    if not leads:
        return f'<li><span class="row">{number}</span></li>'
    return (
        f'<li id="{_line_id(code, thing)}">'
        f'<a class="row" href="#{_place_id(code, thing)}">{number}</a></li>'
    )


def _places(code: str, thing: Thing) -> str:
    """The number of `thing` on each of its places, in one part the thing's line leads to."""
    name = f"{thing.number}: {thing.name}" + ("" if thing.clear else f", {thing.how}")
    links = "".join(
        f'<a class="number{_look(thing)}" href="#{_line_id(code, thing)}" '
        f'aria-label="{escape(name)}" style="--across:{_share(across)};--down:{_share(down)}">'
        f"{thing.number}</a>"
        for across, down in thing.points
    )
    return f'<span class="places" id="{_place_id(code, thing)}">{links}</span>'


def _look(thing: Thing) -> str:
    return "" if thing.clear else " unsure"


def _share(place: float) -> str:
    """How far `place` lies along the picture, as the style reads it."""
    return f"{100 * place / form.FULL:g}%"


def _line_id(code: str, thing: Thing) -> str:
    return f"{code}-line-{thing.number}"


def _place_id(code: str, thing: Thing) -> str:
    return f"{code}-place-{thing.number}"
