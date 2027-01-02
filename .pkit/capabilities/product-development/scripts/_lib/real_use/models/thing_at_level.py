"""What stands of one used thing at one model of a product's field (product-development DEC-014
points 1 and 2; DEC-021 points 1, 2 and 5): part by part, the model's own statements first, and
under them, by its name, what is said of each more general one, through any number of ties, of a
device built into it, and, as an example, of one that is one of it. What the thing was for comes
down by itself from the nearest level that says it; any other general fact is known only in general.
That a model *had none* is a statement like any other: it is told first, and hides nothing.

It is worked out from the files each time, for any model in use, compared or not, and is plain data,
so that whoever tells it, such as `show`, a page or a request, works out nothing."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from typing import TypeVar

from _lib.common import levels
from _lib.common.levels import At, Related, Stands
from _lib.common.model import Holdings
from _lib.pictures import project_pictures
from _lib.real_use.models import field_models, picture_models
from _lib.real_use.models.field_models import FieldModels, Model, Of
from _lib.real_use.places import field_place_sureness, field_places
from _lib.real_use.places.field_place_sureness import Sureness
from _lib.real_use.places.field_places import FieldPlace, Part, Shown, Statement, UsedThing

T = TypeVar("T")

#: The parts of a thing at a model, in the order they are told.
PARTS = (field_places.HAD_NONE, *field_places.THING_PARTS)

#: Why a part is missing though something is said there.
CONTESTED = field_place_sureness.Sure(field_place_sureness.CONTESTED).said


@dataclass(frozen=True)
class PartAt:
    """One part of a used thing at one model: what is `said` there; and, where nothing is said of
    the model itself, the mark it carries for the model, None where it carries none. `unasked` says
    that it reads *not found*, and nobody was asked of which models."""

    key: str
    said: At[Statement]
    mark: str | None
    unasked: bool

    @property
    def known(self) -> bool:
        """Whether it holds a statement of the model's own that is not contested."""
        return self.said.counts(None)

    @property
    def known_in_general(self) -> bool:
        """Whether one that is not contested is said of a more general model, where this one does
        not say its own in its place."""
        return any(
            each.standing in (levels.COMES_DOWN, levels.IN_GENERAL) and not each.contested
            for each in self.said.stands
        )

    @property
    def known_of_a_device(self) -> bool:
        """Whether one that is not contested is said of a device built in."""
        return self.said.counts(levels.DEVICE)

    @property
    def applies(self) -> bool:
        """Whether it is a part of the thing in this model. That it had none is one only where
        something says so, of this model or of another than an example."""
        if self.key == field_places.HAD_NONE:
            return any(each.relation != levels.EXAMPLE for each in self.said.stands)
        return self.mark != field_places.DOES_NOT_APPLY

    @property
    def missing(self) -> str | None:
        """How prose says that nothing counts as said of the model itself, or None where something
        does, or where nothing is missing, as where nobody says that a model had none."""
        if self.known:
            return None
        if self.said.own:
            return CONTESTED
        if self.key == field_places.HAD_NONE:
            return None
        if self.mark is not None:
            return field_places.MARKS[self.mark]
        return field_models.NOT_ASKED if self.unasked else field_places.NOT_WRITTEN


@dataclass(frozen=True)
class ThingAt:
    """What stands of the used thing `thing` of `place` at `model`: its parts by their keys, in the
    order of `PARTS`, and the pictures that show it."""

    thing: UsedThing
    place: FieldPlace
    model: Model
    parts: Mapping[str, PartAt]
    pictures: At[Shown]

    @property
    def had_none(self) -> bool:
        """Whether a statement of the model's own that is not contested says that it had none."""
        return self.parts[field_places.HAD_NONE].known


