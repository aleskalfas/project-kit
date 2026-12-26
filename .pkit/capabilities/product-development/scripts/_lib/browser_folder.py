"""The throwaway folder a browser is started with, for its profile and the page it opens (DEC-009
point 2): made under `WORKSPACE`, held by a lock for as long as its command lives, and removed with
it. The system frees the lock however the command ends, so a later run tells a folder left behind
from one in use, and removes it."""

from __future__ import annotations

import contextlib
import fcntl
import os
import shutil
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

#: The folder of the throwaway folders, under the project's root, and what each one's name starts
#: with while it is being made and once its command holds it.
WORKSPACE = ".agent-workspace/product-development/browser"
MAKING = "making-"
RUN = "run-"

#: How long a folder is taken as still being made, in seconds, which takes a moment.
MAKING_SECONDS = 60.0

#: How often a folder's removal is tried, and the wait between: a part of the browser may outlive
#: it by a moment, and write as it goes.
REMOVALS = 5
REMOVAL_WAIT = 0.2


@dataclass(frozen=True)
class Folder:
    """A folder a command holds, by the lock `held`, until `remove`."""

    path: Path
    held: int

    def remove(self) -> None:
        _remove(self.path)
        os.close(self.held)


def made(root: Path) -> Folder:
    """A new folder in the project at `root`, once each one left behind there is removed. Raises
    OSError where none can be made, with nothing left of it."""
    parent = _workspace(root)
    _remove_left_behind(parent)
    making = Path(tempfile.mkdtemp(prefix=MAKING, dir=parent))
    with contextlib.ExitStack() as undo:
        undo.callback(_remove, making)
        held = os.open(making, os.O_RDONLY | os.O_DIRECTORY)
        undo.callback(os.close, held)
        fcntl.flock(held, fcntl.LOCK_EX)
        # Named as a run's only once locked, so no other run takes it for one left behind.
        path = making.rename(parent / f"{RUN}{making.name.removeprefix(MAKING)}")
        undo.pop_all()
    return Folder(path, held)


def _workspace(root: Path) -> Path:
    """The folder of the throwaway folders in the project at `root`, made where it is missing.
    Raises OSError where a link leads out of it, since what lies in it is removed."""
    parent = root.resolve() / WORKSPACE
    parent.mkdir(parents=True, exist_ok=True)
    if parent.resolve() != parent:
        raise OSError(f"`{WORKSPACE}` is reached through a link")
    return parent


def _remove_left_behind(parent: Path) -> None:
    """Remove each folder in `parent` whose command has ended, one cut off while it was being made
    among them."""
    for folder in sorted((*parent.glob(f"{RUN}*"), *parent.glob(f"{MAKING}*"))):
        try:
            held = os.open(folder, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        except OSError:  # Another run removed it, or it is no folder of a run's.
            continue
        try:
            # One being made is not locked yet for a moment.
            just_made = time.time() - os.fstat(held).st_mtime < MAKING_SECONDS
            if folder.name.startswith(MAKING) and just_made:
                continue
            fcntl.flock(held, fcntl.LOCK_EX | fcntl.LOCK_NB)
            _remove(folder)
        except BlockingIOError:  # Its command still runs.
            pass
        finally:
            os.close(held)


def _remove(folder: Path) -> None:
    for _ in range(REMOVALS):
        shutil.rmtree(folder, ignore_errors=True)
        if not folder.exists():
            return
        time.sleep(REMOVAL_WAIT)
