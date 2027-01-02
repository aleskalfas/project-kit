"""How sure each statement and mark of a field place is, worked out each time and never written
(product-development DEC-017 point 5): the first that fits of *contested*, where its review goes
against it; *not reviewed*, where no verdict counts for it as it stands; *sources disagree*, where
the review names another statement against it; *no source that counts*; and on how many sites it
stands. Beside that stands how many passages were not read for it, those added since among them.
A used thing a statement names is as sure as the passages found to mean it (DEC-020 point 2). Of
which models a passage says a statement, `field_place_of_models` tells."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field, replace
from functools import cached_property
from pathlib import Path

from _lib.common.model import Holdings
from _lib.common.phrasing import count
from _lib.common.writes import Refused
from _lib.real_use.models.field_models import Mention
from _lib.real_use.places import (
    field_place_covered,
    field_place_keys,
    field_place_of_models,
    field_place_reviews,
    field_places,
)
from _lib.real_use.places.field_place_kept import Kept, LeftOut
from _lib.real_use.places.field_place_keys import Judgeable
from _lib.real_use.places.field_place_of_models import OfModels
from _lib.real_use.places.field_place_reviews import Found, PlaceReview, Verdict
from _lib.real_use.places.field_places import FieldPlace
from _lib.research.facts import fact_passages, fact_sites, fact_verdicts
from _lib.research.facts.fact_passages import Passage
from _lib.research.facts.fact_sites import Backing

#: The states, the least sure first. A mark that holds stands on no site: it is `HELD`.
CONTESTED = "contested"
NOT_REVIEWED = "not-reviewed"
DISAGREE = "disagree"
NO_SOURCE = "no-source"
SITES = "sites"
HELD = "held"
_LEAST_FIRST = (CONTESTED, NOT_REVIEWED, DISAGREE, NO_SOURCE, SITES)

#: The verdicts by which a review goes against what it judged. One that finds no source says nothing
#: against it, and it reads *no source that counts*.
GOES_AGAINST = (
    fact_verdicts.CONTRADICTED,
    fact_verdicts.SAYS_MORE,
    fact_verdicts.ANOTHER_MODEL,
)

#: How prose says each, but for the sites, whose number it says.
_SAID = {
    CONTESTED: "contested",
    NOT_REVIEWED: "not reviewed",
    DISAGREE: "sources disagree",
    NO_SOURCE: "no source that counts",
    HELD: "reviewed",
}


@dataclass(frozen=True)
class Sure:
    """How sure a statement or a mark is: its state; on how many sites it stands, 0 but where its
    state is `SITES`; how many passages were not read for it; and, where no source counts only since
    none says of which model, `model_unsaid`, that, in prose. A file that keeps how sure something
    was does not keep that, and the two are as sure."""

    state: str
    sites: int = 0
    unread: int = 0
    model_unsaid: str = field(default="", compare=False)

    @property
    def said(self) -> str:
        """Its state, as prose says it, such as `on 3 sites`."""
        if self.state != SITES:
            return self.model_unsaid or _SAID[self.state]
        return "on one site" if self.sites == 1 else f"on {self.sites} sites"

    @property
    def told(self) -> str:
        """Its state, and how many passages were not read, where there are any."""
        if not self.unread:
            return self.said
        return f"{self.said}; {count(self.unread, 'passage', 'passages')} not read"


@dataclass(frozen=True)
class Counts:
    """What of a field place asks to be looked at, what was set aside left out: how many of its
    statements and marks are contested, how much that would mislead is left out, and how many of
    them are not reviewed; whether it has a review at all; how many of those contested are said of
    the wrong level; how many of the used things its statements name no passage of theirs means; and
    of how many reviewed statements the level, and how many things they name, nobody judged."""

    contested: int
    left_out: int
    not_reviewed: int
    reviewed: bool
    wrong_level: int = 0
    not_meant: int = 0
    level_not_judged: int = 0
    named_not_judged: int = 0


@dataclass(frozen=True)
class Meant:
    """What the review says of one used thing a statement names: the verdict on whether its passages
    mean that one, *not judged* where none counts, and how sure it is that they do."""

    judged: str
    sure: Sure


@dataclass(frozen=True)
class _AtPlace:
    """What is worked out of one field place: how sure what lies at each JSON Pointer is, what the
    person left out of it, by the used thing's number, None for the account; its counts; what the
    review says of the level of each statement it judged that has one, by where that lies; of each
    used thing a statement names, by where the statement lies and the thing's id; of which models
    its passages say what lies at each pointer, `of_models`; what the review quoted of each of them
    that says so, by its slug, `quoted`; the digest of what lies there; and
    which digests the review says disagree, two by two."""

    sure: Mapping[str, Sure]
    left_out: Mapping[int | None, tuple[LeftOut, ...]]
    counts: Counts
    level: Mapping[str, str]
    named: Mapping[tuple[str, str], Meant]
    of_models: Mapping[str, OfModels]
    quoted: Mapping[str, Mapping[str, str]]
    digests: Mapping[str, str]
    pairs: frozenset[tuple[str, str]]


@dataclass(frozen=True)
class Sureness:
    """How sure all that a product's field places say is, by each place's id."""

    _places: Mapping[str, _AtPlace] = field(default_factory=dict)

    def at(self, place_id: str, at: str) -> Sure:
        """How sure what lies `at` in the field place `place_id` is, by the JSON Pointer a
        statement, another name or a mark carries; a mark that stands for a whole part lies where
        the part does, and a step of how pieces worked together at its thing's
        `/worked-together/<index>`. *Not reviewed* for anything no review judges."""
        found = self._places.get(place_id)
        return found.sure.get(at, _UNKNOWN) if found is not None else _UNKNOWN

    def level(self, place_id: str, at: str) -> str | None:
        """What the review says of the level of the statement `at` in the field place `place_id`:
        one of its `LEVELS`, or *not judged* where its verdict says nothing of that; None where
        nothing reviewed has a level there."""
        found = self._places.get(place_id)
        return found.level.get(at) if found is not None else None

    def named(self, place_id: str, at: str, thing_id: str) -> Meant:
        """What the review says of the used thing `thing_id`, which the statement `at` in the field
        place `place_id` names."""
        found = self._places.get(place_id)
        return found.named.get((at, thing_id), _NOT_JUDGED) if found is not None else _NOT_JUDGED

    def of_models(self, place_id: str, at: str) -> OfModels:
        """Of which of its models the passages of what lies `at` in the field place `place_id` say
        it, by its review."""
        found = self._places.get(place_id)
        unknown = field_place_of_models.UNKNOWN
        return found.of_models.get(at, unknown) if found is not None else unknown

    def quoted(self, place_id: str, at: str) -> Mapping[str, str]:
        """What its review quoted of each passage that says what lies `at` in the field place
        `place_id`, by the passage's slug."""
        found = self._places.get(place_id)
        return found.quoted.get(at, {}) if found is not None else {}

    def against(self, place_id: str, at: str) -> frozenset[tuple[str, str]]:
        """What a review names against what lies `at` in the field place `place_id`, or the other
        way round, as both now stand: each by its place's id and where it lies there."""
        found = self._places.get(place_id)
        own = found.digests.get(at) if found is not None else None
        return frozenset(
            where for other in self._opposed.get(own or "", ()) for where in self._lying[other]
        )

    @cached_property
    def _opposed(self) -> Mapping[str, frozenset[str]]:
        """The digests each digest is said to disagree with, those alone that something now has."""
        found: dict[str, set[str]] = {}
        for one, other in (each for of in self._places.values() for each in of.pairs):
            if one in self._lying and other in self._lying:
                found.setdefault(one, set()).add(other)
                found.setdefault(other, set()).add(one)
        return {digest: frozenset(others) for digest, others in found.items()}

    @cached_property
    def _lying(self) -> Mapping[str, tuple[tuple[str, str], ...]]:
        """Where each digest lies."""
        found: dict[str, tuple[tuple[str, str], ...]] = {}
        for place_id, of in self._places.items():
            for at, digest in of.digests.items():
                found[digest] = (*found.get(digest, ()), (place_id, at))
        return found

    def left_out(self, place_id: str, thing: int | None, part: str) -> tuple[LeftOut, ...]:
        """What the person left out of the `part` of the used thing numbered `thing`, or of the
        account, None, though that would mislead: in the guide's words, to show beside the part."""
        found = self._places.get(place_id)
        every = found.left_out.get(thing, ()) if found is not None else ()
        return tuple(each for each in every if each.part == part)

    def counts(self, place_id: str) -> Counts:
        """What of the field place `place_id` asks to be looked at."""
        found = self._places.get(place_id)
        return found.counts if found is not None else Counts(0, 0, 0, reviewed=False)


