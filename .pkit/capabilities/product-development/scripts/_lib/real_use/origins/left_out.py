"""Which used things of its field places a product leaves out on purpose, read from its file of
links (product-development DEC-020 point 3): each by its id, with why where the person gave it, so
that a choice can be told from an oversight."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from _lib.common.reading import as_list, as_mapping, as_text
from _lib.real_use.models.field_models import Mention
from _lib.real_use.origins import on_word
from _lib.real_use.origins.on_word import OnWord
from _lib.real_use.persons_yes import SetAside
from _lib.real_use.takes_after import field_said
from _lib.real_use.takes_after.field_said import Field

#: The key the file of links keeps them under, and the keys of one.
LEFT_OUT = "left-out"
USED_THING = field_said.USED_THING
BECAUSE = "because"


@dataclass(frozen=True)
class LeftOut:
    """That the product leaves out the used thing `thing`, `because` of what the person said, None
    where they gave no reason. `set_aside` says that the thing, or its place, is set aside now."""

    at: str
    thing: Mention
    because: str | None
    set_aside: SetAside | None
    word: OnWord


def read(data: Mapping[str, Any], field: Field) -> tuple[LeftOut, ...]:
    """What `data`, the content of a file of links, says is left out, what is dropped among it, by
    what its product keeps of its `field`, in the order it was written."""
    found: list[LeftOut] = []
    for index, entry in enumerate(map(as_mapping, as_list(data.get(LEFT_OUT)))):
        thing_id = as_text(entry.get(USED_THING)) or ""
        found.append(
            LeftOut(
                at=f"/{LEFT_OUT}/{index}",
                thing=field.mention(thing_id),
                because=as_text(entry.get(BECAUSE)),
                set_aside=field.set_aside(thing_id),
                word=on_word.read(entry, BECAUSE),
            )
        )
    return tuple(found)


def standing(found: Iterable[LeftOut]) -> tuple[LeftOut, ...]:
    """Those of `found` that are not dropped."""
    return tuple(each for each in found if each.word.dropped is None)
