"""What the check finds broken in a sketch request beside what it finds of every record that names
others, as errors, whether a command or a hand edit wrote it (product-development DEC-002 point 11):
a request that serves, as the product as a whole, a product other than its own. An element it names
that was retired or moved since is no error (DEC-007 point 5). Each finding's label is listed in the
README's "The check"."""

from __future__ import annotations

from _lib import ids
from _lib import sketch_requests as requests
from _lib.findings import ERROR, Finding
from _lib.model import Holdings
from _lib.reading import as_mapping


def findings(held: Holdings) -> list[Finding]:
    """Every finding of the location's sketch requests."""
    found: list[Finding] = []
    for request_id, record in held.of_kind(ids.SKETCH_REQUEST_NAMESPACE).items():
        named = ids.named(request_id)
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
