"""The real things a reading is asked for, as the command is given them, each a name, a few words
that say which thing is meant, and the sets of questions that fit it. For a sketch the words say
what it is for (DEC-015 point 3). For a field place they say only what it is, such as "a garment",
since the place's draft says what it was for, and its account is one more thing (DEC-017 point 1).
A reading is kept by its thing's name alone, so two things of one name are told apart here by what
they are."""

from __future__ import annotations

import shlex
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from _lib.common.plain_text import one_line
from _lib.common.writes import Refused
from _lib.research.facts import fact_questions
from _lib.research.facts.fact_limits import FactLimits
from _lib.research.facts.fact_questions import Thing
from _lib.research.facts.fact_readings import Reading

#: What the reviewer is told a place's account is of.
A_PLACE = "a place or a role where people worked, and how the work ran there"


@dataclass(frozen=True)
class _Given:
    name: str
    words: str
    sets: tuple[str, ...]


def of_sketch(given: Sequence[Sequence[str]], limits: FactLimits) -> list[Thing]:
    """The things `given` for a sketch. Raises Refused where one is not given whole, or is given
    twice, or they are more than one call takes."""
    _refuse_too_many(len(given), limits)
    skill = fact_questions.by_kind()
    read = [_read(each, "what it is for", limits.purpose, limits) for each in given]
    return _once(
        [Thing(each.name, each.words, None, {s: skill[s] for s in each.sets}) for each in read]
    )


def of_place(
    given: Sequence[Sequence[str]], account: str | None, limits: FactLimits
) -> list[Thing]:
    """The used things `given` of a field place and, where the name of the place is given for it,
    its `account`, the first. Raises Refused as `of_sketch` does."""
    _refuse_too_many(len(given) + (account is not None), limits)
    things = []
    if account is not None:
        name = one_line(account)
        _fits("name", name, name, limits.name)
        things.append(Thing(name, None, A_PLACE, fact_questions.for_place((), account=True)))
    for each in (_read(each, "what it is", limits.what, limits) for each in given):
        asked = fact_questions.for_place(each.sets, account=False)
        things.append(Thing(each.name, None, each.words, asked))
    return _once(things)


def refuse_another(things: Sequence[Thing], readings: Mapping[str, Reading]) -> None:
    """Raise Refused where a reading of the same name was made for something else than one of
    `things`, by what each is said to be."""
    for thing in things:
        kept = readings.get(thing.key)
        if thing.what is None or kept is None or kept.what is None:
            continue
        if one_line(kept.what).casefold() != thing.what.casefold():
            raise Refused(
                f'`{thing.name}` was read for as "{kept.what}", and not as "{thing.what}". Where '
                f"it is the same thing, say what it is in those first words. Where it is another, "
                f"the two cannot share one reading: give one a name of its own at its place"
            )


def maybe_others(things: Sequence[Thing], readings: Mapping[str, Reading]) -> list[str]:
    """That a reading of the same name as one of `things` may be another thing's, since it was told
    what its thing is for, and this one what it is, or the other way round; a line for each."""
    return [
        f"`{thing.name}` was read for before, told another way. "
        f"{fact_questions.told(kept.purpose, kept.what)}. What is read now joins that, so where "
        f"yours is another thing, give it a name of its own first."
        for thing in things
        if (kept := readings.get(thing.key)) is not None
        and (kept.what if thing.what is not None else kept.purpose) is None
    ]


def kept_words(things: Sequence[Thing], readings: Mapping[str, Reading]) -> list[str]:
    """That a thing keeps what it was first said to be for, where that differs; a line for each."""
    return [
        f"`{thing.name}` keeps what it was said to be for when it was first read: {kept.purpose}."
        for thing in things
        if (kept := readings.get(thing.key)) is not None
        and None not in (kept.purpose, thing.purpose)
        and kept.purpose != thing.purpose
    ]


def _refuse_too_many(number: int, limits: FactLimits) -> None:
    if number > limits.things:
        raise Refused(
            f"one call reads for {limits.things} real things at the most, a place's account among "
            f"them, not {number}: ask for the others in a call of their own"
        )


def _read(given: Sequence[str], says: str, most: int, limits: FactLimits) -> _Given:
    """The thing `given`, its words, which say `says`, in `most` characters at the most."""
    named = ", ".join(f"`{kind}`" for kind in fact_questions.KINDS)
    form = f'`--thing "<name>" "<{says}>" <questions>...`, the questions among {named}'
    words = [one_line(each) for each in given]
    if len(words) < 3 or not all(words) or set(words[2:]) - set(fact_questions.KINDS):
        raise Refused(f"a thing is given as {form}, and not as {' '.join(map(shlex.quote, given))}")
    name, told, *sets = words
    _fits("name", name, name, limits.name)
    _fits(f"words that say {says}", told, name, most)
    return _Given(name, told, tuple(dict.fromkeys(sets)))


def _fits(part: str, words: str, name: str, most: int) -> None:
    if len(words) > most:
        raise Refused(
            f"`{name[:most]}`: its {part} came to {len(words)} characters, and {most} is the most, "
            f"since the reviewer is told which thing is meant, and no claim of how it was"
        )


def _once(things: list[Thing]) -> list[Thing]:
    twice = [key for key, many in Counter(each.key for each in things).items() if many > 1]
    if twice:
        raise Refused(
            f"`{twice[0]}` is given twice: name each thing once, with all its questions, and where "
            f"a place and a thing at it, or two things, share a name, give one a name of its own"
        )
    return things
