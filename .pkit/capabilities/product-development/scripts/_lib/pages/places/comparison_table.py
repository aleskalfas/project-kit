"""The table on top of the page of a product's field places (DEC-014 point 4): a line for each
used thing that has pieces or is no piece of another, those that are pieces set in under the
first they are a piece of, a column for each compared model, and in each
cell how much is known, in words and with a colour. Each cell and each control's name leads to the
control, and each model's name to the model."""

from __future__ import annotations

from collections.abc import Sequence

from _lib.pages.base import page_base
from _lib.pages.base.page_text import line, text
from _lib.pages.places import comparison_board
from _lib.pages.places.compared_models import Compared
from _lib.real_use.models.field_comparison import Comparison, Control, Counted
from _lib.real_use.places import field_places

_HOW = "Tap a control or a model to open it. Each colour says what is known of the model itself:"

#: What a colour says, by the name it has in the style.
_LEGEND = (
    ("places-known-all", "something is known of each part"),
    ("places-known-some", "of some"),
    ("places-known-none", "of none"),
)


def anchor(control: Control) -> str:
    """The name the section of the control has on the page, whose card at its place has its id."""
    return anchor_of(control.whole.thing.id)


def anchor_of(thing_id: str) -> str:
    """The name the section has where the used thing `thing_id` is compared as a control."""
    return f"compared-{thing_id}"


def of(comparison: Comparison, compared: Sequence[Compared]) -> str:
    heads = "".join(
        f'<th scope="col" class="places-table-edge places-table-model {each.look}">'
        f'<a class="places-table-way" href="#{text(each.id)}" dir="auto">'
        f"{line(each.model.name)}</a></th>"
        for each in compared
    )
    lines = "".join(_line(each, compared) for each in comparison.controls)
    legend = "".join(
        f'<li><span class="places-legend-colour {look}"></span>{said}</li>'
        for look, said in _LEGEND
    )
    return comparison_board.of(
        "known",
        "<h2>What is known, control by control</h2>"
        f'{page_base.note(_HOW)}<ul class="places-legend">{legend}</ul>'
        '<div class="places-scroll" tabindex="0" role="region" '
        'aria-label="What is known, as a table"><table class="places-table"><thead><tr>'
        f'<td class="places-table-edge places-table-line"></td>{heads}</tr></thead>'
        f"<tbody>{lines}</tbody></table></div>",
    )


def _line(control: Control, compared: Sequence[Compared]) -> str:
    where = f'href="#{text(anchor(control))}"'
    cells = "".join(
        f'<td class="places-table-cell {each.look} {_colour(counted)}">'
        f'<a class="places-table-count" {where}>{_said(counted)}</a></td>'
        for each in compared
        for counted in [control.counted(each.id)]
    )
    name = line(control.whole.thing.name)
    return (
        '<tr><th scope="row" class="places-table-edge places-table-line">'
        f'<div class="places-table-deep" style="--places-deep:{control.deep}">'
        f'<a class="places-table-way" {where} dir="auto">{name}</a>{_within(control)}</div></th>'
        f"{cells}</tr>"
    )


def _within(control: Control) -> str:
    """What the control is a piece of, in words, since a line is set in only so far."""
    of = ", ".join(f"<bdi>{line(each.name or each.id)}</bdi>" for each in control.piece_of)
    return f'<p class="places-table-within">In {of}</p>' if of else ""


def _colour(counted: Counted) -> str:
    if not counted.rows:
        return "places-known-no-row"
    if counted.known == counted.rows:
        return "places-known-all"
    return "places-known-some" if counted.known else "places-known-none"


def _said(counted: Counted) -> str:
    """How much is known, what is known of other models on a line of its own."""
    if not counted.rows:
        return line(field_places.MARKS[field_places.DOES_NOT_APPLY])
    known, _, beside = str(counted).partition(", ")
    return f"<b>{known}</b>" + (
        f'<b>,</b> <span class="places-table-tied">{beside}</span>' if beside else ""
    )
