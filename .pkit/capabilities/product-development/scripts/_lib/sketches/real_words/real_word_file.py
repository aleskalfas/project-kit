"""What a sketch request keeps of what it brings of each real thing, and what reads it back
(product-development DEC-007 points 5 and 10): beside the request, in the file that holds what its
elements take after, the lines its sketcher is given in place of the element's own words, and those
the person dropped. Each keeps the statement as the field said it, by which it is told whether that
still stands, and the words the sketch has for it. A file edited by hand to another shape reads as
holding nothing there, and the backbone's data validation says so."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from _lib.common import model
from _lib.common.model import Holdings, Record
from _lib.common.reading import as_list, as_mapping, as_text
from _lib.real_use.places import field_place_lines, field_place_sureness
from _lib.real_use.takes_after import field_said
from _lib.real_use.takes_after import takes_after_brought as brought
from _lib.real_use.takes_after.field_said import Field, Said
from _lib.sketches.real_words.real_word import PARTS, Line, OfElement, Offers

#: The keys of the real elements in the file, and of a line of one beside those of a statement.
REAL = "real"
DROPPED = "dropped"
SAYS = "says"
LEVEL = "level"
KNOWN = "known"
ON = model.USED_THINGS
DISAGREES_WITH = "disagrees-with"
ALSO_CONTESTED = "also-contested"
OTHER_SIDE = "other-side"


@dataclass(frozen=True)
class Kept:
    """A line as the file keeps it: the used thing it is of, with its name where that is another
    than the one shown, a piece of it or the `other_side` of a line; its `part`; the words the
    sketch `says`; its more general `level` and what that leaves open, `known`, both empty where it
    is of none; the used things it said so of, `on`; the words of each statement that a review named
    against it, `disagrees_with`; whether another that says the same was contested; and the `entry`
    itself."""

    thing: str
    piece: str
    part: str
    says: str
    level: str
    known: str
    on: frozenset[str]
    disagrees_with: frozenset[str]
    also_contested: bool
    other_side: bool
    entry: Mapping[str, Any]

    def said(self, field: Field) -> Said:
        """The statement as the field said it then."""
        return field.statement(self.entry)

    @property
    def contested(self) -> bool:
        """Whether its review went against it when it was let through."""
        sure = brought.sure_of(self.entry)
        return sure is not None and sure.state == field_place_sureness.CONTESTED


@dataclass(frozen=True)
class KeptOf:
    """What the file keeps for one real element, by its `number`: where it holds it, `at`, the used
    thing with its name, the models meant, in words, its lines and those the person dropped."""

    at: str
    number: int
    thing: str
    name: str
    models: object
    of: str
    lines: tuple[Kept, ...]
    dropped: tuple[Kept, ...]


def data(of: OfElement) -> dict[str, Any]:
    """What is brought for one real element, as the file keeps it."""
    meant = of.of
    models = [each.id for each in meant.models] if meant is not None else []
    named = "; ".join(map(field_place_lines.called, meant.models)) if meant is not None else ""
    return {
        brought.ELEMENT: of.number,
        brought.USED_THING: of.thing.id,
        brought.NAME: field_place_lines.called(of.thing),
        **({brought.MODELS: models, brought.OF: named} if models else {}),
        brought.LINES: [_line(each, of.offers) for each in of.lines],
        **({DROPPED: [_line(each, of.offers) for each in of.dropped]} if of.dropped else {}),
    }


def _line(line: Line, offers: Offers) -> dict[str, Any]:
    other = {
        brought.USED_THING: line.thing.id,
        brought.NAME: field_place_lines.called(line.thing),
        **({OTHER_SIDE: True} if line.other_side else {}),
    }
    against = list(dict.fromkeys(each.said.words for each in offers.against(line)))
    statement = field_said.statement_data(line.said)
    # One set aside is told by the model that takes its place, as the question told it.
    models = {brought.MODELS: sorted(line.said.models)} if line.said.models else {}
    return {
        brought.PART: line.part,
        **(other if line.of_another else {}),
        **statement,
        **models,
        **({ON: sorted(line.on)} if line.on else {}),
        **({LEVEL: line.level, KNOWN: line.known} if line.level else {}),
        SAYS: line.words,
        **({DISAGREES_WITH: against} if against else {}),
        **({ALSO_CONTESTED: True} if line.also_contested else {}),
        **({brought.SURE: brought.sure_data(line.said.sure)} if line.said.sure else {}),
    }


def read(record: Record) -> tuple[KeptOf, ...]:
    """What the file `record` keeps for each real element of its request."""
    return tuple(
        _of(entry, f"/{REAL}/{index}")
        for index, entry in enumerate(map(as_mapping, as_list(record.data.get(REAL))))
    )


def of_request(held: Holdings, request: Mapping[str, Any] | None) -> dict[int, KeptOf]:
    """What the sketch request `request` brings of each real thing, by the number of the element
    that shows it; nothing for one written before its words came from the research model."""
    record = held.brought.get(str((request or {}).get("id")))
    return {each.number: each for each in read(record)} if record is not None else {}


def _of(entry: Mapping[str, Any], at: str) -> KeptOf:
    number, thing = entry.get(brought.ELEMENT), _text(entry, brought.USED_THING)
    return KeptOf(
        at=at,
        number=number if isinstance(number, int) else 0,
        thing=thing,
        name=_text(entry, brought.NAME),
        models=entry.get(brought.MODELS),
        of=_text(entry, brought.OF),
        lines=_lines(entry.get(brought.LINES), thing),
        dropped=_lines(entry.get(DROPPED), thing),
    )


def _lines(value: object, thing: str) -> tuple[Kept, ...]:
    entries = map(as_mapping, as_list(value))
    return tuple(
        Kept(
            thing=_text(each, brought.USED_THING) or thing,
            piece=_text(each, brought.NAME),
            part=part,
            says=_text(each, SAYS),
            level=_text(each, LEVEL),
            known=_text(each, KNOWN),
            on=frozenset(map(str, as_list(each.get(ON)))),
            disagrees_with=frozenset(map(str, as_list(each.get(DISAGREES_WITH)))),
            also_contested=each.get(ALSO_CONTESTED) is True,
            other_side=each.get(OTHER_SIDE) is True,
            entry=each,
        )
        for each in entries
        if (part := _text(each, brought.PART)) in PARTS
    )


def _text(entry: Mapping[str, Any], key: str) -> str:
    return as_text(entry.get(key)) or ""
