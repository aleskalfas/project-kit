"""Pictures looked at in one call (DEC-010 points 2 to 4): the new ones are taken from their pages
one after another, their files put in the part's folder; one that was taken before is asked of no
site again; and the looks then run at once, each a run of its own. What a call may ask for, and what
of it is kept, is its caller's."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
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
class Kept:
    """A picture taken before, as it is kept, to look at for what is now looked for in it."""

    picture: Mapping[str, Any]
    looked_for: str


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

    def at_all(
        self, wanted: Sequence[Wanted | Kept], codes: Sequence[str]
    ) -> list[dict[str, Any] | NotTaken]:
        """Each picture of `wanted`, in their order, as it is to be kept under its code, or why it
        was not taken. Raises `redrawing.NoLibrary`, with no site asked, where one is to be taken
        and the imaging library does not start."""
        came = self._taken([each for each in wanted if isinstance(each, Wanted)])
        with ThreadPoolExecutor(max_workers=len(wanted)) as looks:
            return list(
                looks.map(
                    lambda each, code: self._ended(
                        came[each] if isinstance(each, Wanted) else each, each.looked_for, code
                    ),
                    wanted,
                    codes,
                )
            )

    def _taken(self, new: Sequence[Wanted]) -> dict[Wanted, Taken | NotTaken]:
        """What became of each picture that is to be taken from its page."""
        if not new:
            return {}
        # The time of a look is kept back, so that what was fetched is also looked at.
        by = self.by - self.limits.seconds - self.limits.ending
        came = picture_taking.take([each.asked for each in new], by, turn=self.turn)
        return dict(zip(new, came, strict=True))

    def _ended(
        self, came: Taken | NotTaken | Kept, looked_for: str, code: str
    ) -> dict[str, Any] | NotTaken:
        if isinstance(came, NotTaken):
            return came
        if isinstance(came, Kept):
            picture = {**came.picture, field_pictures.LOOKED_FOR: looked_for}
        else:
            picture = field_pictures.found(came, looked_for, self.at)
            file = self.folder / field_pictures.file_name(code, came.redrawn.kind)
            writes.write_whole(file, came.redrawn.image)
        return field_pictures.looked_at(picture, self._seen(picture, code))

    def _seen(self, picture: Mapping[str, Any], code: str) -> dict[str, Any] | NotLooked:
        file, caption = picture[field_pictures.FILE], field_pictures.CAPTION
        kind = file[field_pictures.KIND]
        shown = ToLookAt(
            self.folder / field_pictures.file_name(code, kind),
            kind,
            (file["width"], file["height"]),
            "" if picture[caption] == field_pictures.NO_WORDS else picture[caption],
            picture[field_pictures.LOOKED_FOR],
        )
        try:
            return picture_viewer.look(self.root, shown, self.by, self.limits)
        except NotLooked as exc:
            return exc
