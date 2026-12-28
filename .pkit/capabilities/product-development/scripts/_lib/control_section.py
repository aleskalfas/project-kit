"""One control across the compared models (DEC-014 points 3 and 4): what it was for; how its pieces
worked together; then piece by piece the models beside one another, each with what is said of it,
what is missing and the pictures of that piece; and last what is of no compared model. A control of
no pieces is compared as one."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from _lib import (
    comparison_table,
    field_places,
    known_at_model,
    of_no_compared_model,
    place_pictures,
    statement_markup,
    thing_markup,
)
from _lib.compared_models import Compared, named
from _lib.field_comparison import SET_ASIDE, Control, Piece, ThingCompared
from _lib.page_text import line, text
from _lib.place_pictures import Placed

_PURPOSE = field_places.PURPOSE
_NO_PICTURE = "No picture shows this."
_NONE_OF_IT = "No picture is said to show this in this model."


def of(control: Control, compared: Sequence[Compared], pictures: Mapping[str, Placed]) -> str:
    whole = control.whole
    purpose = whole.thing.parts[_PURPOSE]
    told = statement_markup.held(
        purpose, statement_markup.statements(purpose.holds) if purpose.holds else ""
    )
    pieces = "".join(
        _piece(number, each, control, compared, pictures)
        for number, each in enumerate(control.pieces, 1)
    )
    return (
        f'<section class="board control" id="{text(comparison_table.anchor(control))}">'
        f'<h3 dir="auto">{line(whole.thing.name)}</h3>{_kept_at(whole)}'
        f"{thing_markup.names(whole.thing)}"
        f"<h4>{line(field_places.SAID[_PURPOSE])}</h4>{told}{_together(control)}{pieces}"
        f"{_whole(control, compared, pictures)}"
        f"{of_no_compared_model.told(control, pictures)}</section>"
    )


def _kept_at(thing: ThingCompared) -> str:
    """The way to the card of the thing at its place."""
    return (
        f'<p class="soft">At <a href="#{text(thing.thing.id)}"><bdi>{line(thing.place.name)}</bdi>'
        "</a></p>"
    )


def _together(control: Control) -> str:
    if not control.pieces:
        return ""
    told = thing_markup.together(control.whole.thing, control.written_since)
    return f"<h4>{line(field_places.SAID[field_places.WORKED_TOGETHER])}</h4>{told}"


def _piece(
    number: int,
    piece: Piece,
    control: Control,
    compared: Sequence[Compared],
    pictures: Mapping[str, Placed],
) -> str:
    found = piece.found
    name = line(piece.named.name or piece.named.id)
    head = f'<h4 class="part">{number}. <bdi>{name}</bdi></h4>'
    if found is None or piece.gone is not None:
        why = (
            "It was set aside, and this control still names it. What it said was found wrong or "
            "double, so nothing of it is counted."
            if piece.gone == SET_ASIDE
            else "The product does not hold it, so nothing is known of it."
        )
        return f'<div class="piece">{head}<p class="state warn">{why}</p></div>'
    elsewhere = _kept_at(found) if found.place.id != control.whole.place.id else ""
    return (
        f'<div class="piece">{head}{elsewhere}{thing_markup.names(found.thing)}{_general(found)}'
        f"{_beside(found, control, compared, pictures, field_places.THING_PARTS)}</div>"
    )


def _general(piece: ThingCompared) -> str:
    """What a piece was for, as far as it is said of no compared model. What is of one stands at
    it."""
    purpose = piece.parts[_PURPOSE]
    if purpose.part.missing is not None:
        said = statement_markup.held(purpose.part, "")
    else:
        others = [each.what for each in purpose.said.not_compared]
        of_none = (*purpose.said.not_said, *purpose.said.not_asked, *others)
        said = statement_markup.statements(of_none) if of_none else ""
    what = line(field_places.SAID[_PURPOSE])
    return f"<dl><div><dt>{what}</dt><dd>{said}</dd></div></dl>" if said else ""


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
    return f'<div class="piece"><h4 class="part">{head}</h4>{beside}</div>'


def _beside(
    thing: ThingCompared,
    control: Control,
    compared: Sequence[Compared],
    pictures: Mapping[str, Placed],
    keys: Sequence[str],
) -> str:
    """The models beside one another at `thing`, the control or one of its pieces."""
    shown = thing.thing.pictures
    needs_one = thing is not control.whole or not control.pieces
    none_at_all = needs_one and not shown.holds and shown.mark != field_places.DOES_NOT_APPLY
    cells = "".join(
        f'<div class="cell {each.look}">{named(each)}'
        f"{_cell(thing, control, each, pictures, keys)}</div>"
        for each in compared
    )
    no_picture = f'<p class="soft">{_NO_PICTURE}</p>' if none_at_all else ""
    return f'<div class="cells">{cells}</div>{no_picture}'


def _cell(
    thing: ThingCompared,
    control: Control,
    each: Compared,
    pictures: Mapping[str, Placed],
    keys: Sequence[str],
) -> str:
    """What is known of `thing` in the one model, what is missing, and the pictures of it."""
    parts = thing.parts_at(each.id, keys)
    figures = _figures(thing, each, pictures)
    if not figures and (none := known_at_model.nothing_applies(parts)):
        return none
    at = None if thing is control.whole else thing.thing.id
    missing = [
        one
        for one in control.missing(each.id)
        if (one.piece.id if one.piece is not None else None) == at
    ]
    none = f'<p class="soft">{_NONE_OF_IT}</p>' if thing.thing.pictures.holds else ""
    return (
        f"{known_at_model.said(thing, each.id, keys)}"
        f"{known_at_model.gaps(missing, known_at_model.not_applying(parts))}{figures or none}"
    )


def _figures(thing: ThingCompared, each: Compared, pictures: Mapping[str, Placed]) -> str:
    """The pictures of the model, whole, then those that come across a tie, small, since each stands
    whole at the model it shows, or at the end of the section."""
    at, name = thing.pictures.at[each.id], thing.thing.name
    own = "".join(place_pictures.whole(pictures[one.picture], one, name) for one in at.own)
    return own + known_at_model.smalls(at.through, pictures)
