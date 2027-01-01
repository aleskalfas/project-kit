"""Running a program, and a run that gives no answer.

A program runs with none of the variables Biome reads its own configuration from, such as
`BIOME_CONFIG_PATH`, so what a person's shell holds never replaces the project's settings.
The backbone's means bounds the whole call, so no run carries a bound of its own
([software-engineering:DEC-005-floor-of-checks] point 5).
"""

from __future__ import annotations

import os
import subprocess
from collections.abc import Callable, Iterable, Sequence
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import TypeVar

Item = TypeVar("Item")
Result = TypeVar("Result")

#: How many runs that read one file each go side by side.
_SIDE_BY_SIDE = 8


class NoAnswer(Exception):
    """A tool ran and failed, or printed what the command cannot read: no answer."""


def run(
    argv: Sequence[str], cwd: Path, stdin: str | None = None
) -> subprocess.CompletedProcess[str]:
    """`argv` run from `cwd`, `stdin` on its standard input, its output captured."""
    environment = {k: v for k, v in os.environ.items() if not k.startswith("BIOME_")}
    return subprocess.run(
        list(argv),
        cwd=cwd,
        input=stdin,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        check=False,
        env=environment,
    )


def for_each(work: Callable[[Item], Result], items: Iterable[Item]) -> list[Result]:
    """`work` on each item, some side by side, its results in the items' order."""
    with ThreadPoolExecutor(max_workers=_SIDE_BY_SIDE) as pool:
        return list(pool.map(work, items))
