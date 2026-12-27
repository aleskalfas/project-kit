"""The numbers of the check of libraries that are software-engineering's own, not the person's
bounds, from the capability's `settings/libraries.json`
([software-engineering:DEC-016-technology-choices] point 3)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

PATH = Path(__file__).resolve().parents[2] / "settings" / "libraries.json"


@dataclass(frozen=True)
class Settings:
    """`edits` makes two names near, and `long_edits` two names of at least `long_name`
    characters each. Counts older than `count_days` are not the last full month's. Of a
    package a design proposes, the `versions` last published are asked about."""

    edits: int
    long_edits: int
    long_name: int
    count_days: int
    versions: int


def read() -> Settings:
    given = json.loads(PATH.read_text(encoding="utf-8"))
    near = given["near-spelling"]
    return Settings(
        near["edits"],
        near["edits-in-long-names"],
        near["long-name"],
        given["counts"]["days"],
        given["proposals"]["versions"],
    )
