"""The short name a confined run's temp folder is given to the harness by, which the runner
makes before the harness starts and removes once it has ended (ADR-066 point 6).

The temp folder lies in the run's workspace, on a path too long for the harness in two ways:

- Claude Code gives a sandboxed command the folder `CLAUDE_CODE_TMPDIR` names only where the
  path is short. For a long one it gives the shell its shared per-user folder under `/tmp`
  instead. Its documentation says so and gives no length; release 2.1.162 allows 44 bytes,
  the `/claude-<uid>` it adds included.
- On Linux its sandbox makes Unix sockets in the folder `TMPDIR` names. A socket's path holds
  at most 107 bytes there, and the socket's own name takes up to 35 of them.

So the harness is given a link to the folder, in a folder of its own that only this account
opens. Every file still lies in the workspace, where the link leads.

Standard library only, and Python 3.9's, as the runner.
"""

from __future__ import annotations

import contextlib
import shutil
import tempfile
from pathlib import Path

#: Where the links' folders are made: the shortest path every platform the harness's
#: sandbox runs on has. Not `tempfile`'s own choice, which on macOS is a long one.
PARENT = "/tmp"
PREFIX = "pkit-"
NAME = "t"

#: The folder of each link this process made and has not removed.
_made: list[Path] = []


def make(temp: str) -> str:
    """A new link to the folder *temp*, by its path. Raises `OSError` where it cannot be
    made."""
    folder = Path(tempfile.mkdtemp(prefix=PREFIX, dir=PARENT))
    _made.append(folder)
    link = folder / NAME
    link.symlink_to(temp, target_is_directory=True)
    return str(link)


def remove_all() -> None:
    """Remove each link this process made, with its folder, and nothing a link leads to.
    One that cannot be removed is left: it holds no file of the run's."""
    while _made:
        with contextlib.suppress(OSError):
            shutil.rmtree(_made.pop())
