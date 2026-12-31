"""What the elements of a product take after, as the sketch explorer shows it, as plain values
(product-development DEC-016 point 1): of each element the real things it was thought up from, each
with the person's words on what to take. What a request brought of that is
`sketch_brings_shown`'s to tell."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Mapping
from typing import Any

from _lib.common import ids
from _lib.common.plain_text import one_line
from _lib.real_use.places import field_place_lines
from _lib.real_use.takes_after import takes_after, takes_after_lines
from _lib.real_use.takes_after.takes_after import Link


def by_element(links: Iterable[Link]) -> Mapping[str, list[dict[str, Any]]]:
    """What each element takes after by `links`, those dropped left out, by the element's id. One
    the product does not hold stands on no page."""
    found: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for each in takes_after.standing(links):
        if each.element_id is not None:
            found[each.element_id].append(_shown(each))
    return found


def needing_a_look(links: Iterable[Link], asked: Iterable[str]) -> dict[str, dict[str, Any]]:
    """Each of `links` that needs a look, by those of the names `asked`, as the document gives a
    record of another kind, since a link has none of its own: named by the two it joins, with what
    to take, and with the element, which `show` tells of it by."""
    named = frozenset(asked)
    return {
        each.name: {
            "kind": takes_after.SPOKEN,
            "words": one_line(each.take),
            "name": f"{(ids.element_name(each.element_id) or '').replace('-', ' ')} after "
            f"{field_place_lines.called(each.thing)}",
            "state": None,
            "concerns": [each.element_id],
            "told_by": each.element_id,
        }
        for each in takes_after.standing(links)
        if each.name in named
    }


def _shown(link: Link) -> dict[str, Any]:
    return {
        "link": link.name,
        "thing": field_place_lines.called(link.thing),
        "used_thing": link.thing.id,
        "set_aside": link.set_aside is not None,
        "meant": takes_after_lines.meant(link.models),
        "take": one_line(link.take),
    }
