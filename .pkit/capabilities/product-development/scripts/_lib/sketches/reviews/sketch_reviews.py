"""What the fact reviews of a sketch request say (product-development DEC-015 points 4, 5 and 7):
each what the capability's fact reviewer found when it held the request's words against what it had
read, or why no review could be made; the latest is the one that counts. A review keeps the
fingerprint of the words it judged, each claim with its verdict, what the proposal leaves out, and
the answers those rest on, each with its quote, its source and its model, so that it points into no
reading; and why the person went on against a finding, where they did. How one is made and kept is
`sketch_review_files`'.

What a review left open is told by `Finding`, the worst first, for whoever shows it: `show`, the
sketch explorer, the question that takes the person's yes, and the guide."""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from _lib.common.model import Holdings
from _lib.common.plain_text import capital, one_line
from _lib.common.reading import as_list, as_mapping, as_text
from _lib.records.shaping import shaping
from _lib.research.facts import fact_verdicts
from _lib.sketches.reviews.sketch_proposal import Proposal

#: The key a request's file of reviews holds them under, and those of one review.
REVIEWS = "reviews"
AT = shaping.AT
JUDGED = "judged"
PASSAGES = "passages"
KEPT = "kept"
READ = "read"
NOT_GIVEN = "answers-not-given"
CLAIMS = "claims"
LEFT_OUT = "left-out"
ANSWERS = "answers"
NOT_REVIEWED = "not-reviewed"

#: The keys of a claim, of what is left out, and of an answer, beside those of a verdict.
NUMBER = "number"
PLACE = "place"
WORDS = "words"
VERDICT = "verdict"
SAID = "said"
BECAUSE = "because"
WHY = "why"
SAYS = "says"
MISLEADS = "misleads"
HOW = "how"
DESPITE = "despite"
ABOUT = "about"
QUESTION = "question"
QUOTE = "quote"
PASSAGE = "passage"
MODEL = "model"
SOURCE = "source"
ADDRESSES_AN_AI = "addresses-an-ai"

#: What stands before the number of a claim, or of something left out, in a finding's name.
_CLAIM = "claim"
_LEFT_OUT = "left-out"

#: How prose says a verdict of a claim that does not simply hold.
SAID_OF = {
    fact_verdicts.CONTRADICTED: "contradicted",
    fact_verdicts.SAYS_MORE: "says more than its source",
    fact_verdicts.ANOTHER_MODEL: "of another model",
    fact_verdicts.NO_SOURCE: "no source",
    fact_verdicts.NOT_JUDGED: "not judged",
}

#: Findings of each kind, the worst first; what is left out has one place where it misleads and one
#: where it does not.
_ORDER = (
    fact_verdicts.CONTRADICTED,
    MISLEADS,
    fact_verdicts.SAYS_MORE,
    fact_verdicts.ANOTHER_MODEL,
    fact_verdicts.NOT_JUDGED,
    fact_verdicts.NO_SOURCE,
    LEFT_OUT,
)


@dataclass(frozen=True)
class Quote:
    """An answer a finding rests on: what it says, its passage's exact words, that passage, by its
    slug, the address it is from, the model it is of, None where it names none, and whether the
    passage addresses an AI."""

    says: str
    quote: str
    passage: str
    source: str
    model: str | None
    addresses_an_ai: bool


@dataclass(frozen=True)
class Finding:
    """Something a review left open: its `name`, by which the person answers it, such as `claim-4`
    or `left-out-1`; the `verdict` on a claim, None for something left out; whether that
    `misleads`; `where` the claim stands, empty for something left out; the claim's words, or what
    is left out; `why`, in the reviewer's words or the command's; the answers it rests on; and why
    the person went on against it, None where they did not say."""

    name: str
    verdict: str | None
    misleads: bool
    where: str
    words: str
    why: str
    quotes: tuple[Quote, ...]
    despite: str | None

    @property
    def needs_a_why(self) -> bool:
        """Whether a sketch is drawn against it only with the person's why (DEC-015 point 5)."""
        return self.verdict == fact_verdicts.CONTRADICTED or self.misleads

    @property
    def said(self) -> str:
        """How prose says what kind of finding it is."""
        if self.verdict is None:
            return "left out, and it would mislead" if self.misleads else "left out"
        return SAID_OF[self.verdict]

    @property
    def told(self) -> str:
        """The finding as a line of prose tells it: what kind it is, the words, where they stand
        and why."""
        words = f"\u201c{self.words}\u201d"
        where = f" ({self.where})" if self.where else ""
        stop = "" if not where and self.words.endswith((".", "!", "?")) else "."
        return f"{self.said}: {words}{where}{stop}{f' {self.why}' if self.why else ''}"


