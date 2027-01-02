"""What research says of a real thing that one of the product takes after, statement by statement,
as the page of a sketch with its layers tells it (product-development DEC-018 point 7): each by
what it tells and of which models, with how many websites say it, what its review found, and the
quotes. It is the field as it stands now, and of it only what the link means.

It is kept by the rules of the evidence: a statement nobody reviewed is told as that, without a
quote, and a passage that addresses an AI, and a reason that may rest on one, are held back."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from functools import cached_property

from _lib.application.sketch_layers import layer_statements
from _lib.application.sketch_layers.layer_passages import Passages
from _lib.application.sketch_layers.layer_statements import Backed, Statement
from _lib.common.model import Holdings
from _lib.common.phrasing import count
from _lib.common.plain_text import capital, one_line
from _lib.real_use.models.field_models import Of
from _lib.real_use.places import (
    field_place_keys,
    field_place_lines,
    field_place_of_models,
    field_place_reviews,
    field_place_sureness,
    field_places,
)
from _lib.real_use.places.field_place_keys import Judgeable
from _lib.real_use.places.field_place_reviews import Verdict
from _lib.real_use.places.field_place_sureness import Sure
from _lib.real_use.places.field_places import FieldPlace, UsedThing
from _lib.real_use.takes_after import field_said
from _lib.real_use.takes_after.field_said import Field, OfAThing, Said
from _lib.real_use.takes_after.takes_after import Link
from _lib.records.fingerprint import Fingerprint
from _lib.research.facts import fact_findings, fact_sites
from _lib.research.facts.fact_findings import Quote
from _lib.research.facts.fact_quoted import Quoted

#: What was found of a statement, by how sure it is, but for how many websites one that holds stands
#: on; one that is contested has its verdict told too.
_FOUND = {
    field_place_sureness.DISAGREE: "Sources disagree",
    field_place_sureness.NO_SOURCE: "No source that counts says it",
    field_place_sureness.CONTESTED: "Contested",
    field_place_sureness.NOT_REVIEWED: "Not reviewed: no agent compared it with its sources",
}
_SUMMED_UP = "It is as sure as what it sums up"
_LEFT_OUT = capital(fact_findings.SAID_OF[fact_findings.MISLEADING])


@dataclass(frozen=True)
class RealWords:
    """A statement of a real thing: what stands before it, `at`, such as `What it was for, of the
    tall lamp`; whether it is said `of_a_piece` of the thing; and the statement."""

    at: str
    of_a_piece: bool
    statement: Statement


@dataclass(frozen=True)
class RealThings:
    """What a product's `field` says of its real things, by their reviews, and by the `passages`
    research keeps of it."""

    held: Holdings
    field: Field
    passages: Passages

    def meant_by(self, link: Link, without: frozenset[str]) -> tuple[RealWords, ...]:
        """Each statement of the thing `link` names, and of its pieces, that it means, but for the
        pieces `without`, by their ids; none of a thing set aside."""
        found: list[RealWords] = []
        for said in self.field.says(link.thing.id):
            if said.thing.id in without:
                continue
            place, thing = self.field.things[said.thing.id]
            told = _Told(self, self._at(place), thing, said, piece=thing.id != link.thing.id)
            found += told.meant_by(link)
        return tuple(found)

    def _at(self, place: FieldPlace) -> _Place:
        if place.id not in self._judged:
            every = field_place_keys.judgeable(place, self.field.places, self.passages.kept)
            by_key = field_place_reviews.verdicts(self.held, place.id)
            self._judged[place.id] = _Place(place, {each.at: each for each in every}, by_key)
        return self._judged[place.id]

    def sites(self, each: Judgeable) -> int:
        """On how many websites `each` stands, whether or not others say otherwise, but for what is
        held back; what sums up others, on as many as the least sure of them."""
        if each.kind == field_place_keys.WORKED_TOGETHER:
            return min(map(self.sites, each.rests_on), default=0)
        verdict = self._at(self._places[each.place]).verdicts.get(each.key)
        if verdict is None:
            return 0
        stands = field_place_sureness.backings(each, verdict, self.passages.kept)
        return fact_sites.counted(
            (backing for slug, backing in stands if not self.passages.holds_back((slug,))),
            each.models,
        )

    @cached_property
    def _judged(self) -> dict[str, _Place]:
        """Each place read so far, by its id."""
        return {}

    @cached_property
    def _places(self) -> Mapping[str, FieldPlace]:
        return {each.id: each for each in self.field.places}


@dataclass(frozen=True)
class _Place:
    """A field place, what of it a review judges, by where that lies, and its verdicts, by what each
    judged."""

    place: FieldPlace
    judgeable: Mapping[str, Judgeable]
    verdicts: Mapping[Fingerprint, Verdict]


@dataclass(frozen=True)
class _Told:
    """What the field says of one used thing, the one taken after or a `piece` of it."""

    every: RealThings
    at: _Place
    thing: UsedThing
    said: OfAThing
    piece: bool

    def meant_by(self, link: Link) -> list[RealWords]:
        found: list[RealWords] = []
        for part, held in self.said.parts.items():
            found += [
                RealWords(self._before(part, each), self.piece, self._statement(part, index, each))
                for index, each in enumerate(held)
                if link.means(part, each)
            ]
        # What the person left out of a part that holds nothing would mislead as well.
        for part in field_said.PARTS:
            for left in self.every.field.left_out(self.thing.id, part):
                words, why = one_line(left.words), one_line(left.why)
                statement = Statement(words, None, True, _LEFT_OUT, despite=why)
                found.append(RealWords(self._before(part, None), self.piece, statement))
        return found

    def _before(self, part: str, said: Said | None) -> str:
        """What the statement tells, of which piece and of which models, and for which alone it
        holds."""
        what = field_places.SAID[part]
        what = f"{one_line(self.thing.name)}, {what}" if self.piece else what
        only = f"only for {one_line(said.holds_for)}" if said and said.holds_for else ""
        beside = [each for each in (_level(said.of if said else None), only) if each]
        return capital(f"{what} ({'; '.join(beside)})" if beside else what)

    def _statement(self, part: str, index: int, said: Said) -> Statement:
        if part == field_said.WORKED_TOGETHER:
            at, kept = f"{self.thing.at}/{part}/{index}", said.words
        else:
            kept = field_places.statements_of(self.thing.parts[part])[index]
            at = kept.at
        beside = field_place_lines.sureness_beside(
            self.at.place.id, self.every.field.sureness, self.thing.kept
        )
        sure = said.sure or Sure(field_place_sureness.NOT_REVIEWED)
        judged = self.at.judgeable.get(at)
        verdict = self._verdict(judged, sure)
        passages = self.every.passages
        hidden = sum(
            each.addresses_an_ai or passages.holds_back((each.passage,))
            for each in (verdict.said_by if verdict is not None else ())
        )
        why = verdict.why if verdict is not None else ""
        quotes = self._quotes(judged, verdict) if verdict is not None and judged else ()
        against = beside.against(part, kept)
        not_meant = self._not_meant(at, part, index)
        sites = self._sites(sure, judged)
        told = _found(sure, sites, verdict, part)
        found = [told, beside.level_said(at), *not_meant, _unread(sure)]
        return Statement(
            words=one_line(said.words),
            backed=_backed(sure, sites),
            doubtful=sure.state != field_place_sureness.SITES or not sites or bool(not_meant),
            found="; ".join(each for each in found if each),
            reason="" if hidden else capital(one_line(why)),
            despite=one_line(against[0].why) if against else None,
            quotes=quotes,
            held_back=hidden + bool(hidden and why),
        )

    def _verdict(self, judged: Judgeable | None, sure: Sure) -> Verdict | None:
        """The verdict that counts for what is `judged`; None for what no review judged as it
        stands."""
        if judged is None or sure.state == field_place_sureness.NOT_REVIEWED:
            return None
        return self.at.verdicts.get(judged.key)

    def _sites(self, sure: Sure, judged: Judgeable | None) -> int:
        """On how many websites what is `judged` stands, as `sure` as its review makes it: none
        where that says no source holds it."""
        says_so = sure.state in (field_place_sureness.SITES, field_place_sureness.DISAGREE)
        return self.every.sites(judged) if says_so and judged is not None else 0

    def _quotes(self, judged: Judgeable, verdict: Verdict) -> tuple[Quoted, ...]:
        """The passages that say it, with what was quoted of each."""
        cited = {each.slug: each for each in judged.sources}
        models, kept = self.every.field.models, self.every.passages.kept
        quotes = (
            Quote(
                says="",
                quote=one_line(each.quote),
                passage=each.passage,
                source=cited[each.passage].address,
                model=fact_findings.of_model(
                    ", ".join(
                        field_place_lines.called(models.mention(model))
                        for model in field_place_of_models.said_of(each, kept[each.passage])
                    ),
                    by_title=each.by_title,
                ),
                addresses_an_ai=False,
            )
            for each in field_place_of_models.backing(judged, verdict, kept)
        )
        return self.every.passages.shown(quotes)[0]

    def _not_meant(self, at: str, part: str, index: int) -> list[str]:
        """That no passage means a thing the statement names, for each of those."""
        if part == field_said.WORKED_TOGETHER:
            return []
        statement = field_places.statements_of(self.thing.parts[part])[index]
        sureness = self.every.field.sureness
        return [
            f"no passage it cites means {field_place_lines.called(each)}"
            for each in statement.used_things
            if sureness.named(self.at.place.id, at, each.id).judged
            in field_place_sureness.GOES_AGAINST
        ]


def _level(of: Of | None) -> str:
    """Which models something is said of; empty where the product has none, or was not asked."""
    if of is None or not of.asked:
        return ""
    return ", ".join(map(one_line, of.names)) or str(of.missing)


def _backed(sure: Sure, sites: int) -> Backed:
    if sure.state == field_place_sureness.NOT_REVIEWED:
        return Backed.NOT_CHECKED
    return layer_statements.bars(sites)


def _found(sure: Sure, sites: int, verdict: Verdict | None, part: str) -> str:
    """What was found of a statement as `sure`, which stands on `sites` websites."""
    if sure.state == field_place_sureness.SITES:
        summed_up = part == field_said.WORKED_TOGETHER and sites > 0
        return _SUMMED_UP if summed_up else layer_statements.say_so(sites)
    found = capital(sure.model_unsaid) or _FOUND[sure.state]
    if sure.state != field_place_sureness.CONTESTED or verdict is None:
        return found
    return f"{found}: {fact_findings.SAID_OF.get(verdict.verdict, verdict.verdict)}"


def _unread(sure: Sure) -> str:
    return f"{count(sure.unread, 'passage', 'passages')} not read" if sure.unread else ""
