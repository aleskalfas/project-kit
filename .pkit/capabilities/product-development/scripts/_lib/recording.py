"""What the commands that write a record share (DEC-002 points 3, 6 and 7): the location's files,
read with a refusal where they cannot be listed; the product a record goes into, which the location
must hold; a record the command acts on, which the location must hold; the records a record names,
each of the location and never of another product; and, once a principle's or a factor's words
change, which verdicts judged it as it stood and now count for nothing until given again or
confirmed. What a record rests on is `resting`'s."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from _lib import ids, listing, model, support
from _lib.model import Holdings
from _lib.references import Refs
from _lib.writes import Files, Refused


def held(files: Files) -> Holdings:
    """The files of the location `files` writes into. Raises Refused where they cannot be
    listed."""
    try:
        return model.read(files.root, files.location)
    except listing.ListingFailed as exc:
        raise Refused(f"the files of `{files.location}` cannot be listed: {exc}") from exc


def product_held(held_now: Holdings, product: str) -> None:
    """Refuse a product the location does not hold."""
    if product not in held_now.products:
        raise Refused(
            f"`{held_now.location}/` holds no product `{product}`: start it with "
            f"`pkit product new-product {product}`"
        )


def found(held_now: Holdings, record_id: str, kinds: Iterable[str]) -> model.Found:
    """The record `record_id`, of one of `kinds`. Raises Refused where the location holds none."""
    wanted = tuple(kinds)
    hit = held_now.find(record_id)
    if hit is None or hit.kind not in wanted:
        named = ids.named(record_id)
        kind = named.kind if named is not None and named.kind in wanted else None
        said = ids.spoken(kind) if kind else " or ".join(ids.spoken(each) for each in wanted)
        raise Refused(f"`{held_now.location}/` holds no {said} `{record_id}`")
    return hit


def referenced(
    held_now: Holdings, product: str, refs: Refs, given: Iterable[str]
) -> dict[str, Any]:
    """The references a record of `product` keeps, as `refs` says, to the records `given` names,
    each once and in id order. Raises Refused for an id that names no record of a kind `refs` takes
    that the location holds, or a record of another product."""
    chosen: dict[str, set[str]] = {kind: set() for kind in refs.kinds}
    for record_id in given:
        named = ids.named(record_id)
        if named is not None and named.product not in (None, product):
            raise Refused(
                f"`{record_id}` is a record of the product `{named.product}`, and a product's "
                f"records name only its own records and the shared principles"
            )
        hit = found(held_now, record_id, refs.kinds)
        chosen[hit.kind].add(record_id)
    return refs.content(chosen)


def stopped(of: str, record_id: str, before: model.Record, research: model.Record | None) -> str:
    """What to say of the verdicts that judged the principle or factor `record_id`, of the kind
    `of`, as it stood before its words changed, which now count for nothing; empty where none
    did."""
    if research is None:
        return ""
    gone = [each for each in support.verdicts(of, before.data, research) if each.current]
    if not gone:
        return ""
    studies = ", ".join(f"`{each.study}`" for each in gone)
    return (
        f"The verdicts on {studies} judged the {of} as it stood, and count for nothing until you "
        f"give each again, `pkit product judge-study {record_id} <study> <verdict>`, or confirm "
        f"that it still holds, `pkit product confirm {record_id} --study <study> --because "
        f"<reason>`, or the {of} goes back to what they judged."
    )
