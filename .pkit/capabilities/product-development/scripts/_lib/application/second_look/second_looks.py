"""Which field pictures may be looked at once more (product-development DEC-013 point 3). A picture
has one second look at most, for a description that says where its things are, and only while no
record rests on the description it has. The command that looks and the one that takes a new
description in both ask here, since a picture may change between the two, and so do what tells of
one that waits and what says on a page why a picture has no numbers. What stands against a look is
one decision, `against`. A command says it by `why_not`, with ids, and a page in words of its own
(`picture_unnumbered`)."""

from __future__ import annotations

from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass
from typing import Any

from _lib.common import ids
from _lib.common.model import Holdings
from _lib.common.reading import as_list, as_mapping
from _lib.pictures import field_pictures, project_pictures
from _lib.pictures.looking import picture_description
from _lib.real_use.kept_pictures import Kept
from _lib.real_use.places import field_places
from _lib.research import notes
from _lib.sketches.requests import sketch_requests as requests

#: What stands against a second look, where no record that names the picture does: there is no file
#: to look at, words in the picture address whoever looks, it had its second look, or its
#: description says where its things are.
NO_FILE = "no-file"
ADDRESSES = "addresses"
LOOKED_TWICE = "looked-twice"
PLACED = "placed"

#: How a command says each but the first, which the picture says itself.
_SAID = {
    ADDRESSES: "words in it address whoever looks, an AI or a program, and no second look may take "
    "that warning away",
    LOOKED_TWICE: "it was looked at a second time already",
    PLACED: "its description says already where its things are",
}


@dataclass(frozen=True)
class Resting:
    """A record that names a picture, and so rests on its description as it is: its kind, a
    namespace, its id and what it holds."""

    kind: str
    id: str
    data: Mapping[str, Any]


def _of_request(data: Mapping[str, Any]) -> Iterator[object]:
    return (each.get(requests.PICTURE) for each in requests.field_pictures(data))


def _of_place(data: Mapping[str, Any]) -> Iterator[object]:
    return (
        as_mapping(each).get(field_places.PICTURE)
        for thing in as_list(data.get(field_places.USED_THINGS))
        for each in as_list(as_mapping(thing).get(field_places.FIELD_PICTURES))
    )


#: Each kind of a product's records that names field pictures, and so rests on their descriptions as
#: they are, with how the pictures one names are read. `picture_unnumbered` names one of each to the
#: person.
_RESTS: Mapping[str, Callable[[Mapping[str, Any]], Iterator[object]]] = {
    ids.SKETCH_REQUEST_NAMESPACE: _of_request,
    ids.FIELD_PLACE_NAMESPACE: _of_place,
}


def against(held: Holdings, picture_id: str, picture: Kept) -> str | Resting | None:
    """What stands against looking once more at the picture `picture_id`, which a report's record
    keeps as `picture`, and against taking in a new description of it: one of the reasons above, or
    the first record that rests on the one it has. None where nothing does."""
    if picture.file is None:
        return NO_FILE
    recorded = project_pictures.found(held, picture_id)
    if _addresses_whoever_looks(recorded):
        return ADDRESSES
    if notes.SECOND_LOOK in recorded:
        return LOOKED_TWICE
    if any(thing.points for thing in picture.things):
        return PLACED
    return _resting_on(held, picture_id)


def why_not(held: Holdings, picture_id: str, picture: Kept) -> str | None:
    """What stands `against` it, as a command says it, naming a record by its id; None where nothing
    does."""
    stands = against(held, picture_id, picture)
    if stands is None:
        return None
    if isinstance(stands, Resting):
        return f"the {ids.spoken(stands.kind)} `{stands.id}` rests on its description as it is"
    return picture.missing if stands == NO_FILE else _SAID[stands]


def _addresses_whoever_looks(picture: Mapping[str, Any]) -> bool:
    seen = picture.get(field_pictures.DESCRIPTION)
    return bool(seen and seen[picture_description.TO_THE_VIEWER][picture_description.ANY])


def _resting_on(held: Holdings, picture_id: str) -> Resting | None:
    """The first record that names the picture `picture_id`."""
    product = project_pictures.read_id(picture_id).product
    return next(
        (
            Resting(kind, record_id, record.data)
            for kind, named in _RESTS.items()
            for record_id, record in held.of_product(product, kind).items()
            if picture_id in named(record.data)
        ),
        None,
    )
