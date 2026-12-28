"""One compared model with all that is known of it (DEC-014 point 4): what it is, and its ties; then
control by control and piece by piece what is said of it, with small pictures; and at the end, down
to each part of each piece, what is known only of related models, and what is still missing to build
it."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator, Mapping
from itertools import groupby

from _lib import (
    comparison_board,
    comparison_table,
    field_models,
    field_places,
    known_at_model,
    page_base,
    statement_markup,
)
from _lib.compared_models import Compared
from _lib.field_comparison import Comparison, Control, Missing, ThingCompared, Through
from _lib.field_models import FieldModels, Model, Tie
from _lib.page_text import line
from _lib.place_pictures import Placed


def of(each: Compared, comparison: Comparison, pictures: Mapping[str, Placed]) -> str:
    model = each.model
    controls = "".join(_control(control, each, pictures) for control in comparison.controls)
    lacks = [(control, control.missing(each.id)) for control in comparison.controls]
    related = _by_control(
        [(control, [one for one in missing if one.through]) for control, missing in lacks], _parts
    )
    missing = _by_control(
        [(control, [one for one in missing if not one.through]) for control, missing in lacks],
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
        for one, tie, other in _every_tie(models)
        if model.id in (one.id, other.id) and one.id != other.id
    ]
    if not said:
        return ""
    return f"{comparison_board.head('How it belongs with others')}{statement_markup.listed(said)}"


def _every_tie(models: FieldModels) -> Iterator[tuple[Model, Tie, Model]]:
    """Each tie that stands, between the models its two ends are read as."""
    for each in models.models:
        for tie in each.ties:
            one, other = models.read_as(each.id), models.read_as(tie.to)
            if tie.set_aside is None and one is not None and other is not None:
                yield one, tie, other


def _control(control: Control, each: Compared, pictures: Mapping[str, Placed]) -> str:
    whole = control.whole
    head = page_base.way(_where(control), line(whole.thing.name), as_held=True)
    known = _known(whole, each, pictures)
    for number, piece in enumerate(control.pieces, 1):
        if piece.found is not None and piece.gone is None:
            said = _known(piece.found, each, pictures)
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


def _known(thing: ThingCompared, each: Compared, pictures: Mapping[str, Placed]) -> str:
    """What is said of the model at `thing`, which parts do not apply to it, and the pictures."""
    parts = thing.parts_at(each.id, field_places.THING_PARTS)
    at = thing.pictures.at[each.id]
    smalls = known_at_model.smalls([*(Through(one, ()) for one in at.own), *at.through], pictures)
    if not smalls and (none := known_at_model.nothing_applies(parts)):
        return none
    said = known_at_model.said(thing, each.id, field_places.THING_PARTS)
    return f"{said}{known_at_model.gaps((), known_at_model.not_applying(parts))}{smalls}"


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
