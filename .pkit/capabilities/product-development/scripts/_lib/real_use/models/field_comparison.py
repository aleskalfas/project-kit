"""What is known of each control in each compared model of a product's field (product-development
DEC-014 points 1 to 4), worked out from the field places, the list of models and the records of
pictures each time it is read, and stored nowhere. A *control* here is any used thing in use that is
no piece of another, a called order as much as a lever.

For each compared model it gives what is said of the model itself, what comes across one tie and
whose that is, the marks, and what is not written yet, part by part of the control and of each of
its pieces; the pictures likewise; how many of the control's rows are known; and what is missing.
Beside that stands what is of no compared model: what no source names a model for, what nobody was
asked about, and what is of models not compared. A mark holds for the models it names alone, and
comes across no tie, so a gap is never hidden by another model's."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Generic, TypeVar

from _lib.common.model import Holdings
from _lib.pictures import project_pictures
from _lib.real_use.models import field_models, picture_models
from _lib.real_use.models.field_models import FieldModels, Mention, Model, Of, Related
from _lib.real_use.places import field_places
from _lib.real_use.places.field_places import FieldPlace, Marked, Part, Shown, Statement, UsedThing
from _lib.records.shaping import shaping

T = TypeVar("T")

#: The parts of a control that has no pieces that each count as a row: all but what it was for.
ROWS = tuple(key for key in field_places.THING_PARTS if key != field_places.PURPOSE)

#: Why a whole piece is missing, whatever the model.
SET_ASIDE = "set aside"
NOT_HELD = "not held"


@dataclass(frozen=True)
class Through(Generic[T]):
    """What stands at a model across one tie, and whose it is."""

    what: T
    whose: tuple[Related, ...]


@dataclass(frozen=True)
class At(Generic[T]):
    """What stands at one compared model: what is of the model itself, and what comes across a
    tie."""

    own: tuple[T, ...]
    through: tuple[Through[T], ...]


@dataclass(frozen=True)
class NotCompared(Generic[T]):
    """What is of models not compared alone, and each compared model it is shown at too, across a
    tie."""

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
class PartAt:
    """One part of a used thing at one compared model: what is said of it there, and, where nothing
    is said of the model itself, the mark it carries for the model, None where it carries none.
    `unasked` says that it reads *not found*, and nobody was asked of which models."""

    key: str
    said: At[Statement]
    mark: str | None
    unasked: bool

    @property
    def known(self) -> bool:
        """Whether it holds a statement of the model's own."""
        return bool(self.said.own)

    @property
    def applies(self) -> bool:
        return self.mark != field_places.DOES_NOT_APPLY

    @property
    def missing(self) -> str | None:
        """How prose says that nothing is said of the model itself, or None where something is."""
        if self.known:
            return None
        if self.mark is not None:
            return field_places.MARKS[self.mark]
        return field_models.NOT_ASKED if self.unasked else field_places.NOT_WRITTEN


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
    """A used thing across the compared models, with its place, its parts by their keys, and the
    pictures that show it."""

    thing: UsedThing
    place: FieldPlace
    parts: Mapping[str, PartCompared]
    pictures: Spread[Shown]

    @property
    def is_set_aside(self) -> bool:
        """Whether it, or its place, is set aside."""
        return self.thing.set_aside is not None or self.place.set_aside is not None

    def parts_at(self, model_id: str, keys: Iterable[str]) -> tuple[PartAt, ...]:
        return tuple(self.parts[key].at[model_id] for key in keys)


@dataclass(frozen=True)
class Piece:
    """A piece as its control names it, and what is known of it, None where the product holds no
    such used thing."""

    named: Mention
    found: ThingCompared | None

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
    model's own, how many there are, and how many hold only what comes across a tie."""

    known: int
    rows: int
    through: int

    def __str__(self) -> str:
        beside = f", and {self.through} through a tie" if self.through else ""
        return f"{self.known} of {self.rows}{beside}"


@dataclass(frozen=True)
class Missing:
    """What is still missing of a model: a part of the control, or of the piece named, or the whole
    piece, where `part` is None; how prose says why; and whether something comes across a tie."""

    piece: Mention | None
    part: str | None
    why: str
    through: bool


@dataclass(frozen=True)
class WrittenSince:
    """What was written anew since a control's explanation: in the control or in the piece `of`,
    each part by its key."""

    of: Mention
    parts: tuple[str, ...]


