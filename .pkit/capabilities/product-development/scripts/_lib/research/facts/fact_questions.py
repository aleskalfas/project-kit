"""The questions asked of a real thing. Three sets go by what the thing is (DEC-015 point 2):
whether somebody works it, whether it runs step by step, or whether it is neither. They stand in one
place, the skill's `questions-of-a-thing.md`, which the guide goes by, and are read from there, so
that the guide and the fact reviewer ask the same. Two more ask for what a field place keeps and
those leave out (DEC-017 point 1): one of each used thing, and one of the place's account, whose
steps the questions of something that runs ask for."""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from _lib import QUESTIONS
from _lib.common.phrasing import line
from _lib.common.plain_text import one_line
from _lib.common.writes import Refused

#: The set of something that runs, which a place's account is asked too.
RUNS = "runs"

#: What a thing may be, as whoever asks names it, by the heading its questions stand under.
HEADINGS = {
    "worked": "The six questions of a control",
    RUNS: "The six questions of something that runs",
    "neither": "The four questions of a thing that is neither",
}
KINDS = tuple(HEADINGS)

#: The sets a field place adds: of a used thing of it, and of its account.
PART = "part"
ACCOUNT = "account"

#: The questions of these sets, each by the part of a field place its answer goes into. A word
#: changed here has every reading for a place made again.
OF_PLACE: Mapping[str, Mapping[str, str]] = {
    PART: {
        "purpose": "What is it for?",
        "acted-on": "What does it act on?",
        "showed-effect": "What shows that it had its effect: something seen, heard or felt?",
        "went-wrong": "What goes wrong with it, or while it is used or runs?",
    },
    ACCOUNT: {
        "purpose": "What is the place or the role for?",
        "received": (
            "What comes to it from other places, such as goods, people or word of something, and "
            "from where?"
        ),
        "passed-on": "What does it pass on to other places, and to where?",
    },
}

_ITEM = re.compile(r"\d+\. +(.+)")


def by_kind() -> dict[str, tuple[str, ...]]:
    """The questions of each kind of thing, in their order. Raises Refused where the skill does not
    hold them."""
    try:
        text = QUESTIONS.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise Refused(f"the questions to ask cannot be read: {exc}") from exc
    return {kind: _under(heading, text) for kind, heading in HEADINGS.items()}


def for_place(sets: Iterable[str], *, account: bool) -> dict[str, tuple[str, ...]]:
    """What a field place asks, by its sets: of a used thing the skill's `sets` that fit it and the
    place's own parts, and of its `account` how the work ran and the account's own parts. Raises
    Refused as `by_kind` does."""
    own = ACCOUNT if account else PART
    skill = by_kind()
    asked = dict.fromkeys((*sets, RUNS) if account else sets)
    return {**{each: skill[each] for each in asked}, own: tuple(OF_PLACE[own].values())}


def _under(heading: str, text: str) -> tuple[str, ...]:
    _, found, rest = text.partition(f"\n## {heading}\n")
    section = rest.partition("\n## ")[0]
    items = tuple(
        line(match.group(1).replace("**", ""))
        for each in section.splitlines()
        if (match := _ITEM.fullmatch(each))
    )
    if not found or not items:
        raise Refused(f"`{QUESTIONS.name}` holds no questions under `{heading}`")
    return items


@dataclass(frozen=True)
class Thing:
    """A real thing asked about: its name; for a sketch its `purpose`, what it is for, or for a
    field place `what` it is, never both, since the place's draft says what it was for; and what is
    `asked` of it, the questions of each set that fits it."""

    name: str
    purpose: str | None
    what: str | None
    asked: Mapping[str, tuple[str, ...]]

    def __post_init__(self) -> None:
        if (self.purpose is None) == (self.what is None):
            raise ValueError("a thing is told by what it is for or by what it is, never by both")

    @property
    def key(self) -> str:
        """What tells it from another thing: its name, however it is written in capitals."""
        return key_of(self.name)

    @property
    def questions(self) -> dict[str, str]:
        """Each question asked of it, by how an answer names it, such as `worked-2`."""
        return _by_name(self.asked)


def by_name() -> dict[str, str]:
    """Every question there is to ask, of a thing and of a field place's account, by how an answer
    names it. Raises Refused as `by_kind` does."""
    of_place = {own: tuple(asked.values()) for own, asked in OF_PLACE.items()}
    return _by_name({**by_kind(), **of_place})


def _by_name(asked: Mapping[str, Iterable[str]]) -> dict[str, str]:
    return {
        f"{kind}-{number}": words
        for kind, questions in asked.items()
        for number, words in enumerate(questions, start=1)
    }


def told(purpose: str | None, what: str | None) -> str:
    """How the fact reviewer is told which thing is meant: what it is for, or else what it is."""
    return f"What it is for: {purpose}" if purpose is not None else f"What it is: {what}"


def key_of(name: str) -> str:
    """The key of the thing named `name`."""
    return one_line(name).casefold()


def kind_of(question: str) -> str:
    """The kind the question named `question` is of."""
    return question.rpartition("-")[0]
