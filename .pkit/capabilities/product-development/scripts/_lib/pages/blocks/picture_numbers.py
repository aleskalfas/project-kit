"""A field picture with a number for each thing an agent named in it, and the list of those things,
on each page that shows it large (DEC-013 point 2). Their look is
`picture_numbers.css`.

A number stands beside the picture, in a strip above or below it (`picture_strips`), and a thin line
leads from it to a small ring at each place its thing lies at, so that nothing covers what the
picture shows. The same number stands on the thing's line in the list, and each leads to the other.
What is less sure looks different on both. A switch over the picture hides all that stands beside
it.

Such a page runs no script, so each end is a link to the other, and the style lights the end a link
led to: a thing's number, its lines and its rings are all in one part, which its line leads to. The
`anchor` of a picture names these on the page, and no two pictures of a page share one."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from html import escape

from _lib.pages.base.page_text import picture_address, text
from _lib.pages.blocks import picture_strips
from _lib.pages.blocks.picture_strips import Stand
from _lib.pictures.looking import picture_description as form
from _lib.pictures.picture_things import Thing
from _lib.real_use.kept_pictures import File, Kept

#: How far from the picture a line starts, in pixels, which is under its number.
_UNDER_NUMBER = 12


def any_of(things: Iterable[Thing]) -> bool:
    """Whether any of `things` has a number."""
    return any(each.number for each in things)


def framed(anchor: str, picture: Kept, file: File, opens: str = "") -> str:
    """The picture of `file`, which `anchor` names, in a frame of its shape, so that each place
    stays where it is however large the picture stands: with the numbers of its things around it,
    and the switch that hides them, where any has one. Without numbers it leads to the address it
    `opens`, where that is given. With them it leads nowhere itself, so that a finger beside a
    number opens no file."""
    shape = f"--picture-numbers-width:{file.width};--picture-numbers-height:{file.height}"
    in_its_place = text(picture.seen[0].words if picture.seen else picture.waits)
    image = (
        f'<img class="picture-numbers-image" alt="{in_its_place}" '
        f'src="{picture_address(picture.kind, file.image)}">'
    )
    stands = picture_strips.of(picture.things)
    if not stands:
        shown = f'<a href="{escape(opens)}">{image}</a>' if opens else image
        return f'<div class="picture-numbers-shown" style="{shape}">{shown}</div>'
    strips = "".join(
        f";--picture-numbers-{side}:{int(any(each.above is above for each in stands.values()))}"
        for side, above in (("above", True), ("below", False))
    )
    parts = "".join(
        _beside(anchor, each, stands[each.number])
        for each in picture.things
        if each.number is not None
    )
    return (
        f'{_switch(anchor)}<div class="picture-numbers-shown picture-numbers-numbered" '
        f'style="{shape}{strips}">{image}{parts}</div>'
    )


def lists(anchor: str, picture: Kept, beside: Callable[[Thing], str]) -> list[tuple[str, str]]:
    """The things in `picture`, those clearly there apart from the less sure: each list after what
    it is. `anchor` names the picture's parts on the page, and `beside` gives the markup the page
    puts under the line of a thing."""
    numbered = any_of(picture.things)
    leads = numbered and picture.file is not None
    sure, less = [], []
    for each in picture.things:
        line = _line(anchor, each, beside(each), numbered=numbered, leads=leads)
        (sure if each.clear else less).append(line)
    return [
        (head, f'<ul class="picture-numbers-things">{"".join(lines)}</ul>')
        for head, lines in (("Clearly in the picture", sure), ("Less sure", less))
        if lines
    ]


def _line(anchor: str, thing: Thing, beside: str, *, numbered: bool, leads: bool) -> str:
    """The line of `thing`, with the markup `beside` under it: after its number, or the room of one,
    where the things are `numbered`. It `leads` to its number beside the picture where that has
    one."""
    how = f'<span class="picture-numbers-how">{escape(thing.how)}</span>' if thing.how else ""
    said = (
        f'<span class="picture-numbers-words" dir="auto">'
        f'<b class="picture-numbers-name">{escape(thing.name)}</b> {how}</span>'
    )
    look = "picture-numbers-row"
    if thing.number is not None:
        said = f'<span class="{_number_look(thing)}">{thing.number}</span> {said}'
    elif numbered:
        said = f'<span class="picture-numbers-blank"></span>{said}'
    if numbered:
        look += " picture-numbers-row-numbered"
    under = f'<div class="picture-numbers-beside">{beside}</div>' if beside else ""
    if thing.number is None or not leads:
        return f'<li class="picture-numbers-thing"><span class="{look}">{said}</span>{under}</li>'
    return (
        f'<li class="picture-numbers-thing" id="{_line_id(anchor, thing)}">'
        f'<a class="{look}" href="#{_place_id(anchor, thing)}">{said}</a>{under}</li>'
    )


def _switch(anchor: str) -> str:
    """What hides the numbers and shows them again. The style reads it, so it stands before the
    frame."""
    name = f"{anchor}-hides"
    return (
        f'<input type="checkbox" class="picture-numbers-hides" id="{name}">'
        f'<label class="picture-numbers-switch" for="{name}">'
        '<span class="picture-numbers-hide">Hide the numbers</span>'
        '<span class="picture-numbers-show">Show the numbers</span></label>'
    )


def _beside(anchor: str, thing: Thing, stand: Stand) -> str:
    """The number of `thing` where it is to `stand`, its lines and its rings, in one part the
    thing's line leads to. The lines are written once and drawn twice, the wider time as the edge
    that sets them off from the picture."""
    name = f"{thing.number}: {thing.name}" + ("" if thing.clear else f", {thing.how}")
    look = f"picture-numbers-place picture-numbers-{'over' if stand.above else 'under'}"
    if not thing.clear:
        look += " picture-numbers-unsure"
    way = f"{anchor}-way-{thing.number}"
    return (
        f'<span class="{look}" id="{_place_id(anchor, thing)}">'
        '<svg class="picture-numbers-lines" aria-hidden="true">'
        f'<use class="picture-numbers-edge" href="#{way}"/><g class="picture-numbers-inner">'
        f'<g id="{way}">{_lines(thing, stand)}</g></g></svg>'
        f'<a class="{_number_look(thing)}" href="#{_line_id(anchor, thing)}" '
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
        drawn.append(f'<circle class="picture-numbers-ring" cx="{to_x}" cy="{to_y}"/>')
    return "".join(drawn)


def _number_look(thing: Thing) -> str:
    look = "picture-numbers-number"
    return look if thing.clear else f"{look} picture-numbers-guessed"


def _share(place: float) -> str:
    """How far `place` lies along the picture, as a drawing over it reads it."""
    return f"{100 * place / form.FULL:g}%"


def _line_id(anchor: str, thing: Thing) -> str:
    return f"{anchor}-line-{thing.number}"


def _place_id(anchor: str, thing: Thing) -> str:
    return f"{anchor}-place-{thing.number}"
