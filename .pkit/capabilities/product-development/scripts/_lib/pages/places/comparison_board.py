"""What holds one part of the views of a field's models, the table, a control or a model, in a box,
and the headings in it (DEC-014 point 4). The box is the base's, and stands in a piece of the page's
that carries its name on the page and, for one model's part, the names that show that model alone
(ADR-128 point 5)."""

from __future__ import annotations

from _lib.pages.base import page_base
from _lib.pages.base.page_text import line, text


def of(anchor: str, held: str, tint: str = "") -> str:
    """What is `held` in a box a link to `anchor` leads to, with a model's colour at its side where
    `tint` gives the names of what belongs to it."""
    look = f"places-board places-board-tinted {tint}" if tint else "places-board"
    return f'<section class="{look}" id="{text(anchor)}">{page_base.box(held)}</section>'


def top(name: str, under: str, *, tinted: bool = False) -> str:
    """The `name` of what the box is about, and what stands `under` it."""
    look = "places-board-name places-board-model" if tinted else "places-board-name"
    return (
        f'<header class="places-board-top"><h3 class="{look}" dir="auto">{line(name)}</h3>'
        f"{under}</header>"
    )


def head(what: str) -> str:
    """The heading of `what` is said in the box."""
    return f'<h4 class="places-board-head">{line(what)}</h4>'


def part(named: str, *, leads: bool = False) -> str:
    """The heading of a part `named` by markup, which `leads` somewhere where it holds a link."""
    look = "places-part places-part-leads" if leads else "places-part"
    return f'<h4 class="{look}">{named}</h4>'
