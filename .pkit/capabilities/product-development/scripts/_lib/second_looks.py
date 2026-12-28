"""Which field pictures may be looked at once more (product-development DEC-013 point 3). A picture
has one second look at most, for a description that says where its things are, and only while no
record rests on the description it has. The command that looks and the one that takes a new
description in both ask here, since a picture may change between the two, and so does what tells of
one that waits."""

from __future__ import annotations

from collections.abc import Callable, Iterator, Mapping
from typing import Any

from _lib import field_pictures, field_places, ids, picture_description, project_pictures
from _lib import sketch_requests as requests
from _lib.kept_pictures import Kept
from _lib.model import Holdings
from _lib.reading import as_list, as_mapping


def _of_request(data: Mapping[str, Any]) -> Iterator[object]:
    return (each.get(requests.PICTURE) for each in requests.field_pictures(data))


def _of_place(data: Mapping[str, Any]) -> Iterator[object]:
    return (
        as_mapping(each).get(field_places.PICTURE)
        for thing in as_list(data.get(field_places.USED_THINGS))
        for each in as_list(as_mapping(thing).get(field_places.FIELD_PICTURES))
    )


#: Each kind of a product's records that names field pictures, and so rests on their descriptions as
#: they are, with how the pictures one names are read.
_RESTS: Mapping[str, Callable[[Mapping[str, Any]], Iterator[object]]] = {
    ids.SKETCH_REQUEST_NAMESPACE: _of_request,
    ids.FIELD_PLACE_NAMESPACE: _of_place,
}


def why_not(held: Holdings, picture_id: str, picture: Kept) -> str | None:
    """Why the picture `picture_id`, which a report's record keeps as `picture`, is not to be looked
    at once more, nor a new description of it taken in; None where nothing stands against it."""
    if picture.file is None:
        return picture.missing
    recorded = project_pictures.found(held, picture_id)
    if _addresses_whoever_looks(recorded):
        return (
            "words in it address whoever looks, an AI or a program, and no second look may take "
            "that warning away"
        )
    if field_pictures.SECOND_LOOK in recorded:
        return "it was looked at a second time already"
    if any(thing.points for thing in picture.things):
        return "its description says already where its things are"
    if resting := _resting_on(held, picture_id):
        kind, record_id = resting
        return f"the {ids.spoken(kind)} `{record_id}` rests on its description as it is"
    return None


def _addresses_whoever_looks(picture: Mapping[str, Any]) -> bool:
    seen = picture.get(field_pictures.DESCRIPTION)
    return bool(seen and seen[picture_description.TO_THE_VIEWER][picture_description.ANY])


def _resting_on(held: Holdings, picture_id: str) -> tuple[str, str] | None:
    """The first record that names the picture `picture_id`, its kind and its id."""
    product = project_pictures.read_id(picture_id).product
    return next(
        (
            (kind, record_id)
            for kind, named in _RESTS.items()
            for record_id, record in held.of_product(product, kind).items()
            if picture_id in named(record.data)
        ),
        None,
    )
