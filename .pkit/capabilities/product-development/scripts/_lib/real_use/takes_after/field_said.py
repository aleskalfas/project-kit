"""What a product's field says of a used thing and of its pieces, at any depth, in the one shape in
which a link that says what an element takes after keeps it (product-development DEC-016 points 1
and 4). What the field says now and what a link kept are read into that shape alike, so the two
compare statement by statement: by the words, the models, one set aside read as the one that takes
its place, and the limit, never by the sources. What the field says now names the passages it rests
on and says how sure it is (DEC-017 point 5), and a statement a file keeps does neither. A mark is
no statement."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field, replace
from functools import cached_property
from pathlib import Path
from typing import Any

from _lib.common import walks
from _lib.common.model import Holdings
from _lib.common.plain_text import one_line
from _lib.common.reading import as_list, as_mapping, as_text
from _lib.real_use.models import field_models
from _lib.real_use.models.field_models import FieldModels, Mention, Of
from _lib.real_use.persons_yes import SetAside
from _lib.real_use.places import field_place_pieces, field_place_sureness, field_places
from _lib.real_use.places.field_place_kept import LeftOut
from _lib.real_use.places.field_place_sureness import Sure, Sureness
from _lib.real_use.places.field_places import FieldPlace, Statement, UsedThing

#: The key a file names a used thing under, beside its parts.
USED_THING = "used-thing"

#: The parts whose statements are kept, in their order. How the pieces worked together is told step
#: by step, in the guide's words, and says no model.
WORKED_TOGETHER = field_places.WORKED_TOGETHER
PARTS = (*field_places.THING_PARTS, WORKED_TOGETHER)


@dataclass(frozen=True)
class Said:
    """A statement as it is compared: its words, for which it holds, where it holds only for some,
    and the models it is of, by their ids, one set aside by the one that takes its place; none for
    a statement whose source names none, or of which nobody was asked. Two that agree in these are
    equal. `of` is how prose tells its models; `sources` names the passages it rests on, by their
    slugs, and `sure` is how sure it is, where the field says it now."""

    words: str
    holds_for: str | None
    models: frozenset[str]
    of: Of | None = field(compare=False)
    sources: tuple[str, ...] = field(default=(), compare=False)
    sure: Sure | None = field(default=None, compare=False)

    @property
    def contested(self) -> bool:
        """Whether the field says it now and its review goes against it."""
        return self.sure is not None and self.sure.state == field_place_sureness.CONTESTED


@dataclass(frozen=True)
class OfAThing:
    """What the field says, or said, of one used thing: its statements, by those of `PARTS` that
    hold any."""

    thing: Mention
    parts: Mapping[str, tuple[Said, ...]]


@dataclass(frozen=True)
class Field:
    """What a product keeps of its field: each used thing with its place, by its id, its models, and
    how sure what its places say is."""

    product: str
    places: tuple[FieldPlace, ...]
    things: Mapping[str, tuple[FieldPlace, UsedThing]]
    models: FieldModels
    sureness: Sureness

    def mention(self, thing_id: str) -> Mention:
        """The used thing `thing_id` as a file names it, with its present name."""
        found = self.things.get(thing_id)
        return Mention(thing_id, found[1].name if found is not None else None)

    def set_aside(self, thing_id: str) -> SetAside | None:
        """That the used thing `thing_id`, or its place, is set aside; None where neither is, or the
        product holds no such thing."""
        found = self.things.get(thing_id)
        return (found[1].set_aside or found[0].set_aside) if found is not None else None

    def says(self, thing_id: str) -> tuple[OfAThing, ...]:
        """What the field says now of the used thing `thing_id`, then of each of its pieces and of
        theirs, each that is set aside left out; nothing where the thing itself is set aside, or not
        held."""
        found = self.things.get(thing_id)
        if found is None or self.set_aside(thing_id) is not None:
            return ()
        return tuple(self._of(place, thing) for place, thing in (found, *self.pieces(thing_id)))

    def pieces(self, thing_id: str) -> tuple[tuple[FieldPlace, UsedThing], ...]:
        """The pieces of the used thing `thing_id`, which the product holds, and theirs, at any
        depth, each with its place; none that is set aside."""
        beneath = field_place_pieces.beneath(self.things[thing_id][1], self._standing)
        return tuple(self.things[each.id] for each in beneath)

    def wholes(self, thing_id: str) -> tuple[UsedThing, ...]:
        """What the used thing `thing_id` is a piece of, at any depth, the nearest first; none that
        is set aside."""
        above = walks.ways(
            thing_id, lambda each: [whole.id for whole in self._wholes.get(each, ())]
        )
        return tuple(self._standing[each] for each in above)

    @cached_property
    def _wholes(self) -> Mapping[str, tuple[UsedThing, ...]]:
        return field_place_pieces.wholes(self._standing)

    @cached_property
    def _standing(self) -> Mapping[str, UsedThing]:
        return field_place_pieces.standing(self.places)

    def left_out(self, thing_id: str, part: str) -> tuple[LeftOut, ...]:
        """What the person left out of the `part` of the used thing `thing_id`, though its review
        found that this would mislead, in the guide's words (DEC-017 point 3)."""
        found = self.things.get(thing_id)
        if found is None:
            return ()
        place, thing = found
        return self.sureness.left_out(place.id, thing.number, part)

    def kept(self, value: object) -> tuple[OfAThing, ...]:
        """What the field said, read from the `value` a file keeps, as `as_data` writes it."""
        return tuple(self._kept(as_mapping(each)) for each in as_list(value))

    def read_as(self, models: Iterable[Mention]) -> frozenset[str]:
        """The ids of `models`, one set aside by the one that takes its place, or by its own where
        none does."""
        stands = ((each.id, self.models.read_as(each.id)) for each in models)
        return frozenset(found.id if found is not None else own for own, found in stands)

    def _of(self, place: FieldPlace, thing: UsedThing) -> OfAThing:
        parts = {
            key: tuple(self.said(place, each) for each in field_places.statements_of(part))
            for key, part in thing.parts.items()
        }
        steps = self.steps(place, thing)
        return of_a_thing(Mention(thing.id, thing.name), {**parts, WORKED_TOGETHER: steps})

    def said(self, place: FieldPlace, statement: Statement) -> Said:
        """The `statement` of `place` as the field says it now: with the passages it rests on and
        how sure it is."""
        return replace(
            self._said(statement.words, statement.holds_for, statement.of),
            sources=tuple(one.slug for one in statement.sources),
            sure=self.sureness.at(place.id, statement.at),
        )

    def steps(self, place: FieldPlace, thing: UsedThing) -> tuple[Said, ...]:
        """How the pieces of `thing`, a used thing of `place`, worked together, step by step."""
        return tuple(
            replace(
                self._said(words, None, None),
                sure=self.sureness.at(place.id, f"{thing.at}/{WORKED_TOGETHER}/{index}"),
            )
            for index, words in enumerate(thing.worked_together)
        )

    def _kept(self, entry: Mapping[str, Any]) -> OfAThing:
        parts = {
            key: tuple(self.statement(as_mapping(each)) for each in as_list(entry.get(key)))
            for key in field_places.THING_PARTS
        }
        steps = tuple(
            self._said(str(each), None, None) for each in as_list(entry.get(WORKED_TOGETHER))
        )
        thing = self.mention(as_text(entry.get(USED_THING)) or "")
        return of_a_thing(thing, {**parts, WORKED_TOGETHER: steps})

    def statement(self, entry: Mapping[str, Any]) -> Said:
        """The statement a file keeps as `entry`, as `statement_data` writes it."""
        return self._said(
            as_text(entry.get(field_places.WORDS)) or "",
            as_text(entry.get(field_places.HOLDS_FOR)),
            self.models.of(entry.get(field_models.MODELS)),
        )

    def _said(self, words: str, holds_for: str | None, of: Of | None) -> Said:
        models = self.read_as(of.models if of is not None else ())
        return Said(words, holds_for, models, of)