@dataclass(frozen=True)
class Control:
    """A used thing that is no piece of another, with its pieces, in the order they worked, and what
    its explanation of how they worked together draws on that was written anew since."""

    whole: ThingCompared
    pieces: tuple[Piece, ...]
    written_since: tuple[WrittenSince, ...]

    def counted(self, model_id: str) -> Counted:
        """How much is known of the compared model `model_id`. A row that does not apply to it is
        left out, and pictures do not count."""
        rows = [row for row in self._rows(model_id) if _applies(row)]
        known = [any(part.known for part in row) for row in rows]
        across = [any(part.said.through for part in row) for row in rows]
        through = sum(there and not own for own, there in zip(known, across, strict=True))
        return Counted(sum(known), len(rows), through)

    def missing(self, model_id: str) -> tuple[Missing, ...]:
        """What is still missing of the compared model `model_id`, down to each part of each piece.
        What a thing was for is the same in every model, so it is missing of one only where nothing
        else could be said of the piece, as of a gauge nobody worked."""
        found: list[Missing] = []
        for piece in self.pieces:
            if piece.found is None or piece.gone is not None:
                found.append(Missing(piece.named, None, piece.gone or NOT_HELD, through=False))
            else:
                purpose, *rest = piece.found.parts_at(model_id, field_places.THING_PARTS)
                parts = rest if any(each.applies for each in rest) else [purpose]
                found += [_missing(piece.named, each) for each in parts if _is_missing(each)]
        own = self.whole.parts_at(model_id, self._own_rows)
        return (*found, *(_missing(None, each) for each in own if _is_missing(each)))

    @property
    def _own_rows(self) -> tuple[str, ...]:
        """The parts of the control itself that each count as a row."""
        return (field_places.WENT_WRONG,) if self.pieces else ROWS

    def _rows(self, model_id: str) -> list[tuple[PartAt, ...]]:
        """Each row, by the parts it is known by: one for each piece, by all of its parts, or by
        none where it is gone, and one for each part of the control itself."""
        pieces = [
            piece.found.parts_at(model_id, field_places.THING_PARTS)
            if piece.found is not None and piece.gone is None
            else ()
            for piece in self.pieces
        ]
        return [*pieces, *((each,) for each in self.whole.parts_at(model_id, self._own_rows))]


@dataclass(frozen=True)
class Comparison:
    """What is known of each control of a product, in the order of its places, in each model its
    person chose to compare."""

    models: FieldModels
    controls: tuple[Control, ...]

    def counted(self, model_id: str) -> Counted:
        """How much is known of the compared model `model_id`, over all the controls."""
        each = [control.counted(model_id) for control in self.controls]
        known, rows = sum(one.known for one in each), sum(one.rows for one in each)
        return Counted(known, rows, sum(one.through for one in each))


def of_product(root: Path, held: Holdings, product: str) -> Comparison:
    """The comparison of the controls of `product`; with no control in it where the product has no
    models, since nothing is asked of them there."""
    models = field_models.of_product(root, held, product)
    return of(held, models, field_places.of_product(root, held, product))


def of(held: Holdings, models: FieldModels, places: Sequence[FieldPlace]) -> Comparison:
    """The comparison of the controls of `places`, all the field places of a product, whose field's
    models are `models`."""
    if not models.in_use:
        return Comparison(models, ())
    in_use = [
        (place, thing) for place in places if place.set_aside is None for thing in place.in_use
    ]
    pieces = {piece.id for _, thing in in_use for piece in thing.pieces}
    every = {thing.id: (place, thing) for place in places for thing in place.used_things}

    def piece(named: Mention) -> Piece:
        found = every.get(named.id)
        return Piece(named, _thing(held, models, *found) if found is not None else None)

    controls = [
        Control(
            whole=_thing(held, models, place, thing),
            pieces=tuple(piece(each) for each in thing.pieces),
            written_since=_written_since(
                thing, [every[each.id][1] for each in thing.pieces if each.id in every]
            ),
        )
        for place, thing in in_use
        if thing.id not in pieces
    ]
    return Comparison(models, tuple(controls))


def _thing(
    held: Holdings, models: FieldModels, place: FieldPlace, thing: UsedThing
) -> ThingCompared:
    pictures = [(shown, _shows(held, models, shown)) for shown in thing.pictures.holds]
    return ThingCompared(
        thing=thing,
        place=place,
        parts={key: _part(models, part) for key, part in thing.parts.items()},
        pictures=_spread(models, pictures),
    )


def _shows(held: Holdings, models: FieldModels, shown: Shown) -> Of | None:
    """The models the picture `shown` shows, None where no record holds it."""
    picture = project_pictures.recorded(held, shown.picture)
    return picture_models.of(models, picture) if picture is not None else None


