"""What the review of a field place left open of the subjects judged, the worst first
(product-development DEC-017 points 3 to 5), and how much of them holds. How sure a statement is, is
worked out by `field_place_sureness`, here as everywhere. What the review goes against, and what is
left out and would mislead, takes the person's why, unless they gave one already and the words
stand. So does a statement that names a used thing none of its passages means: mended by taking that
name off, the statement stays (DEC-020 point 2). Where the words hold and no source says of which
model, that is told as it is, never as words nothing backs, and takes no why
(`place_model_unsaid`)."""

from __future__ import annotations

from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass

from _lib.common.plain_text import capital, one_line
from _lib.real_use.models.field_models import Mention
from _lib.real_use.places import field_place_covered, field_place_keys, field_place_sureness
from _lib.real_use.places.field_place_kept import Kept, KeptAgainst
from _lib.real_use.places.field_place_keys import Judgeable
from _lib.real_use.places.field_place_reviews import Found, FoundLeftOut, PlaceReview, Verdict
from _lib.real_use.places.field_place_sureness import Sureness
from _lib.real_use.places.field_places import MARKS, SAID
from _lib.real_use.places.review import place_model_unsaid
from _lib.real_use.places.review.place_subjects import Scope, Subject
from _lib.real_use.places.review.place_whole_review import Whole
from _lib.research.facts import fact_findings, fact_reviews, fact_verdicts
from _lib.research.facts.fact_findings import Finding, Quote

#: What stands before the number of a statement and of a mark in a finding's name. What is left out
#: is named as in every fact review.
STATEMENT = "statement"
MARK = "mark"
LEFT_OUT = fact_findings.LEFT_OUT

#: The findings in the order the person reads them, each kind by how bad it is: what goes against
#: the place, what is left out, then sources that disagree, and what nobody can rest on.
_ORDER = (
    fact_verdicts.CONTRADICTED,
    fact_verdicts.SAYS_MORE,
    fact_verdicts.ANOTHER_MODEL,
    fact_findings.MISLEADING,
    fact_findings.DISPUTED,
    fact_verdicts.NO_SOURCE,
    fact_findings.MODEL_UNSAID,
    fact_verdicts.NOT_JUDGED,
    fact_findings.HARMLESS,
)

#: How sure what holds is.
_HOLDING = (field_place_sureness.SITES, field_place_sureness.HELD)

#: Why a finding stands whose review gave none.
_NO_SOURCE = "No passage it cites says it."
_RESTS_ON = {
    field_place_sureness.CONTESTED: "It rests on something that is contested.",
    field_place_sureness.NOT_REVIEWED: "It rests on something that is not reviewed.",
    field_place_sureness.DISAGREE: "It rests on something that sources disagree on.",
    field_place_sureness.NO_SOURCE: "It rests on something with no source that counts.",
}


@dataclass(frozen=True)
class Open:
    """Something the review left open: the `finding`, as it is told; the subject it is of; and what
    it is on, the statement or the mark `said`, or what is `left_out`, the other of the two
    None."""

    finding: Finding
    subject: Subject
    said: Judgeable | None = None
    left_out: FoundLeftOut | None = None


@dataclass(frozen=True)
class Findings:
    """What is `open`, the worst first; the questions nothing read answers, in words, by the name of
    their subject; how many statements and marks hold, and how many of those that hold stand on one
    site alone; how many passages were not read for some of them; and whether the run judged all it
    was to."""

    open: tuple[Open, ...]
    not_found: Mapping[str, tuple[str, ...]]
    hold: int
    on_one_site: int
    unread: int
    all_judged: bool

    @property
    def asking(self) -> tuple[Open, ...]:
        """Those that take the person's why and have none."""
        return tuple(
            each for each in self.open if each.finding.needs_a_why and each.finding.despite is None
        )


