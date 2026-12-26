"""Pictures taken from their pages and looked at, in one call (DEC-010 points 2 to 4): the pictures
are taken one after another, their files put in the part's folder, and the looks at them then run at
once, each a run of its own. What a call may ask for, and what of it is kept, is its caller's."""

from __future__ import annotations

from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from _lib import field_pictures, picture_taking, picture_viewer, writes
from _lib.fetching import Turn
from _lib.look_document import Wanted
from _lib.picture_limits import LookLimits
from _lib.picture_taking import NotTaken, Taken
from _lib.picture_viewer import NotLooked, ToLookAt


@dataclass(frozen=True)
class Ended:
    """What became of a picture asked for: the picture as it is kept, or why it was not taken; and
    whether a look at it started."""

    picture: dict[str, Any] | NotTaken
    looked: bool = False


@dataclass(frozen=True)
class Looking:
    """Where a call looks, and within what: the project at `root`, the `folder` the pictures' files
    are put in, the moment `at` it acts, the moment `by` of the monotonic clock by which all is
    done, how a site's `turn` is waited for, and the limits of a look."""

    root: Path
    folder: Path
    at: datetime
    by: float
    turn: Turn
    limits: LookLimits

    def at_all(self, wanted: Sequence[Wanted], codes: Sequence[str]) -> list[Ended]:
        """What became of each picture of `wanted`, in their order, each kept under its code. Raises
        `redrawing.NoLibrary`, with no site asked, where the imaging library does not start."""
        # The time of a look is kept back, so that what was fetched is also looked at.
        fetched_by = self.by - self.limits.seconds - self.limits.ending
        came = picture_taking.take([each.asked for each in wanted], fetched_by, turn=self.turn)
        with ThreadPoolExecutor(max_workers=len(came)) as looks:
            return list(looks.map(self._ended, came, wanted, codes))

    def _ended(self, came: Taken | NotTaken, wanted: Wanted, code: str) -> Ended:
        if isinstance(came, NotTaken):
            return Ended(came)
        file = self.folder / field_pictures.file_name(code, came.redrawn.kind)
        writes.write_whole(file, came.redrawn.image)
        seen = self._seen(file, came, wanted)
        started = not (isinstance(seen, NotLooked) and seen.why in picture_viewer.UNSTARTED)
        return Ended(field_pictures.found(came, wanted.looked_for, self.at, seen), started)

    def _seen(self, file: Path, came: Taken, wanted: Wanted) -> dict[str, Any] | NotLooked:
        picture = ToLookAt(file, came.redrawn.kind, came.shown.words, wanted.looked_for)
        try:
            return picture_viewer.look(self.root, picture, self.by, self.limits)
        except NotLooked as exc:
            return exc
