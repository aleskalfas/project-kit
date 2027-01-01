"""What a run that judges a field place says of a statement beside its verdict, held to its form
(product-development DEC-020 point 2; DEC-021 point 2): whether it is said of what its source speaks
of, and of each used thing it names whether the passages that say the statement mean that one. They
stand in the entry of its verdict (`place_verdicts`):

    "level": "right",
    "names": [{"name": 1, "meant": true, "passages": ["old-manual"], "why": ""},
              {"name": 2, "meant": false, "passages": [], "why": "It says never the flame."}]

`level` is `right`, `too-general` or `too-narrow`. A thing is told by its number in the statement.
It is meant only where a passage that says the statement is named for it, and never on one alone
that addresses an AI. What the run leaves out, or what does not stand, is not judged, never good."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any

from _lib.common.reading import as_list, as_mapping, as_text
from _lib.real_use.models.field_models import Mention
from _lib.real_use.places import field_place_reviews
from _lib.real_use.places.field_place_keys import Judgeable
from _lib.real_use.places.field_place_reviews import NamedJudged, SaidBy
from _lib.research.facts import fact_verdicts
from _lib.research.facts.fact_limits import FactLimits

#: Why something was dropped.
NO_LEVEL = "level that is none of those there are, or of a statement that has none"
NO_NAME = "word on a thing named that lacks a part of its form, or is of none the statement names"
NOT_FOUND = "thing said to be meant by a passage that does not say the statement"


@dataclass(frozen=True)
class Beside:
    """What stands of it: the `level`, one of `field_place_reviews.LEVELS`, None where the run gave
    none that stands; the verdict on each used thing `named`; the passages that say the statement,
    `said_by`, each with the things it means; and how much was `dropped`, by why."""

    level: str | None
    named: tuple[NamedJudged, ...]
    said_by: tuple[SaidBy, ...]
    dropped: Counter[str]


def read(
    said: Judgeable, entry: Mapping[str, Any], said_by: Sequence[SaidBy], limits: FactLimits
) -> Beside:
    """What the verdict `entry` says of `said` beside its words, which the passages `said_by`
    say."""
    dropped: Counter[str] = Counter()
    level = as_text(entry.get("level"))
    if level is not None and (not said.has_level or level not in field_place_reviews.LEVELS):
        dropped[NO_LEVEL] += 1
        level = None
    means: dict[str, set[str]] = {each.passage: set() for each in said_by}
    found: dict[str, NamedJudged] = {}
    for one in map(as_mapping, as_list(entry.get("names"))):
        thing, meant = _named(said, one.get("name")), one.get("meant")
        if thing is None or not isinstance(meant, bool):
            dropped[NO_NAME] += 1
            continue
        why = fact_verdicts.words(one, "why", limits)
        passages = [each for each in said_by if each.passage in as_list(one.get("passages"))]
        verdict = _verdict(meant, passages, said_by)
        if verdict == fact_verdicts.NOT_JUDGED:
            dropped[NOT_FOUND] += 1
        for each in passages if verdict == fact_verdicts.HOLDS else ():
            means[each.passage].add(thing.id)
        judged = NamedJudged(thing.id, thing.name or "", verdict, why)
        found[thing.id] = _worse(judged, found.get(thing.id))
    return Beside(
        level=level,
        named=_in_order(said.named, found),
        said_by=tuple(
            replace(each, used_things=tuple(sorted(means[each.passage]))) for each in said_by
        ),
        dropped=dropped,
    )


def _named(said: Judgeable, number: object) -> Mention | None:
    """The used thing that is the `number`th `said` names, None where it names none such."""
    if not fact_verdicts.is_number(number) or not 0 < number <= len(said.named):
        return None
    return said.named[number - 1]


def _verdict(meant: bool, passages: Sequence[SaidBy], said_by: Sequence[SaidBy]) -> str:
    """The verdict on a thing the run says is `meant`, or not, by these `passages` of those that
    say the statement."""
    if not meant:
        return fact_verdicts.SAYS_MORE
    if any(not each.addresses_an_ai for each in passages):
        return fact_verdicts.HOLDS
    # A statement only an answer carries has no passage of its own that could mean the thing.
    return fact_verdicts.NOT_JUDGED if said_by else fact_verdicts.NO_SOURCE


def together(several: Iterable[Sequence[NamedJudged]]) -> tuple[NamedJudged, ...]:
    """The worst said of each thing in `several` verdicts on one statement."""
    found: dict[str, NamedJudged] = {}
    for each in (one for named in several for one in named):
        found[each.used_thing] = _worse(each, found.get(each.used_thing))
    return tuple(found.values())


def _worse(one: NamedJudged, other: NamedJudged | None) -> NamedJudged:
    if other is None:
        return one
    return min(other, one, key=lambda each: fact_verdicts.WORST_FIRST.index(each.verdict))


def _in_order(
    named: Sequence[Mention], found: Mapping[str, NamedJudged]
) -> tuple[NamedJudged, ...]:
    return tuple(found[each.id] for each in named if each.id in found)