_UNKNOWN = Sure(NOT_REVIEWED)
_NOT_JUDGED = Meant(fact_verdicts.NOT_JUDGED, _UNKNOWN)


def of_product(root: Path, held: Holdings, product: str) -> Sureness:
    """How sure all that the field places of `product` say is."""
    places = field_places.of_product(root, held, product)
    found = {each.id: field_place_reviews.of(held, each.id) for each in places}
    try:
        passages = fact_passages.of_product(root, held.location, product)
    except Refused:
        # No passage can be compared with the one that was judged, so nothing that cites one reads
        # as reviewed. What is wrong with the file, the backbone's data validation says.
        passages = {}
    reviews = {place_id: review for place_id, review in found.items() if review is not None}
    return of(places, reviews, passages)


def of(
    places: Iterable[FieldPlace],
    reviews: Mapping[str, PlaceReview],
    passages: Mapping[str, Passage],
) -> Sureness:
    """How sure all that `places` say is, a product's, by their `reviews`, each by its place's id,
    and by the `passages` research keeps for it now. A draft may stand among `places` in place of
    the one it changes."""
    every = {each.id: each for each in places}
    found = {each: _Review(review, passages) for each, review in reviews.items()}
    return Sureness(
        {
            place_id: _at_place(place, every.values(), found, passages)
            for place_id, place in every.items()
        }
    )


