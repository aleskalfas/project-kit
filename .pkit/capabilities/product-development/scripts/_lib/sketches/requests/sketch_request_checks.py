"""What the check finds broken in a sketch request beside what it finds of every record that names
others, as errors, whether a command or a hand edit wrote it (product-development DEC-002 point 11):
a request that serves, as the product as a whole, a product other than its own, one that has a
change start from a view the product neither keeps nor placed in a sketch (DEC-008 point 4), and one
that names a field picture no record holds, or another product's (DEC-010 point 9). An element it
names that was retired or moved since, or a picture removed since, is no error (DEC-007 point 5).
Each finding's label is listed in the README's "The check"."""

from __future__ import annotations

from collections.abc import Iterator

from _lib.common import ids
from _lib.common.findings import ERROR, Finding
from _lib.common.model import Holdings, Record
from _lib.common.reading import as_list, as_mapping
from _lib.pictures import project_pictures
from _lib.sketches import sketches
from _lib.sketches.kept_views import kept_views
from _lib.sketches.requests import sketch_requests as requests


def findings(held: Holdings) -> list[Finding]:
    """Every finding of the location's sketch requests."""
    found: list[Finding] = []
    for request_id, record in held.of_kind(ids.SKETCH_REQUEST_NAMESPACE).items():
        named = ids.named(request_id)
        if named is not None and named.product is not None:
            found += _starts_from_nothing(held, named.product, request_id, record)
            found += _pictures(held, named.product, request_id, record)
        product = as_mapping(record.data.get(requests.SERVES)).get(requests.PRODUCT)
        if named is None or product in (None, named.product):
            continue
        message = (
            f"the sketch request `{request_id}` serves the product `{product}`, and a request "
            f"serves its own product, or a shaping point or a variation of it"
        )
        place = f"{record.rel}#/{requests.SERVES}/{requests.PRODUCT}"
        found.append(Finding(ERROR, place, message, "product"))
    return found


def _starts_from_nothing(
    held: Holdings, product: str, request_id: str, record: Record
) -> Iterator[Finding]:
    """Each view the request `record` has a change start from that `product` neither keeps nor
    placed in a version of a sketch."""
    changes = requests.changed(record.data)
    if not changes:
        return
    known = set(kept_views.of_product(held, product)) | {
        part.view
        for sketch in sketches.of_product(held, product).values()
        for version in sketches.versions(sketch.data)
        for part in sketches.parts(version)
    }
    for index, one in enumerate(changes):
        for place, code in enumerate(as_list(one.get(requests.FROM))):
            if code not in known:
                why = (
                    f"the sketch request `{request_id}` has a change start from the view `{code}`, "
                    f"which `{product}` neither keeps nor placed in a sketch"
                )
                at = f"/{requests.CHANGED}/{index}/{requests.FROM}/{place}"
                yield Finding(ERROR, f"{record.rel}#{at}", why, "refers")


def _pictures(held: Holdings, product: str, request_id: str, record: Record) -> Iterator[Finding]:
    """Each field picture the request `record` names that no record holds, or that is another
    product's than `product`."""
    for index, each in enumerate(requests.field_pictures(record.data)):
        picture_id = str(each.get(requests.PICTURE))
        named = f"the sketch request `{request_id}` names the field picture `{picture_id}`"
        at = f"{record.rel}#/{requests.FIELD_PICTURES}/{index}/{requests.PICTURE}"
        read = ids.read_picture(picture_id)
        if read is not None and read.product != product:
            message = f"{named}, of the product `{read.product}`, and a request names its own's"
            yield Finding(ERROR, at, message, "product")
        elif read is not None and project_pictures.recorded(held, picture_id) is None:
            yield Finding(ERROR, at, f"{named}, which no record of pictures holds", "refers")
