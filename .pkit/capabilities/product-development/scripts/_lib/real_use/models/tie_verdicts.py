"""What a run that judges ties between models answers, held to its form and to the passages it was
given (product-development DEC-021 point 2). The answer is one JSON object that repeats the code on
its file's last line:

    {"code": "bf9a1c2e",
     "ties": [
       {"number": 1, "verdict": "holds", "why": "",
        "said-by": [{"passage": "old-manual", "quote": "the tall lamp is a wick lamp"}]},
       {"number": 2, "verdict": "no-source", "said-by": [], "why": "It names both, and no more."}],
     "addressing": ["odd-page"]}

A tie holds only on a quote that stands in a passage it cites, and never on one alone that addresses
an AI. What a run said nothing of that stands is *not judged*, never good. The words are an agent's,
so why something was dropped is said here in words of the command's own."""

from __future__ import annotations

from collections import Counter
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from _lib.common.plain_text import capital
from _lib.common.reading import as_list, as_mapping, as_text
from _lib.real_use.models.tie_reviews import Claim, Found, Quoted
from _lib.research.facts import fact_answers, fact_verdicts
from _lib.research.facts.fact_limits import FactLimits
from _lib.research.facts.fact_passages import Passage
from _lib.research.facts.fact_verdicts import (
    CONTRADICTED,
    HOLDS,
    NO_SOURCE,
    NOT_JUDGED,
    SAYS_MORE,
    WORST_FIRST,
)

#: The verdicts there are on a tie.
ON_A_TIE = (CONTRADICTED, SAYS_MORE, NO_SOURCE, HOLDS)

# --- why something was dropped --------------------------------------------------------------------

NO_TIE = "of no tie the run was to judge"
NO_VERDICT = "that is none of the verdicts there are on a tie"
NO_QUOTE = "that a tie holds, with no quote that stands in a passage it cites"
ONLY_TO_AN_AI = "that rests only on a passage that addresses an AI, on which nothing holds"


@dataclass
class Came:
    """What one run came to: what stands of each tie, in the order they were given; and how much was
    dropped, by why."""

    found: list[Found] = field(default_factory=list)
    dropped: Counter[str] = field(default_factory=Counter)


def read(
    answer: str,
    code: str,
    claims: Sequence[Claim],
    passages: Mapping[str, Passage],
    limits: FactLimits,
) -> Came:
    """What holds of the `answer` on a file that gave `claims` and ends in `code`. Raises
    fact_answers.BrokenForm and NoCode."""
    data = fact_answers.document(answer, code, ("ties", "addressing"))
    to_an_ai = {each for each in data["addressing"] if isinstance(each, str)}
    came = Came()
    stands: dict[int, list[Found]] = {number: [] for number in range(1, len(claims) + 1)}
    lost: dict[int, str] = {}
    for entry in map(as_mapping, data["ties"]):
        number = entry.get("number")
        if not fact_verdicts.is_number(number) or number not in stands:
            came.dropped[NO_TIE] += 1
            continue
        found, why_not = _found(entry, claims[number - 1], passages, to_an_ai, limits)
        if found is None:
            came.dropped[why_not] += 1
            lost.setdefault(number, why_not)
        else:
            stands[number].append(found)
    came.found = [_one_of(several, lost.get(number)) for number, several in stands.items()]
    return came


def _found(
    entry: Mapping[str, Any],
    claim: Claim,
    passages: Mapping[str, Passage],
    to_an_ai: Collection[str],
    limits: FactLimits,
) -> tuple[Found | None, str]:
    """What stands of the verdict `entry` gives on `claim`, or None with why it is dropped."""
    verdict = as_text(entry.get("verdict")) or ""
    if verdict not in ON_A_TIE:
        return None, NO_VERDICT
    cited = {slug for slug, _ in claim.passages}
    said_by: dict[str, Quoted] = {}
    for each in map(as_mapping, as_list(entry.get("said-by"))):
        slug = as_text(each.get("passage")) or ""
        words = fact_verdicts.quoted(passages.get(slug) if slug in cited else None, each, limits)
        if words is not None:
            said_by.setdefault(slug, Quoted(slug, words, slug in to_an_ai))
    if verdict == HOLDS and all(each.addresses_an_ai for each in said_by.values()):
        return None, ONLY_TO_AN_AI if said_by else NO_QUOTE
    why = fact_verdicts.words(entry, "why", limits)
    return Found(verdict, tuple(said_by.values()), why), ""


def _one_of(several: Sequence[Found], lost: str | None) -> Found:
    """The worst of `several` verdicts on one tie, and *not judged* where there is none, or where
    the worst is good and another was dropped, for `lost`, which may have been worse."""
    if several and (worst := min(several, key=_badness)) and (lost is None or _is_bad(worst)):
        return worst
    because = f"the run gave a verdict {lost}" if lost is not None else fact_verdicts.SILENT
    return Found(NOT_JUDGED, why=f"{capital(because)}.")


def _badness(found: Found) -> int:
    return WORST_FIRST.index(found.verdict)


def _is_bad(found: Found) -> bool:
    return found.verdict != HOLDS
