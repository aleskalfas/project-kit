"""Settles, before the person's yes, what a sketch request brings of the real things its elements
take after (product-development DEC-016 point 2). Each link of an element it brings is spoken of:
its lines are named, or, in a sketch drawn again, those of the request before it are proposed; or it
brings nothing, since the person leaves it out, it needs a look, its thing is set aside, or the
sketch shows its element as the real thing it was. A link nobody spoke of refuses the request, with
what the field says of it to pick from, so that none is passed over in silence."""

from __future__ import annotations

import argparse
from collections.abc import Iterator, Mapping, Sequence
from pathlib import Path
from typing import Any

from _lib.common.model import Holdings, Record
from _lib.common.writes import Refused
from _lib.real_use.takes_after import (
    field_said,
    takes_after,
    takes_after_brought,
    takes_after_look_lines,
    takes_after_offers,
    takes_after_searched,
)
from _lib.real_use.takes_after.field_said import Field
from _lib.real_use.takes_after.takes_after import Link
from _lib.real_use.takes_after.takes_after_brought import Brought
from _lib.real_use.takes_after.takes_after_offers import Offers
from _lib.records.elements import elements
from _lib.records.look import Look
from _lib.sketches.brings import (
    sketch_brings_again,
    sketch_brings_flags,
    sketch_brings_left_out,
    sketch_brings_levels,
    sketch_brings_lines,
    sketch_brings_picking,
)
from _lib.sketches.brings.sketch_brings import Brings, ForLink
from _lib.sketches.brings.sketch_brings_flags import Given
from _lib.sketches.real_words.real_word_offers import Research
from _lib.sketches.requests import sketch_requests as requests


def settled(
    root: Path,
    held: Holdings,
    product: str,
    content: Mapping[str, Any],
    args: argparse.Namespace,
    before: Record | None = None,
) -> Brings:
    """What the request `content` of `product` brings, by what `args` gives and, for a sketch drawn
    again, by what the request `before` it brought. Raises Refused as `sketch_brings_flags.by_link`
    and `sketch_brings_picking.picked` do, for a link given that brings nothing, and for one nobody
    spoke of."""
    links = tuple(_links(root, held, product, content))
    given = sketch_brings_flags.by_link(args, links)
    if not links:
        return Brings()
    field = field_said.of_product(root, held, product)
    real = tuple(each for each in links if requests.real_as(content, each.element_id or ""))
    own = [each for each in links if each not in real]
    left_out = tuple(each for each in own if each.name in given.nothing)
    aside = tuple(each for each in own if each.set_aside is not None and each not in left_out)
    looks = {each.name: takes_after_look_lines.of(each, field) for each in own}
    need_a_look = tuple(
        (each, looks[each.name])
        for each in own
        if looks[each.name] and each not in (*left_out, *aside)
    )
    nothing = (*real, *aside, *(each for each, _ in need_a_look))
    for each in nothing:
        _refuse_given(each, given, looks.get(each.name, ()))
    may = [each for each in own if each not in (*nothing, *left_out)]
    brought = _for_links(root, held, product, may, given, field, before) if may else ()
    return Brings(brought, left_out, need_a_look, aside, real)


def _links(root: Path, held: Holdings, product: str, content: Mapping[str, Any]) -> Iterator[Link]:
    """Each link, not dropped, of an element the request `content` brings, but one retired."""
    brought = {
        element_id
        for element_id, record in requests.brought(held, product, content).items()
        if not elements.is_retired(record.data)
    }
    for each in takes_after.standing(takes_after.of_product(root, held, product)):
        if each.element_id in brought:
            yield each


def _for_links(
    root: Path,
    held: Holdings,
    product: str,
    links: Sequence[Link],
    given: Given,
    field: Field,
    before: Record | None,
) -> tuple[ForLink, ...]:
    """What is brought for each of `links`, each of which may bring something."""
    searched = takes_after_searched.of_product(root, held.location, product)
    research = Research(held, field, searched.addressing)
    earlier = _brought_by(held, before, field)
    found: list[ForLink] = []
    unsaid: list[Offers] = []
    for link in links:
        offers = sketch_brings_levels.told(
            takes_after_offers.of(link, field, searched.addressing), research
        )
        if link.name in given.lines:
            picked = sketch_brings_picking.picked(offers, given.lines[link.name], searched, field)
        elif (brought := earlier.get((link.element, link.thing.id))) is not None:
            picked = sketch_brings_again.proposed(brought, offers, searched, field)
        else:
            unsaid.append(offers)
            continue
        whole = sketch_brings_left_out.with_what_was_left_out(picked, field)
        found.append(sketch_brings_picking.with_what_stands_beside(whole, given))
    if unsaid:
        raise Refused(sketch_brings_lines.to_pick_from(unsaid))
    return tuple(found)


def _brought_by(
    held: Holdings, before: Record | None, field: Field
) -> dict[tuple[int, str], Brought]:
    """What the request `before` brought for each link, by its element's number and its thing."""
    record = held.brought.get(str(before.data["id"])) if before is not None else None
    found = takes_after_brought.read(record, field) if record is not None else ()
    return {(each.element, each.thing): each for each in found}


def _refuse_given(link: Link, given: Given, looks: Sequence[Look]) -> None:
    """Refuse where something is given for `link`, which brings nothing, and say why it does."""
    if link.name not in {*given.lines, *given.against, *given.otherwise}:
        return
    if link.set_aside is not None:
        raise Refused(f"what `{link.name}` names is set aside, so it brings nothing: leave it out")
    if looks:
        raise Refused(
            f"`{link.name}` needs a look, and brings nothing until the person answers it: "
            f"{'; '.join(each.said() for each in looks)}. They change the link, `pkit product "
            f"element takes-after change`, or say that it still holds, `pkit product confirm "
            f"{link.name} --because <reason>`"
        )
    raise Refused(
        f"the sketch shows `{link.element_id}` as the real thing it was, so it brings nothing of "
        f"what it takes after: leave `{link.name}` out"
    )
