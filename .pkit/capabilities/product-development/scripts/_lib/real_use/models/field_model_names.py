"""What still names a model of a product's field, or a tie of one (product-development DEC-014 point
1), which the person sees before they set it aside: the statements, the marks and the other names at
each field place; the pictures of each report; the ties of other models; and the links that say what
an element takes after (DEC-016 point 1). Setting it aside rewrites none of them."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from _lib.common import ids
from _lib.common.model import Holdings
from _lib.pictures import field_pictures
from _lib.real_use.models import picture_models
from _lib.real_use.models.field_models import FieldModels, Model, Of, Tie
from _lib.real_use.places.field_places import FieldPlace
from _lib.real_use.takes_after import takes_after
from _lib.real_use.takes_after.takes_after import Link
from _lib.research import notes


@dataclass(frozen=True)
class AtPlace:
    """How often a field place names a model: in how many statements, marks and other names."""

    place: FieldPlace
    statements: int
    marks: int
    other_names: int


@dataclass(frozen=True)
class NamedBy:
    """All that names a model: the field places; the codes of the pictures that show it, by their
    report; the ties of other models to it, each with the model that holds it; the models it took
    the place of; and the links, not dropped, that mean it."""

    places: tuple[AtPlace, ...]
    pictures: Mapping[str, tuple[str, ...]]
    ties: tuple[tuple[Model, Tie], ...]
    took_place_of: tuple[Model, ...]
    links: tuple[Link, ...]


def of(
    held: Holdings,
    places: Sequence[FieldPlace],
    links: Sequence[Link],
    models: FieldModels,
    model_id: str,
) -> NamedBy:
    """What names the model `model_id` of `models`, among the `places` and the `links` of its
    product and the pictures `held` keeps."""
    at_places = (_at_place(place, model_id) for place in places)
    return NamedBy(
        places=tuple(
            each for each in at_places if each.statements or each.marks or each.other_names
        ),
        pictures=_pictures(held, model_id),
        ties=tuple(
            (each, tie)
            for each in models.models
            for tie in each.ties
            if tie.to == model_id and tie.set_aside is None and each.id != model_id
        ),
        took_place_of=tuple(
            each
            for each in models.models
            if each.set_aside is not None and each.set_aside.replaced_by == model_id
        ),
        links=tuple(
            each
            for each in takes_after.standing(links)
            if model_id in {named.id for named in each.models}
        ),
    )


def _at_place(place: FieldPlace, model_id: str) -> AtPlace:
    def names(found: Of | None) -> bool:
        return found is not None and model_id in {each.id for each in found.models}

    return AtPlace(
        place=place,
        statements=sum(names(each.of) for each in place.statements),
        marks=sum(names(each.of) for part in place.parts for each in part.marked),
        other_names=sum(
            names(each.of) for thing in place.used_things for each in thing.other_names
        ),
    )


def _pictures(held: Holdings, model_id: str) -> dict[str, tuple[str, ...]]:
    found: dict[str, tuple[str, ...]] = {}
    for report_id, record in sorted(held.pictures.items()):
        codes = tuple(
            read.code
            for picture in notes.picture_entries(record.data)
            if model_id in picture_models.named(picture)
            and (read := ids.read_picture(picture.get(field_pictures.ID))) is not None
        )
        if codes:
            found[report_id] = codes
    return found
