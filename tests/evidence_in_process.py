"""The evidence capability's add, answered in the test's own process, for the capabilities whose
research save calls it as `pkit evidence add` (lean-business DEC-006 point 2; product-development
DEC-003 point 2): every other `pkit` call goes to the in-process `pkit`, and the add runs from this
checkout's evidence capability with standard input as it was given, noting for each add whether
another held the folder's lock while it ran."""

from __future__ import annotations

import fcntl
import io
import os
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from tests.in_process import InProcessPkit, load, run_main

(evidence_add,) = load("evidence", "add.py")


class EvidencePkit:
    """The in-process `pkit`, with `pkit evidence add` run from this checkout's evidence
    capability in this process, standard input as it was given. `locked` holds, for each
    add, whether the folder's lock was held while it ran."""

    def __init__(self) -> None:
        self.inner = InProcessPkit()
        self.locked: list[bool] = []

    def __call__(self, args: Sequence[str], **options: Any) -> subprocess.CompletedProcess[Any]:
        argv = [os.fspath(word) for word in args]
        if argv[1:3] != ["evidence", "add"]:
            return self.inner(argv, **options)
        self.locked.append(held_by_another(Path(argv[3])))
        given = options["stdin"].read().encode("utf-8")
        saved = sys.stdin
        sys.stdin = io.TextIOWrapper(io.BytesIO(given), encoding="utf-8")
        try:
            return run_main(evidence_add, *argv[3:], cwd=options.get("cwd"))
        finally:
            sys.stdin = saved


def held_by_another(folder: Path) -> bool:
    """Whether another holds the exclusive lock on `folder`."""
    handle = os.open(folder, os.O_RDONLY)
    try:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return True
    else:
        fcntl.flock(handle, fcntl.LOCK_UN)
        return False
    finally:
        os.close(handle)
