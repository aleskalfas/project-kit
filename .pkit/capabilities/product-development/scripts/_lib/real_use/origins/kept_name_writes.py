"""The real things' names a product split off keeps, written and dropped (product-development
DEC-006 point 6; DEC-020 point 3). The field places stay with the original, so the copy of an
element keeps of each thing it takes after its name alone, as text, once where two things share one.
What is invented stays so, and what was left out on purpose does not come along."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from _lib.common import ids
from _lib.common.model import Holdings, Record
from _lib.common.writes import Files
from _lib.real_use.origins import kept_names, origins
from _lib.real_use.origins.invented import INVENTED
from _lib.real_use.origins.kept_names import BY_NAME
from _lib.real_use.persons_yes import Yes
from _lib.real_use.takes_after import links_file, takes_after
from _lib.records import fingerprint
from _lib.records.acting import Context
from _lib.records.recording import Acted
from _lib.records.shaping import shaping, shaping_writes


def split_off(files: Files, held: Holdings, product: str, new: str) -> bool:
    """Put into `files` the file of links of the product `new`, split off from `product`, whose
    elements keep their numbers: each thing one took after, by name, on the word and since the
    moment it was written, and each invented as it stands. Nothing where there is neither; whether
    there was."""
    keeps = origins.kept(files.root, held, product)
    file = links_file.of(held, product)
    names = _each_once(
        *(
            _named(each.element, each.thing.name or each.thing.id, each.given)
            for each in takes_after.standing(keeps.links)
        ),
        *(
            file.entries(BY_NAME)[index]
            for index, each in enumerate(keeps.names)
            if each.word.dropped is None
        ),
    )
    said = [
        file.entries(INVENTED)[index]
        for index, each in enumerate(keeps.invented)
        if each.word.dropped is None
    ]
    if not names and not said:
        return False
    started = links_file.new(files.location, new).record
    both = {**({INVENTED: said} if said else {}), **({BY_NAME: names} if names else {})}
    files.put_new(started.rel, {**started.data, **both})
    return True


def dropped(ctx: Context, acted: Acted, name: str, why: str) -> Record | None:
    """The file of links with the thing called `name` the element `acted` takes after dropped, put
    into the write; None where it keeps no such name of it."""
    number = ids.read_numbered(acted.id)
    keeps = origins.kept(acted.files.root, acted.held, acted.product)
    file = links_file.of(acted.held, acted.product)
    for index, each in enumerate(keeps.names):
        if number is None or each.word.dropped is not None:
            continue
        if (each.element, each.name) == (number.number, name):
            state = {shaping.STATE: takes_after.DROPPED, shaping.WHY: why}
            entry = file.entries(BY_NAME)[index]
            after = shaping_writes.with_entry(ctx, entry, shaping.STATES, state)
            return file.put(acted.files, BY_NAME, index, after)
    return None


def _each_once(*names: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    """Each of `names`, the first of those that say of one element that it takes after one name."""
    found: dict[tuple[object, object], Mapping[str, Any]] = {}
    for each in names:
        found.setdefault((each.get(kept_names.ELEMENT), each.get(kept_names.NAME)), each)
    return list(found.values())


def _named(element: int, name: str, given: Yes | None) -> Mapping[str, Any]:
    return {
        kept_names.ELEMENT: element,
        kept_names.NAME: name,
        shaping.STATES: [
            {
                shaping.STATE: takes_after.ACTIVE,
                **({fingerprint.BY: given.by, shaping.AT: given.moment} if given else {}),
            }
        ],
    }