def _part(models: FieldModels, part: Part[Statement]) -> PartCompared:
    said = _spread(models, [(each, each.of) for each in part.holds])
    marks: dict[str, set[str]] = {each.id: set() for each in models.compared}
    not_compared: list[Marked] = []
    for marked in part.marked:
        named = _read(models, marked.of).keys() & marks.keys()
        for model_id in named:
            marks[model_id].add(marked.mark)
        if not named:
            not_compared.append(marked)
    at = {
        model_id: PartAt(
            key=part.key,
            said=there,
            mark=None if there.own else _mark(part, marks[model_id]),
            unasked=part.unasked,
        )
        for model_id, there in said.at.items()
    }
    return PartCompared(part, at, said, tuple(not_compared))


def _mark(part: Part[Statement], named: set[str]) -> str | None:
    """The mark `part` carries for a model, by those that name it, `named`, or by one that names
    none and so holds for every model. Of two that disagree, the one that leaves the gap open."""
    if part.mark == field_places.DOES_NOT_APPLY:
        return part.mark
    if field_places.NOT_FOUND in named:
        return field_places.NOT_FOUND
    return field_places.DOES_NOT_APPLY if named else None


def _spread(models: FieldModels, entries: Iterable[tuple[T, Of | None]]) -> Spread[T]:
    """Each of `entries`, with the models it is of, at the compared models it stands at, or among
    those of none of them."""
    own: dict[str, list[T]] = {each.id: [] for each in models.compared}
    through: dict[str, list[Through[T]]] = {each.id: [] for each in models.compared}
    not_said: list[T] = []
    not_asked: list[T] = []
    not_compared: list[NotCompared[T]] = []
    for what, of_models in entries:
        if of_models is None or not of_models.models:
            asked = of_models is not None and of_models.asked
            (not_said if asked else not_asked).append(what)
            continue
        read = _read(models, of_models)
        shown_at: list[Model] = []
        for compared in models.compared:
            others = models.shown_at[compared.id]
            whose = tuple(others[each] for each in read if each in others)
            if compared.id in read:
                own[compared.id].append(what)
            elif whose:
                through[compared.id].append(Through(what, whose))
                shown_at.append(compared)
        if own.keys().isdisjoint(read):
            not_compared.append(NotCompared(what, tuple(shown_at)))
    at = {each: At(tuple(own[each]), tuple(through[each])) for each in own}
    return Spread(at, tuple(not_said), tuple(not_asked), tuple(not_compared))


def _read(models: FieldModels, of_models: Of) -> dict[str, Model]:
    """The models something is of, as they are read, by their ids, once each: one set aside as the
    one that takes its place, and none where nothing does."""
    found = (models.read_as(each.id) for each in of_models.models)
    return {each.id: each for each in found if each is not None}


def _applies(row: Sequence[PartAt]) -> bool:
    return not row or any(part.applies for part in row)


def _is_missing(part: PartAt) -> bool:
    return part.missing is not None and part.applies


def _missing(piece: Mention | None, part: PartAt) -> Missing:
    return Missing(piece, part.key, part.missing or "", through=bool(part.said.through))


def _written_since(whole: UsedThing, pieces: Iterable[UsedThing]) -> tuple[WrittenSince, ...]:
    """What the explanation of how the pieces of `whole` worked together draws on that was written
    anew since it was: a statement at the control or at one of its `pieces`, or which pieces it
    has."""
    if not whole.worked_together or not whole.given:
        return ()
    explained = max(
        index
        for index, yes in enumerate(whole.given)
        if index == 0 or field_places.WORKED_TOGETHER in yes.changed
    )
    drawn_on = (*field_places.THING_PARTS, field_places.PIECES)
    found = [_since(whole, [yes.changed for yes in whole.given[explained + 1 :]], drawn_on)]
    moment = shaping.moment(whole.given[explained].moment)
    for piece in pieces:
        written = tuple(key for key, part in piece.parts.items() if part.holds)
        since = [
            yes.changed or written
            for yes in piece.given
            if moment is not None and (at := shaping.moment(yes.moment)) is not None and at > moment
        ]
        found.append(_since(piece, since, field_places.THING_PARTS))
    return tuple(each for each in found if each.parts)


def _since(
    thing: UsedThing, changed: Iterable[Sequence[str]], drawn_on: Iterable[str]
) -> WrittenSince:
    keys = {key for each in changed for key in each}
    parts = tuple(key for key in drawn_on if key in keys)
    return WrittenSince(Mention(thing.id, thing.name), parts)
