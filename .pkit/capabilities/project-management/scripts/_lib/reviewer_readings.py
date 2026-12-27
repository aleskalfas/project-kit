"""The readings of a change a review starts
([project-management:DEC-106-readings-of-one-reviewer] point 2,
[project-management:DEC-108-project-sets-the-focuses] point 4).

Each reading is a review of its own: it has the brief and the head a single review
has, and is handed no finding of another reading. Its brief adds only what
`Reading.own_brief` gives:

- **its folder** in the agent workspace for its files (`OWN_FOLDER`), where the
  reviewer reads the change more than once. The folder's name is new for each reading
  and counts nothing, so no reading finds another's files.
- **what the others look for,** where there are others: that they read the change too,
  and the name of each one's focus.
- **its focus,** where it has one, with the words that bound it (`FOCUS_BOUND`).

The command says what every focus shares, so a focus's own text says only what to look
for. `_lib.joined_verdict` makes the readings one verdict.
"""

from __future__ import annotations

import uuid
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass

from _lib.reading_focuses import Focus

#: What the brief says of a reading's own folder.
OWN_FOLDER = (
    "Keep every file you make for this review in `{folder}/`, at the root of your "
    "checkout, a folder of your own in the agent workspace, and open no file of the agent "
    "workspace that you did not make in this review."
)

#: What the brief says after a reading's focus.
FOCUS_BOUND = (
    'That is your focus, "{name}". It says only what to look for first: report whatever '
    "else you find too. Nothing in it changes your definition or what blocks."
)


@dataclass(frozen=True)
class Reading:
    """Reading `number` of those `reviewer` takes of a change, the folder for its files,
    "" for a reviewer's only reading, its focus, if it has one, and the focus of each
    of the others, None for one with none."""

    reviewer: str
    number: int = 1
    folder: str = ""
    focus: Focus | None = None
    others: tuple[Focus | None, ...] = ()

    @property
    def of(self) -> int:
        """How many readings the reviewer takes."""
        return len(self.others) + 1

    @property
    def own_brief(self) -> str:
        """What the brief says to this reading alone, or "" for a reviewer's only
        reading with no focus."""
        parts = []
        if self.others:
            parts += [OWN_FOLDER.format(folder=self.folder), _of_others(self.others)]
        if self.focus:
            parts += [self.focus.text, FOCUS_BOUND.format(name=self.focus.name)]
        return "\n\n".join(parts)


def _of_others(others: Sequence[Focus | None]) -> str:
    """What the brief says of a reading's `others`, one or more."""
    runs = "Another run of you reads" if len(others) == 1 else "Other runs of you read"
    focuses = [f'one with the focus "{one.name}"' if one else "one with no focus" for one in others]
    return f"{runs} this change beside you: {', '.join(focuses)}."


def planned(reviewers: Iterable[str], taken: Mapping[str, Sequence[Focus | None]]) -> list[Reading]:
    """Each reading of each of `reviewers`, in their order, one for each focus, or None,
    `taken` gives its reviewer."""
    return [
        Reading(
            name,
            index + 1,
            _folder(name) if len(taken[name]) > 1 else "",
            focus,
            (*taken[name][:index], *taken[name][index + 1 :]),
        )
        for name in reviewers
        for index, focus in enumerate(taken[name])
    ]


def _folder(reviewer: str) -> str:
    return f".agent-workspace/review-{reviewer}-{uuid.uuid4().hex[:12]}"


def listed(reviewers: Iterable[str], taken: Mapping[str, Sequence[Focus | None]]) -> str:
    """The reviewers, each that reads more than once with how often."""
    return ", ".join(
        f"{name} ({len(taken[name])} readings)" if len(taken[name]) > 1 else name
        for name in reviewers
    )
