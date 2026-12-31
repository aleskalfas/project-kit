"""One call of the reading of a product's passages (DEC-015 points 3 and 8): the runs its time and
the person's yes have room for, what each came to kept as soon as it ended, and what the call came
to in all, for the command to tell."""

from __future__ import annotations

import time
from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from pathlib import Path

from _lib.common.looking_run import NO_TIME
from _lib.research.facts import fact_readings, fact_reviewer
from _lib.research.facts.fact_answers import Said
from _lib.research.facts.fact_limits import FactLimits
from _lib.research.facts.fact_plan import Asked
from _lib.research.facts.fact_reviewer import NotRead
from _lib.research.facts.fact_tries import Tries
from _lib.research.facts.fact_yes import Yes


@dataclass
class Came:
    """What the runs of one call came to: what each that ended `said`; the slugs of the passages an
    answer was dropped from for its quote, which are `quoted_again`; those that go into smaller
    files, since theirs was too much for one run; those that may say `more` than a run gives; how
    many runs were `cut` off by their time; those that failed, each with why; and whether the
    person interrupted the call."""

    said: list[Said] = field(default_factory=list)
    quoted_again: set[str] = field(default_factory=set)
    in_smaller: set[str] = field(default_factory=set)
    more: set[str] = field(default_factory=set)
    cut: int = 0
    failed: list[tuple[Asked, NotRead]] = field(default_factory=list)
    interrupted: bool = False

    @property
    def broke_off(self) -> bool:
        """Whether something went wrong. That passages are left, or go into smaller files, is
        nothing wrong."""
        return self.interrupted or bool(self.failed)

    def not_read(self) -> Counter[str]:
        """How many passages the runs that failed were for, by why."""
        found: Counter[str] = Counter()
        for asked, why in self.failed:
            found[str(why)] += len(asked.passages)
        return found


def read(
    root: Path, product: str, runs: Sequence[Asked], yes: Yes, tries: Tries, limits: FactLimits
) -> Came:
    """Have as many of `runs` read as the time of one call and what is left of the person's `yes`
    have room for. No lock is held while an agent reads."""
    came = Came()

    def pay(asked: Asked) -> None:
        yes.pay(asked.cents(limits))

    def keep(asked: Asked, said: Said | None) -> None:
        several = len(asked.passages) > 1
        slugs = {each.slug for each in asked.passages}
        smaller = limits.bytes_after(asked.size)
        if said is None:
            tries.cut_off(asked.things, asked.passages, smaller)
            came.cut += 1
        else:
            parts = fact_reviewer.parts(product, asked, said, tries)
            fact_readings.keep_waiting(root, product, parts)
            too_much = said.full and several
            tries.came(parts, asked.passages, smaller if too_much else None)
            came.said.append(said)
            came.more |= _marked(each.more.values() for each in parts)
            if not too_much:
                came.quoted_again |= _marked(each.again.values() for each in parts)
        if several and (said is None or said.full):
            came.in_smaller |= slugs

    by = time.monotonic() + limits.call
    paid_for = _covered(runs, yes, limits)
    try:
        missing = fact_reviewer.read_all(root, paid_for, by, limits, pay, keep)
    except KeyboardInterrupt:
        came.interrupted = True
    else:
        came.failed = [(paid_for[at], why) for at, why in missing.items() if why.why != NO_TIME]
    return came


def _covered(runs: Iterable[Asked], yes: Yes, limits: FactLimits) -> list[Asked]:
    """The first of `runs` that what is left of `yes` covers together."""
    found: list[Asked] = []
    cents = 0.0
    for each in runs:
        cents += each.cents(limits)
        if not yes.covers(cents):
            break
        found.append(each)
    return found


def _marked(held: Iterable[Iterable[frozenset[str]]]) -> set[str]:
    return {slug for of_thing in held for slugs in of_thing for slug in slugs}
