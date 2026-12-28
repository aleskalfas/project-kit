"""What each reading of a reviewer looks for first
([project-management:DEC-107-focus-of-each-reading] points 1 and 2).

A rule of a capability's reviewer contribution may name a focus for each of its
readings, beside their number:

    readings: 2
    focuses:
      - name: what the task says
        text: Your focus is the task. Report anything else you find too.
      - name: what breaks it
        text: Your focus is breaking it. Report anything else you find too.

The name is what people see, and the text is what the reading's brief carries. A
list that cannot be read, or that is longer or shorter than the rule's number of
readings, is a problem to report, never read as no focus.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

#: The key of a contribution's rule.
FOCUSES_KEY = "focuses"


@dataclass(frozen=True)
class Focus:
    """The focus of one reading: its name, on one line, and the text for its brief."""

    name: str
    text: str


def parse(raw: Any, readings: int | None) -> tuple[tuple[Focus, ...], list[str]]:
    """The focuses in `raw`, a rule's list for its `readings`, None where that number
    itself cannot be read; or the problems with it, and then no focus."""
    if not isinstance(raw, list):
        return (), [f"must be a list of a `name` and a `text` for each reading, got {raw!r}"]
    focuses: list[Focus] = []
    problems: list[str] = []
    for number, item in enumerate(raw, 1):
        name, text = (_text(item, key) for key in ("name", "text"))
        if len(name.splitlines()) != 1:
            problems.append(f"must give focus {number} a `name` on one line")
        if not text:
            problems.append(f"must give focus {number} a `text`")
        focuses.append(Focus(name, text))
    if readings is not None and len(raw) != readings:
        problems.append(f"must hold one for each reading: {len(raw)} named, {readings} to take")
    return ((), problems) if problems else (tuple(focuses), [])


def _text(item: Any, key: str) -> str:
    """The text under `key` of `item`, or "" where there is none."""
    value = item.get(key) if isinstance(item, dict) else None
    return value.strip() if isinstance(value, str) else ""


def for_each_reading(focuses: Sequence[Focus], readings: int) -> list[Focus | None]:
    """The focus of each of a reviewer's `readings`, in order. A reviewer that reads
    once takes none, nor does one that takes fewer readings than there are focuses,
    since a focus may tell of a reading that never runs. Readings past the list take
    none."""
    if readings == 1 or readings < len(focuses):
        return [None] * readings
    return [*focuses, *[None] * (readings - len(focuses))]
