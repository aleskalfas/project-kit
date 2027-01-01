"""The person's yes to a reading (DEC-015 point 8): the sum its question named, and how much of that
the runs started since took, each counted at what one costs at most, since no run says what it cost.
It is kept in the agent workspace, a file for each thing a yes of a product is for, such as the
reading of a set of things (`reading`), so that none touches another's. No run starts but on a sum
the person said yes to. A yes answers the last question that named a sum for it, and uses it up, so
none is taken twice, nor to a sum that grew since. A run is paid for before it starts, from what the
file holds at that moment, under a lock, since two calls may go on under one yes. A file that is
gone, or cannot be read, holds no yes, so whatever goes wrong with it asks the person again."""

from __future__ import annotations

import hashlib
import json
import math
import secrets
from collections.abc import Sequence
from contextlib import AbstractContextManager
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from _lib.common import writes
from _lib.research.facts import fact_left
from _lib.research.facts.fact_questions import Thing

#: What a yes is for, each part of it by its name and what else tells it apart.
For = tuple[tuple[str, ...], ...]

#: What two sums may differ by and still be one, in US cents.
_CLOSE = 0.001


@dataclass(frozen=True)
class _Kept:
    """What is kept of what one yes is for, its sums in US cents: the sum its question named, None
    where none waits for an answer; and the name of the `yes` that stands, None where none does,
    with what is `left` of its sum."""

    asked: float | None = None
    yes: str | None = None
    left: float = 0.0


class Yes:
    """A yes of the person's to have agents run for something, by its `name`, as the `file` of that
    holds it. It stands until it is ended, or another takes its place."""

    def __init__(self, file: _File, name: str) -> None:
        self._file = file
        self._name = name

    def stands(self) -> bool:
        return self._file.read().yes == self._name

    def covers(self, cents: float) -> bool:
        """Whether it stands, and what is left of its sum covers `cents` more."""
        return self._covers(self._file.read(), cents)

    def pay(self, cents: float) -> bool:
        """Take `cents` from what is left, for a run about to start. Returns False, and takes
        nothing, where it does not cover them: then no run may start."""
        with self._file.locked():
            kept = self._file.read()
            if not self._covers(kept, cents):
                return False
            self._file.write(replace(kept, left=kept.left - cents))
            return True

    def end(self) -> None:
        """Have no later call go on under it."""
        with self._file.locked():
            kept = self._file.read()
            if kept.yes == self._name:
                self._file.write(_Kept(asked=kept.asked))

    def _covers(self, kept: _Kept, cents: float) -> bool:
        return kept.yes == self._name and cents <= kept.left + _CLOSE


def reading(things: Sequence[Thing]) -> For:
    """What a yes to have a product's passages read for `things` is for: each of them, with the
    kinds of questions asked of it."""
    return tuple(sorted((each.key, *sorted(each.asked)) for each in things))


def asked(root: Path, product: str, what: For, cents: float) -> None:
    """Keep that the person is asked for a yes to `what`, for `product`, up to `cents`."""
    file = _File(root, product, what)
    with file.locked():
        file.write(replace(file.read(), asked=cents))


def given(root: Path, product: str, what: For, cents: float) -> Yes | None:
    """The new yes, up to `cents`, that answers the question last asked for `what`, in place of any
    that stood. None where no question waits for its answer, or the one that does named a
    smaller sum."""
    file = _File(root, product, what)
    with file.locked():
        named = file.read().asked
        if named is None or cents > named + _CLOSE:
            return None
        yes = secrets.token_hex(8)
        file.write(_Kept(yes=yes, left=cents))
    return Yes(file, yes)


def standing(root: Path, product: str, what: For) -> Yes | None:
    """The yes an earlier call for the same `what` left to go on under, None where none stands."""
    file = _File(root, product, what)
    yes = file.read().yes
    return Yes(file, yes) if yes is not None else None


class _File:
    """The file that keeps the yes to `what`, for a product."""

    def __init__(self, root: Path, product: str, what: For) -> None:
        self._root = root
        self._product = product
        self._what = [list(each) for each in what]
        named = json.dumps(self._what).encode("utf-8")
        name = f"yes-{hashlib.sha256(named).hexdigest()[:16]}.json"
        self._path = fact_left.folder(root, product) / name

    def locked(self) -> AbstractContextManager[None]:
        return fact_left.locked(self._root, self._product)

    def read(self) -> _Kept:
        """What is kept, which is nothing where the file is gone or cannot be read."""
        try:
            held = json.loads(self._path.read_text(encoding="utf-8"))
            if held["things"] != self._what:
                return _Kept()
            asked, yes = held["asked"], held["yes"]
            return _Kept(
                asked=None if asked is None else _sum(asked),
                yes=None if yes is None else str(yes),
                left=_sum(held["left"]),
            )
        except (OSError, ValueError, KeyError, TypeError, OverflowError):
            return _Kept()

    def write(self, kept: _Kept) -> None:
        """Keep `kept` in place of what was, and no file where that is nothing. Call under the
        lock."""
        if kept == _Kept():
            self._path.unlink(missing_ok=True)
            return
        held = {"things": self._what, "asked": kept.asked, "yes": kept.yes, "left": kept.left}
        writes.write_whole(self._path, json.dumps(held, indent=1).encode("utf-8"))


def _sum(value: Any) -> float:
    """The sum a file holds as `value`. Raises ValueError where it is none, such as one without an
    end, which would cover every run."""
    cents = float(value)
    if not math.isfinite(cents):
        raise ValueError("a sum has an end")
    return cents
