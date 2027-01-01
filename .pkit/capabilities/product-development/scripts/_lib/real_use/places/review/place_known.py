"""The verdicts on a field place that count already (product-development DEC-017 point 3), from its
kept review and from one that waits: each by the key of what it judged, with the answers it rests
on. So only what changed is judged."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from _lib.real_use.places.field_place_reviews import Reviewed, Verdict
from _lib.records.fingerprint import Fingerprint
from _lib.research.facts import fact_reviews, fact_verdicts


@dataclass(frozen=True)
class Known:
    """A verdict that counts, with the answers it rests on, each as a review's file holds it."""

    verdict: Verdict
    answers: tuple[Mapping[str, Any], ...]


def verdicts(reviewed: Iterable[Reviewed]) -> dict[Fingerprint, Known]:
    """The verdicts that what was `reviewed` holds, by what each judged, a later one in the place of
    an earlier one. What was not judged has none."""
    found: dict[Fingerprint, Known] = {}
    for each in reviewed:
        held = each.found
        if held is None:
            continue
        by_number = {answer.get(fact_reviews.NUMBER): answer for answer in held.answers}
        for verdict in held.verdicts:
            if verdict.judged is None or verdict.verdict == fact_verdicts.NOT_JUDGED:
                continue
            answers = tuple(by_number[number] for number in verdict.answers if number in by_number)
            found[verdict.judged] = Known(verdict, answers)
    return found
