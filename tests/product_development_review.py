"""The fact review of a sketch request as product-development's tests have one (DEC-015 points 4 and
5): a request of how something real was is written only with a review of its words. `reviewed` is
the one plain way to have one, for a test that is about something else. Where research kept no
passage, that is what the review says, and nothing runs. Where it kept some, they are read for the
request's real things, and its words are judged and all hold. No agent runs then either: a stand-in
answers the looking run (`tests/product_development_viewer.py`) from the file it was handed, and a
test of the review itself gives the stand-in's words (`judging`)."""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Mapping, Sequence
from typing import Any

from tests import product_development_world as pd
from tests.product_development_viewer import FINISHED, Handed, Viewer
from tests.product_development_world import DECIDED, World, ok

PASSAGES_FILE = "passages.txt"
PROPOSAL_FILE = pd.LIB["fact_judging"].FILE

Answer = Callable[[Handed], dict[str, Any]]


def is_judging(handed: Handed) -> bool:
    """Whether the run `handed` judges a proposal, and does not read passages."""
    return PROPOSAL_FILE in handed.files


def code_of(handed: Handed) -> str:
    """The code on the last line of the one file a run was handed."""
    [text] = handed.files.values()
    return text.decode("utf-8").splitlines()[-1].rpartition(" ")[2]


def blocks(handed: Handed, name: str) -> dict[str, str]:
    """The words of each block of the proposal's file whose line begins with `name`, by the rest of
    that line up to a comma, such as the claims by their numbers."""
    text = handed.files[PROPOSAL_FILE].decode("utf-8")
    found = re.findall(rf"^{name} ([^,\n]+)[^\n]*\n((?:    [^\n]*\n)*)", text, re.MULTILINE)
    return {key: " ".join(words.split()) for key, words in found}


def claims(handed: Handed) -> dict[int, str]:
    """The words of each claim a judging run was handed, by its number."""
    return {int(number): words for number, words in blocks(handed, "claim").items()}


def place_of(handed: Handed, number: int) -> str:
    """Where claim `number` stands in its proposal, as the file says."""
    text = handed.files[PROPOSAL_FILE].decode("utf-8")
    [place] = re.findall(rf"^claim {number}, (.*)$", text, re.MULTILINE)
    return place


def verdict(claim: int, says: str = "holds", *answers: int, why: str = "") -> dict[str, Any]:
    """A verdict on `claim` that rests on `answers`, the first there is where none is given."""
    named = list(answers or (1,)) if says not in ("no-source", "of-no-real-thing") else []
    return {"claim": claim, "verdict": says, "answers": named, "why": why}


def left_out(says: str, *answers: int, misleads: bool = True, how: str = "") -> dict[str, Any]:
    return {"answers": list(answers or (1,)), "says": says, "misleads": misleads, "how": how}


def said(
    handed: Handed,
    verdicts: Sequence[Any],
    left: Sequence[Any] = (),
    **changed: Any,
) -> dict[str, Any]:
    """A judging run that finished with these words and the code of its file, some `changed`."""
    output = {"code": code_of(handed), "verdicts": verdicts, "left-out": left, **changed}
    return {**FINISHED, "output": json.dumps(output)}


def all_hold(handed: Handed) -> dict[str, Any]:
    return said(handed, [verdict(number) for number in claims(handed)])


def judging(
    by_words: Mapping[str, Sequence[dict[str, Any]]] | None = None,
    left: Sequence[dict[str, Any]] = (),
) -> Answer:
    """What answers a judging run: that each claim holds, but one whose words hold a key of
    `by_words`, which gets the verdicts there, each made for claim 0; and that `left` is left
    out."""

    def answer(handed: Handed) -> dict[str, Any]:
        verdicts = []
        for number, words in claims(handed).items():
            given = next((v for part, v in (by_words or {}).items() if part in words), None)
            of = [verdict(0)] if given is None else given
            verdicts += [{**each, "claim": number} for each in of]
        return said(handed, verdicts, left)

    return answer


def _reads(handed: Handed) -> dict[str, Any]:
    """A reading run that answers each thing it is asked of from the first passage of its file."""
    text = handed.files[PASSAGES_FILE].decode("utf-8")
    slug, words = re.findall(r"^passage (\S+)\n    (.*)$", text, re.MULTILINE)[0]
    quote = " ".join(words.split()[:4])
    things = len(re.findall(r"^\d+\. ", handed.brief, re.MULTILINE))
    answers = [
        {"thing": each, "question": None, "says": "So it was.", "passage": slug, "quote": quote}
        for each in range(1, things + 1)
    ]
    output = {"code": code_of(handed), "answers": answers, "addressing": []}
    return {**FINISHED, "output": json.dumps(output)}


def read_for(here: World, product: str, *names: str) -> None:
    """Have what research quoted read for the things `names`."""
    for at in range(0, len(names), 6):
        things = [w for each in names[at : at + 6] for w in ("--thing", each, "is real", "worked")]
        # A yes answers the question before it, so the sum is asked for first.
        here.run("research_read_passages", product, *things)
        _answered(here, _reads, "research_read_passages", product, *things)


def _answered(here: World, answer: Answer, command: str, *argv: str) -> None:
    """Run a command that starts an agent, which gives `answer`, on the person's yes."""
    route = here.pkit
    assert isinstance(route, Viewer), "the world of this test has no stand-in for the looking run"
    before = route.answer
    route.answer = answer
    try:
        ok(here, command, *argv, DECIDED)
    finally:
        route.answer = before


def judge(here: World, command: str, *argv: str, answer: Answer | None = None) -> None:
    """Have the words `command` is given judged, every claim holding unless `answer` says else,
    once what research quoted was read for each real thing they show; or have it said that research
    kept no source, where it did not."""
    waiting = here.run(command, *argv, "--judge")
    if "no source was kept" in waiting.out:
        return
    if names := re.findall(r"--thing (?:'([^']+)'|(\S+))", waiting.err):
        read_for(here, argv[0].partition("--")[0], *(quoted or plain for quoted, plain in names))
    _answered(here, answer or all_hold, command, *argv, "--judge")


def reviewed(here: World, command: str, *argv: str) -> str:
    """Write the request of how something real was that `command` is given, `sketch_request_new` or
    `sketch_request_redraw`, with a review of its words, and return what the command printed."""
    judge(here, command, *argv)
    return ok(here, command, *argv, DECIDED)
