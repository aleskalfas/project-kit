"""The person's yes to a reading (DEC-015 point 8), as later calls go on under it: the sum it named,
and how much of that the runs started since took, each counted at what one costs at most, since no
run says what it cost. It is kept in the agent workspace while a reading has passages left, so that
the calls it takes together never pass the sum the person said yes to."""

from __future__ import annotations

import json
import threading
from collections.abc import Sequence
from pathlib import Path

from _lib.common import writes
from _lib.research.facts import fact_tries
from _lib.research.facts.fact_questions import Thing

_FILE = "yes.json"

#: What two sums may differ by and still be one, in US cents.
_CLOSE = 0.001


class Yes:
    """The person's yes to have passages read for `things`: `left` of its sum, in US cents."""

    def __init__(self, path: Path, things: Sequence[Sequence[str]], left: float) -> None:
        self._path = path
        self._things = things
        self._left = left
        self._paying = threading.Lock()

    def covers(self, cents: float) -> bool:
        """Whether what is left covers `cents` more."""
        return cents <= self._left + _CLOSE

    def pay(self, cents: float) -> None:
        """Take `cents` from what is left, for a run about to start. Runs start side by side."""
        with self._paying:
            self._left -= cents
            self.keep()

    def keep(self) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        text = json.dumps({"things": self._things, "left": round(self._left, 3)}, indent=1)
        writes.write_whole(self._path, text.encode("utf-8"))

    def end(self) -> None:
        """Have no later call go on under it."""
        self._path.unlink(missing_ok=True)


def given(root: Path, product: str, things: Sequence[Thing], cents: float) -> Yes:
    """A new yes to have the passages of `product` read for `things`, up to `cents`."""
    yes = Yes(_path(root, product), _named(things), cents)
    yes.keep()
    return yes


def standing(root: Path, product: str, things: Sequence[Thing]) -> Yes | None:
    """The yes an earlier call for the same `things` left to go on under; None where it left none
    that can be read."""
    path = _path(root, product)
    try:
        held = json.loads(path.read_text(encoding="utf-8"))
        named, left = held["things"], float(held["left"])
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return Yes(path, named, left) if named == _named(things) else None


def _path(root: Path, product: str) -> Path:
    return root / fact_tries.WORKSPACE / product / _FILE


def _named(things: Sequence[Thing]) -> list[list[str]]:
    return sorted([each.key, *sorted(each.asked)] for each in things)
