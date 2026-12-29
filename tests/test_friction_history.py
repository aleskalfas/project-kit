"""Tests for the history the friction checks read, `project_kit.friction_history`: what a
commit reaches. Its walks are tested through the checks, in `test_friction_repository.py`
and `test_answer_files.py`."""

from __future__ import annotations

import random
from datetime import UTC, datetime

from project_kit.friction_history import Commit, History


def _history(chance: random.Random, size: int) -> History:
    """A log of `size` commits, newest first, each with up to two parents after it; the
    oldest names one this clone does not hold."""
    commits: list[Commit] = []
    for index in range(size):
        older = range(index + 1, size)
        parents = chance.sample(older, min(len(older), chance.choice([1, 1, 1, 2])))
        commits.append(
            Commit(
                sha=f"c{index}",
                parents=tuple(f"c{p}" for p in parents) or ("beyond",),
                author="a",
                date=datetime(2026, 1, 1, tzinfo=UTC),
                subject="s",
                entries=(),
            )
        )
    return History(commits, frozenset())


def _reached(history: History, index: int) -> frozenset[int]:
    """`index` and every commit its parents reach, each walked anew."""
    found = {index}
    for parent in history.parent_positions[index]:
        if parent is not None:
            found |= _reached(history, parent)
    return frozenset(found)


def test_what_a_commit_reaches_does_not_depend_on_what_was_asked_before() -> None:
    """A walk takes in what an earlier one found, in whatever order commits are asked for
    (project-kit#4293)."""
    chance = random.Random(4293)
    for _ in range(50):
        history = _history(chance, 12)
        asked = [chance.randrange(12) for _ in range(20)]
        assert [history.ancestors(i) for i in asked] == [_reached(history, i) for i in asked]
