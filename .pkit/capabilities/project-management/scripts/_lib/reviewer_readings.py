"""The readings of a change a review starts
([project-management:DEC-106-readings-of-one-reviewer] point 2).

Each reading is a review of its own: it has the brief and the head a single review
has, and is told nothing of another reading. A reviewer that reads the change more
than once gets a folder of its own in the agent workspace for each reading's files,
which the brief names (`OWN_FOLDER`). The folder's name is new for each reading and
counts nothing, so no reading finds another's files, or learns from it that there is
another.

`_lib.joined_verdict` makes the readings one verdict.
"""

from __future__ import annotations

import uuid
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

#: What the brief says of a reading's own folder.
OWN_FOLDER = (
    "Keep every file you make for this review in `{folder}/`, at the root of your "
    "checkout, a folder of your own in the agent workspace, and open no file of the agent "
    "workspace that you did not make in this review."
)


@dataclass(frozen=True)
class Reading:
    """Reading `number` of the `of` that `reviewer` takes of a change, and the folder
    for its files, "" for a reviewer's only reading."""

    reviewer: str
    number: int = 1
    of: int = 1
    folder: str = ""


def planned(reviewers: Iterable[str], numbers: Mapping[str, int]) -> list[Reading]:
    """Each reading of each of `reviewers`, in their order, as many as `numbers` gives."""
    return [
        Reading(name, number, numbers[name], _folder(name) if numbers[name] > 1 else "")
        for name in reviewers
        for number in range(1, numbers[name] + 1)
    ]


def _folder(reviewer: str) -> str:
    return f".agent-workspace/review-{reviewer}-{uuid.uuid4().hex[:12]}"


def listed(reviewers: Iterable[str], numbers: Mapping[str, int]) -> str:
    """The reviewers, each that reads more than once with its number."""
    return ", ".join(
        f"{name} ({numbers[name]} readings)" if numbers[name] > 1 else name for name in reviewers
    )
