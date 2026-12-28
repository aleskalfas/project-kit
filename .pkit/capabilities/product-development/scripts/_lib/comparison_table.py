"""The table on top of the page of a product's field places (DEC-014 point 4): a line for each
control, a column for each compared model, and in each cell how much is known, in words and with a
colour. Each cell and each control's name leads to the control, and each model's name to the
model."""

from __future__ import annotations

from collections.abc import Sequence

from _lib import field_places, page_base
from _lib.compared_models import Compared
from _lib.field_comparison import Comparison, Control, Counted
from _lib.page_text import line, text

_HOW = "Tap a control or a model to open it. Each colour says what is known of the model itself:"

#: What a colour says, by the name it has in the style.
_LEGEND = (
    ("known-all", "something is known of each part"),
    ("known-some", "of some"),
    ("known-none", "of none"),
)


def anchor(control: Control) -> str:
    """The name the section of the control has on the page, whose card at its place has its id."""
    return f"compared-{control.whole.thing.id}"


def of(comparison: Comparison, compared: Sequence[Compared]) -> str:
    heads = "".join(
        f'<th scope="col" class="{each.look}"><a href="#{text(each.id)}" dir="auto">'
        f"{line(each.model.name)}</a></th>"
        for each in compared
    )
    lines = "".join(_line(each, compared) for each in comparison.controls)
    legend = "".join(f'<li><span class="{look}"></span>{said}</li>' for look, said in _LEGEND)
    return (
        '<section class="board" id="known"><h2>What is known, control by control</h2>'
        f'{page_base.note(_HOW)}<ul class="legend">{legend}</ul>'
        '<div class="scroll" tabindex="0" role="region" aria-label="What is known, as a table">'
        f"<table><thead><tr><td></td>{heads}</tr></thead><tbody>{lines}</tbody></table></div>"
        "</section>"
    )


def _line(control: Control, compared: Sequence[Compared]) -> str:
    way = f'<a href="#{text(anchor(control))}"'
    cells = "".join(
        f'<td class="{each.look} {_colour(counted)}">{way}>{_said(counted)}</a></td>'
        for each in compared
        for counted in [control.counted(each.id)]
    )
    name = line(control.whole.thing.name)
    return f'<tr><th scope="row">{way} dir="auto">{name}</a></th>{cells}</tr>'


def _colour(counted: Counted) -> str:
    if not counted.rows:
        return "known-no-row"
    if counted.known == counted.rows:
        return "known-all"
    return "known-some" if counted.known else "known-none"


def _said(counted: Counted) -> str:
    """How much is known, what comes through a tie on a line of its own."""
    if not counted.rows:
        return line(field_places.MARKS[field_places.DOES_NOT_APPLY])
    known, _, beside = str(counted).partition(", ")
    return f"<b>{known}</b>" + (f"<b>,</b> <span>{beside}</span>" if beside else "")
