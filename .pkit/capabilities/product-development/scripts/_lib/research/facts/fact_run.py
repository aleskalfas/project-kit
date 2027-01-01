"""One run of the fact reviewer that holds something against what was read (DEC-015 points 4 and 6):
the agent is started as a looking run on the files it is handed, and its answer is held to its form.
Whatever keeps an answer from coming, or from counting, is told in one way. What the files say, what
the brief asks and how the answer reads are the caller's."""

from __future__ import annotations

import tempfile
from collections import Counter
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import TypeVar

from _lib.common import looking_run
from _lib.common.looking_run import NoAnswer, RunTime
from _lib.research.facts import fact_answers, fact_reviewer
from _lib.research.facts.fact_reviewer import BROKEN_FORM, NO_CODE, NotRead

T = TypeVar("T")


class NotJudged(NotRead):
    """Why something was not judged, in the words a reading that failed has."""


def judged(
    root: Path,
    files: Mapping[str, str | bytes],
    brief: str,
    by: float,
    limits: RunTime,
    read: Callable[[str], T],
) -> T:
    """What `read` makes of the answer of one run on `brief`, handed `files`, each by the name it
    takes in the run's folder, in their order, by the moment `by` of the monotonic clock. Raises
    NotJudged."""
    try:
        with tempfile.TemporaryDirectory(prefix="product-judging-") as folder:
            paths = {name: Path(folder) / name for name in files}
            for name, held in files.items():
                paths[name].write_bytes(held if isinstance(held, bytes) else held.encode("utf-8"))
            answer = looking_run.answer(root, fact_reviewer.AGENT, paths, brief, by, limits)
    except NoAnswer as exc:
        raise NotJudged(exc.why, exc.told) from exc
    try:
        return read(answer)
    except fact_answers.NoCode as exc:
        raise NotJudged(NO_CODE) from exc
    except fact_answers.BrokenForm as exc:
        raise NotJudged(BROKEN_FORM, str(exc)) from exc


def dropped_lines(dropped: Counter[str]) -> list[str]:
    """The line that says how much of what a run said was `dropped`, by why; none where nothing
    was."""
    if not dropped:
        return []
    why = "; ".join(f"{many} {each}" for each, many in dropped.most_common())
    return [f"Dropped {dropped.total()} of what the run said: {why}."]
