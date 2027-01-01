"""The judging of a field place as product-development's tests have it (DEC-017 points 1 to 4): the
side of a village feast where they danced, drafted from what research quoted, read for, and judged.
No agent runs: a stand-in answers each looking run (`tests/product_development_viewer.py`) from the
file it was handed, a reading with nothing said unless a test says else, and a judging with each
statement held by the first passage it cites, but for the words a test gives other verdicts for."""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from tests import product_development_world as pd
from tests.product_development_reading import (
    FOLDER,
    PRODUCT,
    an_answer,
    decided,
    in_file,
    nothing_said,
    said,
)
from tests.product_development_viewer import FINISHED, Handed
from tests.product_development_world import DECIDED, World, ok

FILE = pd.LIB["place_file"].FILE
LIMITS = pd.LIB["fact_limits"].read()

SLUG = "dancing-floor"
PLACE = f"{PRODUCT}--fp-001-{SLUG}"
PLACE_FILE = f"{FOLDER}/{PLACE}.yaml"
REVIEW_FILE = f"{FOLDER}/{PLACE}.fact-review.yaml"
WAITS = f".agent-workspace/product-development/places/{PLACE}.review.json"
NAME = "The dancing floor"
LAST_DANCE, FIDDLE = (f"{PLACE}--ut-00{number}" for number in (1, 2))

PASSAGES = {
    "parish-letter": "Most couples danced on until the music stopped, and the eldest pair opened.",
    "fiddlers-book": "The fiddler was paid by the innkeeper, and he played from the loft.",
    "innkeepers-ledger": "Paid by the couples themselves, two pence for the fiddler each feast.",
    "newspaper": "A string broke at the feast of 1911 and they danced to clapping hands.",
}

#: What is given of the things of the place, and its account, to have them read for.
READ_FOR = (
    *("--place", PLACE, "--account"),
    *("--thing", "Last dance", "a dance", "runs"),
    *("--thing", "Fiddle", "an instrument", "worked"),
)

#: What a judging stand-in says of some words: a verdict's keys, which change those of one that
#: holds.
Said = Mapping[str, Any]


def statement(words: str, *sources: str, **more: Any) -> dict[str, Any]:
    return {"words": words, "sources": list(sources or ("parish-letter",)), **more}


EVERY_COUPLE = "Every couple danced until the music stopped."
MOST_COUPLES = "Most couples danced until the music stopped."
INNKEEPER_PAID = "The innkeeper paid the fiddler."
COUPLES_PAID = "The couples paid the fiddler."
FROM_THE_LOFT = "It was played from the loft."
OPENED = "The eldest pair opened the dance."


def draft() -> dict[str, Any]:
    """A draft of the dancing floor, a mark and two statements that disagree among what it says."""
    return {
        "name": NAME,
        "account": {
            "purpose": [statement("They danced there.")],
            "steps": [{"statements": [statement(OPENED)], "used-things": ["Last dance"]}],
            "passed-on": "not-found",
        },
        "used-things": [
            {
                "name": "Last dance",
                "how-worked": [statement(EVERY_COUPLE)],
                "went-wrong": "not-found",
            },
            {
                "name": "Fiddle",
                "purpose": [
                    statement(INNKEEPER_PAID, "fiddlers-book"),
                    statement(COUPLES_PAID, "innkeepers-ledger"),
                ],
                "how-worked": [statement(FROM_THE_LOFT, "fiddlers-book")],
            },
        ],
    }


def drafted(here: World, document: Mapping[str, Any], *target: str) -> str:
    """Hand `document` over, for the new place where no `target` is given; what was shown."""
    words = target or (PRODUCT, "--slug", SLUG)
    return ok(here, "place_draft", *words, given=json.dumps(document))


# --- what a judging run was handed ---------------------------------------------------------------


@dataclass(frozen=True)
class Line:
    """A statement or a mark of the file, by its number: what the line over it says, its words, and
    the passages it cites."""

    number: int
    head: str
    words: str
    cites: tuple[str, ...]

    @property
    def is_mark(self) -> bool:
        return self.head.startswith("mark ")

    @property
    def is_judged(self) -> bool:
        return not self.head.endswith("judged before")


def text_of(handed: Handed) -> str:
    return handed.files[FILE].decode("utf-8")


def is_judging(handed: Handed) -> bool:
    return FILE in handed.files


def blocks(handed: Handed) -> list[tuple[str, tuple[str, ...]]]:
    """Each line of the command's in the file, with the indented ones under it."""
    found = re.findall(r"^(\S[^\n]*)\n((?:    [^\n]*\n)*)", text_of(handed), re.MULTILINE)
    return [(head, tuple(each.strip() for each in under.splitlines())) for head, under in found]


def under(handed: Handed, head: str) -> list[str]:
    """The words under each line of the command's that begins with `head`, those of one in one."""
    return [" ".join(words) for line, words in blocks(handed) if line.startswith(head)]