@dataclass(frozen=True)
class Review:
    """One review of a request's words, as its file holds it."""

    data: Mapping[str, Any]

    @property
    def not_reviewed(self) -> str | None:
        """Why no review could be made, in the command's words; None where one was."""
        entry = as_mapping(self.data.get(NOT_REVIEWED))
        return (as_text(entry.get(WORDS)) or "") if entry else None

    @property
    def verdicts(self) -> Counter[str]:
        """How many claims have each verdict."""
        return Counter(str(each.get(VERDICT)) for each in self._claims)

    @property
    def passages_kept(self) -> int:
        """How many passages research had kept for the product when it was made."""
        return self._count(KEPT)

    @property
    def passages_not_read(self) -> int:
        """How many of those were not read for each of the real things."""
        return self._count(KEPT) - self._count(READ)

    @property
    def answers_not_given(self) -> int:
        """How many answers were too many for the one run."""
        return self._count(NOT_GIVEN)

    @property
    def findings(self) -> list[Finding]:
        """What it left open, the worst first."""
        answers = {
            each.get(NUMBER): _quote(each)
            for each in map(as_mapping, as_list(self.data.get(ANSWERS)))
        }
        found = [
            *(_of_claim(each, answers) for each in self._claims if each.get(VERDICT) in SAID_OF),
            *(_of_left_out(each, answers) for each in self._left_out),
        ]
        return sorted(found, key=_rank)

    @property
    def unanswered(self) -> list[Finding]:
        """Each finding that takes the person's why and has none."""
        return [each for each in self.findings if each.needs_a_why and each.despite is None]

    def judged(self, proposal: Proposal) -> bool:
        """Whether the words it judged are those of `proposal`."""
        return proposal.matches(self.data.get(JUDGED))

    def with_whys(self, whys: Mapping[str, Mapping[str, Any]]) -> Review:
        """This review, keeping `whys`, each the person's, with who and when, by the name of the
        finding they went on against."""

        def kept(key: str, kind: str) -> list[dict[str, Any]]:
            return [
                {**each, **({DESPITE: whys[name]} if name in whys else {})}
                for each in map(as_mapping, as_list(self.data.get(key)))
                for name in (_name(kind, each),)
            ]

        return Review(
            {**self.data, CLAIMS: kept(CLAIMS, _CLAIM), LEFT_OUT: kept(LEFT_OUT, _LEFT_OUT)}
        )

    @property
    def _claims(self) -> list[Mapping[str, Any]]:
        return [as_mapping(each) for each in as_list(self.data.get(CLAIMS))]

    @property
    def _left_out(self) -> list[Mapping[str, Any]]:
        return [as_mapping(each) for each in as_list(self.data.get(LEFT_OUT))]

    def _count(self, key: str) -> int:
        number = as_mapping(self.data.get(PASSAGES)).get(key)
        return number if isinstance(number, int) else 0


def _name(kind: str, entry: Mapping[str, Any]) -> str:
    return f"{kind}-{entry.get(NUMBER)}"


def _rank(finding: Finding) -> int:
    kind = finding.verdict or (MISLEADS if finding.misleads else LEFT_OUT)
    return _ORDER.index(kind)


def _of_claim(claim: Mapping[str, Any], answers: Mapping[Any, Quote]) -> Finding:
    said = [as_mapping(each) for each in as_list(claim.get(SAID))]
    whys = [as_text(claim.get(BECAUSE)), *(as_text(each.get(WHY)) for each in said)]
    return Finding(
        name=_name(_CLAIM, claim),
        verdict=str(claim[VERDICT]),
        misleads=False,
        where=one_line(as_text(claim.get(PLACE)) or ""),
        words=one_line(as_text(claim.get(WORDS)) or ""),
        why=" ".join(capital(one_line(each)) for each in dict.fromkeys(whys) if each),
        quotes=_quotes([n for each in said for n in as_list(each.get(ANSWERS))], answers),
        despite=_despite(claim),
    )


def _of_left_out(entry: Mapping[str, Any], answers: Mapping[Any, Quote]) -> Finding:
    return Finding(
        name=_name(_LEFT_OUT, entry),
        verdict=None,
        misleads=entry.get(MISLEADS) is True,
        where="",
        words=one_line(as_text(entry.get(SAYS)) or ""),
        why=one_line(as_text(entry.get(HOW)) or ""),
        quotes=_quotes(as_list(entry.get(ANSWERS)), answers),
        despite=_despite(entry),
    )


def _quotes(numbers: Sequence[Any], answers: Mapping[Any, Quote]) -> tuple[Quote, ...]:
    return tuple(answers[each] for each in dict.fromkeys(numbers) if each in answers)


def _quote(entry: Mapping[str, Any]) -> Quote:
    def text(key: str) -> str:
        return one_line(as_text(entry.get(key)) or "")

    return Quote(
        says=text(SAYS),
        quote=text(QUOTE),
        passage=text(PASSAGE),
        source=text(SOURCE),
        model=text(MODEL) or None,
        addresses_an_ai=entry.get(ADDRESSES_AN_AI) is True,
    )


def _despite(entry: Mapping[str, Any]) -> str | None:
    why = as_text(as_mapping(entry.get(DESPITE)).get(WHY))
    return one_line(why) if why else None


# --- a request's ---------------------------------------------------------------------------------


def of_request(held: Holdings, request_id: str) -> list[Review]:
    """The reviews of the request `request_id`, the latest last."""
    record = held.fact_reviews.get(request_id)
    entries = as_list(record.data.get(REVIEWS)) if record is not None else []
    return [Review(as_mapping(each)) for each in entries]


def latest(held: Holdings, request_id: str) -> Review | None:
    """The review of the request `request_id` that counts, None where it has none."""
    return next(reversed(of_request(held, request_id)), None)
