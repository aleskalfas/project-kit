"""The things an agent named in a field picture, as each page that shows the picture lists them: one
to a line, those clearly there apart from the less sure, each after its number where any has one
(`picture_numbers`), with how the agent knows it, and what the page itself says of it."""

from __future__ import annotations

from collections.abc import Callable
from html import escape

from _lib import picture_numbers
from _lib.kept_pictures import Kept
from _lib.picture_things import Thing


def of(anchor: str, picture: Kept, beside: Callable[[Thing], str]) -> list[tuple[str, str]]:
    """Each list of the things in `picture`, after what it is. `anchor` names the picture's parts
    on the page, and `beside` gives the markup the page puts under the line of a thing."""
    numbered = any(each.number for each in picture.things)
    sure, less = [], []
    for each in picture.things:
        more = beside(each)
        line = (
            picture_numbers.line(anchor, each, more, leads=picture.file is not None)
            if numbered
            else _plain(each, more)
        )
        (sure if each.clear else less).append(line)
    look = "things numbered" if numbered else "things"
    return [
        (head, f'<ul class="{look}">{"".join(lines)}</ul>')
        for head, lines in (("Clearly in the picture", sure), ("Less sure", less))
        if lines
    ]


def _plain(thing: Thing, beside: str) -> str:
    """The line of `thing`, with `beside` under it, in a picture none of whose things has a
    number."""
    how = f" <span>{escape(thing.how)}</span>" if thing.how else ""
    return f'<li dir="auto"><b>{escape(thing.name)}</b>{how}{beside}</li>'
