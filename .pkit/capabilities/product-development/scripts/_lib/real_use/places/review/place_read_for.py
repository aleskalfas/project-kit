"""What was read of the things of a field place that is to be judged (product-development DEC-017
points 1 and 2), and which of them nothing was read for. A reading is found by its thing's name
alone, and no program can tell whether another thing of that name was meant. So whoever is asked is
told what each was read for as, and where another thing of the product has the same name."""

from __future__ import annotations

import shlex
from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from pathlib import Path

from _lib.common.plain_text import one_line
from _lib.real_use.places import field_place_to_read
from _lib.real_use.places.field_place_reviews import NotReviewed
from _lib.real_use.places.review.place_subjects import Scope, Subject
from _lib.research.facts import fact_no_review, fact_questions
from _lib.research.facts.fact_limits import FactLimits
from _lib.research.facts.fact_no_review import NoReview
from _lib.research.facts.fact_readings import Reading


@dataclass(frozen=True)
class ReadFor:
    """What there is to judge by: the `readings` of the product, by their things' keys; the subjects
    that can be judged by them; and, by its number, why each of the others cannot."""

    readings: Mapping[str, Reading]
    subjects: tuple[Subject, ...]
    without: Mapping[int | None, NotReviewed]


def of(
    root: Path, scope: Scope, readings: Mapping[str, Reading], on: str, limits: FactLimits
) -> ReadFor:
    """What was read for the subjects of `scope`. One for which reading was tried on the day `on`
    and gave nothing cannot be judged. Raises Refused, with the command that has them read, where
    nobody tried to read for one yet."""
    if not scope.passages:
        why = fact_no_review.no_passages(scope.product)
        return ReadFor(readings, (), dict.fromkeys((s.number for s in scope.subjects), _none(why)))
    subjects: list[Subject] = []
    without: dict[int | None, NotReviewed] = {}
    unread: dict[str, str] = {}
    for subject in scope.subjects:
        left = {
            fact_questions.key_of(name): name
            for name, own in _needs(subject)
            if not field_place_to_read.was_read(readings.get(fact_questions.key_of(name)), own)
        }
        if not left:
            subjects.append(subject)
        elif (why := fact_no_review.tried(root, scope.product, left, on)) is not None:
            without[subject.number] = _none(why)
        else:
            unread |= left
    how = _how(scope, list(unread.values()), limits)
    fact_no_review.refuse_unread(root, scope.product, unread, on, how)
    return ReadFor(readings, tuple(subjects), without)


def _none(why: NoReview) -> NotReviewed:
    return NotReviewed(why.why, why.words)


def _needs(subject: Subject) -> Iterator[tuple[str, str]]:
    """Each name a reading is needed of to judge `subject`, with the set of questions that makes it
    one for a field place."""
    yield subject.name, fact_questions.PART if subject.thing else fact_questions.ACCOUNT
    for each in subject.gone:
        yield each.name, fact_questions.PART


def _how(scope: Scope, names: list[str], limits: FactLimits) -> str:
    """The command that has the passages read for `names`, as many as one call takes."""
    account = scope.place.name in names
    things = [each for each in names if each != scope.place.name]
    words = ["pkit product research read-passages", scope.product, "--place", scope.place.id]
    if account:
        words.append("--account")
    for each in things[: limits.things - account]:
        words.append(f'--thing {shlex.quote(one_line(each))} "<what it is>" worked|runs|neither')
    return " ".join(words)


# --- whether another thing of the name was meant --------------------------------------------------


def told(scope: Scope, read: ReadFor) -> list[str]:
    """What each used thing judged by what was read was read for as, and which of them share a name
    with a thing at another place, a line each."""
    lines = []
    things = [thing for each in read.subjects for thing in (each.thing, *each.gone) if thing]
    for thing in things:
        reading = read.readings[fact_questions.key_of(thing.name)]
        sketch = f"; and for a sketch, as used for: {reading.purpose}" if reading.purpose else ""
        lines.append(f"`{one_line(thing.name)}` was read for as: {reading.what}{sketch}.")
        if others := _named_alike(scope, thing.id, thing.name):
            lines.append(
                f"At {' and '.join(others)} stands a thing named `{one_line(thing.name)}` too, and "
                f"the two share what was read. Where they are two things, give one a name of its "
                f"own, and have it read for."
            )
    return lines


def _named_alike(scope: Scope, thing_id: str, name: str) -> list[str]:
    key = fact_questions.key_of(name)
    return [
        f"`{one_line(place.name)}`"
        for place in scope.places
        if place.set_aside is None and place.id != scope.place.id
        for each in place.in_use
        if each.id != thing_id and fact_questions.key_of(each.name) == key
    ]
