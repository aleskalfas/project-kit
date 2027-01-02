"""What a fact review left open (DEC-015 points 4 and 5), each a `Finding`, the worst first, for
whoever shows it, with the quotes it rests on. A claim that one passage says and another denies is
told as one its sources disagree on, never as false, though the worst verdict stands. Which findings
take the person's why is the caller's to say, since it hangs on what the words are for."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any

from _lib.common.plain_text import capital, one_line
from _lib.common.reading import as_list, as_mapping, as_text
from _lib.research.facts import fact_answers, fact_passages, fact_reviews, fact_verdicts

#: What stands before the number of a claim, or of something left out, in a finding's name.
CLAIM = "claim"
LEFT_OUT = "left-out"

# --- the kinds of finding -------------------------------------------------------------------------

#: That one passage says the claim, and another says what cannot be true together with it.
DISPUTED = "disputed"
#: What is left out, where that would mislead, and where it misleads nobody.
MISLEADING = "misleading"
HARMLESS = "harmless"
#: That a source says the words, and none of which model.
MODEL_UNSAID = "model-unsaid"

#: How prose says each kind, the worst first. A claim that simply holds, and words that say nothing
#: of a real thing, are no finding.
SAID_OF = {
    fact_verdicts.CONTRADICTED: "contradicted",
    DISPUTED: "sources disagree",
    MISLEADING: "left out, and it would mislead",
    fact_verdicts.SAYS_MORE: "says more than its source",
    fact_verdicts.ANOTHER_MODEL: "of another model",
    fact_verdicts.NOT_JUDGED: "not judged",
    fact_verdicts.NO_SOURCE: "no source",
    MODEL_UNSAID: "the words hold, but no source says of which model",
    HARMLESS: "left out, misleading nobody",
}
_ORDER = tuple(SAID_OF)

#: What stands between the slugs of several passages. No slug holds it.
_BETWEEN = ", "


@dataclass(frozen=True)
class Quote:
    """What a finding rests on: what an answer says, its passage's exact words, that passage, by its
    slug, the address it is from, the model it is of, with that its page's title alone says so
    (`of_model`), None where none is named, and whether the passage addresses an AI. Where several
    reports kept these words of one page, `passage` names each of theirs."""

    says: str
    quote: str
    passage: str
    source: str
    model: str | None
    addresses_an_ai: bool

    @property
    def passages(self) -> tuple[str, ...]:
        """Each passage named, by its slug."""
        return tuple(self.passage.split(_BETWEEN))


@dataclass(frozen=True)
class Finding:
    """Something a review left open: its `name`, by which the person answers it, such as `claim-4`
    or `left-out-1`; its `kind`, one of `SAID_OF`; whether it `needs_a_why` of the person's before
    anyone goes on against it; `where` the claim stands, empty for something left out; the claim's
    words, or what is left out; `why`, in the reviewer's words or the command's; the answers it
    rests on; and why the person went on against it, None where they did not say."""

    name: str
    kind: str
    needs_a_why: bool
    where: str
    words: str
    why: str
    quotes: tuple[Quote, ...]
    despite: str | None

    @property
    def said(self) -> str:
        """How prose says what kind of finding it is."""
        return SAID_OF[self.kind]

    @property
    def told(self) -> str:
        """The finding as a line of prose tells it: what kind it is, the words, where they stand
        and why."""
        words = f"“{self.words}”"
        where = f" ({self.where})" if self.where else ""
        stop = "" if not where and self.words.endswith((".", "!", "?")) else "."
        return f"{self.said}: {words}{where}{stop}{f' {self.why}' if self.why else ''}"


def of(review: Mapping[str, Any], needs_a_why: Callable[[str], bool]) -> list[Finding]:
    """What the review `review` left open, the worst first. `needs_a_why` tells of a kind whether
    the person goes on against it only with their why."""
    answers = answers_of(review)
    claims = map(as_mapping, as_list(review.get(fact_reviews.CLAIMS)))
    left_out = map(as_mapping, as_list(review.get(fact_reviews.LEFT_OUT)))
    found = [
        *(
            _of_claim(each, answers, needs_a_why)
            for each in claims
            if each.get(fact_reviews.VERDICT) in SAID_OF
        ),
        *(_of_left_out(each, answers, needs_a_why) for each in left_out),
    ]
    return sorted(found, key=lambda each: _ORDER.index(each.kind))


def answers_of(review: Mapping[str, Any]) -> dict[Any, Quote]:
    """The answers the review `review` rests on, by their numbers."""
    entries = map(as_mapping, as_list(review.get(fact_reviews.ANSWERS)))
    return {each.get(fact_reviews.NUMBER): _quote(each) for each in entries}


def name(prefix: str, entry: Mapping[str, Any]) -> str:
    """The name of the finding on `entry`, a claim of a review or what one says is left out."""
    return f"{prefix}-{entry.get(fact_reviews.NUMBER)}"


def _of_claim(
    claim: Mapping[str, Any], answers: Mapping[Any, Quote], needs_a_why: Callable[[str], bool]
) -> Finding:
    said = [as_mapping(each) for each in as_list(claim.get(fact_reviews.SAID))]
    kind = str(claim[fact_reviews.VERDICT])
    if kind == fact_verdicts.CONTRADICTED and any(
        each.get(fact_reviews.VERDICT) == fact_verdicts.HOLDS for each in said
    ):
        kind = DISPUTED
    whys = [
        as_text(claim.get(fact_reviews.BECAUSE)),
        *(as_text(each.get(fact_reviews.WHY)) for each in said),
    ]
    named = [n for each in said for n in as_list(each.get(fact_reviews.ANSWERS))]
    return Finding(
        name=name(CLAIM, claim),
        kind=kind,
        needs_a_why=needs_a_why(kind),
        where=one_line(as_text(claim.get(fact_reviews.PLACE)) or ""),
        words=one_line(as_text(claim.get(fact_reviews.WORDS)) or ""),
        why=" ".join(capital(one_line(each)) for each in dict.fromkeys(whys) if each),
        quotes=quotes(named, answers),
        despite=_despite(claim),
    )


def _of_left_out(
    entry: Mapping[str, Any], answers: Mapping[Any, Quote], needs_a_why: Callable[[str], bool]
) -> Finding:
    kind = MISLEADING if entry.get(fact_reviews.MISLEADS) is True else HARMLESS
    return Finding(
        name=name(LEFT_OUT, entry),
        kind=kind,
        needs_a_why=needs_a_why(kind),
        where="",
        words=one_line(as_text(entry.get(fact_reviews.SAYS)) or ""),
        why=one_line(as_text(entry.get(fact_reviews.HOW)) or ""),
        quotes=quotes(as_list(entry.get(fact_reviews.ANSWERS)), answers),
        despite=_despite(entry),
    )


def quotes(numbers: Sequence[Any], answers: Mapping[Any, Quote]) -> tuple[Quote, ...]:
    """Those of `answers` whose numbers are given, the same words of one page once."""
    found: dict[tuple[str, str], list[Quote]] = {}
    for each in dict.fromkeys(numbers):
        if each in answers:
            quote = answers[each]
            found.setdefault((quote.quote, quote.source), []).append(quote)
    return tuple(map(_as_one, found.values()))


def _as_one(alike: Sequence[Quote]) -> Quote:
    """Quotes of the same words of one page as one, with each passage and each model they name."""
    return replace(
        alike[0],
        passage=_BETWEEN.join(dict.fromkeys(each.passage for each in alike)),
        model=models_of(each.model for each in alike),
        addresses_an_ai=any(each.addresses_an_ai for each in alike),
    )


def _quote(entry: Mapping[str, Any]) -> Quote:
    def text(key: str) -> str:
        return one_line(as_text(entry.get(key)) or "")

    return Quote(
        says=text(fact_reviews.SAYS),
        quote=text(fact_reviews.QUOTE),
        passage=text(fact_reviews.PASSAGE),
        source=text(fact_reviews.SOURCE),
        model=of_model(
            text(fact_reviews.MODEL),
            by_title=entry.get(fact_reviews.MODEL_BY) == fact_answers.TITLE,
        ),
        addresses_an_ai=entry.get(fact_reviews.ADDRESSES_AN_AI) is True,
    )


def of_model(named: str, *, by_title: bool) -> str | None:
    """The model `named` as a quote's reader is told it, None where none is: where the title of its
    page alone says so, `by_title`, with that."""
    return f"{named}, {fact_passages.BY_TITLE}" if named and by_title else named or None


def models_of(named: Iterable[str | None]) -> str | None:
    """The models `named` by several quotes, each once, None where there is none. One that a passage
    names is not told as known by a page's title too."""
    found = dict.fromkeys(each for each in named if each)
    by_title = {of_model(each, by_title=True) for each in found}
    return ", ".join(each for each in found if each not in by_title) or None


def _despite(entry: Mapping[str, Any]) -> str | None:
    why = as_text(as_mapping(entry.get(fact_reviews.DESPITE)).get(fact_reviews.WHY))
    return one_line(why) if why else None
