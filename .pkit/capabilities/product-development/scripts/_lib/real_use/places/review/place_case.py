"""What one run that judges a part of a field place is given (product-development DEC-017 point 2),
numbered: each subject of its share with all that is said of it, which of that the run judges and
which was judged before; the answers read for it; and the passages cited. How a file tells it is
`place_file`'s."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace

from _lib.real_use.places import field_place_keys
from _lib.real_use.places.field_place_keys import Judgeable
from _lib.real_use.places.review.place_ready import Ready
from _lib.real_use.places.review.place_subjects import Scope
from _lib.research.facts.fact_judging import Given
from _lib.research.facts.fact_passages import Passage


@dataclass(frozen=True)
class Line:
    """Something said of a subject, by its number in the run, and whether the run judges it."""

    number: int
    said: Judgeable
    judged: bool

    @property
    def is_mark(self) -> bool:
        return self.said.kind == field_place_keys.MARK


@dataclass(frozen=True)
class Of:
    """A subject as the run is given it: its number there, all said of it, and the answers, numbered
    through the run, after the number `answers_after`, each `thing` of them the number of this
    subject."""

    number: int
    ready: Ready
    lines: tuple[Line, ...]
    answers: tuple[Given, ...]
    answers_after: int


@dataclass(frozen=True)
class Case:
    """All one run is given."""

    scope: Scope
    of: tuple[Of, ...]

    @property
    def to_judge(self) -> tuple[Line, ...]:
        return tuple(line for each in self.of for line in each.lines if line.judged)

    @property
    def answers(self) -> tuple[Given, ...]:
        return tuple(answer for each in self.of for answer in each.answers)

    @property
    def cited(self) -> tuple[Passage, ...]:
        """Each passage that something the run judges cites, once."""
        slugs = dict.fromkeys(source.slug for line in self.to_judge for source in line.said.sources)
        return tuple(self.scope.passages[each] for each in slugs if each in self.scope.passages)


def of(scope: Scope, share: Sequence[Ready]) -> Case:
    """What the run that judges `share`, a part of the subjects of `scope`, is given."""
    found: list[Of] = []
    lines = answers = 0
    for number, ready in enumerate(share, start=1):
        asked = {each.key for each in ready.to_judge}
        found.append(
            Of(
                number=number,
                ready=ready,
                lines=tuple(
                    Line(at, each, each.key in asked)
                    for at, each in enumerate(ready.subject.said, start=lines + 1)
                ),
                answers=tuple(
                    replace(each, number=answers + each.number, thing=number)
                    for each in ready.basis.answers
                ),
                answers_after=answers,
            )
        )
        lines += len(ready.subject.said)
        answers += max((each.number for each in ready.basis.answers), default=0)
    return Case(scope, tuple(found))
