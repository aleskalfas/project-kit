"""The numbers of a field picture, on each page that shows it large (DEC-013 point 2). A number
stands beside the picture, in a strip above or below it (`picture_strips`), and a thin line leads
from it to a small ring at each place its thing lies at, so that nothing covers what the picture
shows. The same number stands on the thing's line in the list, and each leads to the other. What is
less sure looks different on both. A switch over the picture hides all that stands beside it.

Such a page runs no script, so each end is a link to the other, and the style lights the end a link
led to: a thing's number, its lines and its rings are all in one part, which its line leads to. The
`anchor` of a picture names these on the page, and no two pictures of a page share one."""

from __future__ import annotations

from collections.abc import Iterable
from html import escape

from _lib import picture_description as form
from _lib import picture_strips
from _lib.kept_pictures import File
from _lib.picture_strips import Stand
from _lib.picture_things import Thing

#: How far from the picture a line starts, in pixels, which is under its number.
_UNDER_NUMBER = 12
#: How far a ring's rim is from its middle, in pixels.
_RING = 5


def any_of(things: Iterable[Thing]) -> bool:
    """Whether any of `things` has a number."""
    return any(each.number for each in things)


def framed(anchor: str, file: File, things: Iterable[Thing], shown: str) -> str:
    """`shown`, the picture of `file` that `anchor` names, in a frame of its shape, so that each
    place stays where it is however large the picture stands: with the numbers of its `things`
    around it, and the switch that hides them, where any has one."""
    shape = f"--width:{file.width};--height:{file.height}"
    stands = picture_strips.of(things)
    if not stands:
        return f'<div class="shown" style="{shape}">{shown}</div>'
    strips = "".join(
        f";--{side}:{int(any(each.above is above for each in stands.values()))}"
        for side, above in (("above", True), ("below", False))
    )
    parts = "".join(
        _beside(anchor, each, stands[each.number]) for each in things if each.number is not None
    )
    return f'{_switch(anchor)}<div class="shown" style="{shape}{strips}">{shown}{parts}</div>'


def line(anchor: str, thing: Thing, beside: str, *, leads: bool) -> str:
    """The line of `thing` among those of the picture `anchor` names, with the markup `beside` under
    it. It `leads` to its number beside the picture where that has one."""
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


def _switch(anchor: str) -> str:
    """What hides the numbers and shows them again. The style reads it, so it stands before the
    frame."""
    name = f"{anchor}-hides"
    return (
        f'<input type="checkbox" class="hides" id="{name}"><label for="{name}">'
        "<span>Hide the numbers</span><span>Show the numbers</span></label>"
    )


def _beside(anchor: str, thing: Thing, stand: Stand) -> str:
    """The number of `thing` where it is to `stand`, its lines and its rings, in one part the
    thing's line leads to."""
    name = f"{thing.number}: {thing.name}" + ("" if thing.clear else f", {thing.how}")
    side = "above" if stand.above else "below"
    drawn = _lines(thing, stand)
    return (
        f'<span class="places {side}{_look(thing)}" id="{_place_id(anchor, thing)}">'
        f'<svg aria-hidden="true"><g class="edge">{drawn}</g><g>{drawn}</g></svg>'
        f'<a class="number{_look(thing)}" href="#{_line_id(anchor, thing)}" '
        f'aria-label="{escape(name)}" style="left:{stand.across:.2f}%">{thing.number}</a></span>'
    )


def _lines(thing: Thing, stand: Stand) -> str:
    """The way from the number of `thing` to each of its places, and a ring there: first straight
    through the strip, clear of the numbers beside it, then on over the picture. All of it is
    counted down from the picture's edge the number stands at, up being less than nothing, so the
    drawing below the picture starts at its lower edge."""
    x = f"{stand.across:.2f}%"
    start = -_UNDER_NUMBER if stand.above else _UNDER_NUMBER
    edge = 0 if stand.above else form.FULL
    drawn = [f'<line x1="{x}" y1="{start}" x2="{x}" y2="0"/>']
    for across, down in thing.points:
        to_x, to_y = _share(across), _share(down - edge)
        drawn.append(f'<line x1="{x}" y1="0" x2="{to_x}" y2="{to_y}"/>')
        drawn.append(f'<circle cx="{to_x}" cy="{to_y}" r="{_RING}"/>')
    return "".join(drawn)


def _look(thing: Thing) -> str:
    return "" if thing.clear else " unsure"


def _share(place: float) -> str:
    """How far `place` lies along the picture, as a drawing over it reads it."""
    return f"{100 * place / form.FULL:g}%"


def _line_id(anchor: str, thing: Thing) -> str:
    return f"{anchor}-line-{thing.number}"


def _place_id(anchor: str, thing: Thing) -> str:
    return f"{anchor}-place-{thing.number}"