def _at_place(
    place: FieldPlace,
    places: Iterable[FieldPlace],
    reviews: Mapping[str, _Review],
    passages: Mapping[str, Passage],
) -> _AtPlace:
    said = field_place_keys.judgeable(place, places, passages)
    review = reviews.get(place.id)
    verdicts = {each.at: review.verdict(each) if review is not None else None for each in said}
    of_models = {
        each.at: field_place_of_models.of(each, verdicts[each.at], passages) for each in said
    }
    sure = {each.at: _told_of(_sure(each, reviews), of_models[each.at]) for each in said}
    states = Counter(sure[each.at].state for each in said if each.in_use)
    kept = {None: place.account.kept, **{each.number: each.kept for each in place.used_things}}
    in_use = {None: place.account.kept, **{each.number: each.kept for each in place.in_use}}
    level = {
        each.at: word
        for each in said
        if (word := field_place_covered.level(each, verdicts[each.at])) is not None
    }
    named = {
        (each.at, one.id): _meant(each, one, verdicts[each.at], sure[each.at], passages)
        for each in said
        for one in each.named
    }
    levels = Counter(level[each.at] for each in said if each.in_use and each.at in level)
    things = Counter(
        named[each.at, one.id].judged for each in said if each.in_use for one in each.named
    )
    return _AtPlace(
        sure=sure,
        left_out={thing: each.left_out for thing, each in kept.items()},
        counts=Counts(
            contested=states[CONTESTED],
            left_out=_left_out(in_use, review),
            not_reviewed=states[NOT_REVIEWED],
            reviewed=review is not None,
            wrong_level=sum(levels[each] for each in field_place_covered.WRONG_LEVELS),
            not_meant=sum(things[each] for each in GOES_AGAINST),
            level_not_judged=levels[fact_verdicts.NOT_JUDGED],
            named_not_judged=sum(
                len(field_place_covered.unjudged(each, verdicts[each.at]))
                for each in said
                if each.in_use
            ),
        ),
        level=level,
        named=named,
        of_models=of_models,
        quoted={
            each.at: {
                one.passage: one.quote
                for one in field_place_of_models.backing(each, verdict, passages)
            }
            for each in said
            if (verdict := verdicts[each.at]) is not None
        },
        digests={each.at: each.key.sha256 for each in said},
        pairs=review.pairs if review is not None else frozenset(),
    )


def _left_out(kept: Mapping[int | None, Kept], review: _Review | None) -> int:
    """How much that would mislead is left out: what the person left out of each part, as `kept` of
    it tells, or what the review found there, whichever is more, since the two may be one."""
    by_person = Counter((thing, each.part) for thing, one in kept.items() for each in one.left_out)
    by_review = Counter(
        (thing, each.part)
        for thing, found in (review.found.items() if review is not None else ())
        for each in found.found.left_out
        if each.misleads and thing in kept
    )
    return (by_person | by_review).total()


# --- one statement, other name, explanation or mark -----------------------------------------------


@dataclass(frozen=True)
class _FoundOf:
    """What a review found of a thing, or of the account, under the name it had then."""

    name: str
    found: Found


class _Review:
    """A review as a statement is looked up in it: by its key."""

    def __init__(self, review: PlaceReview, passages: Mapping[str, Passage]) -> None:
        self.passages = passages
        self.found = {
            each.thing: _FoundOf(each.name, each.found)
            for each in review.of
            if each.found is not None
        }
        verdicts = [each for one in self.found.values() for each in one.found.verdicts]
        self._verdicts = {each.judged: each for each in verdicts if each.judged is not None}
        self.pairs = frozenset(
            (each.judged.sha256, digest)
            for each in verdicts
            if each.judged is not None
            for digest in each.disagrees_with
        )
        # Two that disagree each read so, whichever of them the review names the other at.
        named = {digest for each in verdicts for digest in each.disagrees_with}
        self._disagree = named | {naming for naming, _ in self.pairs}

    def verdict(self, each: Judgeable) -> Verdict | None:
        """The verdict that counts for `each` as it stands, None where none does."""
        found = self._verdicts.get(each.key)
        return found if found is not None and found.verdict != fact_verdicts.NOT_JUDGED else None

    def disagrees(self, each: Judgeable) -> bool:
        return each.key.sha256 in self._disagree

    def unread(self, each: Judgeable) -> int:
        """How many passages were not read for what `each` is said of, those added since among them;
        none where nothing was read for it under its present name."""
        one = self.found.get(each.thing)
        if one is None or (each.thing is not None and one.name != each.name):
            return 0
        kept, read = one.found.kept, one.found.read
        return max(0, kept - read) + max(0, len(self.passages) - kept)


