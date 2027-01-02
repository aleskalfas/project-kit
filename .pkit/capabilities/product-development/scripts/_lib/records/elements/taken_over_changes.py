"""What a change of one element would change in which general parts the kinds of its product take
over (product-development DEC-021 point 3): where a part that stands in place of a general one is
retired, or moved into a kind or out of it, or moves inside another. It is found by working each
kind out before and after, since a general part comes back only where nothing else keeps it away,
such as a second part in its place, or that the kind leaves it out."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from _lib.common import ids
from _lib.common.model import Record
from _lib.common.phrasing import joined
from _lib.records.elements import elements
from _lib.records.elements.taken_over import Tree, down
from _lib.records.recording import Acted


def told(acted: Acted, data: Mapping[str, Any]) -> str:
    """What the kinds take over, or do no longer, of the general parts that the element `acted`, or
    one inside it, stands in place of, once `acted` is as `data` has it: a sentence for each, as a
    question says them; nothing where nothing changes."""
    held = acted.held.with_record(ids.ELEMENT_NAMESPACE, Record(acted.record.rel, data))
    before, after = Tree.of(acted.held, acted.product), Tree.of(held, acted.product)
    acts = {acted.id, *down(before.contained, [acted.id])}
    replaced = {before.replaces[each] for each in acts if each in before.replaces}
    if not replaced:
        return ""
    found: list[str] = []
    for kind in after.general:
        if elements.is_retired(after.records[kind].data):
            continue
        stood, stands = before.takes_over(kind), after.takes_over(kind)
        found += _sentence(kind, "then takes over", replaced & (stands - stood))
        found += _sentence(kind, "then no longer takes over", replaced & (stood - stands))
    return " ".join(found)


def _sentence(kind: str, does: str, parts: set[str]) -> list[str]:
    return [f"`{kind}` {does} {joined([f'`{each}`' for each in sorted(parts)])}."] if parts else []
