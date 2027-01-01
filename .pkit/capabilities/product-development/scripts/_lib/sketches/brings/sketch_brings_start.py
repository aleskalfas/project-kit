"""Whether what a sketch request brings of the real things its elements take after may still be
given to a sketcher (product-development DEC-016 point 2). No sketcher is started where, since the
person's yes, a link was changed, answered on or dropped, or needs a look, or where a reading named
a passage that one of its lines rests on as addressing an AI. The person then withdraws the request
and asks again, since what it brings was let through as it stood, and is never written anew."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

from _lib.common.model import Holdings, Record
from _lib.common.writes import Refused
from _lib.real_use.takes_after import (
    field_said,
    takes_after,
    takes_after_brought,
    takes_after_look_lines,
    takes_after_searched,
)
from _lib.real_use.takes_after.field_said import Field
from _lib.real_use.takes_after.takes_after import Link
from _lib.real_use.takes_after.takes_after_brought import Brought
from _lib.records import fingerprint
from _lib.sketches.requests import sketch_drawable
from _lib.sketches.requests import sketch_requests as requests


def still_given(root: Path, held: Holdings, product: str, request: Record) -> None:
    """Refuse a start on the request `request` of `product` where what it brings may no longer be
    given, naming each link with why, or where the file that holds it is missing."""
    named = requests.takes_after(request.data)
    if named is None:
        return
    request_id = str(request.data["id"])
    record = held.brought.get(request_id)
    again = sketch_drawable.withdraw_and_ask_again(request_id, request.data, product)
    if record is None:
        raise Refused(
            f"the sketch request `{request_id}` brings what its elements take after in `{named}`, "
            f"which is missing: restore it from version control. Or else: {again}"
        )
    field = field_said.of_product(root, held, product)
    links = takes_after.standing(takes_after.of_product(root, held, product))
    addressing = takes_after_searched.of_product(root, held.location, product).addressing
    lost = [
        why
        for each in takes_after_brought.read(record, field)
        for why in _lost(each, _link(links, each), field, addressing)
    ]
    if lost:
        raise Refused(
            f"what the sketch request `{request_id}` brings of what its elements take after no "
            f"longer stands as you let it through: {'; '.join(lost)}. {again}"
        )


def _link(links: tuple[Link, ...], brought: Brought) -> Link | None:
    return next(
        (
            each
            for each in links
            if (each.element, each.thing.id) == (brought.element, brought.thing)
        ),
        None,
    )


def _lost(
    brought: Brought, link: Link | None, field: Field, addressing: frozenset[str]
) -> Iterator[str]:
    """Why what is `brought` for a link, as `link` now stands, may be given no longer."""
    if link is None:
        yield f"element {brought.element} takes after `{brought.thing}` no longer"
        return
    if looks := takes_after_look_lines.of(link, field):
        yield f"`{link.name}` needs a look: {'; '.join(each.said() for each in looks)}"
    elif fingerprint.compare(brought.link, link.fingerprint) != fingerprint.MATCHES:
        yield f"`{link.name}` was changed, or answered on, since"
    said = {line.said for line in brought.lines if line.said is not None}
    if any(
        field_said.shown(each) in said and not addressing.isdisjoint(each.sources)
        for of in field.says(link.thing.id)
        for held in of.parts.values()
        for each in held
    ):
        yield f"a line of `{link.name}` rests on a passage that a reading says addresses an AI"
