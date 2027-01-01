"""Walks over what leads to what among a product's records, such as from a thing to what it was made
of, or from a model to what it is one of. Each record is reached once, so a circle a hand edit made
ends every walk; whoever holds the records to a rule finds the circle itself by `circle`."""

from __future__ import annotations

from collections.abc import Callable, Iterable

#: What a record leads to directly, by the ids of both, in order.
Following = Callable[[str], Iterable[str]]


def beneath(start: str, following: Following) -> tuple[str, ...]:
    """All that `start` leads to, at any depth, each followed by what it leads to itself; `start`
    never among it."""
    found: dict[str, None] = {}
    waiting = [*following(start)][::-1]
    while waiting:
        each = waiting.pop()
        if each != start and each not in found:
            found[each] = None
            waiting += [*following(each)][::-1]
    return tuple(found)


def ways(start: str, following: Following) -> dict[str, tuple[str, ...]]:
    """All that `start` leads to, the nearest first, each with the shortest way to it: what is
    passed, and it itself, so that the way's length says how far it is."""
    return {each: way for each, way in _reached(start, following).items() if each != start}


def circle(start: str, following: Following) -> tuple[str, ...] | None:
    """The shortest way from `start` back to itself, None where there is none."""
    return _reached(start, following).get(start)


def _reached(start: str, following: Following) -> dict[str, tuple[str, ...]]:
    found: dict[str, tuple[str, ...]] = {}
    layer: list[tuple[str, tuple[str, ...]]] = [(start, ())]
    while layer:
        beyond: list[tuple[str, tuple[str, ...]]] = []
        for each, way in layer:
            for other in following(each):
                if other not in found:
                    found[other] = (*way, other)
                    beyond.append((other, found[other]))
        layer = [(each, way) for each, way in beyond if each != start]
    return found