def _sure(each: Judgeable, reviews: Mapping[str, _Review]) -> Sure:
    """How sure `each` is, by the reviews of its place and of those it rests on."""
    review = reviews.get(each.place)
    if review is None:
        return _UNKNOWN
    unread, verdict = review.unread(each), review.verdict(each)
    if verdict is None:
        return Sure(NOT_REVIEWED, unread=unread)
    if verdict.verdict in GOES_AGAINST:
        return Sure(CONTESTED, unread=unread)
    if review.disagrees(each):
        return Sure(DISAGREE, unread=unread)
    if verdict.verdict != fact_verdicts.HOLDS:
        return Sure(NO_SOURCE, unread=unread)
    if each.kind == field_place_keys.MARK:
        return Sure(HELD, unread=unread)
    if each.kind == field_place_keys.WORKED_TOGETHER:
        under = [_sure(one, reviews) for one in each.rests_on]
        least = min(under, key=_how_sure, default=Sure(NO_SOURCE))
        return replace(least, unread=max([unread, *(one.unread for one in under)]))
    sites = _sites(each, verdict, review.passages)
    return Sure(SITES, sites, unread) if sites else Sure(NO_SOURCE, unread=unread)


def _told_of(sure: Sure, of: OfModels) -> Sure:
    """`sure`, with that only the model is lacking, where that is so `of` its models."""
    return replace(sure, model_unsaid=of.told) if sure.state == NO_SOURCE and of.told else sure


def of_the_same(every: Iterable[Sure]) -> Sure:
    """How sure what several statements say alike is, each as sure as `every` says: that sources
    disagree where they do on one of them, and else as sure as the surest. It counts no sites
    together, since two may stand on one."""
    return max(every, key=lambda each: (each.state == DISAGREE, *_how_sure(each)))


def _how_sure(sure: Sure) -> tuple[int, int]:
    return _LEAST_FIRST.index(sure.state), sure.sites


def _meant(
    each: Judgeable,
    thing: Mention,
    verdict: Verdict | None,
    sure: Sure,
    passages: Mapping[str, Passage],
) -> Meant:
    """What the `verdict` on `each`, which is as `sure` as that, says of the used `thing` it names:
    never surer than the statement, and standing on those of its passages alone that mean the
    thing."""
    judged = field_place_covered.named(verdict, thing)
    if verdict is None or judged == fact_verdicts.NOT_JUDGED:
        left = sure if sure.state == CONTESTED else Sure(NOT_REVIEWED, unread=sure.unread)
        return Meant(fact_verdicts.NOT_JUDGED, left)
    if judged in GOES_AGAINST:
        return Meant(judged, Sure(CONTESTED, unread=sure.unread))
    if sure.state != SITES:
        return Meant(judged, sure)
    meaning = tuple(one for one in verdict.said_by if thing.id in one.used_things)
    sites = _sites(each, replace(verdict, said_by=meaning), passages)
    return Meant(judged, replace(sure, sites=sites) if sites else Sure(NO_SOURCE, 0, sure.unread))


def _sites(each: Judgeable, verdict: Verdict, passages: Mapping[str, Passage]) -> int:
    """On how many sites `each` stands, by those of the passages it cites that say it."""
    return fact_sites.counted(
        (backing for _, backing in backings(each, verdict, passages)), each.models
    )


def backings(
    each: Judgeable, verdict: Verdict, passages: Mapping[str, Passage]
) -> tuple[tuple[str, Backing], ...]:
    """What `each` stands on by its `verdict`: each passage it cites that says it, by its slug, none
    that addresses an AI."""
    addresses = {one.slug: one.address for one in each.sources}
    found: list[tuple[str, Backing]] = []
    for one in field_place_of_models.backing(each, verdict, passages):
        passage = passages[one.passage]
        models = frozenset(field_place_of_models.said_of(one, passage))
        found.append((one.passage, Backing(addresses[one.passage], passage.words, models)))
    return tuple(found)
