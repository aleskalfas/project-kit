"""The things an agent named in a field picture, read back from its description (DEC-013 points 1
and 2): each by its name, how the agent knows it and how sure it is, where it lies on the picture,
and its number. A number is worked out here, from the description alone, each time it is read, and
is never stored. The page of a report's pictures and `show` both take it from here, so the person
and the guide mean the same thing by "number 2"."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from itertools import count
from typing import Any

from _lib.common.plain_text import capital, one_line
from _lib.pictures.looking import picture_description as form

_KNOWN = {
    "seen": "seen",
    "read": "read on it",
    "caption": "taken from the caption",
    "recognised": "recognised",
}
_SURE = {"sure": "sure", "fairly": "fairly sure", "guess": "a guess"}


@dataclass(frozen=True)
class Thing:
    """One thing the agent that looked names in a picture: its name; how the agent knows it, and
    how sure it is, each as the description says it; the points it lies at, each across and down in
    thousandths of the picture, none where the agent gave none; and its number, which it has where
    it has a point."""

    name: str
    known: str
    sure: str
    points: tuple[tuple[int, int], ...]
    number: int | None = None

    @property
    def clear(self) -> bool:
        """Whether it is clearly there. What only the caption tells, and a guess, are not."""
        return _is_clear(self.known, self.sure)

    @property
    def how(self) -> str:
        """How the agent knows it and how sure it is, where that is not simply that it saw it,
        empty where it is."""
        said = [_KNOWN[self.known]] if self.known != "seen" else []
        if self.sure != "sure":
            said.append(_SURE[self.sure])
        return ", ".join(said)


def of(description: Mapping[str, Any]) -> tuple[Thing, ...]:
    """The things `description` names: those with a number first, by it, then the others, as the
    description has them. The numbers run through what is clearly there, then on through what is
    less sure. Raises KeyError, TypeError, ValueError or AttributeError where the description has
    another shape than its schema's."""
    things = description[form.THINGS]
    numbers = count(1)
    placed = [each for each in things if each.get(form.AT)]
    placed.sort(key=lambda each: not _is_clear(each[form.KNOWN], each[form.SURE]))
    return (
        *(_thing(each, next(numbers)) for each in placed),
        *(_thing(each) for each in things if not each.get(form.AT)),
    )


def called(name: str) -> str:
    """The name of a thing as all that tells of it writes it, from the `name` a file holds. So the
    name a person copies from the page is the description's, though an earlier one opens small."""
    return capital(one_line(name))


def told(things: Iterable[Thing], *, numbered: bool) -> str:
    """The `things` in one line, as `each_told` tells them."""
    return "; ".join(each_told(things, numbered=numbered))


def each_told(things: Iterable[Thing], *, numbered: bool) -> tuple[str, ...]:
    """Each of `things` with how the agent knows it and how sure it is, and after its number where
    they are `numbered`."""
    return tuple(
        f"{f'{each.number} ' if numbered and each.number else ''}{each.name} "
        f"({_KNOWN[each.known]}, {_SURE[each.sure]})"
        for each in things
    )


def _is_clear(known: str, sure: str) -> bool:
    return known != "caption" and sure != "guess"


def _thing(thing: Mapping[str, Any], number: int | None = None) -> Thing:
    known, sure, points = thing[form.KNOWN], thing[form.SURE], thing.get(form.AT) or ()
    if known not in _KNOWN or sure not in _SURE or not all(map(form.is_point, points)):
        raise ValueError(f"{known}, {sure}, {points}")
    places = tuple((across, down) for across, down in points)
    return Thing(called(thing[form.NAME]), known, sure, places, number)
