"""What is left to read of a product's passages for some real things, shared over runs, one file
each, and what that costs at most (DEC-015 points 3 and 8), so that the person knows it before any
run starts. A file that was too much for its run, cut off by its time or with as many answers as one
may give, is never planned again as it was: what it held goes into smaller ones."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace

from _lib.research.facts import fact_passages
from _lib.research.facts.fact_limits import FactLimits
from _lib.research.facts.fact_passages import Passage
from _lib.research.facts.fact_questions import Thing
from _lib.research.facts.fact_readings import Reading
from _lib.research.facts.fact_tries import Tries


@dataclass(frozen=True)
class Wanted:
    """What is to be read: the `things` it is read for, the product's `readings` by their things'
    keys, its `passages` by their slugs, and what earlier `tries` of them came to."""

    things: Sequence[Thing]
    readings: Mapping[str, Reading]
    passages: Mapping[str, Passage]
    tries: Tries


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
        """What the run costs at most, in US cents, by the whole file it opens."""
        file = fact_passages.file_of(self.passages, fact_passages.new_code())
        return limits.cents_of(len(file.encode("utf-8")))


@dataclass(frozen=True)
class Plan:
    """The runs the sum of one yes is worked out for, and the passages past them."""

    runs: tuple[Asked, ...]
    past: tuple[Passage, ...]

    @property
    def passages(self) -> int:
        """How many passages are left to read."""
        return self.in_the_sum + len(self.past)

    @property
    def in_the_sum(self) -> int:
        """How many of them the runs read that the sum is worked out for."""
        return sum(len(each.passages) for each in self.runs)


@dataclass(frozen=True)
class Price:
    """What one yes to some runs is given for, with room to read again what was too much for one:
    what they cost at most, in US cents, and about how many minutes they take."""

    cents: float
    minutes: int


def unread(wanted: Wanted) -> set[str]:
    """The slugs of the passages not read, or left to read again, for one of the things `wanted`."""
    return {slug for _, of_thing in _left(wanted) for slugs in of_thing.values() for slug in slugs}


def given_up(wanted: Wanted) -> list[str]:
    """The slugs of the passages not read for one of the things `wanted`, for which no run is asked
    any more under the yes that stands."""
    left = _left(wanted)
    return [
        slug
        for slug, passage in wanted.passages.items()
        if any(
            slug in slugs and wanted.tries.given_up(thing, kind, passage)
            for thing, of_thing in left
            for kind, slugs in of_thing.items()
        )
    ]


def planned(wanted: Wanted, limits: FactLimits, *, anew: bool) -> Plan:
    """What is left to read of what is `wanted`, shared over runs: one asks only for what its
    passages were not read for. Those given up on are among them only where a yes is given `anew`.
    The passages that hold a thing's name go first, so that they are not the ones a limit leaves
    out."""
    together: dict[tuple[tuple[str, tuple[str, ...]], ...], list[tuple[Passage, int]]] = {}
    by_key = {each.key: each for each in wanted.things}
    left = _left(wanted)
    for passage in wanted.passages.values():
        needs = tuple(
            (thing.key, kinds)
            for thing, of_thing in left
            if (
                kinds := tuple(
                    kind
                    for kind, slugs in of_thing.items()
                    if passage.slug in slugs
                    and (anew or not wanted.tries.given_up(thing, kind, passage))
                )
            )
        )
        if needs:
            most = min(
                _most(wanted, by_key[key], kind, passage, limits)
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
    """What a yes to `runs` is given for. The minutes are those of calls that each take their whole
    time: more calls, each a short one, may be needed where a file is split anew several times."""
    more = 1 + limits.share_again
    calls = math.ceil(len(runs) * more / limits.runs_a_call)
    return Price(
        cents=sum(each.cents(limits) for each in runs) * more,
        minutes=math.ceil(calls * limits.call / 60),
    )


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


def _left(wanted: Wanted) -> list[tuple[Thing, dict[str, set[str]]]]:
    """Each thing `wanted`, with the slugs of the passages not read for it, by the kind of the
    questions."""
    return [
        (each, _unread(each, wanted.readings.get(each.key), wanted.passages))
        for each in wanted.things
    ]


def _most(wanted: Wanted, thing: Thing, kind: str, passage: Passage, limits: FactLimits) -> int:
    """How many bytes the file that `passage` is next read in for `thing` may hold."""
    known = wanted.tries.most(thing, kind, passage)
    if known is not None:
        return known
    reading = wanted.readings.get(thing.key)
    is_again = reading is not None and passage.slug in reading.again.get(kind, ())
    return limits.file_bytes_again if is_again else limits.file_bytes


def _only(thing: Thing, kinds: Sequence[str]) -> Thing:
    return replace(thing, asked={kind: thing.asked[kind] for kind in kinds})


def _names_one(passage: Passage, things: Sequence[Thing]) -> bool:
    return any(passage.holds(each.name) for each in things)
