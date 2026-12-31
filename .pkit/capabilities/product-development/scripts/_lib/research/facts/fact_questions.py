"""The questions asked of a real thing, by what the thing is (DEC-015 point 2): whether somebody
works it, whether it runs step by step, or whether it is neither. They stand in one place, the
skill's `questions-of-a-thing.md`, which the guide goes by, and are read from there, so that the
guide and the fact reviewer ask the same."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass

from _lib import QUESTIONS
from _lib.common.phrasing import line
from _lib.common.plain_text import one_line
from _lib.common.writes import Refused

#: What a thing may be, as whoever asks names it, by the heading its questions stand under.
HEADINGS = {
    "worked": "The six questions of a control",
    "runs": "The six questions of something that runs",
    "neither": "The four questions of a thing that is neither",
}
KINDS = tuple(HEADINGS)

_ITEM = re.compile(r"\d+\. +(.+)")


def by_kind() -> dict[str, tuple[str, ...]]:
    """The questions of each kind of thing, in their order. Raises Refused where the skill does not
    hold them."""
    try:
        text = QUESTIONS.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise Refused(f"the questions to ask cannot be read: {exc}") from exc
    return {kind: _under(heading, text) for kind, heading in HEADINGS.items()}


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
    """A real thing asked about: its name, what it is for, and what is `asked` of it, the questions
    of each kind that fits it."""

    name: str
    purpose: str
    asked: Mapping[str, tuple[str, ...]]

    @property
    def key(self) -> str:
        """What tells it from another thing: its name, however it is written in capitals."""
        return key_of(self.name)

    @property
    def questions(self) -> dict[str, str]:
        """Each question asked of it, by how an answer names it, such as `worked-2`."""
        return {
            f"{kind}-{number}": words
            for kind, questions in self.asked.items()
            for number, words in enumerate(questions, start=1)
        }


def key_of(name: str) -> str:
    """The key of the thing named `name`."""
    return one_line(name).casefold()


def kind_of(question: str) -> str:
    """The kind the question named `question` is of."""
    return question.rpartition("-")[0]