def of(
    scope: Scope, whole: Whole, reviews: Mapping[str, PlaceReview], questions: Mapping[str, str]
) -> Findings:
    """What `whole`, a review of the place of `scope`, left open of the subjects judged. `reviews`
    are the kept ones of the product's other places, and `questions` the words of each question by
    its name."""
    sureness = field_place_sureness.of(
        scope.places, {**reviews, scope.place.id: whole.review}, scope.passages
    )
    found = {each.thing: each.found for each in whole.review.of}
    opened: list[Open] = []
    not_found: dict[str, tuple[str, ...]] = {}
    hold = on_one_site = 0
    all_judged = True
    for subject in whole.judged:
        held = found[subject.number]
        assert held is not None
        one = _Subject(scope, subject, held, sureness, whole)
        opened += one.open()
        hold += one.holding
        on_one_site += one.on_one_site
        all_judged = all_judged and one.all_judged
        if held.unanswered:
            not_found[one_line(subject.name)] = tuple(
                questions.get(each, each) for each in held.unanswered
            )
    judged = [each for one in whole.judged if (each := found[one.number]) is not None]
    return Findings(
        open=tuple(sorted(opened, key=_rank)),
        not_found=not_found,
        hold=hold,
        on_one_site=on_one_site,
        unread=max((each.kept - each.read for each in judged), default=0),
        all_judged=all_judged,
    )


def _rank(each: Open) -> tuple[bool, int]:
    """Where a finding stands among the others: what takes a why it has none of goes first."""
    asks = each.finding.needs_a_why and each.finding.despite is None
    return not asks, _ORDER.index(each.finding.kind)


