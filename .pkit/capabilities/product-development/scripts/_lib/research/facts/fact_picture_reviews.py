"""The review of a finished drawing's pictures as data (DEC-015 points 6 and 7): made of what the
run that judged them came to, or of why none could be made, and read back as what it found. It keeps
which drawing it judged, what the run said each picture shows, which pictures nobody looked at, and
each fault with the words and the answers the pictures go against, whole, so that it points into
nothing. The capability's schema of a request's fact reviews holds the form."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from _lib.common.plain_text import capital, one_line
from _lib.common.reading import as_list, as_mapping, as_text
from _lib.research.facts import fact_findings, fact_reviews
from _lib.research.facts.fact_basis import Basis
from _lib.research.facts.fact_findings import Quote
from _lib.research.facts.fact_picture_faults import (
    FEWER_VALUES,
    GUESS_AS_KNOWN,
    OTHER_THAN_WORDS,
    Fault,
    Judged,
)
from _lib.research.facts.fact_picture_judging import Case

#: The keys of a review beside those of a review of words.
DRAWING = "drawing"
SEEN = "seen"
NOT_SEEN = "not-seen"
FAULTS = "faults"

#: The keys of a picture that was looked at, and of a fault.
PICTURE = "picture"
OF = "of"
SHOWS = "shows"
FAULT = "fault"
PICTURES = "pictures"
CLAIMS = "claims"
GUESSES = "guesses"

#: How prose says each kind of fault.
SAID_OF = {
    FEWER_VALUES: "fewer values than it had",
    OTHER_THAN_WORDS: "something else than the words",
    GUESS_AS_KNOWN: "a guess drawn as if it were known",
}


def made(
    at: str, drawing: str, basis: Basis, case: Case, judged: Judged, not_seen: Sequence[str]
) -> dict[str, Any]:
    """The review `judged` comes to, made at the moment `at` of the drawing whose digest is
    `drawing`, from `case` and the answers of `basis`. `not_seen` says what of the drawing the run
    was not given, to which each picture joins that it said nothing of."""
    silent = [
        f"{each.of}, of which the run did not say what it shows"
        for each in case.pictures
        if each.number not in judged.shown
    ]
    missing = [*not_seen, *silent]
    named = {number for each in judged.faults for number in each.answers}
    return {
        fact_reviews.AT: at,
        DRAWING: drawing,
        fact_reviews.PASSAGES: fact_reviews.passages(basis),
        SEEN: [
            {PICTURE: each.number, OF: each.of, SHOWS: judged.shown[each.number]}
            for each in case.pictures
            if each.number in judged.shown
        ],
        **({NOT_SEEN: missing} if missing else {}),
        FAULTS: [_as_data(each, case) for each in judged.faults],
        fact_reviews.ANSWERS: fact_reviews.rested_on(basis, named),
    }


def none_made(at: str, drawing: str, why: str, words: str) -> dict[str, Any]:
    """That the pictures of the drawing whose digest is `drawing` could not be judged at the moment
    `at`: `why`, by its name, and in the command's own words."""
    said = {fact_reviews.WHY: why, fact_reviews.WORDS: words}
    return {fact_reviews.AT: at, DRAWING: drawing, fact_reviews.NOT_REVIEWED: said}


def _as_data(fault: Fault, case: Case) -> dict[str, Any]:
    claims = [
        {fact_reviews.PLACE: each.place, fact_reviews.WORDS: each.words}
        for each in case.claims
        if each.number in fault.claims
    ]
    guesses = [each.words for each in case.guesses if each.number in fault.guesses]
    return {
        FAULT: fault.kind,
        PICTURES: list(fault.pictures),
        fact_reviews.SAYS: fault.says,
        fact_reviews.MISLEADS: fault.misleads,
        **({fact_reviews.HOW: fault.how} if fault.how else {}),
        **({CLAIMS: claims} if claims else {}),
        **({GUESSES: guesses} if guesses else {}),
        **({fact_reviews.ANSWERS: list(fault.answers)} if fault.answers else {}),
    }


# --- read back ------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Found:
    """What a review found wrong with the pictures: its `kind`, one of `SAID_OF`; `where`, the parts
    of the drawing the pictures are of; what they show, the agent's `words`; `why`, how that
    misleads and the words it goes against; whether it `misleads` at all; and the answers it rests
    on."""

    kind: str
    where: str
    words: str
    why: str
    misleads: bool
    quotes: tuple[Quote, ...]

    @property
    def said(self) -> str:
        """How prose says what kind of fault it is."""
        return f"{SAID_OF[self.kind]}{'' if self.misleads else ', misleading nobody'}"

    @property
    def told(self) -> str:
        """The fault as a line of prose tells it."""
        return f"{self.where}: {self.said}: “{self.words}”{f' {self.why}' if self.why else ''}"


def found(review: Mapping[str, Any]) -> list[Found]:
    """What the review `review` found, what misleads first and the worst of it."""
    answers = fact_findings.answers_of(review)
    of = {
        each.get(PICTURE): one_line(as_text(each.get(OF)) or "")
        for each in map(as_mapping, as_list(review.get(SEEN)))
    }
    return [
        Found(
            kind=str(each.get(FAULT)),
            where="; ".join(of[n] for n in as_list(each.get(PICTURES)) if n in of),
            words=one_line(as_text(each.get(fact_reviews.SAYS)) or ""),
            why=_why(each),
            misleads=each.get(fact_reviews.MISLEADS) is True,
            quotes=fact_findings.quotes(as_list(each.get(fact_reviews.ANSWERS)), answers),
        )
        for each in map(as_mapping, as_list(review.get(FAULTS)))
        if each.get(FAULT) in SAID_OF
    ]


def _why(fault: Mapping[str, Any]) -> str:
    """How `fault` misleads, then the words that were to be drawn and what nobody knew."""
    said = [capital(one_line(as_text(fault.get(fact_reviews.HOW)) or ""))]
    for claim in map(as_mapping, as_list(fault.get(CLAIMS))):
        words, place = (
            one_line(as_text(claim.get(key)) or "")
            for key in (fact_reviews.WORDS, fact_reviews.PLACE)
        )
        said.append(f"The words: “{words}” ({place}).")
    said += [f"Nobody knows: “{one_line(str(each))}”." for each in as_list(fault.get(GUESSES))]
    return " ".join(each for each in said if each)
