"""What the research model offers a sketch of a real thing (product-development DEC-020 point 5;
DEC-021 points 1 and 4), worked out from the files each time: every statement on the used thing and
its pieces that stands at the models meant, or whose source names none. What is said of a more
general level may be picked, save where the models meant say their own in that part, name a piece of
their own, or had none. What is of a device built in, or was seen in one of them, is never offered,
and neither is what rests on a passage a reading says addresses an AI, as for what an element takes
after (DEC-016 point 2)."""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path

from _lib.common import levels
from _lib.common.model import Holdings
from _lib.common.plain_text import one_line
from _lib.real_use.models import field_level_words, field_models, thing_at_level
from _lib.real_use.models.field_models import Mention, Model, Of
from _lib.real_use.models.thing_at_level import ThingAt
from _lib.real_use.places import field_place_pieces, field_place_sureness, field_places
from _lib.real_use.places.field_places import FieldPlace, Statement, UsedThing
from _lib.real_use.takes_after import field_said, takes_after_offers, takes_after_searched
from _lib.real_use.takes_after.field_said import Field
from _lib.sketches.real_words import real_word
from _lib.sketches.real_words.real_word import Line, Offers

#: How a level's name ends where the name does not say it is one.
_IN_GENERAL = "in general"

#: The parts whose lack is told, in the order of a thing's parts.
_TOLD_MISSING = (field_places.PURPOSE, field_places.HOW_WORKED, *field_places.NAMING_PARTS)

#: How a line of a more general level stands for the models meant, by how it does at one of them.
#: Where it stands aside at any, it does for all.
_STANDS = {
    levels.STANDS_ASIDE: real_word.ASIDE,
    levels.COMES_DOWN: real_word.COMES_DOWN,
    levels.IN_GENERAL: real_word.IN_GENERAL,
}
_GENERAL = tuple(_STANDS)

#: Why a line of a more general level may not be brought.
_SAYS_ITS_OWN = "the models meant say their own there"
_HAD_NONE = "the models meant had none"
_A_PIECE_OF_ITS_OWN = "the models meant have a piece of their own"
_ASIDE = "a nearer level says its own in its place"

#: Why a part is missing though something is said there.
_NOTHING_COUNTS = "what is said there is contested, or of another model"


@dataclass(frozen=True)
class Research:
    """The research model of a product, as its files now stand: its `field`, and the passages, each
    by its slug, that a reading says address an AI."""

    held: Holdings
    field: Field
    addressing: frozenset[str]

    def of(self, thing_id: str, meant: Of | None) -> Offers:
        """What it offers of the used thing `thing_id`, for the models `meant`. Nothing of one it
        does not hold, or one set aside."""
        mention = self.field.mention(thing_id)
        found = self.field.things.get(thing_id)
        if found is None or self.field.set_aside(thing_id) is not None:
            return Offers(mention, ())
        models = [
            read
            for each in (meant.models if meant is not None else ())
            if (read := self.field.models.read_as(each.id)) is not None
        ]
        every = (found, *self.field.pieces(thing_id))
        looked = _Looked(self, mention, every, models)
        lines = list({each.name: each for each in looked.lines()}.values())
        held_back = [each for each in lines if not self.addressing.isdisjoint(each.said.sources)]
        may = [each for each in lines if each not in held_back]
        why = {each.name: looked.barred(each) for each in may}
        offered = tuple(each for each in may if why[each.name] is None)
        return Offers(
            thing=mention,
            lines=offered,
            barred=tuple((each, said) for each in may if (said := why[each.name]) is not None),
            held_back=tuple(each.name for each in held_back),
            missing=dict(looked.missing(offered)),
        )


def of_product(root: Path, held: Holdings, product: str) -> Research:
    """The research model of `product`."""
    searched = takes_after_searched.of_product(root, held.location, product)
    return Research(held, field_said.of_product(root, held, product), searched.addressing)


