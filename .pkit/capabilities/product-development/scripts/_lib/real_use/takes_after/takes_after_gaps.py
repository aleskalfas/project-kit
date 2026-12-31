"""Which gap, filled as a field place is written, the person is asked about at a link that says what
an element takes after (product-development DEC-016 point 4). A gap filled is told once, and asks
for nothing, save where the guide says, as it is written, that it goes against what to take, or
answers what a sketch request showed as not found. The link then keeps that, and needs a look until
the person answers. It decides over what the write fills, and leaves the writing to the command."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from _lib.common.reading import as_list, as_mapping
from _lib.common.writes import Files, Refused
from _lib.real_use.takes_after import takes_after
from _lib.real_use.takes_after.takes_after_writes import Filled, Took
from _lib.records.acting import Context
from _lib.records.shaping import shaping, shaping_writes


def ask(
    ctx: Context, files: Files, filled: Filled | None, given: Mapping[str, Sequence[str]]
) -> None:
    """Put into `files`, where the links `filled` lie, that the person is asked about what fills a
    gap in each link `given` names, by why, as `look` names it. Raises Refused for one in which the
    write fills none."""
    asked = [
        (why, _took(filled, name)) for why, names in given.items() for name in dict.fromkeys(names)
    ]
    if filled is None or not asked:
        return
    entries = [as_mapping(each) for each in as_list(filled.record.data.get(takes_after.LINKS))]
    for why, took in asked:
        for part in took.parts:
            gap = {
                takes_after.USED_THING: part.thing.id,
                takes_after.PART: part.part,
                shaping.WHY: why,
            }
            entries[took.index] = shaping_writes.with_entry(
                ctx, entries[took.index], takes_after.GAPS, gap
            )
    files.put(filled.record.rel, {**filled.record.data, takes_after.LINKS: entries})


def _took(filled: Filled | None, name: str) -> Took:
    for each in filled.took if filled is not None else ():
        if each.parts and each.link.is_named(name):
            return each
    raise Refused(
        f"what is written fills no gap of `{name}`, so there is nothing to ask of it. A link is "
        f"named by its element and its used thing, `<element>:<used-thing>`, and one whose "
        f"statement changed needs a look by itself"
    )