def of_product(root: Path, held: Holdings, product: str) -> Field:
    """What `product` keeps of its field."""
    places = tuple(field_places.of_product(root, held, product))
    return Field(
        product=product,
        places=places,
        things={thing.id: (place, thing) for place in places for thing in place.used_things},
        models=field_models.of_product(root, held, product),
        sureness=field_place_sureness.of_product(root, held, product),
    )


def of_a_thing(thing: Mention, parts: Mapping[str, tuple[Said, ...]]) -> OfAThing:
    """What is said of `thing`: those of `parts` that hold a statement, in their order."""
    return OfAThing(thing, {part: held for part in PARTS if (held := parts.get(part, ()))})


def shown(said: Said) -> Said:
    """The statement `said` in the words a person is shown, each on one line, with no sign that
    shows as nothing. A sketch request brings it so, and never what they could not see."""
    holds_for = one_line(said.holds_for) if said.holds_for else None
    return replace(said, words=one_line(said.words), holds_for=holds_for)


def as_data(said: Iterable[OfAThing]) -> list[dict[str, Any]]:
    """What the field said, `said`, as a file keeps it."""
    return [
        {
            USED_THING: each.thing.id,
            **{
                part: [
                    one.words if part == WORKED_TOGETHER else statement_data(one) for one in held
                ]
                for part, held in each.parts.items()
            },
        }
        for each in said
    ]


def statement_data(said: Said) -> dict[str, Any]:
    """The statement `said` as a file keeps it."""
    data: dict[str, Any] = {field_places.WORDS: said.words}
    if said.holds_for:
        data[field_places.HOLDS_FOR] = said.holds_for
    if said.of is not None and said.of.asked:
        data[field_models.MODELS] = [each.id for each in said.of.models] or field_models.NOT_SAID
    return data
