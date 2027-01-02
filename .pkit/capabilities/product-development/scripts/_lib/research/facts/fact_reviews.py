"""A fact review as data, whatever it judged (DEC-015 points 4, 5 and 7): made of what a judging run
came to, or of why none could be made. It keeps the fingerprint of the words judged, each claim with
its verdict, what the proposal leaves out, and the answers those rest on, each with its quote, its
source and its model, so that it points into no reading. The keys stand here, and `fact_findings`
reads by them what a review left open. The capability's shared shapes hold the forms."""

from __future__ import annotations

from collections.abc import Container, Mapping
from typing import Any

from _lib.common.reading import as_mapping, as_text
from _lib.records.shaping import shaping
from _lib.research.facts import fact_answers
from _lib.research.facts.fact_basis import Basis
from _lib.research.facts.fact_verdicts import Said, Verdicts

#: The keys of a review.
AT = shaping.AT
JUDGED = "judged"
PASSAGES = "passages"
KEPT = "kept"
READ = "read"
MAY_SAY_MORE = "may-say-more"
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
MODEL_BY = fact_answers.MODEL_BY
SOURCE = "source"
ADDRESSES_AN_AI = "addresses-an-ai"


def made(at: str, judged: Mapping[str, Any], basis: Basis, verdicts: Verdicts) -> dict[str, Any]:
    """The review `verdicts` come to, made at the moment `at` of the words whose fingerprint is
    `judged`, with those of the answers of `basis` that it rests on."""
    claims = [
        {
            NUMBER: each.claim.number,
            PLACE: each.claim.place,
            WORDS: each.claim.words,
            VERDICT: each.verdict,
            **({BECAUSE: each.because} if each.because else {}),
            **({SAID: [_said(said) for said in each.said]} if each.said else {}),
        }
        for each in verdicts.claims
    ]
    left_out = [
        {
            NUMBER: number,
            SAYS: each.says,
            MISLEADS: each.misleads,
            **({HOW: each.how} if each.how else {}),
            ANSWERS: list(each.answers),
        }
        for number, each in enumerate(verdicts.left_out, start=1)
    ]
    named = {n for each in verdicts.claims for said in each.said for n in said.answers}
    named |= {n for each in verdicts.left_out for n in each.answers}
    return {
        AT: at,
        JUDGED: judged,
        PASSAGES: passages(basis),
        CLAIMS: claims,
        LEFT_OUT: left_out,
        ANSWERS: rested_on(basis, named),
    }


def passages(basis: Basis) -> dict[str, int]:
    """How much of what research quoted, and of the answers read, `basis` takes in."""
    return {
        KEPT: basis.passages,
        READ: basis.passages_read,
        **({MAY_SAY_MORE: basis.may_say_more} if basis.may_say_more else {}),
        **({NOT_GIVEN: basis.not_given} if basis.not_given else {}),
    }


def rested_on(basis: Basis, named: Container[int]) -> list[dict[str, Any]]:
    """Each answer of `basis` whose number is among those `named`, whole."""
    return [
        {
            NUMBER: each.number,
            ABOUT: basis.things[each.thing - 1].name,
            **({QUESTION: each.question} if each.question else {}),
            SAYS: each.answer.says,
            PASSAGE: each.answer.passage,
            QUOTE: each.answer.quote,
            **({MODEL: each.answer.model} if each.answer.model else {}),
            **({MODEL_BY: fact_answers.TITLE} if each.answer.by_title else {}),
            SOURCE: basis.sources.get(each.answer.passage, each.answer.passage),
            **({ADDRESSES_AN_AI: True} if each.addresses_an_ai else {}),
        }
        for each in basis.answers
        if each.number in named
    ]


def _said(said: Said) -> dict[str, Any]:
    return {
        VERDICT: said.verdict,
        **({ANSWERS: list(said.answers)} if said.answers else {}),
        **({WHY: said.why} if said.why else {}),
    }


def why_none(review: Mapping[str, Any]) -> str | None:
    """Why no review could be made, in the command's words; None where `review` is one."""
    entry = as_mapping(review.get(NOT_REVIEWED))
    return (as_text(entry.get(WORDS)) or "") if entry else None


def how_many(review: Mapping[str, Any], key: str) -> int:
    """What `review` counts under `key`, `KEPT`, `READ`, `MAY_SAY_MORE` or `NOT_GIVEN`."""
    number = as_mapping(review.get(PASSAGES)).get(key)
    return number if isinstance(number, int) else 0


def none_made(at: str, judged: Mapping[str, Any], why: str, words: str) -> dict[str, Any]:
    """That no review could be made at the moment `at` of the words whose fingerprint is `judged`:
    `why`, by its name, and in the command's own words."""
    return {AT: at, JUDGED: judged, NOT_REVIEWED: {WHY: why, WORDS: words}}
