"""What the commands that say what is invented write (product-development DEC-020 point 3): in the
product's file of links, that an element is invented, or what is new or different in one that takes
after a real thing, on the person's yes, with who and the moment; a change and a drop with why."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from _lib.common import ids, layout
from _lib.common.model import Holdings, Record
from _lib.common.writes import Files, Refused
from _lib.real_use.origins import invented, origin_clash, origins
from _lib.real_use.origins.invented import INVENTED, NEW
from _lib.real_use.takes_after import links_file, takes_after
from _lib.records import words
from _lib.records.acting import Context
from _lib.records.elements import element_writes, elements
from _lib.records.recording import Acted
from _lib.records.shaping import shaping, shaping_writes

#: What the person says in words: what is new or different in the element.
WORDS = words.Words(
    layout.TAKES_AFTER,
    {
        NEW: words.Field(
            "what is new or different",
            "What is new or different in the element, in your words, such as `The patch comes off` "
            "of a patch that takes after an old coat's.",
            optional=True,
        ),
    },
)


def new(
    ctx: Context, files: Files, held: Holdings, product: str, element_id: str, said: str | None
) -> Record:
    """Put into `files` that the element `element_id` of `product` is invented, `said` being what is
    new or different in it, None where nothing is named; the file of links as it then stands.
    Raises Refused for an element the product does not hold, one retired or marked scene, one said
    to be invented already, and one that takes after a real thing, with nothing said."""
    record = element_writes.in_use(held, product, element_id)
    element_id, number = str(record.data["id"]), ids.read_numbered(element_id)
    assert number is not None
    if record.data.get(elements.MARK) != elements.PRODUCT:
        raise Refused(
            f"the element `{element_id}` only sets the scene, and is no part of the product, so "
            f"where it comes from is not said"
        )
    keeps = origins.kept(files.root, held, product)
    if any(each.element == number.number for each in invented.standing(keeps.invented)):
        raise Refused(
            f"the element `{element_id}` is said to be invented already: change what is new in it, "
            f"`pkit product element invented change`"
        )
    if said is None:
        origin_clash.nothing_new(keeps, element_id, number.number)
    entry = {
        invented.ELEMENT: number.number,
        **({NEW: said} if said is not None else {}),
        shaping.STATES: [shaping_writes.stamped(ctx, {shaping.STATE: takes_after.ACTIVE})],
    }
    file = links_file.of(held, product)
    return file.put(files, INVENTED, len(file.entries(INVENTED)), entry)


def changed(ctx: Context, acted: Acted, said: str | None, why: str) -> Record | None:
    """The file of links with `said` as what is new or different in the element `acted`, None for
    nothing named, put into the write; None where it says that already. Raises Refused where the
    element is not said to be invented, and as `new` does."""
    keeps = origins.kept(acted.files.root, acted.held, acted.product)
    index, number = _index(keeps.invented, acted)
    if said is None:
        origin_clash.nothing_new(keeps, acted.id, number)
    file = links_file.of(acted.held, acted.product)
    entry = file.entries(INVENTED)[index]
    after = element_writes.changed(ctx, entry, {NEW: said}, why)
    return file.put(acted.files, INVENTED, index, after) if after != entry else None


def dropped(ctx: Context, acted: Acted, why: str) -> Record:
    """The file of links with what it says is invented of the element `acted` dropped, put into the
    write. Raises Refused where it says nothing."""
    keeps = origins.kept(acted.files.root, acted.held, acted.product)
    index, _ = _index(keeps.invented, acted)
    file = links_file.of(acted.held, acted.product)
    state: Mapping[str, Any] = {shaping.STATE: takes_after.DROPPED, shaping.WHY: why}
    entry = shaping_writes.with_entry(ctx, file.entries(INVENTED)[index], shaping.STATES, state)
    return file.put(acted.files, INVENTED, index, entry)


def _index(said: Sequence[invented.Invented], acted: Acted) -> tuple[int, int]:
    """Where what is said of the element `acted` stands, and the element's number."""
    number = ids.read_numbered(acted.id)
    assert number is not None
    for index, each in enumerate(said):
        if each.element == number.number and each.word.dropped is None:
            return index, number.number
    raise Refused(f"the element `{acted.id}` is not said to be invented")
