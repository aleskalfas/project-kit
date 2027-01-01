"""One control across the compared models (DEC-014 points 3 and 4): what it was for; how its pieces
worked together; then piece by piece the models beside one another (`models_beside`); and last what
is of no compared model. A control of no pieces is compared as one."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from _lib.pages.base import page_base
from _lib.pages.base.page_text import line, text
from _lib.pages.blocks import statement_markup
from _lib.pages.places import (
    comparison_board,
    comparison_table,
    known_at_model,
    models_beside,
    of_no_compared_model,
    thing_markup,
)
from _lib.pages.places.compared_models import Compared
from _lib.pages.places.place_pictures import Placed
from _lib.real_use.models.field_comparison import SET_ASIDE, Control, Piece, ThingCompared
from _lib.real_use.models.thing_at_level import PARTS
from _lib.real_use.places import field_places

_PURPOSE = field_places.PURPOSE
_NO_PICTURE = "No picture shows this."


def of(control: Control, compared: Sequence[Compared], pictures: Mapping[str, Placed]) -> str:
    whole = control.whole
    purpose, beside = whole.thing.parts[_PURPOSE], thing_markup.beside(whole)
    said = statement_markup.statements(purpose.holds, _PURPOSE, beside) if purpose.holds else ""
    told = statement_markup.held(purpose, said, beside)
    pieces = "".join(
        _piece(number, each, control, compared, pictures)
        for number, each in enumerate(control.pieces, 1)
    )
    under = f"{_kept_at(whole)}{_piece_of(control)}{thing_markup.names(whole.thing, beside)}"
    return comparison_board.of(
        comparison_table.anchor(control),
        f"{comparison_board.top(whole.thing.name, under)}"
        f"{comparison_board.head(field_places.SAID[_PURPOSE])}{told}{_together(control)}{pieces}"
        f"{_whole(control, compared, pictures)}{of_no_compared_model.told(control, pictures)}",
    )


def _kept_at(thing: ThingCompared) -> str:
    """The way to the card of the thing at its place."""
    return page_base.note(
        f'At <a href="#{text(thing.thing.id)}"><bdi>{line(thing.place.name)}</bdi></a>'
    )


def _piece_of(control: Control) -> str:
    """The ways to the sections of what the control is a piece of itself."""
    ways = [
        page_base.way(f"#{comparison_table.anchor_of(each.id)}", line(each.name or each.id))
        for each in control.piece_of
    ]
    return (
        f"{page_base.note('A piece of')}{page_base.listed(ways, page_base.CLOSE)}" if ways else ""
    )


def _together(control: Control) -> str:
    if not control.pieces:
        return ""
    whole = control.whole
    told = thing_markup.together(whole.thing, control.written_since, thing_markup.beside(whole))
    return f"{comparison_board.head(field_places.SAID[field_places.WORKED_TOGETHER])}{told}"


def _piece(
    number: int,
    piece: Piece,
    control: Control,
    compared: Sequence[Compared],
    pictures: Mapping[str, Placed],
) -> str:
    found = piece.found
    name = line(piece.named.name or piece.named.id)
    head = comparison_board.part(f"{number}. <bdi>{name}</bdi>")
    if found is None or piece.gone is not None:
        why = (
            "It was set aside, and this control still names it. What it said was found wrong or "
            "double, so nothing of it is counted."
            if piece.gone == SET_ASIDE
            else "The product does not hold it, so nothing is known of it."
        )
        return f'<div class="places-piece">{head}{page_base.warning(why)}</div>'
    elsewhere = _kept_at(found) if found.place.id != control.whole.place.id else ""
    own = (
        page_base.way(f"#{comparison_table.anchor_of(found.thing.id)}", "Its own pieces")
        if found.thing.pieces
        else ""
    )
    return (
        f'<div class="places-piece">{head}{elsewhere}{own}'
        f"{thing_markup.names(found.thing, thing_markup.beside(found))}"
        f"{_general(found)}{known_at_model.left_out(found, PARTS)}"
        f"{_beside(found, control, compared, pictures, PARTS)}</div>"
    )


def _general(piece: ThingCompared) -> str:
    """What a piece was for, as far as no source says it of a compared model. What one says of one
    stands at it."""
    purpose, beside = piece.parts[_PURPOSE], thing_markup.beside(piece)
    if purpose.part.missing is not None:
        said = statement_markup.nothing(purpose.part, beside)
    else:
        others = [each.what for each in purpose.said.not_compared]
        of_none = (*purpose.said.not_said, *purpose.said.not_asked, *others)
        said = statement_markup.statements(of_none, _PURPOSE, beside) if of_none else ""
    what = line(field_places.SAID[_PURPOSE])
    return page_base.facts([page_base.fact(what, said)]) if said else ""


def _whole(control: Control, compared: Sequence[Compared], pictures: Mapping[str, Placed]) -> str:
    """The control itself across the models: all it says where it has no pieces, and otherwise what
    went wrong with the whole, and what else is written there."""
    whole = control.whole
    if not control.pieces:
        head, keys = "In each model", [key for key in whole.parts if key != _PURPOSE]
    else:
        head = "The whole of it"
        keys = [
            key
            for key, each in whole.parts.items()
            if key == field_places.WENT_WRONG or (key != _PURPOSE and each.part.written)
        ]
    beside = _beside(whole, control, compared, pictures, keys)
    above = known_at_model.left_out(whole, [key for key in whole.parts if key != _PURPOSE])
    held = f"{above}{beside}"
    return f'<div class="places-piece">{comparison_board.part(head)}{held}</div>'


def _beside(
    thing: ThingCompared,
    control: Control,
    compared: Sequence[Compared],
    pictures: Mapping[str, Placed],
    keys: Sequence[str],
) -> str:
    """The models beside one another at `thing`, the control or one of its pieces, and that no
    picture shows it, where none does."""
    shown = thing.thing.pictures
    needs_one = thing is not control.whole or not control.pieces
    none_at_all = needs_one and not shown.holds and shown.mark != field_places.DOES_NOT_APPLY
    no_picture = page_base.note(_NO_PICTURE) if none_at_all else ""
    return models_beside.of(thing, control, compared, pictures, keys) + no_picture
