"""The readings of a change a review starts
([project-management:DEC-106-readings-of-one-reviewer] point 2).

Each reading is a review of its own: it has the brief and the head a single review
has, and is handed no finding of another reading. Its brief adds only what
`Reading.own_brief` gives:

- **its focus,** where its capability names one, which may say that another reading
  exists ([project-management:DEC-107-focus-of-each-reading]).
- **its folder** in the agent workspace for its files (`OWN_FOLDER`), where the
  reviewer reads the change more than once. The folder's name is new for each reading
  and counts nothing, so no reading finds another's files.

`_lib.joined_verdict` makes the readings one verdict.
"""

from __future__ import annotations

import uuid
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass

from _lib.reading_focuses import Focus, for_each_reading

#: What the brief says of a reading's own folder.
OWN_FOLDER = (
    "Keep every file you make for this review in `{folder}/`, at the root of your "
    "checkout, a folder of your own in the agent workspace, and open no file of the agent "
    "workspace that you did not make in this review."
)


@dataclass(frozen=True)
class Reading:
    """Reading `number` of the `of` that `reviewer` takes of a change, the folder
    for its files, "" for a reviewer's only reading, and its focus, if it has one."""

    reviewer: str
    number: int = 1
    of: int = 1
    folder: str = ""
    focus: Focus | None = None

    @property
    def own_brief(self) -> str:
        """What the brief says to this reading alone, or "" for a reviewer's only
        reading."""
        folder = OWN_FOLDER.format(folder=self.folder) if self.folder else ""
        focus = self.focus.text if self.focus else ""
        return "\n\n".join(part for part in (folder, focus) if part)


def planned(
    reviewers: Iterable[str],
    numbers: Mapping[str, int],
    focuses: Mapping[str, Sequence[Focus]],
) -> list[Reading]:
    """Each reading of each of `reviewers`, in their order, as many as `numbers` gives,
    each with its focus among those `focuses` gives its reviewer."""
    return [
        Reading(name, number, numbers[name], _folder(name) if numbers[name] > 1 else "", focus)
        for name in reviewers
        for number, focus in enumerate(for_each_reading(focuses.get(name, ()), numbers[name]), 1)
    ]


def _folder(reviewer: str) -> str:
    return f".agent-workspace/review-{reviewer}-{uuid.uuid4().hex[:12]}"


def listed(reviewers: Iterable[str], numbers: Mapping[str, int]) -> str:
    """The reviewers, each that reads more than once with its number."""
    return ", ".join(
        f"{name} ({numbers[name]} readings)" if numbers[name] > 1 else name for name in reviewers
    )
