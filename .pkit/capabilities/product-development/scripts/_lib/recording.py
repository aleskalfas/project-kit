"""What the commands that write a record share (DEC-002 points 3, 6 and 7): the location's files,
read with a refusal where they cannot be listed; the product a record goes into, which the location
must hold; a record the command acts on, which the location must hold, read under the capability's
lock where the command changes it; the records a record names, each of the location and never of
another product; a principle's, a factor's or an exploration's research file, as it stands or as it
starts; the Markdown copies a write of a report, an exploration, a shaping point or a variation
touches (DEC-005 point 2; DEC-006 point 8); and, once a principle's or a factor's words change,
which verdicts judged it as it stood and now count for nothing until given again or confirmed. What
a record rests on is `resting`'s."""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from _lib import copies, ids, layout, listing, model, numbering, shaping_copy, support, writes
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


@dataclass(frozen=True)
class Acted:
    """The record of a product's a command acts on: the files it writes, the location's files, the
    record, and its id and product as they now stand."""

    files: Files
    held: Holdings
    record: model.Record
    id: str
    product: str


@contextmanager
def acting_on(root: Path, record_id: str, kind: str) -> Iterator[Acted]:
    """The record of a product's, of the kind `kind`, that `record_id` names, under the capability's
    lock. Raises Refused where the location holds none."""
    with numbering.locked(root):
        files = Files(root, writes.for_writing(root))
        held_now = held(files)
        record = found(held_now, record_id, [kind]).record
        now = str(record.data["id"])
        named = ids.named(now)
        assert named is not None and named.product is not None
        yield Acted(files, held_now, record, now, named.product)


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
        chosen[hit.kind].add(str(hit.record.data["id"]))
    return refs.content(chosen)


def research_file(held_now: Holdings, hit: model.Found) -> tuple[str, dict[str, Any]]:
    """The research file of the principle or factor `hit`: where it lies and what it holds, every
    key kept, or, where it has none yet, where it starts beside it and what it starts with, naming
    what it serves and holding no verdict (DEC-002 point 5)."""
    served_id = str(hit.record.data.get("id"))
    research = held_now.research_of(served_id)
    if research is not None:
        return research.rel, dict(research.data)
    started: dict[str, Any] = {
        "pkit_schema": layout.RESEARCH,
        "schema_version": 1,
        hit.kind: ids.reference(hit.kind, served_id),
    }
    if hit.kind in model.SERVED:
        started["studies"] = []
    return layout.research_path(hit.record.rel), started


#: The schemas of the records a product's shaping copy is built from (DEC-006 point 8).
_SHAPING = (layout.SHAPING_POINT, layout.VARIATION, layout.SPLIT_FROM)


def put_copies(files: Files, held_after: Holdings, *records: model.Record) -> None:
    """Put into `files` the Markdown copy of each exploration and report of `records`, and of the
    shaping of the product of each shaping point and variation, as the location's files
    `held_after`, which the write would leave, build it (DEC-005 point 2; DEC-006 point 8)."""
    for record in records:
        if record.data.get("pkit_schema") in _SHAPING:
            named = ids.named(record.data.get("id"))
            if named is not None and named.product is not None:
                product = named.product
                text = shaping_copy.of_product(held_after, product)
                files.put_text(layout.shaping_copy_path(files.location, product), text)
            continue
        if record.data.get("pkit_schema") == layout.EXPLORATION:
            text: str | None = copies.of_exploration(held_after, record)
        else:
            text = copies.of_report(files.root, held_after, record)
        if text is not None:
            files.put_text(layout.copy_path(record.rel), text)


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
