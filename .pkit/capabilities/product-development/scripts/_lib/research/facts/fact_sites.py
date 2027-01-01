"""On how many sites something stands that passages say (product-development DEC-017 point 5), for
whoever holds the passages, whatever they back. Nothing kept with a passage names the work it comes
from, so passages of one site count as one, and so do those that largely share their words. Too few
misleads less than too many."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass


@dataclass(frozen=True)
class Backing:
    """A passage that says something: the address it was read at, its words, and the models it says
    it of, by their ids, none where nobody asks of which."""

    address: str
    words: str
    models: frozenset[str] = frozenset()


def counted(said_by: Iterable[Backing], models: Iterable[str] = ()) -> int:
    """On how many sites something stands that the passages `said_by` say. Where it is said of
    `models`, by their ids, each is counted by the passages that say it of that one, and the fewest
    is given."""
    raise NotImplementedError
