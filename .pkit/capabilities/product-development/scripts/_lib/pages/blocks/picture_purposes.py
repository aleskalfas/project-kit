"""What a thing in a picture was for, on its card (DEC-012 point 6): under
its line, for each used thing it is, the place and the purpose written there, each statement with
how many sources it has, or the mark that stands in its place. It leads nowhere: the passages open
on the page of the product's field places. Its look is `picture_purposes.css`."""

from __future__ import annotations

from collections.abc import Sequence

from _lib.pages.base import page_base
from _lib.pages.base.page_text import line
from _lib.pages.blocks import statement_markup
from _lib.real_use.places.field_places import PURPOSE
from _lib.real_use.places.things_at_places import AtPlace


def of(name: str, shown: Sequence[AtPlace]) -> str:
    """What the thing the agent named `name` was for, by the used things the picture has `shown`;
    empty where no field place names it."""
    purposes = "".join(_purpose(name, each) for each in shown if each.is_named(name))
    return f'<div class="picture-purposes">{purposes}</div>' if purposes else ""


def _purpose(name: str, at: AtPlace) -> str:
    part = at.thing.parts[PURPOSE]
    told = statement_markup.listed(map(statement_markup.counted_entry, part.holds))
    said = statement_markup.held(part, told if part.holds else "")
    return f'<div class="picture-purposes-one">{page_base.note(line(at.asks(name)))}{said}</div>'