def of(
    held: Holdings,
    models: FieldModels,
    sureness: Sureness,
    place: FieldPlace,
    thing: UsedThing,
    model: Model,
) -> ThingAt:
    """What stands of `thing`, a used thing of `place`, at `model`, one in use of `models`, where
    what the product's places say is as sure as `sureness` tells."""

    def is_contested(each: Statement) -> bool:
        return sureness.at(place.id, each.at).state == field_place_sureness.CONTESTED

    def part(part: Part[Statement], *, had_none: bool) -> PartAt:
        entries = [(each, each.of) for each in part.holds]
        stands = _stands(models, model, entries, is_contested)
        mark = None if any(not each.whose for each in stands) else _mark(models, part, model)
        gone = had_none or mark == field_places.DOES_NOT_APPLY
        stands = _standing(stands, part.key, gone=gone)
        return PartAt(part.key, levels.told(stands), mark, part.unasked)

    none = part(thing.had_none, had_none=False)
    parts = {key: part(each, had_none=none.known) for key, each in thing.parts.items()}
    pictures = [(each, shows(held, models, each)) for each in thing.pictures.holds]
    return ThingAt(
        thing=thing,
        place=place,
        model=model,
        parts={field_places.HAD_NONE: none, **parts},
        pictures=levels.told(_stands(models, model, pictures, lambda _: False)),
    )


def shows(held: Holdings, models: FieldModels, shown: Shown) -> Of | None:
    """The models the picture `shown` shows, None where no record holds it."""
    picture = project_pictures.recorded(held, shown.picture)
    return picture_models.of(models, picture) if picture is not None else None


def _stands(
    models: FieldModels,
    model: Model,
    entries: Iterable[tuple[T, Of | None]],
    is_contested: Callable[[T], bool],
) -> list[Stands[T]]:
    """Each of `entries`, with the models it is of, that stands at `model`. What a more general one
    says is known in general, until `_standing` says otherwise."""
    others = models.shown_at[model.id]
    found: list[Stands[T]] = []
    for what, of_models in entries:
        read = models.read(of_models)
        whose: tuple[Related, ...] = ()
        if model.id not in read:
            whose = levels.in_order(others[each] for each in read if each in others)
            if not whose:
                continue
        standing = _BY_RELATION[whose[0].relation] if whose else levels.OWN
        found.append(Stands(what, whose, standing, is_contested(what)))
    return found


_BY_RELATION = {
    levels.GENERAL: levels.IN_GENERAL,
    levels.DEVICE: levels.BUILT_IN,
    levels.EXAMPLE: levels.SEEN_IN_ONE,
}


def _standing(stands: list[Stands[T]], key: str, *, gone: bool) -> list[Stands[T]]:
    """`stands`, what is said in the part `key`, each more general fact with how it stands. Where
    the model is `gone` from the part, as one that had none, nobody asks whether it had what is said
    in general. What the thing was for comes down from the nearest that says it, the model itself
    first, by a statement its review does not go against."""
    if not gone and key != field_places.PURPOSE:
        return stands
    holding = [each for each in stands if not each.contested]
    own = any(not each.whose for each in holding)
    general = [each.whose[0].away for each in holding if each.relation == levels.GENERAL]
    nearest = None if gone or own else min(general, default=None)

    def standing(each: Stands[T]) -> Stands[T]:
        if each.relation != levels.GENERAL:
            return each
        comes = not each.contested and each.whose[0].away == nearest
        said = levels.COMES_DOWN if comes else levels.STANDS_ASIDE
        return Stands(each.what, each.whose, said, each.contested)

    return [standing(each) for each in stands]


def _mark(models: FieldModels, part: Part[Statement], model: Model) -> str | None:
    """The mark `part` carries for `model`, by those that name it, or by one that names none and so
    holds for every model. Of two that disagree, the one that leaves the gap open."""
    if part.mark == field_places.DOES_NOT_APPLY:
        return part.mark
    named = {each.mark for each in part.marked if model.id in models.read(each.of)}
    if field_places.NOT_FOUND in named:
        return field_places.NOT_FOUND
    return field_places.DOES_NOT_APPLY if named else None
