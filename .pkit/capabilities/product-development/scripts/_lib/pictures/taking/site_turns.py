"""One question at a time to each site, whichever of the project's commands ask it (DEC-010 point
3): a file for each site in a folder of the agent workspace, whose exclusive `flock` is the turn, so
a command that is stopped gives its turn back. Sites apart are asked at once. Standard library
only."""

from __future__ import annotations

import contextlib
import fcntl
import hashlib
import time
from collections.abc import Iterator
from pathlib import Path

#: How long a wait rests before it asks again whether the turn is free, in seconds.
_REST = 0.05


class SiteTurns:
    """The turns kept in `folder`, which is made where it is missing."""

    def __init__(self, folder: Path) -> None:
        self._folder = folder

    @contextlib.contextmanager
    def turn(self, site: str, by: float) -> Iterator[None]:
        """Hold the turn to ask `site` while the block runs. Raises TimeoutError where it does not
        come by the moment `by` of the monotonic clock."""
        self._folder.mkdir(parents=True, exist_ok=True)
        named = hashlib.sha256(site.encode()).hexdigest()
        with (self._folder / named).open("w") as held:
            while not _taken(held.fileno()):
                if time.monotonic() >= by:
                    raise TimeoutError(f"`{site}` was still being asked by another command")
                time.sleep(_REST)
            yield


def _taken(handle: int) -> bool:
    try:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return False
    return True
