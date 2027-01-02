"""What stands at one level, in one shape for whatever has levels (product-development DEC-021): its
own first, and under it what is said of other levels, each by whose it is, never mixed. It is plain
data: who makes it decides what stands how, and who shows it works out nothing."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Generic, TypeVar

T = TypeVar("T")

#: What another level is to the one looked from: one more general, at any distance; a device built
#: into it; or one of those that are one of it, a tie away.
GENERAL = "general"
DEVICE = "device"
EXAMPLE = "example"
_RELATIONS = (GENERAL, DEVICE, EXAMPLE)

#: How something stands at a level: it is the level's own; it comes down by itself from a more
#: general one; it is said of a more general one, and nobody knows whether it holds here; it is said
#: of a more general one, where this level, or one nearer to it, says its own in its place, or where
#: this level had none, though never because a nearer one had none; it is of a device built in; or
#: it was seen in one of those that are one of it.
OWN = "own"
COMES_DOWN = "comes-down"
IN_GENERAL = "in-general"
STANDS_ASIDE = "stands-aside"
BUILT_IN = "built-in"
SEEN_IN_ONE = "seen-in-one"


@dataclass(frozen=True)
class Related:
    """Another level whose facts are shown at the one looked from: its id and its name, what it is
    to that one, how many ties away, and the worst verdict on the ties between the two, None where
    no review judges such a tie."""

    id: str
    name: str
    relation: str
    away: int
    judged: str | None


@dataclass(frozen=True)
class Stands(Generic[T]):
    """Something that stands at a level: what; whose it is, the nearest first, nobody else's where
    it is the level's own; how it stands there; and whether its review goes against it."""

    what: T
    whose: tuple[Related, ...]
    standing: str
    contested: bool

    @property
    def relation(self) -> str | None:
        """What the nearest of those it is of is to this level, None where it is its own."""
        return self.whose[0].relation if self.whose else None


@dataclass(frozen=True)
class At(Generic[T]):
    """All that stands at a level, in the order it is told."""

    stands: tuple[Stands[T], ...]

    @property
    def own(self) -> tuple[T, ...]:
        """What is of the level itself, what is contested among it."""
        return tuple(each.what for each in self.stands if each.relation is None)

    @property
    def through(self) -> tuple[Stands[T], ...]:
        """What is said of other levels."""
        return tuple(each for each in self.stands if each.relation is not None)

    def counts(self, relation: str | None) -> bool:
        """Whether something of this `relation`, None for the level's own, is not contested."""
        return any(each.relation == relation and not each.contested for each in self.stands)


def in_order(related: Iterable[Related]) -> tuple[Related, ...]:
    """`related`, the more general first, then the devices, then the examples, the nearest of each
    before the others."""
    return tuple(sorted(related, key=_order))


def told(stands: Iterable[Stands[T]]) -> At[T]:
    """All that `stands` at a level, in the order it is told: its own, then each more general level,
    the nearest first, what is of a device, and what was seen in one of them. What is contested
    comes after all that is not, so that it never stands above it."""

    def order(each: Stands[T]) -> tuple[bool, int, int]:
        return each.contested, *(_order(each.whose[0]) if each.whose else (-1, 0))

    return At(tuple(sorted(stands, key=order)))


def _order(each: Related) -> tuple[int, int]:
    return _RELATIONS.index(each.relation), each.away
