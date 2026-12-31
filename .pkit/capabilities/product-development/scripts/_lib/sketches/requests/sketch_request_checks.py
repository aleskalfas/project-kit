"""What the check finds broken in a sketch request beside what it finds of every record that names
others, as errors, whether a command or a hand edit wrote it (product-development DEC-002 point 11):
a request that serves, as the product as a whole, a product other than its own, one that has a
change start from a view the product neither keeps nor placed in a sketch (DEC-008 point 4), one
that names a field picture no record holds, or another product's (DEC-010 point 9), and one that
shows as real a used thing no field place holds, or names for it a model the product's list lacks,
or another product's (DEC-015 point 1), and one that shows how something real was with neither a
fact review nor why there is none (point 5). An element it names that was retired or moved since, a
picture removed since, or a used thing or a model set aside since, is no error (DEC-007 point 5).
Each finding's label is listed in the README's "The check"."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

from _lib.common import ids
from _lib.common.findings import ERROR, Finding
from _lib.common.model import Holdings, Record
from _lib.common.reading import as_list, as_mapping
from _lib.pictures import project_pictures
from _lib.real_use.models import field_model_checks, field_models
from _lib.real_use.places import field_places
from _lib.real_use.places.field_places import Around
from _lib.sketches import sketches
from _lib.sketches.kept_views import kept_views
from _lib.sketches.requests import sketch_requests as requests


def findings(root: Path, held: Holdings) -> list[Finding]:
    """Every finding of the location's sketch requests, in the project at `root`."""
    found: list[Finding] = []
    fields: dict[str, Around] = {}
    for request_id, record in held.of_kind(ids.SKETCH_REQUEST_NAMESPACE).items():
        named = ids.named(request_id)
        if named is not None and named.product is not None:
            found += _unreviewed(held, request_id, record)
            found += _starts_from_nothing(held, named.product, request_id, record)
            found += _pictures(held, named.product, request_id, record)
            if requests.real(record.data):
                if named.product not in fields:
                    fields[named.product] = field_places.around(root, held, named.product)
                found += _real(fields[named.product], named.product, request_id, record)
        product = as_mapping(record.data.get(requests.SERVES)).get(requests.PRODUCT)
        if named is None or product in (None, named.product):
            continue
        message = (
            f"the sketch request `{request_id}` serves the product `{product}`, and a request "
            f"serves its own product, or a shaping point or a variation of it"
        )
        place = f"{record.rel}#/{requests.SERVES}/{requests.PRODUCT}"
        found.append(Finding(ERROR, place, message, "product"))
    return [*found, *_reviews_of_none(held)]


def _unreviewed(held: Holdings, request_id: str, record: Record) -> Iterator[Finding]:
    """That the request `record` shows how something real was, and holds neither what a review
    found nor why none could be made."""
    if requests.shows(record.data) == requests.HOW_IT_WAS and request_id not in held.fact_reviews:
        message = (
            f"the sketch request `{request_id}` shows how something real was, and has neither a "
            f"fact review nor why there is none: `pkit product sketch request judge {request_id}`"
        )
        yield Finding(ERROR, f"{record.rel}#/{requests.SHOWS}", message, "review")


def _reviews_of_none(held: Holdings) -> Iterator[Finding]:
    """Each file of fact reviews where the location holds no sketch request at all, which the core's
    data validation only warns of."""
    if held.of_kind(ids.SKETCH_REQUEST_NAMESPACE):
        return
    for request_id, record in held.fact_reviews.items():
        named = ids.reference(ids.SKETCH_REQUEST_NAMESPACE, request_id)
        message = f"the fact reviews are of `{named}`, and the location holds no sketch request"
        yield Finding(ERROR, f"{record.rel}#/request", message, "serves")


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


def _real(field: Around, product: str, request_id: str, record: Record) -> Iterator[Finding]:
    """Each used thing the request `record` shows as real that no field place of `product` holds, or
    that is another product's, and each model meant that its list lacks, by what it keeps of its
    `field`."""
    for index, each in enumerate(requests.real(record.data)):
        at = f"{record.rel}#/{requests.REAL}/{index}"
        used_id = each.get(requests.USED_THING)
        used = ids.read_used_thing(used_id)
        says = f"the sketch request `{request_id}` shows the used thing `{used_id}`"
        if used is not None and used.product != product:
            message = f"{says}, of the product `{used.product}`, and a request names its own's"
            yield Finding(ERROR, f"{at}/{requests.USED_THING}", message, "product")
        elif used is not None and used_id not in field.things:
            message = f"{says}, which no field place of the product holds"
            yield Finding(ERROR, f"{at}/{requests.USED_THING}", message, "refers")
        for order, model_id in enumerate(as_list(each.get(field_models.MODELS))):
            wrong = field_model_checks.wrong(field.models, product, model_id)
            if wrong is not None:
                message = f"the sketch request `{request_id}` names {wrong.said}"
                where = f"{at}/{field_models.MODELS}/{order}"
                yield Finding(ERROR, where, message, wrong.label)
