"""What stands on the person's word in an entry of the file of links that is no link
(product-development DEC-020 point 3): since when, each change of its words with what stood before,
and, once it is, that it is dropped. A dropped entry stays, and a new one may follow it."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from _lib.common.reading import as_list, as_mapping, as_text
from _lib.real_use import persons_yes
from _lib.real_use.persons_yes import Yes
from _lib.real_use.takes_after import takes_after
from _lib.real_use.takes_after.takes_after import Dropped
from _lib.records.elements import elements
from _lib.records.shaping import shaping


@dataclass(frozen=True)
class Reworded:
    """A change of an entry's words: those that stood before, None where none did, why, who made it
    and the moment."""

    before: str | None
    why: str
    by: str
    moment: str


@dataclass(frozen=True)
class OnWord:
    """The yes that wrote an entry, each change of its words, and that it is dropped."""

    given: Yes | None
    changes: tuple[Reworded, ...]
    dropped: Dropped | None


def read(entry: Mapping[str, Any], words: str | None = None) -> OnWord:
    """What stands on the person's word in `entry`, whose words, where it has any, lie under the key
    `words`."""
    written = shaping.first(entry)
    return OnWord(
        given=Yes((), *_who(written.entry)) if written is not None else None,
        changes=tuple(
            Reworded(
                as_text(as_mapping(each.get(elements.BEFORE)).get(words or "")),
                as_text(each.get(persons_yes.WHY)) or "",
                *_who(each),
            )
            for each in map(as_mapping, as_list(entry.get(persons_yes.HISTORY)))
        ),
        dropped=takes_after.dropped_in(entry),
    )


def _who(entry: Mapping[str, Any]) -> tuple[str, str]:
    return as_text(entry.get(persons_yes.BY)) or "", as_text(entry.get(persons_yes.AT)) or ""
