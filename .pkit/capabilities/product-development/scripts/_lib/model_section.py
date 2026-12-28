"""One compared model with all that is known of it (DEC-014 point 4): what it is, and its ties; then
control by control and piece by piece what is said of it, with small pictures; and at the end what
is still missing to build it, down to each part of each piece."""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from itertools import groupby

from _lib import (
    comparison_table,
    field_models,
    field_places,
    known_at_model,
    statement_markup,
)
from _lib.compared_models import Compared
from _lib.field_comparison import Comparison, Control, ThingCompared, Through
from _lib.field_models import FieldModels, Model, Tie
from _lib.page_text import line, text
from _lib.place_pictures import Placed


def of(each: Compared, comparison: Comparison, pictures: Mapping[str, Placed]) -> str:
    model = each.model
    controls = "".join(_control(control, each, pictures) for control in comparison.controls)
    lacks = "".join(_lacks(control, each) for control in comparison.controls)
    missing = f'<ul class="missing">{lacks}</ul>' if lacks else "<p>Nothing.</p>"
    return (
        f'<section class="board cell {each.look}" id="{text(each.id)}">'
        f'<h3 dir="auto">{line(model.name)}</h3>'
        f'<p class="soft">{line(field_models.KINDS.get(model.kind, model.kind))}. '
        f"Known over all controls: {comparison.counted(each.id)}.</p>"
        f"{_ties(comparison.models, model)}{controls}"
        f"<h4>Still missing, to build this model</h4>{missing}</section>"
    )


def _ties(models: FieldModels, model: Model) -> str:
    """How it belongs with other models, whichever of the two the tie is kept at, with the
    sources."""
    said = "".join(
        statement_markup.entry(
            f"<p><bdi>{line(one.name)}</bdi> {field_models.SAID_TIES.get(tie.tie, tie.tie)} "
            f"<bdi>{line(other.name)}</bdi>.</p>",
            tie.sources,
        )
        for one, tie, other in _every_tie(models)
        if model.id in (one.id, other.id) and one.id != other.id
    )
    return f'<h4>How it belongs with others</h4><ul class="statements">{said}</ul>' if said else ""


def _every_tie(models: FieldModels) -> Iterator[tuple[Model, Tie, Model]]:
    """Each tie that stands, between the models its two ends are read as."""
    for each in models.models:
        for tie in each.ties:
            one, other = models.read_as(each.id), models.read_as(tie.to)
            if tie.set_aside is None and one is not None and other is not None:
                yield one, tie, other


def _control(control: Control, each: Compared, pictures: Mapping[str, Placed]) -> str:
    whole = control.whole
    known = _known(whole, each, pictures)
    for number, piece in enumerate(control.pieces, 1):
        if piece.found is not None and piece.gone is None:
            said = _known(piece.found, each, pictures)
            name = line(piece.found.thing.name)
            known += f"<h5>{number}. <bdi>{name}</bdi></h5>{said}" if said else ""
    return (
        f'<div class="by-control"><h4 class="part">{_way(control)}</h4>'
        f'<p class="soft">{control.counted(each.id)}</p>'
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


def _lacks(control: Control, each: Compared) -> str:
    """What is still missing of the control, a line for each piece, then one for the whole."""
    missing = control.missing(each.id)
    if not missing:
        return ""
    lines = ""
    for piece, lacks in groupby(missing, key=lambda one: one.piece):
        name = (
            f"<b><bdi>{line(piece.name or piece.id)}</bdi></b>"
            if piece is not None
            else ("<b>The whole of it</b>" if control.pieces else "")
        )
        lines += f"<li>{name}{known_at_model.gaps(lacks)}</li>"
    return f"<li>{_way(control)}<ul>{lines}</ul></li>"


def _way(control: Control) -> str:
    """The name of the control, leading to where it is compared."""
    where = text(comparison_table.anchor(control))
    return f'<a href="#{where}" dir="auto">{line(control.whole.thing.name)}</a>'
