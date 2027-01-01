"""What the judging run of the fact reviewer answers, held to its form and to what it was given
(DEC-015 point 4): a verdict for each numbered claim of a proposal, and what the proposal leaves
out. The answer is one JSON object that repeats the code on its file's last line:

    {"code": "bf9a1c2e",
     "verdicts": [{"claim": 1, "verdict": "holds", "answers": [2, 5], "why": ""},
                  {"claim": 2, "verdict": "no-source", "answers": [], "why": "Nothing says it."}],
     "left-out": [{"answers": [7], "says": "The knob stays at any opening.", "misleads": true,
                   "how": "Whoever sees only the drawing takes the knob for a switch."}]}

Every verdict but *no source* names an answer that stands, and so does whatever is left out. One
that names none is dropped, and counted under why. A claim is said to hold only where nothing said
of it is worse and nothing said of it was dropped, and never on passages alone that address an AI.
One with no verdict left is *not judged*. Where several verdicts on one claim stand, the caller says
which holds of it (`Resolve`). The words are an agent's, on a stranger's text, so why
something was dropped is said here in words of the command's own."""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Container, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, TypeGuard

from _lib.common.plain_text import cut, one_line
from _lib.common.reading import as_list, as_mapping, as_text
from _lib.research.facts import fact_answers, fact_passages
from _lib.research.facts.fact_limits import FactLimits
from _lib.research.facts.fact_passages import Passage

# --- the verdicts ---------------------------------------------------------------------------------

HOLDS = "holds"
SAYS_MORE = "says-more"
CONTRADICTED = "contradicted"
ANOTHER_MODEL = "another-model"
NO_SOURCE = "no-source"

#: That a claim says nothing of any real thing, such as who sits at the next table, so there is
#: nothing to judge (DEC-015 point 1). The run may say so only of words that need not speak of one.
OF_NO_REAL_THING = "of-no-real-thing"

#: That nothing the run said of a claim stands: the command's word, never the run's.
NOT_JUDGED = "not-judged"

#: The verdicts, the worst first.
WORST_FIRST = (
    CONTRADICTED,
    SAYS_MORE,
    ANOTHER_MODEL,
    NO_SOURCE,
    NOT_JUDGED,
    HOLDS,
    OF_NO_REAL_THING,
)

#: Those the run may give.
GIVEN = tuple(each for each in WORST_FIRST if each != NOT_JUDGED)

#: Those that rest on no answer.
_WITHOUT_ANSWER = (NO_SOURCE, OF_NO_REAL_THING)

#: Which verdict holds of a claim, by those that stand of it, the worst first, one at least.
Resolve = Callable[[Sequence[str]], str]


def worst(verdicts: Sequence[str]) -> str:
    """The worst of `verdicts`, where the worst is the one to hold."""
    return min(verdicts, key=WORST_FIRST.index)


# --- why a verdict, or something left out, was dropped --------------------------------------------

NO_CLAIM = "of no claim of the proposal"
NO_VERDICT = "that is none of the verdicts there are"
NO_ANSWER = "that names no answer that stands"
ADDRESSES_AN_AI = "that rests only on a passage that addresses an AI, on which nothing holds"
OF_A_REAL_THING = "that calls a claim on a real thing one of none"
NO_FORM = "that lacks a part of its form"
TOO_MANY = "past the most one run may give"

#: Why a claim is not judged where the run said nothing of it at all.
SILENT = "the run gave no verdict on it"


@dataclass(frozen=True)
class Claim:
    """A claim of a proposal: its number, where in the proposal it stands, its words, and whether
    its place makes it one on a real thing, as the state of a knob in a frame does, so that the run
    may not say that it is of none."""

    number: int
    place: str
    words: str
    on_a_real_thing: bool


@dataclass(frozen=True)
class Said:
    """One verdict the run gave: which, the numbers of the answers it names, and why, in the
    agent's words, empty where it gave none."""

    verdict: str
    answers: tuple[int, ...]
    why: str


@dataclass(frozen=True)
class Judged:
    """What stands of a claim: its verdict; each thing the run `said` of it that stands, the worst
    first; and, where it is not judged, why, in words of the command's own."""

    claim: Claim
    verdict: str
    said: tuple[Said, ...]
    because: str = ""


@dataclass(frozen=True)
class LeftOut:
    """What the answers say and the proposal lacks: the numbers of those answers, what they say,
    whether it misleads somebody who sees only the drawing, and how."""

    answers: tuple[int, ...]
    says: str
    misleads: bool
    how: str


@dataclass
class Verdicts:
    """What one judging run came to: what stands of each claim, in the proposal's order; what is
    left out, what misleads first; and how much the command dropped, by why."""

    claims: list[Judged] = field(default_factory=list)
    left_out: list[LeftOut] = field(default_factory=list)
    dropped: Counter[str] = field(default_factory=Counter)


