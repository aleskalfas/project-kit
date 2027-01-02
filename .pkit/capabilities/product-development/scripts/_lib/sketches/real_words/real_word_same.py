"""Lines of the research model that say the same of a thing, and so go by one name, as one line
(product-development DEC-020 point 5): as where two places of a book are written down apart, each
naming another thing it acted on, or a model was set aside for another that had the same words.
What they say is joined as `said_alike` does, and so is what else stands of them."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import replace
from itertools import chain

from _lib.real_use.takes_after import said_alike
from _lib.sketches.real_words.real_word import Line


def joined(lines: Iterable[Line]) -> tuple[Line, ...]:
    """`lines`, each name once, where its first stood."""
    by_name: dict[str, list[Line]] = {}
    for each in lines:
        by_name.setdefault(each.name, []).append(each)
    return tuple(each[0] if len(each) == 1 else _one(each) for each in by_name.values())


def _one(every: Sequence[Line]) -> Line:
    """The one line of `every`, which say the same: those that stand, or, where all are contested,
    all of them. It is said of each thing one of these is said of."""
    stand = [each for each in every if not each.contested]
    of = stand or every
    on = frozenset(chain.from_iterable(each.on for each in of))
    against_on = chain(
        *(each.contested_on for each in every),
        *(each.on for each in every if stand and each.contested),
    )
    said = [each.said for each in every]
    return replace(
        of[0],
        at=frozenset(chain.from_iterable(each.at for each in of)),
        said=said_alike.as_one(said),
        on=on,
        contested_on=frozenset(against_on) - on,
        against=frozenset(chain.from_iterable(each.against for each in of)),
        also_contested=said_alike.also_contested(said),
    )
