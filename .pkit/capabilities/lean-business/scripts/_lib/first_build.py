"""What a product's first build needs to test an assumption, as the person said it
(lean-business DEC-008 points 1 and 2).

- **An open assumption** (`is_open`) is one whose outcome reads neither supported nor
  refuted: untested, being tested or inconclusive, or one whose outcome cannot be told,
  since it may be any of them. The specification's list of what is still unproven is this
  list.
- **The answer** (`answer`), stored on the assumption as `first-build`: its kind, what the
  first build must hold to test it (`to-build`), how it is tested instead
  (`tested-without-building`), or that it is left untested and why (`accepted-risk`), and
  the person's words. It is content, with no fingerprint, and no state of the assumption.
- **What is not yet said** (`unanswered`): the open assumptions that hold no answer, in the
  order given, which the status counts and a product hand-off refuses on.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any, Protocol

from _lib import readings
from _lib.reading import as_list, as_mapping, as_text

#: The assumption's key that holds the answer.
FIELD = "first-build"

#: The answer's kinds (DEC-008 point 2).
TO_BUILD = "to-build"
WITHOUT_BUILDING = "tested-without-building"
ACCEPTED_RISK = "accepted-risk"
KINDS = (TO_BUILD, WITHOUT_BUILDING, ACCEPTED_RISK)

#: Each kind, in words.
WORDS = {
    TO_BUILD: "to build",
    WITHOUT_BUILDING: "tested without building",
    ACCEPTED_RISK: "accepted risk",
}

#: What the readable files say of an open assumption that holds no answer.
NOT_YET_SAID = "not yet said"

#: The outcomes that settle an assumption.
SETTLED = (readings.SUPPORTED, readings.REFUTED)


def is_open(outcome: str | None) -> bool:
    """Whether an assumption whose outcome is `outcome`, None where it cannot be told, is
    open: neither supported nor refuted."""
    return outcome not in SETTLED


@dataclass(frozen=True)
class Answer:
    """What the first build needs for an assumption: its kind and the person's words."""

    kind: str
    text: str

    def as_data(self) -> dict[str, Any]:
        return {"kind": self.kind, "text": self.text}

    def words(self) -> str:
        return f"{WORDS[self.kind]}: {self.text}"


def answer(entry: Mapping[str, Any]) -> Answer | None:
    """The answer the assumption `entry` holds, or None where it holds none that reads."""
    held = as_mapping(entry.get(FIELD))
    kind, text = held.get("kind"), as_text(held.get("text"))
    if kind not in KINDS or text is None or not text.strip():
        return None
    return Answer(str(kind), text)


def words(data: object) -> str:
    """An answer as a specification holds it, `{kind, text}` or None, in words."""
    held = as_mapping(data)
    kind, text = held.get("kind"), held.get("text")
    if kind not in WORDS or not isinstance(text, str):
        return NOT_YET_SAID
    return f"{WORDS[str(kind)]}: {text}"


class Ranked(Protocol):
    """An assumption as the status gives it: its id and its outcome."""

    @property
    def id(self) -> str | None: ...

    @property
    def outcome(self) -> str | None: ...


def unanswered(assumptions: Iterable[Ranked], listed: Mapping[str, Any] | None) -> list[str]:
    """The ids of the open assumptions among `assumptions` whose entry in the variant's
    file `listed` holds no answer, in the order given."""
    held = {
        entry.get("id"): entry
        for entry in as_list(as_mapping(listed).get("assumptions"))
        if isinstance(entry, Mapping)
    }
    return [
        each.id
        for each in assumptions
        if each.id is not None
        and is_open(each.outcome)
        and answer(as_mapping(held.get(each.id))) is None
    ]
