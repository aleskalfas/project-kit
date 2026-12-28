"""What a thing in a picture was for, on the page of a report's pictures (DEC-012 point 6): under
its line, for each used thing it is, the place and the purpose written there, each statement with
how many sources it has, or the mark that stands in its place. It leads nowhere: the passages open
on the page of the product's field places."""

from __future__ import annotations

from collections.abc import Sequence

from _lib import statement_markup
from _lib.field_places import PURPOSE
from _lib.page_text import line
from _lib.things_at_places import AtPlace


def of(name: str, shown: Sequence[AtPlace]) -> str:
    """What the thing the agent named `name` was for, by the used things the picture has `shown`;
    empty where no field place names it."""
    return "".join(_purpose(name, each) for each in shown if each.is_named(name))


def _purpose(name: str, at: AtPlace) -> str:
    part = at.thing.parts[PURPOSE]
    if part.missing is not None:
        said = f'<p class="{statement_markup.look(part)}">{line(part.missing)}</p>'
    else:
        said = "".join(
            f"<li>{statement_markup.words(each)}"
            f'<p class="soft">{statement_markup.counted(each.sources)}</p></li>'
            for each in part.holds
        )
        said = f'<ul class="statements">{said}</ul>{statement_markup.marked(part.marked)}'
    asked = line(at.asks(name))
    return f'<div class="purpose"><p class="soft" dir="auto">{asked}</p>{said}</div>'
