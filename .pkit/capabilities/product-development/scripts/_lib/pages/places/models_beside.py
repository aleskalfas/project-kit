"""The compared models beside one another at one used thing, a control or a piece of it (DEC-014
point 4): each of which something is known there, with what is said of it, its pictures and, folded
into one line, what is still missing; then, in one line together, those of which nothing is known
yet, which says why once it is opened."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from _lib.common.phrasing import count
from _lib.pages.base import page_base
from _lib.pages.base.page_text import line
from _lib.pages.places import compared_models, known_at_model, place_pictures
from _lib.pages.places.compared_models import Compared, named
from _lib.pages.places.place_pictures import Placed
from _lib.real_use.models.field_comparison import Control, Missing, ThingCompared
from _lib.real_use.places import field_places

_PURPOSE = field_places.PURPOSE
_NONE_OF_IT = "No picture is said to show this in this model."


def of(
    thing: ThingCompared,
    control: Control,
    compared: Sequence[Compared],
    pictures: Mapping[str, Placed],
    keys: Sequence[str],
) -> str:
    """The models at `thing`, which is `control` or one of its pieces, by its parts `keys`."""
    whole_at = _whole_at(thing, compared)
    cells = ""
    unknown: list[Compared] = []
    for each in compared:
        if held := _cell(thing, control, each, pictures, keys, whole_at):
            cells += f'<div class="places-cell {each.look}">{named(each)}{held}</div>'
        else:
            unknown.append(each)
    beside = f'<div class="places-cells">{cells}</div>' if cells else ""
    return beside + _nothing(thing, control, unknown, keys)


def _cell(
    thing: ThingCompared,
    control: Control,
    each: Compared,
    pictures: Mapping[str, Placed],
    keys: Sequence[str],
    whole_at: Mapping[str, str],
) -> str:
    """What is known of `thing` in the one model, that it has no such thing among it, and what is
    missing; empty where nothing is known."""
    parts = thing.parts_at(each.id, keys)
    figures = _figures(thing, each, pictures, whole_at)
    if not figures and (none := known_at_model.nothing_applies(parts)):
        return none
    said = _said(thing, each, keys)
    if not (said or figures):
        return ""
    unseen = bool(thing.thing.pictures.holds) and not figures
    return (
        f"{said}{known_at_model.gaps((), known_at_model.not_applying(parts))}{figures}"
        f"{_still_missing(_missing(thing, control, each), unseen)}"
    )


def _said(thing: ThingCompared, each: Compared, keys: Sequence[str]) -> str:
    """What the parts `keys` say of the model. What the thing was for is left out where the section
    says it above the models already, unless nothing else is known here."""
    beside = [key for key in keys if key != _PURPOSE or not _stands_above(thing, each)]
    return known_at_model.said(thing, each.id, beside) or known_at_model.said(thing, each.id, keys)


def _stands_above(thing: ThingCompared, each: Compared) -> bool:
    """Whether all that is said here of what the thing was for is of models not compared, which
    stands above the models."""
    purpose = thing.parts[_PURPOSE]
    here, above = purpose.at[each.id].said, [one.what for one in purpose.said.not_compared]
    return not here.own and all(one.what in above for one in here.through)


def _missing(thing: ThingCompared, control: Control, each: Compared) -> list[Missing]:
    """What is still missing of the model at `thing`, but what is known of a related model, which
    stands there."""
    at = None if thing is control.whole else thing.thing.id
    return [
        one
        for one in control.missing(each.id)
        if (one.piece.id if one.piece is not None else None) == at and not one.through
    ]


def _still_missing(missing: Sequence[Missing], unseen: bool) -> str:
    """What is missing beside what is known, folded into one line; and that no picture shows the
    thing in the model, where `unseen` says so."""
    none = page_base.note(_NONE_OF_IT) if unseen else ""
    if not missing:
        return none
    many = count(len(missing), "thing", "things")
    return page_base.fold(
        f"Still missing: {many}", f"{known_at_model.gaps(missing)}{none}", quiet=True
    )


def _nothing(
    thing: ThingCompared, control: Control, unknown: Sequence[Compared], keys: Sequence[str]
) -> str:
    """The models of which nothing is known at `thing`, in one line, which opens why for each."""
    if not unknown:
        return ""
    names = compared_models.BETWEEN.join(
        f'<span class="{each.look}"><bdi>{line(each.model.name)}</bdi></span>' for each in unknown
    )
    why = [
        f'<div class="places-why {each.look}">{named(each)}'
        f"{known_at_model.gaps(_missing(thing, control, each), known_at_model.not_applying(parts))}"
        "</div>"
        for each in unknown
        for parts in [thing.parts_at(each.id, keys)]
    ]
    return (
        f'<div class="places-nothing {compared_models.shared(unknown)}">'
        f"{page_base.fold(f'Nothing known yet: {names}', ''.join(why), quiet=True)}</div>"
    )


def _whole_at(thing: ThingCompared, compared: Sequence[Compared]) -> Mapping[str, str]:
    """The model at which each picture that shows no compared model itself stands whole, by the
    picture's id: the first one it is shown at."""
    own = {one.picture for each in compared for one in thing.pictures.at[each.id].own}
    first: dict[str, str] = {}
    for each in compared:
        for one in thing.pictures.at[each.id].through:
            if one.what.picture not in own:
                first.setdefault(one.what.picture, each.id)
    return first


def _figures(
    thing: ThingCompared,
    each: Compared,
    pictures: Mapping[str, Placed],
    whole_at: Mapping[str, str],
) -> str:
    """The pictures at the model: its own, whole; then those of related models, each with whose it
    is, whole where `whole_at` has it stand here, and otherwise small, since it stands whole at
    another model of the same thing."""
    at, name = thing.pictures.at[each.id], thing.thing.name
    here = [one for one in at.through if whole_at.get(one.what.picture) == each.id]
    wholes = [(one, "") for one in at.own]
    wholes += [(one.what, known_at_model.whose(one.whose)) for one in here]
    told = "".join(
        place_pictures.whole(pictures[shown.picture], shown, name, whose) for shown, whose in wholes
    )
    return told + known_at_model.smalls([one for one in at.through if one not in here], pictures)