class _Looked:
    """A used thing and its pieces, `every`, the thing first, looked at from each of the `models`
    meant; from none where the product has no models, or nobody can say which is meant."""

    def __init__(
        self,
        research: Research,
        mention: Mention,
        every: Sequence[tuple[FieldPlace, UsedThing]],
        models: Sequence[Model],
    ) -> None:
        self._research, self._field = research, research.field
        self._thing, self._every, self._models = mention, every, models
        self._at = {
            thing.id: [self._seen(place, thing, model) for model in models]
            for place, thing in every
        }

    def _seen(self, place: FieldPlace, thing: UsedThing, model: Model) -> ThingAt:
        field = self._field
        return thing_at_level.of(
            self._research.held, field.models, field.sureness, place, thing, model
        )

    # --- the lines ------------------------------------------------------------------------------

    def lines(self) -> Iterator[Line]:
        """Each line, by the order of the parts, the models' own first in each."""
        for place, thing in self._every:
            for key in thing_at_level.PARTS:
                part = thing.had_none if key == field_places.HAD_NONE else thing.parts[key]
                found = [self._line(place, thing, key, each) for each in part.holds]
                yield from sorted(filter(None, found), key=_own_first)
            if not self._models:
                yield from self._steps(place, thing)

    def _line(
        self, place: FieldPlace, thing: UsedThing, part: str, statement: Statement
    ) -> Line | None:
        """The `statement` as a line, None where it is of no level that is offered."""
        stands = self._stands(thing, part, statement)
        if stands is None:
            return None
        said = field_said.shown(self._field.said(place, statement))
        mention = Mention(thing.id, thing.name)
        how, whose, level, known = stands
        on = (
            each.id
            for each in statement.used_things
            if self._field.sureness.named(place.id, statement.at, each.id).sure.state
            != field_place_sureness.CONTESTED
        )
        return Line(
            name=takes_after_offers.name_of(mention, part, said),
            thing=mention,
            piece=thing.id != self._thing.id,
            part=part,
            said=said,
            stands=how,
            whose=whose,
            level=level,
            known=known,
            on=frozenset(on),
        )

    def _stands(
        self, thing: UsedThing, part: str, statement: Statement
    ) -> tuple[str, str | None, str, str] | None:
        """How the `statement` stands for the models meant, whose it is in words, its more general
        level and what that leaves open."""
        named = self._field.models.read(statement.of)
        if not self._field.models.in_use:
            return real_word.OWN, None, "", ""
        if not named:
            if statement.of is not None and statement.of.models:
                return None  # Each model it is of is set aside, and nothing takes its place.
            return real_word.UNSAID, field_models.SAID_NONE if self._models else None, "", ""
        if not self._models:
            return real_word.ANOTHER, _listed(named.values()), "", ""
        if own := [each for each in self._models if each.id in named]:
            every = len(own) == len(self._models)
            return real_word.OWN, None if every else _listed(own), "", ""
        seen = [
            each
            for at in self._at[thing.id]
            for each in at.parts[part].said.stands
            if each.what.at == statement.at and each.relation == levels.GENERAL
        ]
        if not seen:
            return None
        general = min(seen, key=lambda each: _GENERAL.index(each.standing))
        level = one_line(general.whose[0].name)
        limited = statement.holds_for is not None
        known = field_level_words.whose(general, lambda one: one_line(one.name), limited=limited)
        return _STANDS[general.standing], _in_general(level), level, known

    def _steps(self, place: FieldPlace, thing: UsedThing) -> Iterator[Line]:
        """How the pieces of `thing` worked together, which names no model, and so comes only where
        none is meant (DEC-016 point 2)."""
        mention = Mention(thing.id, thing.name)
        for said in map(field_said.shown, self._field.steps(place, thing)):
            yield Line(
                name=takes_after_offers.name_of(mention, field_said.WORKED_TOGETHER, said),
                thing=mention,
                piece=thing.id != self._thing.id,
                part=field_said.WORKED_TOGETHER,
                said=said,
                stands=real_word.OWN,
            )

    # --- what may not be brought, and what is missing -------------------------------------------

    def barred(self, line: Line) -> str | None:
        """Why the `line`, of a more general level, may not be brought; None where it may."""
        if line.stands not in (real_word.IN_GENERAL, real_word.ASIDE):
            return None
        around = [one for one in self._every if self._holds(one[1], line.thing.id)]
        if any(at.had_none for _, one in around for at in self._at[one.id]):
            return _HAD_NONE
        here = self._at[line.thing.id]
        if any(at.parts[line.part].known for at in here):
            return _SAYS_ITS_OWN
        if line.stands == real_word.ASIDE:
            return _ASIDE
        others = (one for _, one in self._every if one.id not in (self._thing.id, line.thing.id))
        return _A_PIECE_OF_ITS_OWN if any(map(self._says_its_own, others)) else None

    def _holds(self, whole: UsedThing, thing_id: str) -> bool:
        """Whether `whole` is the used thing `thing_id`, or has it as a piece at any depth."""
        things = {one.id: one for _, one in self._every}
        beneath = (each.id for each in field_place_pieces.beneath(whole, things))
        return whole.id == thing_id or thing_id in beneath

    def _says_its_own(self, thing: UsedThing) -> bool:
        return any(
            part.known
            for at in self._at[thing.id]
            for key, part in at.parts.items()
            if key != field_places.HAD_NONE
        )

    def missing(self, offered: Iterable[Line]) -> Iterator[tuple[str, str]]:
        """Each part of the thing itself with nothing that counts among what is `offered`, with why.
        Of a thing with pieces, only those nobody says at a piece instead (DEC-014 point 3)."""
        counts = {
            each.part
            for each in offered
            if not each.piece
            and not each.contested
            and each.stands not in (real_word.IN_GENERAL, real_word.ANOTHER)
        }
        _, thing = self._every[0]
        if field_places.HAD_NONE in counts:
            return
        for key in _TOLD_MISSING:
            if key in counts or (thing.pieces and key not in field_places.WHOLE_PARTS):
                continue
            seen = [at.parts[key] for at in self._at[thing.id]]
            part = thing.parts[key]
            if part.mark == field_places.DOES_NOT_APPLY or any(not each.applies for each in seen):
                continue
            why = next((each.missing for each in seen if each.missing), part.missing)
            yield key, why or _NOTHING_COUNTS


def _own_first(line: Line | None) -> int:
    order = (
        real_word.OWN,
        real_word.COMES_DOWN,
        real_word.UNSAID,
        real_word.IN_GENERAL,
        real_word.ASIDE,
        real_word.ANOTHER,
    )
    assert line is not None
    return order.index(line.stands)


def _in_general(level: str) -> str:
    """How words say that they are of the more general `level`."""
    return level if level.casefold().endswith(_IN_GENERAL) else f"{level} {_IN_GENERAL}"


def _listed(models: Iterable[Model]) -> str:
    return " and ".join(one_line(each.name) for each in models)
