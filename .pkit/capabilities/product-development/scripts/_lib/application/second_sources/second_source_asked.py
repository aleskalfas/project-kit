"""What a search for a second source asks, and the name of the part of an exploration that asks it
(product-development DEC-003 point 5; DEC-005 point 2). The name alone says which thing was looked
for again, on which questions and of which models, such as
`second-source-fp-001-ut-003-worked-1-steps-2`. So once the part has its report, whose id holds the
name, what was asked is read from there, and nothing else is kept of it."""

from __future__ import annotations

import hashlib
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from _lib.common import ids
from _lib.research.facts import fact_questions

#: The question of a step of how the work ran, numbered by the field place the work ran at, and the
#: one of how a thing was worked, where its review names no question that is answered.
STEPS = "steps"
USE = "use-1"
_USED = "How is it worked or used, or how does it run?"

_OPENS = "second-source"
_TOKEN = r"[a-z]+-[0-9]+(?:-of-[0-9a-f]{6})?"
_NAME = re.compile(
    rf"{_OPENS}-fp-(?P<place>[0-9]+)-ut-(?P<thing>[0-9]+)-(?P<asked>{_TOKEN}(?:-{_TOKEN})*)"
)


@dataclass(frozen=True)
class Sought:
    """What was looked for again: a used thing, by its field place's number and its own, and what
    was asked of it, each as `token` writes it."""

    thing: tuple[int, int]
    asked: frozenset[str]


def token(question: str, models: Iterable[str]) -> str:
    """What a name says of `question`, asked of `models`, by their ids, none for no model. The
    models stand as a digest, so that a name stays short however many there are."""
    named = ",".join(sorted(set(models)))
    of = f"-of-{hashlib.sha256(named.encode('utf-8')).hexdigest()[:6]}" if named else ""
    return f"{question}{of}"


def name(thing_id: str, asked: Iterable[str]) -> str:
    """The name of the part that asks `asked`, each as `token` writes it, of the used thing
    `thing_id`."""
    place, thing = numbers(thing_id)
    digits = ids.DIGITS
    return "-".join((_OPENS, f"fp-{place:0{digits}d}", f"ut-{thing:0{digits}d}", *asked))


def read(part: str) -> Sought | None:
    """What the part named `part` looked for again, None where it is no such part."""
    found = _NAME.fullmatch(part)
    if found is None:
        return None
    asked = frozenset(re.findall(_TOKEN, found["asked"]))
    return Sought((int(found["place"]), int(found["thing"])), asked)


def numbers(thing_id: str) -> tuple[int, int]:
    """The number of the field place of the used thing `thing_id`, and the thing's own there."""
    thing = ids.read_used_thing(thing_id)
    if thing is None:
        raise ValueError(f"{thing_id} is no id of a used thing")
    return place_number(thing.place), thing.number


def place_number(place_id: str) -> int:
    """The number of the field place `place_id`."""
    place = ids.read_numbered(place_id)
    if place is None:
        raise ValueError(f"{place_id} is no id of a field place")
    return place.number


def of_a_part(part: str, answered: Iterable[str]) -> str:
    """The question a statement under `part` of a used thing answers: the first of those its review
    says are `answered`, or else the one the part stands for."""
    known = _words()
    found = next((each for each in answered if each in known and _is_of_a_thing(each)), None)
    if found is not None:
        return found
    own = list(fact_questions.OF_PLACE[fact_questions.PART])
    return f"{fact_questions.PART}-{own.index(part) + 1}" if part in own else USE


def of_a_step(place_id: str) -> str:
    """The question a step of how the work ran at the field place `place_id` answers."""
    return f"{STEPS}-{place_number(place_id)}"


def words(question: str, place_names: Mapping[int, str]) -> str:
    """How `question` is asked, by the names of the field places, each by its number. It says
    nothing of any answer."""
    kind, _, number = question.rpartition("-")
    if kind == STEPS:
        where = place_names.get(int(number))
        at = f"As the work ran at “{where}”" if where else "As the work ran"
        return f"{at}, what was done with it, by whom, and in which order?"
    return _words()[question]


def _words() -> dict[str, str]:
    return {**fact_questions.by_name(), USE: _USED}


def _is_of_a_thing(question: str) -> bool:
    return fact_questions.kind_of(question) != fact_questions.ACCOUNT
