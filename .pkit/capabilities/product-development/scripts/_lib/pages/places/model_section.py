"""One compared model with all that is known of it (DEC-014 point 4): what it is, and its ties; then
control by control and piece by piece what is said of it, with small pictures; and at the end, down
to each part of each piece, what is known only of related models, and what is still missing to build
it."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from itertools import groupby

from _lib.pages.base import page_base
from _lib.pages.base.page_text import line
from _lib.pages.blocks import statement_markup
from _lib.pages.places import comparison_board, comparison_table, known_at_model
from _lib.pages.places.compared_models import Compared
from _lib.pages.places.place_pictures import Placed
from _lib.real_use.models import field_models
from _lib.real_use.models.field_comparison import Comparison, Control, Missing, ThingCompared
from _lib.real_use.models.field_models import FieldModels, Model
from _lib.real_use.models.thing_at_level import PARTS
from _lib.real_use.places import field_places


def of(each: Compared, comparison: Comparison, pictures: Mapping[str, Placed]) -> str:
    model = each.model
    controls = "".join(_control(control, each, pictures) for control in comparison.controls)
    lacks = [(control, control.missing(each.id)) for control in comparison.controls]
    related = _by_control(
        [(control, [one for one in missing if one.through]) for control, missing in lacks], _parts
    )
    missing = _by_control(
        [(control, [one for one in missing if one.is_gap]) for control, missing in lacks],
        known_at_model.gaps,
    )
    known = f"{comparison_board.head('Known only of related models')}{related}" if related else ""
    kind = line(field_models.KINDS.get(model.kind, model.kind))
    none = "<p>Nothing else.</p>" if related else "<p>Nothing.</p>"
    counted = page_base.note(f"{kind}. Known over all controls: {comparison.counted(each.id)}.")
    return comparison_board.of(
        each.id,
        f"{comparison_board.top(model.name, counted, tinted=True)}"
        f"{_ties(comparison.models, model)}{controls}{known}"
        f"{comparison_board.head('Still missing, to build this model')}{missing or none}",
        tint=each.look,
    )


def _ties(models: FieldModels, model: Model) -> str:
    """How it belongs with other models, whichever of the two the tie is kept at, with the
    sources."""
    said = [
        statement_markup.entry(
            f"<p><bdi>{line(one.name)}</bdi> {field_models.SAID_TIES.get(tie.tie, tie.tie)} "
            f"<bdi>{line(other.name)}</bdi>.</p>",
            tie.sources,
        )
        for one, tie, other in models.standing_ties
        if model.id in (one.id, other.id)
    ]
    if not said:
        return ""
    return f"{comparison_board.head('How it belongs with others')}{statement_markup.listed(said)}"


def _control(control: Control, each: Compared, pictures: Mapping[str, Placed]) -> str:
    whole = control.whole
    head = page_base.way(_where(control), line(whole.thing.name), as_held=True)
    known = _known(whole, each, pictures)
    for number, piece in enumerate(control.pieces, 1):
        if piece.found is not None and piece.gone is None:
            said = (
                _by_itself(piece.found)
                if piece.found.thing.pieces
                else _known(piece.found, each, pictures)
            )
            name = line(piece.found.thing.name)
            known += (
                f'<h5 class="places-by-control-piece">{number}. <bdi>{name}</bdi></h5>{said}'
                if said
                else ""
            )
    return (
        f'<div class="places-by-control">{comparison_board.part(head, leads=True)}'
        f"{page_base.note(str(control.counted(each.id)))}"
        f"{known or '<p>Nothing is said of it here.</p>'}</div>"
    )


def _by_itself(piece: ThingCompared) -> str:
    """The way to where a piece that has pieces of its own is told."""
    return page_base.way(
        f"#{comparison_table.anchor_of(piece.thing.id)}", "It has pieces of its own"
    )


def _known(thing: ThingCompared, each: Compared, pictures: Mapping[str, Placed]) -> str:
    """What is said of the model at `thing`, what was left out of those parts, which do not apply to
    it, and the pictures."""
    parts = thing.parts_at(each.id, PARTS)
    smalls = known_at_model.smalls(thing.pictures.at[each.id].stands, pictures)
    if not smalls and (none := known_at_model.nothing_applies(parts)):
        return none
    said = known_at_model.said(thing, each.id, PARTS)
    left_out = known_at_model.left_out(thing, [part.key for part in parts if part.said.stands])
    gaps = known_at_model.gaps((), known_at_model.not_applying(parts))
    return f"{said}{left_out}{gaps}{smalls}"


#: How the parts of one thing that are missing are told.
_Told = Callable[[Iterable[Missing]], str]


def _by_control(lacks: Iterable[tuple[Control, Iterable[Missing]]], told: _Told) -> str:
    """What each control lacks, by control, a line for each piece, then one for the whole; empty
    where none lacks anything."""
    lines = "".join(
        f"<li>{page_base.way(_where(control), line(control.whole.thing.name))}"
        f'<ul class="places-missing-parts">{said}</ul></li>'
        for control, missing in lacks
        for said in [_by_piece(control, missing, told)]
        if said
    )
    return f'<ul class="places-missing">{lines}</ul>' if lines else ""


def _by_piece(control: Control, missing: Iterable[Missing], told: _Told) -> str:
    lines = ""
    for piece, lacks in groupby(missing, key=lambda one: one.piece):
        name = (
            f"<b><bdi>{line(piece.name or piece.id)}</bdi></b>"
            if piece is not None
            else ("<b>The whole of it</b>" if control.pieces else "")
        )
        lines += f"<li>{name}{told(lacks)}</li>"
    return lines


def _parts(related: Iterable[Missing]) -> str:
    """The parts of one thing that are known only of related models. A whole piece never is."""
    said = ", ".join(field_places.SAID[one.part] for one in related if one.part is not None)
    return f'<p class="places-lacks">{line(said)}</p>'


def _where(control: Control) -> str:
    """Where the name of the control leads to: the section that compares it."""
    return f"#{comparison_table.anchor(control)}"