def lines(handed: Handed) -> list[Line]:
    """The statements and the marks of the file, in their order."""
    found = []
    for head, words in blocks(handed):
        if match := re.match(r"(?:statement|mark) (\d+), of thing \d+, ", head):
            cites = [each.removeprefix("Cites: ") for each in words if each.startswith("Cites: ")]
            slugs = tuple(cites[0].split(", ")) if cites else ()
            found.append(Line(int(match[1]), head, words[0], slugs))
    return found


def number_of(handed: Handed, words: str) -> int:
    """The number of the statement that says `words`."""
    [found] = [each.number for each in lines(handed) if each.words == words]
    return found


def answer_number(handed: Handed, words: str) -> int:
    """The number of the answer whose words hold `words`."""
    [found] = [
        int(re.findall(r"answer (\d+),", head)[0])
        for head, told in blocks(handed)
        if head.startswith("answer ") and words in " ".join(told)
    ]
    return found


# --- what stands in for the reviewer -------------------------------------------------------------


Answer = Callable[[Handed], dict[str, Any]]


@dataclass
class Judge:
    """What answers a judging run: that each statement holds, by the first words of the first
    passage it cites, and each mark, but for one that says a key of `verdicts`, whose keys change
    the verdict, or, for several, give each; and what is `left_out`. A value may be made from what
    the run was handed."""

    verdicts: Mapping[str, Any] = field(default_factory=dict)
    left_out: Sequence[Any] = ()

    def __call__(self, handed: Handed) -> dict[str, Any]:
        found: list[dict[str, Any]] = []
        for line in lines(handed):
            if not line.is_judged:
                continue
            given = self.verdicts.get(line.words, {})
            for each in given if isinstance(given, list) else [given]:
                changed = each(handed) if callable(each) else each
                found.append({**_holds(handed, line), **changed})
        left = [each(handed) if callable(each) else each for each in self.left_out]
        return answered(handed, found, left)


def answered(
    handed: Handed, verdicts: Sequence[Any], left_out: Sequence[Any] = (), **changed: Any
) -> dict[str, Any]:
    """A judging run that finished with these words and the code of its file, some `changed`."""
    code = text_of(handed).splitlines()[-1].rpartition(" ")[2]
    output = {"code": code, "verdicts": verdicts, "left-out": left_out, **changed}
    return {**FINISHED, "output": json.dumps(output)}


def _holds(handed: Handed, line: Line) -> dict[str, Any]:
    if line.is_mark or not line.cites:
        return {"number": line.number, "verdict": "holds", "why": ""}
    [passage] = under(handed, f"passage {line.cites[0]}")
    quote = " ".join(passage.split()[:5])
    said_by = [{"passage": line.cites[0], "quote": quote, "models": []}]
    return {"number": line.number, "verdict": "holds", "said-by": said_by, "why": ""}


def left(says: str, *answers: int, thing: int = 1, **more: Any) -> dict[str, Any]:
    """Something left out, which misleads unless `more` says else."""
    return {
        **{"thing": thing, "part": "how-worked", "question": None, "answers": list(answers)},
        **{"says": says, "misleads": True, "how": "They would take it otherwise.", "known": None},
        **more,
    }


@dataclass
class Reviewer:
    """The stand-in for both jobs: what answers a reading, and what answers a judging."""

    judging: Answer = field(default_factory=Judge)
    reading: Answer = nothing_said

    def __call__(self, handed: Handed) -> dict[str, Any]:
        return self.judging(handed) if is_judging(handed) else self.reading(handed)


def reads(handed: Handed) -> dict[str, Any]:
    """A reading that finds how the last dance ran, and what went wrong with the fiddle, where its
    file holds the passages that say so."""
    held = in_file(handed)
    of = {name: int(at) for at, name in re.findall(r"^(\d+)\. ([^.]+)\.", handed.brief, re.M)}
    found = []
    if "parish-letter" in held and "Last dance" in of:
        found.append(
            an_answer(
                "parish-letter",
                "Most couples danced on until the music stopped",
                thing=of["Last dance"],
                question="runs-4",
                says="Most couples danced on until the music stopped.",
            )
        )
    if "newspaper" in held and "Fiddle" in of:
        found.append(
            an_answer(
                "newspaper",
                "they danced to clapping hands",
                thing=of["Fiddle"],
                question="part-4",
                says="Once a string broke, and they danced to clapping hands.",
            )
        )
    return said(handed, *found)


# --- the commands --------------------------------------------------------------------------------


def read_for(here: World, *given: str) -> None:
    """Have what research quoted read for the place, its account and its things, as `given`."""
    done = decided(here, *(given or READ_FOR))
    assert done.code == 0, done.err


def judged(here: World, *given: str) -> pd.Run:
    """`place judge` as a person says yes to it: asked first, where it asks, and then decided."""
    words = given or (PLACE,)
    asked = here.run("place_judge", *words)
    return here.run("place_judge", *words, DECIDED) if asked.code == 3 else asked


def written(here: World, *given: str) -> pd.Run:
    return here.run("place_write", PLACE, *given, DECIDED)
