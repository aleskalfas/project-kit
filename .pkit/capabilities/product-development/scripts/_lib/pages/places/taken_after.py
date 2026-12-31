"""The elements of the product that take after a used thing, as its card on the page of a product's
field places names them (DEC-016 point 1): each by its name, with the person's words on what to take
and, where they mean some models of the thing, which."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Mapping

from _lib.common import ids
from _lib.common.plain_text import capital
from _lib.pages.base import page_base
from _lib.pages.base.page_text import line, text
from _lib.real_use.takes_after import takes_after, takes_after_lines
from _lib.real_use.takes_after.takes_after import Link

_WHAT = "What in your product takes after it"


def at_cards(links: Iterable[Link]) -> Mapping[str, str]:
    """What stands on the card of each used thing that some of `links` name, by the thing's id;
    those dropped are left out."""
    of_a_thing: dict[str, list[Link]] = defaultdict(list)
    for each in takes_after.standing(links):
        of_a_thing[each.thing.id].append(each)
    return {
        thing_id: page_base.fact(_WHAT, page_base.listed(map(_element, found), page_base.LINES))
        for thing_id, found in of_a_thing.items()
    }


def _element(link: Link) -> str:
    called = ids.element_name(link.element_id) or takes_after_lines.element_said(link)
    retired = page_base.note("Retired") if link.retired else ""
    models = capital(takes_after_lines.meant(link.models)) if link.models else ""
    return (
        f'<b dir="auto">{line(called.replace("-", " "))}</b>'
        f'<p dir="auto">To take: “{text(link.take)}”</p>'
        f"{page_base.note(text(models)) if models else ''}{retired}"
    )
