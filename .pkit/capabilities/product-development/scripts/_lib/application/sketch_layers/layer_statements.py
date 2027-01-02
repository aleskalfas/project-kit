"""What was said of the things a sketch of how something real was shows, sentence by sentence, as
the page with its layers tells it (product-development DEC-018 points 3 to 5): each with how many
websites say it, what the review found, whose reason that is, and the quotes; and the one signal
that several of them come to. The sentences are those the sketch was drawn from. One the review
judged in other words, or not at all, is not checked.

A passage that addresses an AI, and a reason that rests on one, are held back here, so nothing that
draws them can show them."""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Collection, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, replace
from enum import Enum
from typing import Any

from _lib.application.sketch_layers.layer_passages import Passages
from _lib.common.plain_text import capital, one_line
from _lib.common.reading import as_list, as_mapping, as_text
from _lib.real_use.takes_after import said_alike
from _lib.research.facts import fact_findings, fact_questions, fact_reviews, fact_sites
from _lib.research.facts import fact_verdicts as verdicts
from _lib.research.facts.fact_findings import Quote
from _lib.research.facts.fact_quoted import Quoted
from _lib.research.facts.fact_sites import Backing
from _lib.research.facts.fact_verdicts import Claim
from _lib.sketches.reviews.sketch_reviews import Review

#: The places of words in a proposal, as `sketch_proposal` writes them, that tell of which element,
#: in which frame, or by which behaviour note they stand.
_OF_AN_ELEMENT = re.compile(r"\b(?:what|how|of|with) el-0*(\d+)\b|^el-0*(\d+) in frame ")
_IN_A_FRAME = re.compile(r"(?:^| in )frame (\d+)$")
_A_NOTE = re.compile(r"note (\d+)$")
#: The places of the words a signal stands beside: what a thing is for, or that there was none of
#: it, and what a frame says.
_BESIDE = re.compile(r"(?:what el-\d+ is for|that there was none of el-\d+|frame \d+)$")

#: Words that claim nothing: the sketch's question, and what a redraw was asked to change.
_ASKS = re.compile(r"the question$|what to change(?: of el-\d+)?$")

#: What is said where the review did not judge the words.
NOT_CHECKED = "Not checked: the review did not judge these words"
_CONTESTED = "The review of its field place goes against it"
_OF_NOTHING_REAL = "It says nothing of a real thing, so there was nothing to check"


class Backed(Enum):
    """How many websites say something: two or more, one, or none; or that it was not checked."""

    TWO = "two"
    ONE = "one"
    NONE = "none"
    NOT_CHECKED = "not-checked"


def bars(sites: int) -> Backed:
    """How what `sites` websites say is backed."""
    return Backed.TWO if sites > 1 else Backed.ONE if sites else Backed.NONE


def say_so(sites: int) -> str:
    """That `sites` websites say something that holds, as its bars count them. Where it rests on
    passages that address an AI alone, none does."""
    if not sites:
        return "No website that counts says so"
    return "One website says so" if sites == 1 else f"{sites} websites say so"


#: The one that counts of several sentences, first.
_LEAST_FIRST = (Backed.NOT_CHECKED, Backed.NONE, Backed.ONE, Backed.TWO)


@dataclass(frozen=True)
class Signal:
    """What stands beside words: how they are `backed`, None where they claim nothing of a real
    thing, and whether to `look` at what is said, since some of it does not hold or was not
    checked."""

    backed: Backed | None
    look: bool


@dataclass(frozen=True)
class Statement:
    """A sentence, or something left out that would mislead: how it is `backed`, None where it
    claims nothing or was left out; whether it is `doubtful`; what the review `found`; the
    reviewer's `reason`; why the person went on, `despite` it; its `quotes`, in their passages; and
    how many quotes and reasons were `held_back`. `beside` says whether its signal stands beside
    these very words: what a thing is for, or what a frame says; `in_general`, that it is known of
    no more than a more general level; and `contested`, that the review of its field place goes
    against it."""

    words: str
    backed: Backed | None
    doubtful: bool
    found: str
    reason: str = ""
    despite: str | None = None
    quotes: tuple[Quoted, ...] = ()
    held_back: int = 0
    beside: bool = False
    in_general: bool = False
    contested: bool = False


@dataclass(frozen=True)
class Stands:
    """What a statement is of: `elements`, by their numbers, none where it is of no one thing; and
    the `frame` of a storyboard it is told of, None where it holds in general."""

    elements: frozenset[int] = frozenset()
    frame: int | None = None


Placed = tuple[Stands, Statement]

#: Of a sentence of the research model on a more general level, by where it stands and its words,
#: what that leaves open, in prose.
Levels = Mapping[tuple[str, str], str]


class AtPlace(Enum):
    """How the review of its field place had a line as it was brought: nothing went against it; it
    went against another that says the same; or against the line itself."""

    STANDS = "stands"
    ALSO_CONTESTED = "also-contested"
    CONTESTED = "contested"


