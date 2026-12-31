"""A folder as the lock of what lies in it: an exclusive `flock` on the folder itself. Of two
commands at once, or two threads of one, one waits until the other is done, and one that is killed
lets it go."""

from __future__ import annotations

import fcntl
import os
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path


@contextmanager
def folder_locked(folder: Path) -> Iterator[None]:
    """Hold the lock of `folder`, which stands, for as long as the block runs, once whoever holds it
    lets it go. Held twice by one thread, it waits for itself for ever."""
    handle = os.open(folder, os.O_RDONLY)
    try:
        fcntl.flock(handle, fcntl.LOCK_EX)
        yield
    finally:
        os.close(handle)
