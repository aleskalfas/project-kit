"""Which product choices are at risk, worked out each time it is read, never stored (DEC-001 point
5; DEC-002 points 8 and 10): a product choice is at risk where a principle use it rests on is
*assumed* or *contradicted here*. Of those two, this version works out only *assumed*, since nothing
is tested in a product yet, so a principle use's support is its principle's. A factor's support, and
a quality, put no choice at risk. The status shows it, never the check, since every new product
starts with its principle uses assumed."""

from __future__ import annotations

from dataclasses import dataclass

from _lib.common import ids
from _lib.common.model import Holdings, Record
from _lib.records import kinds, support, uses

#: The supports of a principle use that put a product choice resting on it at risk.
AT_RISK = (support.ASSUMED,)


@dataclass(frozen=True)
class Risk:
    """A principle use that puts a product choice at risk, by its id, and its support."""

    use: str
    support: str


def of(held: Holdings, choice: Record) -> list[Risk]:
    """Each principle use the product choice `choice` rests on that puts it at risk, in the order
    it names them; a principle use the location does not hold is the data validation's to
    report."""
    found: list[Risk] = []
    for use_id in kinds.RESTS.ids(choice.data, ids.PRINCIPLE_USE_NAMESPACE):
        use = held.of_kind(ids.PRINCIPLE_USE_NAMESPACE).get(use_id)
        if use is None:
            continue
        standing = uses.standing(held, use_id, use)
        if standing.support in AT_RISK:
            found.append(Risk(use_id, standing.support))
    return found
