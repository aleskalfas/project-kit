"""What the run that judges the pictures of a finished drawing answers, held to its form and to what
it was given (DEC-015 point 6): first what each picture shows, then what is wrong with them. The
answer is one JSON object that repeats the code on its file's last line:

    {"code": "bf9a1c2e",
     "pictures": [{"picture": 1, "shows": "A foot on a pedal that is right down."}],
     "faults": [{"fault": "fewer-values", "pictures": [1], "claims": [], "answers": [7],
                 "guesses": [], "says": "The pedal is up or down, and nowhere between.",
                 "misleads": true, "how": "They take it for a thing with two places."}]}

What the pictures show stands first, since a run that has compared already sees what it was told to
expect. An answer in another order is none. A fault stands only on pictures the run said that of,
and only where it names what the picture goes against: a claim, an answer or a guess, as its kind
asks. The rest is dropped, and counted under why. The words are an agent's, on a stranger's text, so
why something was dropped is said here in words of the command's own."""

from __future__ import annotations

from collections import Counter
from collections.abc import Container, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from _lib.common.reading import as_list, as_mapping, as_text
from _lib.research.facts import fact_answers, fact_verdicts
from _lib.research.facts.fact_limits import FactLimits

#: The keys of an answer, in the order they must stand in.
PICTURES = "pictures"
FAULTS = "faults"

#: What a fault may name that the pictures go against.
CLAIMS = "claims"
ANSWERS = "answers"
GUESSES = "guesses"

# --- the kinds of fault ---------------------------------------------------------------------------

#: That a control seems to have fewer values than it had.
FEWER_VALUES = "fewer-values"
#: That a picture shows something else than the words it was drawn from.
OTHER_THAN_WORDS = "other-than-the-words"
#: That something nobody knows is drawn as if it were known.
GUESS_AS_KNOWN = "guess-as-known"

#: What each kind must name, the worst kind first.
RESTS_ON = {FEWER_VALUES: ANSWERS, OTHER_THAN_WORDS: CLAIMS, GUESS_AS_KNOWN: GUESSES}

# --- why a fault was dropped ----------------------------------------------------------------------

NO_KIND = "that is none of the kinds there are"
NO_PICTURE = "in no picture it had said what it shows"
NOTHING_AGAINST = "that names nothing the picture goes against"
NO_FORM = "that lacks a part of its form"
TOO_MANY = "past the most one run may give"


@dataclass(frozen=True)
class Fault:
    """What is wrong: its `kind`, the numbers of the `pictures` it is seen in, those of the claims,
    the answers and the guesses these go against, what it `says`, whether it `misleads` somebody who
    sees only the drawing, and `how`."""

    kind: str
    pictures: tuple[int, ...]
    claims: tuple[int, ...]
    answers: tuple[int, ...]
    guesses: tuple[int, ...]
    says: str
    misleads: bool
    how: str


@dataclass
class Judged:
    """What one run came to: what it says each picture shows, by its number; what is wrong, what
    misleads first and the worst kind of it; and how much the command dropped, by why."""

    shown: dict[int, str]
    faults: list[Fault] = field(default_factory=list)
    dropped: Counter[str] = field(default_factory=Counter)


@dataclass(frozen=True)
class Known:
    """The numbers of what the run was given: the pictures, the claims, the answers and the
    guesses."""

    pictures: Container[int]
    claims: Container[int]
    answers: Container[int]
    guesses: Container[int]


def read(answer: str, code: str, known: Known, limits: FactLimits) -> Judged:
    """What holds of the `answer` on a file that ends in `code`, by the numbers `known`. Raises
    fact_answers.BrokenForm and NoCode."""
    data = fact_answers.document(answer, code, (PICTURES, FAULTS))
    order = list(data)
    if order.index(PICTURES) > order.index(FAULTS):
        raise fact_answers.BrokenForm("it says what is wrong before what each picture shows")
    judged = Judged(_shown(data[PICTURES], known, limits))
    if not judged.shown:
        raise fact_answers.BrokenForm("it says of no picture what it shows")
    most = limits.pictures.faults
    given = data[FAULTS]
    judged.dropped[TOO_MANY] = max(0, len(given) - most)
    for entry in map(as_mapping, given[:most]):
        fault = _fault(entry, judged.shown, known, limits)
        if isinstance(fault, Fault):
            judged.faults.append(fault)
        else:
            judged.dropped[fault] += 1
    judged.faults.sort(key=lambda each: (not each.misleads, list(RESTS_ON).index(each.kind)))
    judged.dropped = +judged.dropped
    return judged


def _shown(given: Sequence[Any], known: Known, limits: FactLimits) -> dict[int, str]:
    """What the run says each picture shows, the first it says of one."""
    found: dict[int, str] = {}
    for entry in map(as_mapping, given):
        shows = fact_verdicts.words(entry, "shows", limits)
        for number in fact_verdicts.named([entry.get("picture")], known.pictures):
            if shows:
                found.setdefault(number, shows)
    return found


def _fault(
    entry: Mapping[str, Any], shown: Container[int], known: Known, limits: FactLimits
) -> Fault | str:
    """The fault `entry` gives, or why it is dropped."""
    kind = as_text(entry.get("fault"))
    if kind not in RESTS_ON:
        return NO_KIND
    pictures = fact_verdicts.named(as_list(entry.get(PICTURES)), shown)
    if not pictures:
        return NO_PICTURE
    against = {
        CLAIMS: fact_verdicts.named(entry.get(CLAIMS), known.claims),
        ANSWERS: fact_verdicts.named(entry.get(ANSWERS), known.answers),
        GUESSES: fact_verdicts.named(entry.get(GUESSES), known.guesses),
    }
    if not against[RESTS_ON[kind]]:
        return NOTHING_AGAINST
    says = fact_verdicts.words(entry, "says", limits)
    if not says:
        return NO_FORM
    # Where the run does not say plainly that it misleads nobody, the person is told that it may.
    misleads = entry.get("misleads") is not False
    how = fact_verdicts.words(entry, "how", limits)
    return Fault(kind, pictures, **against, says=says, misleads=misleads, how=how)
