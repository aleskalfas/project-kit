"""What may not stand together of where a product's elements come from (product-development DEC-020
point 3): a used thing left out on purpose that an element of the product takes after, and an
element said to be invented, with nothing said of what is new in it, that takes after a real thing.
Each is refused as it would be written, with how to go on. What only sets the scene is no part of
the product, so it takes after what it likes, until it is marked as a part of the product."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from _lib.common.writes import Refused
from _lib.real_use.origins import invented, left_out
from _lib.real_use.origins.origins import Kept
from _lib.real_use.takes_after import takes_after
from _lib.records.elements import elements


def a_link(keeps: Kept, element_id: str, element: int, data: Mapping[str, Any], thing: str) -> None:
    """Refuse a link of the element `data`, numbered `element`, to the used thing `thing` where
    what the product `keeps` says otherwise of either."""
    if data.get(elements.MARK) != elements.PRODUCT:
        return
    if any(each.thing.id == thing for each in left_out.standing(keeps.left_out)):
        raise Refused(
            f"the product leaves out `{thing}` on purpose: where that no longer holds, drop it "
            f"first, `pkit product left-out drop`"
        )
    said = (each for each in invented.standing(keeps.invented) if each.element == element)
    if any(each.new is None for each in said):
        raise Refused(
            f"the element `{element_id}` is said to be invented: say first what is new in it, "
            f"`pkit product element invented change --new`, or drop that, `drop`"
        )


def marked_product(keeps: Kept, element_id: str, element: int, data: Mapping[str, Any]) -> None:
    """Refuse that the element `data`, numbered `element`, becomes a part of the product where what
    it took after as it only set the scene would be refused of one that is."""
    if not elements.in_the_product_model(data):
        return
    for each in takes_after.standing(keeps.links):
        if each.element == element:
            a_link(keeps, element_id, element, data, each.thing.id)
    said = (each for each in invented.standing(keeps.invented) if each.element == element)
    if any(each.new is None for each in said):
        nothing_new(keeps, element_id, element)


def nothing_new(keeps: Kept, element_id: str, element: int) -> None:
    """Refuse an element numbered `element` said to be invented, with nothing said of what is new
    in it, where it takes after a real thing."""
    after = keeps.origin(element).after
    if after:
        raise Refused(
            f"the element `{element_id}` takes after {after[0].name}: say what is new or different "
            f"in it"
        )


def leaving_out(keeps: Kept, product_model: Mapping[int, str], thing: str) -> None:
    """Refuse to leave out the used thing `thing` where an element of the `product_model`, each id
    by its number, takes after it."""
    for each in takes_after.standing(keeps.links):
        if each.thing.id == thing and each.element in product_model:
            raise Refused(
                f"the element `{product_model[each.element]}` takes after `{thing}`, so the "
                f"product does not leave it out: drop that link first, `pkit product element "
                f"takes-after drop`"
            )