class _Subject:
    """One subject judged, with what its review found."""

    def __init__(
        self, scope: Scope, subject: Subject, found: Found, sureness: Sureness, whole: Whole
    ) -> None:
        self._scope = scope
        self._subject = subject
        self._found = found
        self._whole = whole
        self._sureness = sureness
        self._answers = fact_findings.answers_of({fact_reviews.ANSWERS: list(found.answers)})
        self._verdicts = {each.judged: each for each in found.verdicts}
        self._by_digest = {each.judged.sha256: each for each in found.verdicts if each.judged}
        thing = subject.thing
        self._kept: Kept = thing.kept if thing is not None else scope.place.account.kept
        self._sure = {each.at: sureness.at(scope.place.id, each.at) for each in subject.said}
        holding = [
            sure
            for each in subject.said
            if (sure := self._sure[each.at]).state in _HOLDING and not self._not_meant(each)
        ]
        self.holding = len(holding)
        self.on_one_site = sum(each.sites == 1 for each in holding)

    @property
    def all_judged(self) -> bool:
        """Whether every statement and mark was judged, with its level and each thing it names."""
        return all(
            each.verdict != fact_verdicts.NOT_JUDGED for each in self._found.verdicts
        ) and all(
            field_place_covered.whole(each, self._verdicts[each.key])
            for each in self._subject.said
            if each.key in self._verdicts
        )

    def open(self) -> Iterator[Open]:
        told: set[frozenset[str]] = set()
        for said in self._subject.said:
            verdict = self._verdicts.get(said.key)
            if verdict is None:
                continue
            finding = self._of(said, verdict, told)
            if finding is not None:
                yield Open(finding, self._subject, said=said)
            if finding is None or not finding.needs_a_why:
                for each in self._beside(said, verdict):
                    yield Open(each, self._subject, said=said)
        for each in self._found.left_out:
            yield Open(self._left_out(each), self._subject, left_out=each)

    # --- a statement or a mark --------------------------------------------------------------------

    def _of(self, said: Judgeable, verdict: Verdict, told: set[frozenset[str]]) -> Finding | None:
        """What is open of `said`, None where it holds, or where the other side of a disagreement
        was `told` already."""
        state = self._sure[said.at].state
        if state == field_place_sureness.CONTESTED and verdict.verdict != fact_verdicts.HOLDS:
            wrong = field_place_covered.WRONG_LEVELS.get(verdict.level or "")
            level = f"It is {wrong}." if wrong else ""
            named = self._named_wrongly(said, verdict)
            why = " ".join(filter(None, (level, verdict.why, named)))
            return self._finding(said, verdict, verdict.verdict, why, self._cited(said))
        if verdict.verdict == fact_verdicts.NOT_JUDGED:
            return self._finding(said, verdict, verdict.verdict, verdict.why, self._cited(said))
        if verdict.disagrees_with and state == field_place_sureness.DISAGREE:
            return self._disputed(said, verdict, told)
        if said.kind == field_place_keys.WORKED_TOGETHER and state in _RESTS_ON:
            kind = _KIND_OF[state]
            return self._finding(said, verdict, kind, verdict.why or _RESTS_ON[state], ())
        if state == field_place_sureness.NO_SOURCE:
            if (of := self._sureness.of_models(self._scope.place.id, said.at)).unsaid:
                why = place_model_unsaid.told(said, of, self._models(of.unsaid))
                kind = fact_findings.MODEL_UNSAID
                return self._finding(said, verdict, kind, why, self._cited(said))
            kind = fact_verdicts.NO_SOURCE
            return self._finding(said, verdict, kind, verdict.why or _NO_SOURCE, self._cited(said))
        return None

    def _not_meant(self, said: Judgeable) -> list[Mention]:
        """The used things `said` names that none of its passages means."""
        verdict = self._verdicts.get(said.key)
        against = field_place_sureness.GOES_AGAINST
        return [each for each in said.named if field_place_covered.named(verdict, each) in against]

    def _named_wrongly(self, said: Judgeable, verdict: Verdict) -> str:
        """That `said` names used things none of its passages means, and why; empty for none."""
        whys = {each.used_thing: each.why for each in verdict.named}
        return " ".join(
            f"It names {one_line(each.name or each.id)}, which no passage it cites means."
            + (f" {capital(one_line(why))}" if (why := whys[each.id]) else "")
            for each in self._not_meant(said)
        )

    def _beside(self, said: Judgeable, verdict: Verdict) -> Iterator[Finding]:
        """What is open of `said` beside its words: the things it names that no passage means, and
        what of its level and of those things nobody judged."""
        if why := self._named_wrongly(said, verdict):
            kind, quotes = fact_verdicts.SAYS_MORE, tuple(self._quoted(said, verdict))
            yield self._finding(said, verdict, kind, why, quotes)
        unjudged = field_place_covered.unjudged(said, verdict)
        names = " and ".join(one_line(each.name or each.id) for each in unjudged)
        missing = [f"whether a passage it cites means {names}"] if names else []
        if field_place_covered.level(said, verdict) == fact_verdicts.NOT_JUDGED:
            missing.append("whether its source speaks of just what it is said of")
        if missing:
            why = f"Nobody judged {', nor '.join(missing)}."
            yield self._finding(said, verdict, fact_verdicts.NOT_JUDGED, why, ())

    def _disputed(
        self, said: Judgeable, verdict: Verdict, told: set[frozenset[str]]
    ) -> Finding | None:
        others = [
            self._by_digest[each] for each in verdict.disagrees_with if each in self._by_digest
        ]
        pair = frozenset((said.key.sha256, *verdict.disagrees_with))
        if pair in told:
            return None
        told.add(pair)
        against = "; ".join(f"“{one_line(each.words or '')}”" for each in others)
        why = f"Against it stands: {against}" if against else "Another statement goes against it."
        quotes = [*self._quoted(said, verdict), *(q for each in others for q in self._said(each))]
        return self._finding(said, verdict, fact_findings.DISPUTED, why, tuple(quotes))

    def _finding(
        self, said: Judgeable, verdict: Verdict, kind: str, why: str, quotes: Sequence[Quote]
    ) -> Finding:
        is_mark = said.kind == field_place_keys.MARK
        takes = kind in field_place_sureness.GOES_AGAINST and (
            verdict.verdict == kind or bool(self._not_meant(said))
        )
        words = MARKS.get(said.words, said.words) if is_mark else said.words
        return Finding(
            name=f"{MARK if is_mark else STATEMENT}-{verdict.number}",
            kind=kind,
            needs_a_why=takes,
            where=self._where(said.part, said),
            words=one_line(words),
            why=one_line(why),
            quotes=(*fact_findings.quotes(verdict.answers, self._answers), *quotes),
            despite=self._despite(said) if takes else None,
        )

    def _where(self, part: str, said: Judgeable | None = None) -> str:
        """The part, of which thing, and, of something `said` that has a level, of which models."""
        where = [one_line(self._subject.name)] if self._subject.thing else []
        where.append(SAID[part])
        if said is not None and said.has_level:
            where.append(f"said of {self._models(said.models)}")
        return ", ".join(where)

    def _models(self, models: Sequence[str]) -> str:
        """The `models`, by their names."""
        named = map(self._scope.models.mention, models)
        return " and ".join(dict.fromkeys(one_line(each.name or each.id) for each in named))

    def _by_title(self, said: Judgeable, slug: str) -> str | None:
        """The models that only the title of its page has the passage `slug` say `said` of."""
        of = self._sureness.of_models(self._scope.place.id, said.at)
        return fact_findings.of_model(self._models(of.by_title.get(slug, ())), by_title=True)

    def _despite(self, said: Judgeable) -> str | None:
        """Why the person kept `said` against its review before, None where they did not."""
        why = next((each.why for each in self._kept.against if is_of(each, said)), None)
        return one_line(why) if why is not None else None

    def _cited(self, said: Judgeable) -> tuple[Quote, ...]:
        """The passages `said` cites, whole, so that the person sees what it was held against."""
        return tuple(
            Quote(
                *("", one_line(each.passage or ""), each.slug, each.address),
                model=self._by_title(said, each.slug),
                addresses_an_ai=False,
            )
            for each in said.sources
        )

    def _quoted(self, said: Judgeable, verdict: Verdict) -> list[Quote]:
        address = {each.slug: each.address for each in said.sources}
        return [
            Quote(
                *("", q.quote, q.passage, address.get(q.passage, "")),
                model=self._by_title(said, q.passage),
                addresses_an_ai=q.addresses_an_ai,
            )
            for q in verdict.said_by
        ]

    def _said(self, other: Verdict) -> list[Quote]:
        """The quotes of the statement the verdict `other` is on."""
        said = next((each for each in self._subject.said if each.key == other.judged), None)
        return self._quoted(said, other) if said is not None else []

    # --- what is left out -------------------------------------------------------------------------

    def _left_out(self, each: FoundLeftOut) -> Finding:
        knowingly = self._whole.still.get(each.number)
        return Finding(
            name=f"{LEFT_OUT}-{each.number}",
            kind=fact_findings.MISLEADING if each.misleads else fact_findings.HARMLESS,
            needs_a_why=each.misleads,
            where=self._where(each.part),
            words=one_line(each.says),
            why=one_line(each.how),
            quotes=fact_findings.quotes(each.answers, self._answers),
            despite=one_line(knowingly.why) if knowingly is not None else None,
        )


#: The kind of a finding on how pieces worked together that says no more than what it rests on.
_KIND_OF = {
    field_place_sureness.CONTESTED: fact_verdicts.NO_SOURCE,
    field_place_sureness.NOT_REVIEWED: fact_verdicts.NOT_JUDGED,
    field_place_sureness.DISAGREE: fact_findings.DISPUTED,
    field_place_sureness.NO_SOURCE: fact_verdicts.NO_SOURCE,
}


def is_of(kept: KeptAgainst, said: Judgeable) -> bool:
    """Whether what the person kept against a review is `said`, as it stands now."""
    words = kept.mark if said.kind == field_place_keys.MARK else kept.words
    stood = (kept.part, words, kept.holds_for)
    beside = (set(kept.models), set(kept.sources), set(kept.used_things))
    cites = {each.slug for each in said.sources}
    return (stood, beside) == (
        (said.part, said.words, said.holds_for),
        (set(said.models), cites, set(said.used_things)),
    )
