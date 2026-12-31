"""What a product's file of links names that another file holds: elements, used things and models.
The commands that write it say where such a file is not committed yet, since the file of links then
waits with it (product-development DEC-016 point 1)."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from pathlib import Path

from _lib.common import ids
from _lib.common.model import Holdings
from _lib.common.plain_text import one_line
from _lib.real_use.models.field_models import Mention
from _lib.real_use.places import uncommitted
from _lib.real_use.takes_after.takes_after import Link


def lines(
    root: Path,
    held: Holdings,
    product: str,
    rel: str,
    links: Iterable[Link],
    beside: Sequence[str] = (),
) -> list[str]:
    """What to say of the files that the file `rel` of `product`, which holds `links`, goes into one
    commit with, those written `beside` it among them. Raises Refused where git does not say what is
    committed."""
    return uncommitted.lines(root, rel, _named(held, product, tuple(links)), beside)


def _named(held: Holdings, product: str, links: tuple[Link, ...]) -> dict[str, dict[str, str]]:
    """What `links` name: by the file that holds it, each id with its name."""
    named: dict[str, dict[str, str]] = {}
    for each in links:
        element = held.element(each.element_id) if each.element_id is not None else None
        if element is not None and each.element_id is not None:
            named.setdefault(element.rel, {})[each.element_id] = each.element_id
    places = held.of_kind(ids.FIELD_PLACE_NAMESPACE)
    for thing in _things(links):
        used = ids.read_used_thing(thing.id)
        if used is not None and used.place in places:
            found = named.setdefault(places[used.place].rel, {})
            found[thing.id] = one_line(thing.name or thing.id)
    models = held.of_kind(ids.FIELD_MODELS_NAMESPACE).get(ids.field_models_id(product))
    if models is not None:
        found = named.setdefault(models.rel, {})
        found |= {each.id: one_line(each.name or each.id) for each in _models(links)}
    return named


def _things(links: tuple[Link, ...]) -> list[Mention]:
    """Each used thing `links` name, and each whose statements they keep."""
    return [each for link in links for each in (link.thing, *(of.thing for of in link.said))]


def _models(links: tuple[Link, ...]) -> list[Mention]:
    """Each model `links` mean, and each a statement they keep is of."""
    kept = (
        one.of.models
        for link in links
        for of in link.said
        for part in of.parts.values()
        for one in part
        if one.of is not None
    )
    return [each for link in links for each in link.models] + [each for of in kept for each in of]
