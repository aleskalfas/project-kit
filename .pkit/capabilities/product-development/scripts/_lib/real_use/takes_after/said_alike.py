"""Statements of the field that say the same, told as one: as where two places of a book are written
down apart, each from its own source. They are as good as those of them that stand, whatever their
order in the file. What its review goes against takes nothing from another that says the same, and
is told beside it."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import replace
from itertools import chain

from _lib.real_use.places import field_place_sureness
from _lib.real_use.takes_after.field_said import Said

#: What stands beside a statement where another that says the same is contested.
ALSO_CONTESTED = "another statement that says the same is contested"


def as_one(every: Sequence[Said]) -> Said:
    """The one statement of `every`, which say the same: with the sources of those that stand and as
    sure as they are together; where all are contested, of all of them."""
    of = [each for each in every if not each.contested] or every
    sure = [each.sure for each in of if each.sure is not None]
    return replace(
        of[0],
        sources=tuple(dict.fromkeys(chain.from_iterable(each.sources for each in of))),
        sure=field_place_sureness.of_the_same(sure) if sure else None,
    )


def also_contested(every: Iterable[Said]) -> bool:
    """Whether some of `every`, which say the same, are contested, and not all."""
    return len({each.contested for each in every}) > 1


def each_once(every: Iterable[Said]) -> tuple[Said, ...]:
    """`every`, those that say the same as one, where the first of them stood."""
    alike: dict[Said, list[Said]] = {}
    for each in every:
        alike.setdefault(each, []).append(each)
    return tuple(map(as_one, alike.values()))