#: How each line of the research model that holds a sentence was had at its field place, in the
#: order the lines are told, by where the sentence stands and its words.
AtPlaces = Mapping[tuple[str, str], Sequence[AtPlace]]


def signal(said: Sequence[Statement], *, reviewed: bool) -> Signal:
    """The signal of a thing or a frame of which all of `said` is said: the bars of the words it
    stands beside, by the sentence fewest websites say, and whether anything said of it is in doubt.
    Without a review all would be, so that is said once, at the title; but what is known of a more
    general level alone has its sign whether or not one was made (DEC-021 point 4), and so has what
    its field place contests."""
    backed = {each.backed for each in said if each.beside}
    least = next((each for each in _LEAST_FIRST if each in backed), None)
    look = any(each.in_general or each.contested or (reviewed and each.doubtful) for each in said)
    return Signal(least, look)


def least_sure_first(said: Iterable[Statement]) -> list[Statement]:
    """`said` as a card tells it."""

    def by(each: Statement) -> tuple[bool, int]:
        backed = len(_LEAST_FIRST) if each.backed is None else _LEAST_FIRST.index(each.backed)
        return not each.doubtful, backed

    return sorted(said, key=by)


# --- the words a sketch was drawn from ------------------------------------------------------------


def of(
    claims: Iterable[Claim],
    review: Review | None,
    passages: Passages,
    notes: Mapping[int, frozenset[int]],
    things: Mapping[int, Collection[str]],
    levels: Levels | None = None,
    at_places: AtPlaces | None = None,
) -> list[Placed]:
    """Each sentence of `claims`, the words a sketch was drawn from, that claims something, and each
    thing `review` says was left out and would mislead, with what it is of. `passages` are what
    research keeps, `notes` the elements each behaviour note involves, and `things` the names each
    real thing has or had, by the number of the element that shows it. A sentence of `levels` keeps
    its signal and is in doubt, since it is known of no more than a more general level (DEC-021
    point 4), and so is one of a line contested in `at_places`, whatever `review` says of it."""
    judged = _Judged(review, passages)
    general = levels or {}
    told: list[Placed] = [
        (
            stands(each.place, notes),
            _of_its_place(_of_its_level(judged.statement(each), each, general), at_place),
        )
        for each, at_place in _each_at_its_place(claims, at_places or {})
        if not _ASKS.match(each.place)
    ]
    return [*told, *judged.left_out(things)]


def _of_its_level(said: Statement, claim: Claim, levels: Levels) -> Statement:
    """`said`, of `claim`, in doubt with what its level leaves open where that is a more general
    one."""
    known = levels.get((claim.place, said.words))
    if known is None:
        return said
    found = f"{said.found}. {capital(known)}"
    return replace(said, doubtful=True, found=found, in_general=True)


def _each_at_its_place(
    claims: Iterable[Claim], at_places: AtPlaces
) -> Iterator[tuple[Claim, AtPlace]]:
    """Each of `claims` with how the line it is a sentence of was had at its field place. Lines that
    share a sentence are told apart by their order, which the claims keep."""
    met: Counter[tuple[str, str]] = Counter()
    for each in claims:
        sentence = (each.place, one_line(each.words))
        lines = at_places.get(sentence, ())
        yield each, lines[min(met[sentence], len(lines) - 1)] if lines else AtPlace.STANDS
        met[sentence] += 1


def _of_its_place(said: Statement, at_place: AtPlace) -> Statement:
    """`said` as its field place has it, `at_place`: in doubt with that where it is contested, and
    with a word, and no doubt, where only another that says the same is."""
    if at_place is AtPlace.CONTESTED:
        return replace(said, doubtful=True, found=f"{said.found}. {_CONTESTED}", contested=True)
    if at_place is AtPlace.ALSO_CONTESTED:
        return replace(said, found=f"{said.found}. {capital(said_alike.ALSO_CONTESTED)}")
    return said


def stands(place: str, notes: Mapping[int, frozenset[int]]) -> Stands:
    """What the words at `place` of a proposal are of, where `notes` are the elements each behaviour
    note involves."""
    note, frame, element = (form.search(place) for form in (_A_NOTE, _IN_A_FRAME, _OF_AN_ELEMENT))
    if note is not None:
        return Stands(notes.get(int(note[1]), frozenset()))
    of = frozenset({int(element[1] or element[2])}) if element is not None else frozenset[int]()
    return Stands(of, int(frame[1]) if frame is not None else None)