def read(
    answer: str,
    code: str,
    claims: Sequence[Claim],
    addressing: Mapping[int, bool],
    limits: FactLimits,
    resolve: Resolve,
) -> Verdicts:
    """What holds of the `answer` on a file that ends in `code`, to `claims`. `addressing` holds the
    number of each answer the run was given, with whether its passage addresses an AI. `resolve`
    says which of several verdicts on one claim holds. Raises fact_answers.BrokenForm and NoCode."""
    data = fact_answers.document(answer, code, ("verdicts", "left-out"))
    found = Verdicts()
    by_number = {each.number: each for each in claims}
    stands: dict[int, list[Said]] = {each: [] for each in by_number}
    lost: dict[int, str] = {}
    given = data["verdicts"]
    most = limits.judging.verdicts_a_claim * len(claims)
    found.dropped[TOO_MANY] = max(0, len(given) - most)
    for entry in map(as_mapping, given[:most]):
        number = entry.get("claim")
        if not is_number(number) or number not in by_number:
            found.dropped[NO_CLAIM] += 1
            continue
        said, why_not = _said(entry, by_number[number], addressing, limits)
        if said is None:
            found.dropped[why_not] += 1
            lost.setdefault(number, why_not)
        elif said not in stands[number]:
            stands[number].append(said)
    found.claims = [
        _judged(each, stands[each.number], lost.get(each.number), resolve) for each in claims
    ]
    _take_left_out(found, data["left-out"], addressing, limits)
    found.dropped = +found.dropped
    return found


def _said(
    entry: Mapping[str, Any], claim: Claim, addressing: Mapping[int, bool], limits: FactLimits
) -> tuple[Said | None, str]:
    """The verdict `entry` gives on `claim`, or None with why it is dropped."""
    verdict = as_text(entry.get("verdict"))
    if verdict not in GIVEN:
        return None, NO_VERDICT
    if verdict == OF_NO_REAL_THING and claim.on_a_real_thing:
        return None, OF_A_REAL_THING
    answers = () if verdict in _WITHOUT_ANSWER else named(entry.get("answers"), addressing)
    if not answers and verdict not in _WITHOUT_ANSWER:
        return None, NO_ANSWER
    if verdict == HOLDS and all(addressing[each] for each in answers):
        return None, ADDRESSES_AN_AI
    return Said(verdict, answers, words(entry, "why", limits)), ""


def _judged(claim: Claim, stands: Sequence[Said], lost: str | None, resolve: Resolve) -> Judged:
    """What stands of `claim`: what `resolve` makes of what `stands`, but *not judged* where nothing
    does, or where all that does is good and something said of it was dropped, for `lost`, which
    may have been worse."""
    said = tuple(sorted(stands, key=lambda each: WORST_FIRST.index(each.verdict)))
    verdict = resolve([each.verdict for each in said]) if said else NOT_JUDGED
    if lost is not None and WORST_FIRST.index(verdict) > WORST_FIRST.index(NOT_JUDGED):
        verdict = NOT_JUDGED
    if verdict != NOT_JUDGED:
        return Judged(claim, verdict, said)
    because = f"the run gave a verdict {lost}" if lost is not None else SILENT
    return Judged(claim, verdict, said, because)


def _take_left_out(
    found: Verdicts, given: object, addressing: Mapping[int, bool], limits: FactLimits
) -> None:
    """Take what the run says is left out into `found`, or count why it is dropped."""
    entries = as_list(given)
    found.dropped[TOO_MANY] += max(0, len(entries) - limits.judging.left_out)
    for entry in map(as_mapping, entries[: limits.judging.left_out]):
        says, answers = words(entry, "says", limits), named(entry.get("answers"), addressing)
        if not says:
            found.dropped[NO_FORM] += 1
        elif not answers:
            found.dropped[NO_ANSWER] += 1
        else:
            # Where the run does not say plainly that it misleads nobody, the person is asked.
            misleads = entry.get("misleads") is not False
            found.left_out.append(LeftOut(answers, says, misleads, words(entry, "how", limits)))
    found.left_out.sort(key=lambda each: not each.misleads)


def named(given: object, known: Container[int]) -> tuple[int, ...]:
    """Those of the numbers `given` that are `known`, as those of the answers the run was given."""
    numbers = (each for each in as_list(given) if is_number(each))
    return tuple(dict.fromkeys(each for each in numbers if each in known))


def is_number(value: object) -> TypeGuard[int]:
    return isinstance(value, int) and not isinstance(value, bool)


def quoted(passage: Passage | None, entry: Mapping[str, Any], limits: FactLimits) -> str | None:
    """The words of `passage` that `entry` quotes, None where they do not stand in it, or are too
    few to show anything."""
    found = passage.quoted(as_text(entry.get("quote")) or "") if passage is not None else None
    if found is None or fact_passages.words_in(found) < limits.quote_words:
        return None
    return found


def words(entry: Mapping[str, Any], key: str, limits: FactLimits) -> str:
    return cut(one_line(as_text(entry.get(key)) or ""), limits.says)
