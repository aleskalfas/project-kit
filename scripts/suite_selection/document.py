"""The selection a pull request's run hands its parts (ADR-114 points 1, 3 and 9).

The deciding job computes the selection once, and keeps it as the artifact
`test-selection`, the file `selection.json`, for every part:

    {"format": "pkit-test-selection 1", "selected": true, "why": "...",
     "map": {"commit": "<sha>", "run": "<url>"}, "left_out": ["tests/...", ...]}

- **`selected: true`:** the parts run every test but those `left_out` lists.
- **`selected: false`,** with tests `left_out`: selection is off, so every test runs,
  and the list is the *would-be* selection, which names a failing test it would have
  left out. Such a would-be miss fails nothing.
- **`selected: false`** with none: the whole suite runs, as `why` says.

It lists the tests left out, not those kept, so every test the map does not know runs.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

FORMAT = "pkit-test-selection 1"

#: The artifact the deciding job keeps, and the file it holds.
ARTIFACT = "test-selection"
FILE = "selection.json"


class Unreadable(Exception):
    """The document cannot be read as this format, and why."""


@dataclass(frozen=True)
class Selection:
    """What a run's parts run of the suite, and why."""

    selected: bool
    why: str
    left_out: Sequence[str] = ()
    map_commit: str = ""
    map_run: str = ""

    @property
    def would_be(self) -> bool:
        """Selection is off, and this is what it would have left out."""
        return not self.selected and bool(self.left_out)


def write(path: Path, selection: Selection) -> None:
    document = {
        "format": FORMAT,
        "selected": selection.selected,
        "why": selection.why,
        "map": (
            {"commit": selection.map_commit, "run": selection.map_run}
            if selection.map_commit
            else None
        ),
        "left_out": sorted(selection.left_out),
    }
    path.write_text(json.dumps(document, indent=1) + "\n", encoding="utf-8")


def read(path: Path) -> Selection:
    """The selection at `path`. Raises Unreadable where it is not of this format."""
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise Unreadable(f"{path} cannot be read: {exc}") from exc
    held = cast("Mapping[str, Any]", document) if isinstance(document, Mapping) else {}
    if held.get("format") != FORMAT:
        raise Unreadable(f"{path} is not a selection of the format {FORMAT!r}")
    selected, why, left_out = held.get("selected"), held.get("why"), held.get("left_out")
    named = cast("list[Any]", left_out) if isinstance(left_out, list) else None
    if not (
        isinstance(selected, bool)
        and isinstance(why, str)
        and named is not None
        and all(isinstance(test, str) for test in named)
    ):
        raise Unreadable(f"{path} does not say whether it selected, why, and what it left out")
    source = held.get("map")
    mapped = cast("Mapping[str, Any]", source) if isinstance(source, Mapping) else {}
    return Selection(
        selected,
        why,
        tuple(cast("list[str]", named)),
        str(mapped.get("commit") or ""),
        str(mapped.get("run") or ""),
    )
