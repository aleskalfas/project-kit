"""What a sketch request brings of the real things its elements take after, read from the file
beside it that it names (product-development DEC-016 point 2): for each link, the element, by its
number, the thing and the models meant, the person's line, and the lines on the thing they let
through, each a statement of the field, or a question with nothing that answers it; and the
fingerprint of the link as it then stood. A later correction of the field leaves the file as it was.
A sketcher opens it, so it holds no source, no passage and nothing its question did not show. A file
edited by hand to another shape reads as holding nothing there, and the backbone's data validation
says so."""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from typing import Any

from _lib.common import ids
from _lib.common.model import Holdings, Record
from _lib.common.reading import as_list, as_mapping, as_text
from _lib.real_use.models import field_models
from _lib.real_use.places import field_places
from _lib.real_use.takes_after import field_said
from _lib.real_use.takes_after.field_said import Field, Said

#: The keys of the file, of each link it holds and of a line of one. `of` is how prose says which
#: models a link means, or a statement is of, beside their ids.
REQUEST = "request"
TAKES_AFTER = "takes-after"
ELEMENT = "element"
USED_THING = field_said.USED_THING
NAME = "name"
MODELS = field_models.MODELS
OF = "of"
TAKE = "take"
LINK = "link"
LINES = "lines"
PART = "part"
ASKED = "asked"
QUESTION = "question"
NOTHING = "nothing"
GOES_AGAINST = "goes-against"

#: What a question without an answer says: that the product's passages were searched for one, or
#: that nothing is written yet.
NOT_FOUND = "not-found"
NOT_WRITTEN = "not-written-yet"
SAID_NOTHING = {
    NOT_FOUND: "not found in what research kept",
    NOT_WRITTEN: field_places.NOT_WRITTEN,
}


@dataclass(frozen=True)
class Line:
    """A line brought of a thing. A statement has its `part` and what it `said`, of the used thing
    `thing`, the one taken after or a piece of it, the question it answers, `asked`, where the
    person was told of one, and whether they were told that it goes `against` what to take. A
    question that nothing answers has what was `asked`, and that `nothing` does."""

    thing: str
    part: str | None
    said: Said | None
    asked: str | None
    nothing: str | None
    against: bool


@dataclass(frozen=True)
class Brought:
    """What a request brings for one link: where the file holds it, `at`, the element, by its
    number, the used thing and the models meant, by their ids, the fingerprint kept of the link,
    `link`, and the lines."""

    at: str
    element: int
    thing: str
    models: tuple[str, ...]
    link: object
    lines: tuple[Line, ...]


def entries(record: Record) -> list[Mapping[str, Any]]:
    """What the file `record` holds for each link, as it holds it."""
    return [as_mapping(each) for each in as_list(record.data.get(TAKES_AFTER))]


def read(record: Record, field: Field) -> tuple[Brought, ...]:
    """What the file `record` says that its request brings, by what its product keeps of its
    `field`."""
    return tuple(
        _brought(entry, f"/{TAKES_AFTER}/{index}", field)
        for index, entry in enumerate(entries(record))
    )


def of_product(held: Holdings, product: str) -> Iterator[Record]:
    """The file of each sketch request of `product` that brings something."""
    for request_id, record in held.brought.items():
        named = ids.named(request_id)
        if named is not None and named.product == product:
            yield record


def statements(held: Holdings, field: Field) -> dict[tuple[int, str], frozenset[Said]]:
    """The statements the sketch requests of the product of `field` brought for each link, by its
    element's number and its used thing's id."""
    found: dict[tuple[int, str], set[Said]] = {}
    for record in of_product(held, field.product):
        for each in read(record, field):
            said = {
                line.said
                for line in each.lines
                if line.said is not None and line.part != field_said.WORKED_TOGETHER
            }
            found.setdefault((each.element, each.thing), set()).update(said)
    return {link: frozenset(said) for link, said in found.items()}


def _brought(entry: Mapping[str, Any], at: str, field: Field) -> Brought:
    number, thing = entry.get(ELEMENT), as_text(entry.get(USED_THING)) or ""
    return Brought(
        at=at,
        element=number if isinstance(number, int) else 0,
        thing=thing,
        models=tuple(str(each) for each in as_list(entry.get(MODELS))),
        link=entry.get(LINK),
        lines=tuple(_line(as_mapping(each), thing, field) for each in as_list(entry.get(LINES))),
    )


def _line(entry: Mapping[str, Any], thing: str, field: Field) -> Line:
    part = as_text(entry.get(PART))
    return Line(
        thing=as_text(entry.get(USED_THING)) or thing,
        part=part,
        said=field.statement(entry) if part is not None else None,
        asked=as_text(entry.get(ASKED)),
        nothing=as_text(entry.get(NOTHING)),
        against=entry.get(GOES_AGAINST) is True,
    )
