"""What is known of each control in each compared model of a product's field (product-development
DEC-014 points 1 to 4; DEC-020 point 1; DEC-021), worked out from the field places, the list of
models and the records of pictures each time it is read, and stored nowhere. A *control* here is
any used thing in use that has pieces, or that is no piece of another, a called order as much as a
lever.

For each compared model it gives what stands there of the control and of each of its pieces, as
`thing_at_level` tells it: what is said of the model itself, under it what is said of others and
whose that is, the marks, and what is not written yet, part by part; the pictures likewise; how many
of the control's rows are known; and what is missing. A statement its place's fact review goes
against stands where it is said, and makes no row known: what only such a one says is missing, as
*contested* (DEC-017 point 5).
Beside that stands what is of no compared model: what no source names a model for, what nobody was
asked about, and what is of models not compared. A mark holds for the models it names alone, and
comes across no tie, so a gap is never hidden by another model's."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Generic, TypeVar

from _lib.common.levels import At
from _lib.common.model import Holdings
from _lib.real_use.models import field_models, thing_at_level, written_since
from _lib.real_use.models.field_models import FieldModels, Mention, Model, Of
from _lib.real_use.models.thing_at_level import CONTESTED, PARTS, PartAt, ThingAt
from _lib.real_use.models.written_since import WrittenSince
from _lib.real_use.places import field_place_pieces, field_place_sureness, field_places
from _lib.real_use.places.field_place_sureness import Sureness
from _lib.real_use.places.field_places import FieldPlace, Marked, Part, Shown, Statement, UsedThing

T = TypeVar("T")

#: The parts of a control that has no pieces that each count as a row: all but what it was for.
ROWS = tuple(key for key in field_places.THING_PARTS if key != field_places.PURPOSE)

#: Why a whole piece is missing, whatever the model.
SET_ASIDE = "set aside"
NOT_HELD = "not held"


@dataclass(frozen=True)
class NotCompared(Generic[T]):
    """What is of models not compared alone, and each compared model it is shown at too."""

    what: T
    shown_at: tuple[Model, ...]


@dataclass(frozen=True)
class Spread(Generic[T]):
    """What a part holds, or the pictures of a used thing: at each compared model, by its id; and
    what is of none of them, since its source names no model, nobody was asked, or its models are
    not compared, those set aside with nothing in their place among them."""

    at: Mapping[str, At[T]]
    not_said: tuple[T, ...]
    not_asked: tuple[T, ...]
    not_compared: tuple[NotCompared[T], ...]


@dataclass(frozen=True)
class PartCompared:
    """One part of a used thing across the compared models, by their ids; what is said in it of none
    of them; and each mark that names none of them."""

    part: Part[Statement]
    at: Mapping[str, PartAt]
    said: Spread[Statement]
    marks_not_compared: tuple[Marked, ...]


@dataclass(frozen=True)
class ThingCompared:
    """A used thing across the compared models, with its place and how sure all that its product's
    places say is, what stands at each of them, by its id, its parts by their keys, that a model had
    none the first, and the pictures that show it."""

    thing: UsedThing
    place: FieldPlace
    sureness: Sureness
    at: Mapping[str, ThingAt]
    parts: Mapping[str, PartCompared]
    pictures: Spread[Shown]

    @property
    def is_set_aside(self) -> bool:
        """Whether it, or its place, is set aside."""
        return self.thing.set_aside is not None or self.place.set_aside is not None

    def parts_at(self, model_id: str, keys: Iterable[str]) -> tuple[PartAt, ...]:
        return tuple(self.at[model_id].parts[key] for key in keys)


@dataclass(frozen=True)
class Piece:
    """A piece as its control names it; what is known of it, None where the product holds no such
    used thing; and what is known of all that is `beneath` it, where it has pieces of its own."""

    named: Mention
    found: ThingCompared | None
    beneath: tuple[ThingCompared, ...]

    @property
    def gone(self) -> str | None:
        """Why nothing of it counts, or None where it stands. One set aside stays named until its
        control is written anew, and what it said was found wrong or double."""
        if self.found is None:
            return NOT_HELD
        return SET_ASIDE if self.found.is_set_aside else None


@dataclass(frozen=True)
class Counted:
    """How much of a control is known of a model: how many of its rows hold a statement of the
    model's own, how many there are; and, of the others, how many hold what is said of a more
    general model, and how many only what is said of a device built into it, none of it contested.
    What was seen in one that is one of it is not counted."""

    known: int
    rows: int
    in_general: int
    from_device: int

    def __str__(self) -> str:
        beside = [
            *([f"{self.in_general} in general"] if self.in_general else []),
            *([f"{self.from_device} from a device built in"] if self.from_device else []),
        ]
        return ", ".join([f"{self.known} of {self.rows}", *beside])


@dataclass(frozen=True)
class Missing:
    """What is still missing of a model: a part of the control, or of the piece named, or the whole
    piece, where `part` is None; how prose says why; and whether something that is not contested is
    said there of a more general model, or of a device built in. What was seen in one that is one of
    it fills nothing."""

    piece: Mention | None
    part: str | None
    why: str
    through: bool

    @property
    def is_gap(self) -> bool:
        """Whether nothing stands in its place: what a related model says fills a part nothing is
        written in, and settles nothing where what is said of the model itself is contested."""
        return not self.through or self.why == CONTESTED


@dataclass(frozen=True)
class Control:
    """A used thing that has pieces, or is no piece of another, with its pieces, in the order they
    worked, and what its explanation of how they worked together draws on that was written anew
    since; what it is a piece of itself; and how many controls it stands beneath, where it follows
    the one it was first reached from."""

    whole: ThingCompared
    pieces: tuple[Piece, ...]
    written_since: tuple[WrittenSince, ...]
    piece_of: tuple[Mention, ...]
    deep: int

    def counted(self, model_id: str) -> Counted:
        """How much is known of the compared model `model_id`. A row that does not apply to it is
        left out, and pictures do not count."""
        rows = self._rows(model_id)
        known = sum(any(part.known for part in row) for row in rows)
        others = [row for row in rows if not any(part.known for part in row)]
        general = [any(part.known_in_general for part in row) for row in others]
        device = [any(part.known_of_a_device for part in row) for row in others]
        from_device = sum(it and not other for it, other in zip(device, general, strict=True))
        return Counted(known, len(rows), sum(general), from_device)

    def missing(self, model_id: str) -> tuple[Missing, ...]:
        """What is still missing of the compared model `model_id`, down to each part of each piece.
        What a thing was for is the same in every model, so it is missing of one only where nothing
        else could be said of the piece, as of a gauge nobody worked. A piece that has pieces of its
        own lacks here only what went wrong with it, since the rest is told where it is a control
        itself. Of what the model had none of, nothing is missing, piece by piece either, but what
        is said of the model itself and contested."""
        whole = self.whole.at[model_id]
        found: list[Missing] = []
        for piece in self.pieces:
            if piece.found is None or piece.gone is not None:
                if not whole.had_none:
                    found.append(Missing(piece.named, None, piece.gone or NOT_HELD, through=False))
                continue
            due = _due(piece.found.at[model_id])
            due = _contested(due) if whole.had_none else due
            found += [_missing(piece.named, each) for each in due if _is_missing(each)]
        return (*found, *(_missing(None, each) for each in _own(whole) if _is_missing(each)))

    def _rows(self, model_id: str) -> list[tuple[PartAt, ...]]:
        """Each row that applies to the model, by the parts it is known by: one for each piece, by
        all of its parts and of those of all beneath it, or by none where it is gone; and one for
        each part of the control itself. Where the model had no such thing, one says so, and no
        other counts but those something is known of."""
        whole = self.whole.at[model_id]
        rows = [
            tuple(
                part
                for each in (piece.found, *piece.beneath)
                for part in each.parts_at(model_id, PARTS)
            )
            if piece.found is not None and piece.gone is None
            else ()
            for piece in self.pieces
        ]
        rows += [(whole.parts[key],) for key in _own_rows(whole.thing)]
        rows = [row for row in rows if not row or any(part.applies for part in row)]
        if not whole.had_none:
            return rows
        known = [row for row in rows if any(part.known for part in row)]
        return [(whole.parts[field_places.HAD_NONE],), *known]


@dataclass(frozen=True)
class Comparison:
    """What is known of each control of a product, in the order of its places, each followed by its
    pieces that are controls themselves, in each model its person chose to compare."""

    models: FieldModels
    controls: tuple[Control, ...]

    def counted(self, model_id: str) -> Counted:
        """How much is known of the compared model `model_id`, over all the controls."""
        each = [control.counted(model_id) for control in self.controls]
        return Counted(
            known=sum(one.known for one in each),
            rows=sum(one.rows for one in each),
            in_general=sum(one.in_general for one in each),
            from_device=sum(one.from_device for one in each),
        )


def of_product(root: Path, held: Holdings, product: str) -> Comparison:
    """The comparison of the controls of `product`; with no control in it where the product has no
    models, since nothing is asked of them there."""
    models = field_models.of_product(root, held, product)
    sureness = field_place_sureness.of_product(root, held, product)
    return of(held, models, field_places.of_product(root, held, product), sureness)


def of(
    held: Holdings, models: FieldModels, places: Sequence[FieldPlace], sureness: Sureness
) -> Comparison:
    """The comparison of the controls of `places`, all the field places of a product, whose field's
    models are `models`, and all they say is as sure as `sureness` tells."""
    if not models.in_use:
        return Comparison(models, ())
    every = {thing.id: (place, thing) for place in places for thing in place.used_things}
    standing = field_place_pieces.standing(places)
    wholes = field_place_pieces.wholes(standing)
    compared = {
        thing_id: _thing(held, models, place, thing, sureness)
        for thing_id, (place, thing) in every.items()
    }

    def piece(named: Mention) -> Piece:
        found = standing.get(named.id)
        beneath = field_place_pieces.beneath(found, standing) if found is not None else ()
        return Piece(named, compared.get(named.id), tuple(compared[each.id] for each in beneath))

    controls = [
        Control(
            whole=compared[thing.id],
            pieces=tuple(piece(each) for each in thing.pieces),
            written_since=written_since.of(thing, field_place_pieces.beneath(thing, standing)),
            piece_of=tuple(Mention(each.id, each.name) for each in wholes.get(thing.id, ())),
            deep=deep,
        )
        for thing, deep in field_place_pieces.from_the_top(standing)
    ]
    return Comparison(models, tuple(controls))


def _thing(
    held: Holdings, models: FieldModels, place: FieldPlace, thing: UsedThing, sureness: Sureness
) -> ThingCompared:
    at = {
        each.id: thing_at_level.of(held, models, sureness, place, thing, each)
        for each in models.compared
    }
    shown = [(each, thing_at_level.shows(held, models, each)) for each in thing.pictures.holds]
    return ThingCompared(
        thing=thing,
        place=place,
        sureness=sureness,
        at=at,
        parts={part.key: _part(models, part, at) for part in thing.all_said},
        pictures=_spread(models, shown, {each: there.pictures for each, there in at.items()}),
    )


def _part(
    models: FieldModels, part: Part[Statement], things_at: Mapping[str, ThingAt]
) -> PartCompared:
    at = {each: there.parts[part.key] for each, there in things_at.items()}
    said = _spread(
        models,
        [(each, each.of) for each in part.holds],
        {each: there.said for each, there in at.items()},
    )
    not_compared = [each for each in part.marked if at.keys().isdisjoint(models.read(each.of))]
    return PartCompared(part, at, said, tuple(not_compared))


def _spread(
    models: FieldModels, entries: Iterable[tuple[T, Of | None]], at: Mapping[str, At[T]]
) -> Spread[T]:
    """What stands `at` each compared model, by its id, and each of `entries`, with the models it is
    of, that is of none of them."""
    not_said: list[T] = []
    not_asked: list[T] = []
    not_compared: list[NotCompared[T]] = []
    for what, of_models in entries:
        if of_models is None or not of_models.models:
            asked = of_models is not None and of_models.asked
            (not_said if asked else not_asked).append(what)
            continue
        read = models.read(of_models)
        if at.keys().isdisjoint(read):
            shown_at = [
                each
                for each in models.compared
                if not models.shown_at[each.id].keys().isdisjoint(read)
            ]
            not_compared.append(NotCompared(what, tuple(shown_at)))
    return Spread(at, tuple(not_said), tuple(not_asked), tuple(not_compared))


def _own_rows(thing: UsedThing) -> tuple[str, ...]:
    """The parts of a thing itself that each count as a row."""
    return (field_places.WENT_WRONG,) if thing.pieces else ROWS


def _own(at: ThingAt) -> tuple[PartAt, ...]:
    """The parts of a control that are missing where nothing is said in them of the model `at`
    which it stands; only what is contested where the model had none."""
    return _unless_had_none(at, [at.parts[key] for key in _own_rows(at.thing)])


def _due(at: ThingAt) -> tuple[PartAt, ...]:
    """The same of a piece."""
    if at.thing.pieces:
        return _own(at)
    purpose, *rest = (at.parts[key] for key in field_places.THING_PARTS)
    return _unless_had_none(at, rest if any(each.applies for each in rest) else [purpose])


def _unless_had_none(at: ThingAt, parts: Sequence[PartAt]) -> tuple[PartAt, ...]:
    due = (at.parts[field_places.HAD_NONE], *parts)
    return _contested(due) if at.had_none else due


def _contested(parts: Iterable[PartAt]) -> tuple[PartAt, ...]:
    return tuple(each for each in parts if each.missing == CONTESTED)


def _is_missing(part: PartAt) -> bool:
    return part.missing is not None and part.applies


def _missing(piece: Mention | None, part: PartAt) -> Missing:
    through = part.known_in_general or part.known_of_a_device
    return Missing(piece, part.key, part.missing or "", through)