class _Judged:
    """What a review says of each sentence it judged, found by where it stood and its words; and
    nothing, where there is none."""

    def __init__(self, review: Review | None, passages: Passages) -> None:
        data = review.data if review is not None and review.not_reviewed is None else {}
        self._data = data
        self._passages = passages
        self._answers = fact_findings.answers_of(data)
        self._about = {
            each.get(fact_reviews.NUMBER): as_text(each.get(fact_reviews.ABOUT)) or ""
            for each in map(as_mapping, as_list(data.get(fact_reviews.ANSWERS)))
        }
        self._claims = {
            (_text(each, fact_reviews.PLACE), _text(each, fact_reviews.WORDS)): each
            for each in map(as_mapping, as_list(data.get(fact_reviews.CLAIMS)))
        }

    def statement(self, claim: Claim) -> Statement:
        words, beside = one_line(claim.words), _BESIDE.match(claim.place) is not None
        entry = self._claims.get((one_line(claim.place), words))
        verdict = entry.get(fact_reviews.VERDICT) if entry is not None else verdicts.NOT_JUDGED
        if entry is None or verdict == verdicts.NOT_JUDGED:
            return Statement(words, Backed.NOT_CHECKED, True, NOT_CHECKED, beside=beside)
        if verdict == verdicts.OF_NO_REAL_THING:
            return Statement(words, None, False, _OF_NOTHING_REAL, beside=beside)
        said = [as_mapping(each) for each in as_list(entry.get(fact_reviews.SAID))]
        numbers = [n for each in said for n in as_list(each.get(fact_reviews.ANSWERS))]
        quotes, held_back = self._quotes(numbers)
        reasons = [
            (_text(each, fact_reviews.WHY), as_list(each.get(fact_reviews.ANSWERS)))
            for each in said
        ]
        shown = [why for why, of in reasons if why and not self._addressing(of)]
        says_so = [
            n
            for each in said
            if each.get(fact_reviews.VERDICT) == verdicts.HOLDS
            for n in as_list(each.get(fact_reviews.ANSWERS))
        ]
        holds = verdict == verdicts.HOLDS
        disputed = verdict == verdicts.CONTRADICTED and any(
            each.get(fact_reviews.VERDICT) == verdicts.HOLDS for each in said
        )
        kind = fact_findings.DISPUTED if disputed else str(verdict)
        sites = self._sites(says_so)
        return Statement(
            words=words,
            backed=bars(sites),
            doubtful=not holds or not sites,
            found=say_so(sites) if holds else capital(fact_findings.SAID_OF.get(kind, kind)),
            reason=" ".join(capital(why) for why in dict.fromkeys(shown)),
            despite=_despite(entry),
            quotes=quotes,
            held_back=held_back + sum(1 for why, of in reasons if why and self._addressing(of)),
            beside=beside,
        )

    def left_out(self, things: Mapping[int, Collection[str]]) -> list[Placed]:
        """Each thing left out that would mislead, with the real things its answers are about."""
        found: list[Placed] = []
        for entry in map(as_mapping, as_list(self._data.get(fact_reviews.LEFT_OUT))):
            if entry.get(fact_reviews.MISLEADS) is not True:
                continue
            numbers = as_list(entry.get(fact_reviews.ANSWERS))
            about = {fact_questions.key_of(self._about.get(n, "")) for n in numbers}
            of = frozenset(
                number
                for number, names in things.items()
                if not about.isdisjoint(map(fact_questions.key_of, names))
            )
            quotes, held_back = self._quotes(numbers)
            hidden = self._addressing(numbers)
            words = "Something a passage that addresses an AI tells"
            statement = Statement(
                words=words if hidden else _text(entry, fact_reviews.SAYS),
                backed=None,
                doubtful=True,
                found=capital(fact_findings.SAID_OF[fact_findings.MISLEADING]),
                reason="" if hidden else capital(_text(entry, fact_reviews.HOW)),
                despite=_despite(entry),
                quotes=quotes,
                held_back=held_back + hidden,
            )
            found.append((Stands(of), statement))
        return found

    def _sites(self, numbers: Sequence[Any]) -> int:
        """On how many websites the answers `numbers` stand, but for what is held back."""
        return fact_sites.counted(
            Backing(each.source, words)
            for each in fact_findings.quotes(numbers, self._answers)
            if not self._passages.holds_back_quote(each)
            for words in self._words_of(each)
        )

    def _words_of(self, quote: Quote) -> Iterator[str]:
        """Each passage `quote` is from, as research keeps it, or the quote where it no longer
        does."""
        for slug in quote.passages:
            passage = self._passages.kept.get(slug)
            yield passage.words if passage is not None else quote.quote

    def _quotes(self, numbers: Sequence[Any]) -> tuple[tuple[Quoted, ...], int]:
        """What the answers `numbers` quote, but what addresses an AI, and how many do that."""
        return self._passages.shown(fact_findings.quotes(numbers, self._answers))

    def _addressing(self, numbers: Iterable[Any]) -> bool:
        named = (self._answers[n] for n in numbers if n in self._answers)
        return any(map(self._passages.holds_back_quote, named))


def _text(entry: Mapping[str, Any], key: str) -> str:
    return one_line(as_text(entry.get(key)) or "")


def _despite(entry: Mapping[str, Any]) -> str | None:
    return _text(as_mapping(entry.get(fact_reviews.DESPITE)), fact_reviews.WHY) or None
