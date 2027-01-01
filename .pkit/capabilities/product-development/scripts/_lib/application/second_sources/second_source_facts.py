"""The facts that stand on one website alone and that something of the person's uses: each statement
of a thing that is used, and each step of how the work ran that names one (product-development
DEC-012 point 1), by the review of its field place (DEC-017 point 5). Each is told by its thing, by
the question it answers and by where it stands, and never by what it says."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from _lib.application.second_sources import second_source_asked as asked
from _lib.application.second_sources.second_source_uses import Used
from _lib.common import ids
from _lib.common.model import Holdings
from _lib.common.plain_text import one_line
from _lib.real_use.models.field_models import Mention
from _lib.real_use.places import field_place_keys, field_place_reviews, field_place_sureness
from _lib.real_use.places.field_place_keys import Judgeable
from _lib.real_use.places.field_place_reviews import Verdict
from _lib.real_use.places.field_places import FieldPlace
from _lib.real_use.takes_after.field_said import Field
from _lib.records.fingerprint import Fingerprint
from _lib.research.facts import fact_sites
from _lib.research.facts.fact_passages import Passage


@dataclass(frozen=True)
class Fact:
    """A fact that stands on one website alone: the used `things` it is of, by their ids, the one it
    is told under first, and, for a step of how the work ran, each other one the step names; the
    `question` it answers, by its name; the `models` of which it stands on one alone, none where it
    names none; the `sites` it stands on, more than one where they say it in the same words; and
    its `sources`, by their slugs."""

    things: tuple[str, ...]
    question: str
    models: tuple[Mention, ...]
    sites: tuple[str, ...]
    sources: tuple[str, ...]

    @property
    def thing(self) -> str:
        return self.things[0]


@dataclass(frozen=True)
class Found:
    """The facts on one website alone, the nearest to what uses them first; and how many of what
    is used nobody checked, by the field place, since of these nobody can say where they stand."""

    facts: tuple[Fact, ...]
    unchecked: Mapping[str, int]


def of_product(
    held: Holdings, field: Field, passages: Mapping[str, Passage], used: Mapping[str, Used]
) -> Found:
    """The facts on one website alone of the things `used`, by what the product's `field` and its
    `passages` hold now."""
    nearest = {thing: index for index, thing in enumerate(used)}
    facts: list[tuple[tuple[bool, bool, int], Fact]] = []
    unchecked: Counter[str] = Counter()
    for place in field.places:
        if place.set_aside is not None:
            continue
        verdicts = _verdicts(held, place.id)
        named = _named_by_step(place)
        for each in field_place_keys.judgeable(place, field.places, passages):
            things = _things(each, place, named, field, used)
            if not things:
                continue
            sure = field.sureness.at(place.id, each.at)
            if sure.state == field_place_sureness.NOT_REVIEWED:
                unchecked[place.id] += 1
            elif sure.state == field_place_sureness.SITES and sure.sites == 1:
                fact = _fact(each, things, verdicts[each.key], place, field, passages)
                is_piece = used[fact.thing].piece_of is not None
                facts.append(((is_piece, each.thing is None, nearest[fact.thing]), fact))
    # A sort keeps what stands alike in the order of the files.
    return Found(tuple(fact for _, fact in sorted(facts, key=lambda each: each[0])), unchecked)


def _verdicts(held: Holdings, place_id: str) -> dict[Fingerprint, Verdict]:
    review = field_place_reviews.of(held, place_id)
    found = [each.found for each in review.of if each.found is not None] if review else []
    return {
        verdict.judged: verdict
        for each in found
        for verdict in each.verdicts
        if verdict.judged is not None
    }


def _named_by_step(place: FieldPlace) -> dict[str, frozenset[str]]:
    """The used things each step of how the work ran names, by where each of its statements
    lies."""
    return {
        statement.at: frozenset(thing.id for thing in step.used_things)
        for step in place.account.steps.holds
        for statement in step.statements
    }


def _things(
    each: Judgeable,
    place: FieldPlace,
    named_by_step: Mapping[str, frozenset[str]],
    field: Field,
    used: Mapping[str, Used],
) -> tuple[str, ...]:
    """The things `used` that the statement `each` is of, the nearest first; none for what is no
    statement in use, for one of a model no use means, and for one of the account that is no
    step."""
    if each.kind != field_place_keys.STATEMENT or not each.in_use:
        return ()
    models = field.read_as(map(field.models.mention, each.models))
    if each.thing is None:
        of: Iterable[str] = named_by_step.get(each.at, ())
    else:
        of = (ids.used_thing_id(place.id, each.thing),)
    return tuple(thing for thing in used if thing in of and used[thing].means(models))


def _fact(
    each: Judgeable,
    things: tuple[str, ...],
    verdict: Verdict,
    place: FieldPlace,
    field: Field,
    passages: Mapping[str, Passage],
) -> Fact:
    """What `each`, a statement of `things` that stands on one website alone, is told by."""
    stands = field_place_sureness.backings(each, verdict, passages)
    alone = tuple(
        model
        for model in each.models
        if fact_sites.counted((backing for _, backing in stands), (model,)) == 1
    )
    of_these = [
        (slug, backing)
        for slug, backing in stands
        if not alone or backing.models.intersection(alone)
    ]
    if each.thing is None:
        question = asked.of_a_step(place.id)
    else:
        question = asked.of_a_part(each.part, verdict.questions)
    return Fact(
        things=things,
        question=question,
        models=tuple(field.models.mention(model) for model in alone),
        sites=tuple(
            dict.fromkeys(
                one_line(fact_sites.site_of(backing.address))
                for _, backing in of_these
                if fact_sites.is_website(backing.address)
            )
        ),
        sources=tuple(slug for slug, _ in of_these),
    )
