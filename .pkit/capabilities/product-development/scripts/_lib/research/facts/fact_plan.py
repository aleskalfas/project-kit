"""What is left to read of a product's passages for some real things, shared over runs, one file
each, and what that costs at most (DEC-015 points 3 and 8), so that the person knows it before any
run starts. A file that was too much for its run, cut off by its time or with as many answers as one
may give, is never planned again as it was: what it held goes into smaller ones."""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, replace

from _lib.research.facts import fact_passages
from _lib.research.facts.fact_limits import FactLimits
from _lib.research.facts.fact_passages import Passage
from _lib.research.facts.fact_questions import Thing
from _lib.research.facts.fact_readings import Reading
from _lib.research.facts.fact_tries import Tries


@dataclass(frozen=True)
class Asked:
    """What one run is asked: the things, each with the questions still to answer from these
    passages, and the passages of its file."""

    things: tuple[Thing, ...]
    passages: tuple[Passage, ...]

    @property
    def size(self) -> int:
        """How many bytes of its file give the passages."""
        return fact_passages.size_of(self.passages)

    def cents(self, limits: FactLimits) -> float:
        """What the run costs at most, in US cents."""
        return limits.cents_of(self.size)

    def in_smaller(self, limits: FactLimits) -> list[Asked]:
        """The runs that read again what this one was asked, once its file was too much for it."""
        most = limits.bytes_after(self.size)
        files = fact_passages.shared_out((each, most) for each in self.passages)
        return [replace(self, passages=file) for file in files]


@dataclass(frozen=True)
class Plan:
    """The runs the sum of one yes is worked out for, and the passages past them."""

    runs: tuple[Asked, ...]
    past: tuple[Passage, ...]

    @property
    def passages(self) -> int:
        """How many passages are left to read."""
        return sum(len(each.passages) for each in self.runs) + len(self.past)


@dataclass(frozen=True)
class Price:
    """What some runs take at most: how many they are, what they cost, in US cents, how many calls
    of the command they need, and how many minutes these last."""

    runs: int
    cents: float
    calls: int
    minutes: int


def unread(
    things: Iterable[Thing], readings: Mapping[str, Reading], passages: Mapping[str, Passage]
) -> set[str]:
    """The slugs of the passages not read, or left to read again, for one of `things`."""
    left = (_unread(each, readings.get(each.key), passages) for each in things)
    return {slug for of_thing in left for slugs in of_thing.values() for slug in slugs}


def given_up(
    things: Sequence[Thing],
    readings: Mapping[str, Reading],
    passages: Mapping[str, Passage],
    tries: Tries,
) -> list[str]:
    """The slugs of the passages not read for one of `things`, for which no run is asked any
    more."""
    left = [(each, _unread(each, readings.get(each.key), passages)) for each in things]
    return [
        slug
        for slug, passage in passages.items()
        if any(
            slug in slugs and tries.given_up(thing, kind, passage)
            for thing, of_thing in left
            for kind, slugs in of_thing.items()
        )
    ]


def planned(
    things: Sequence[Thing],
    readings: Mapping[str, Reading],
    passages: Mapping[str, Passage],
    tries: Tries,
    limits: FactLimits,
) -> Plan:
    """What is left to read of `passages` for `things`, by the `readings` there are and what earlier
    `tries` came to, shared over runs: one asks only for what its passages were not read for. The
    passages that hold a thing's name go first, so that they are not the ones a limit leaves out."""
    together: dict[tuple[tuple[str, tuple[str, ...]], ...], list[tuple[Passage, int]]] = {}
    by_key = {each.key: each for each in things}
    left = [(each, _unread(each, readings.get(each.key), passages)) for each in things]
    for passage in passages.values():
        needs = tuple(
            (thing.key, kinds)
            for thing, of_thing in left
            if (
                kinds := tuple(
                    kind
                    for kind, slugs in of_thing.items()
                    if passage.slug in slugs and not tries.given_up(thing, kind, passage)
                )
            )
        )
        if needs:
            most = min(
                _most(by_key[key], kind, passage, readings.get(key), tries, limits)
                for key, kinds in needs
                for kind in kinds
            )
            together.setdefault(needs, []).append((passage, most))

    runs: list[Asked] = []
    for needs, wanting in together.items():
        asked = tuple(_only(by_key[key], kinds) for key, kinds in needs)
        # Those that may stand in a file as large come together, so that files are filled.
        wanting.sort(key=lambda each, of=asked: (not _names_one(each[0], of), -each[1]))
        runs += [Asked(asked, file) for file in fact_passages.shared_out(wanting)]
    runs.sort(key=lambda run: not _names_one(run.passages[0], run.things))
    past = tuple(each for run in runs[limits.files :] for each in run.passages)
    return Plan(tuple(runs[: limits.files]), past)


def price(runs: Sequence[Asked], limits: FactLimits) -> Price:
    """What `runs` take at the most."""
    calls = math.ceil(len(runs) / limits.runs_a_call)
    return Price(
        runs=len(runs),
        cents=sum(each.cents(limits) for each in runs),
        calls=calls,
        minutes=_minutes(calls, limits),
    )


def price_with_again(runs: Sequence[Asked], limits: FactLimits) -> Price:
    """What `runs` take at the most where as many of them as a yes has room for, the dearest to read
    again, were too much, and what they held is read again. A call that has room for more runs than
    are left takes them all, and each such call leaves smaller files alone, so there are no more of
    them than a file can be split anew."""
    again = sorted(
        (each.in_smaller(limits) for each in runs),
        key=lambda smaller: sum(each.cents(limits) for each in smaller),
        reverse=True,
    )
    many = math.ceil(len(runs) * limits.share_again)
    whole = price([*runs, *(each for smaller in again[:many] for each in smaller)], limits)
    splits = max((_splits(each, limits) for each in runs), default=0)
    calls = min(whole.runs, whole.calls + splits)
    return replace(whole, calls=calls, minutes=_minutes(calls, limits))


def _minutes(calls: int, limits: FactLimits) -> int:
    return math.ceil(calls * limits.call / 60)


def _splits(run: Asked, limits: FactLimits) -> int:
    """How often what `run` reads may be read again at the most, the second run on a passage alone
    among them."""
    if len(run.passages) == 1:
        return 1
    return 1 + max(_splits(each, limits) for each in run.in_smaller(limits))


def _unread(
    thing: Thing, reading: Reading | None, passages: Mapping[str, Passage]
) -> dict[str, set[str]]:
    """The slugs of the passages not read for `thing`, by the kind of the questions."""
    if reading is None:
        return {kind: set(passages) for kind in thing.asked}
    return {
        kind: {each.slug for each in reading.unread(kind, questions, passages)}
        for kind, questions in thing.asked.items()
    }


def _most(
    thing: Thing,
    kind: str,
    passage: Passage,
    reading: Reading | None,
    tries: Tries,
    limits: FactLimits,
) -> int:
    """How many bytes the file that `passage` is next read in may hold."""
    known = tries.most(thing, kind, passage)
    if known is not None:
        return known
    is_again = reading is not None and passage.slug in reading.again.get(kind, ())
    return limits.file_bytes_again if is_again else limits.file_bytes


def _only(thing: Thing, kinds: Sequence[str]) -> Thing:
    return replace(thing, asked={kind: thing.asked[kind] for kind in kinds})


def _names_one(passage: Passage, things: Sequence[Thing]) -> bool:
    return any(passage.holds(each.name) for each in things)
