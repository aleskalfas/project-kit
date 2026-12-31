"""Kept pictures looked at once more in one call (product-development DEC-013 point 3), as many at
once as one call may ask for, and the next as soon as one ends. A look is started only while its
whole time is left, so that none is paid for and then cut short."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from _lib.common import looking_run
from _lib.pictures.looking import picture_viewer
from _lib.pictures.looking.picture_viewer import NotLooked, ToLookAt
from _lib.pictures.picture_limits import LookLimits


def at_all(
    root: Path,
    pictures: Mapping[str, ToLookAt],
    by: float,
    limits: LookLimits,
    keep: Callable[[str, dict[str, Any]], None],
) -> dict[str, NotLooked]:
    """Look at each of `pictures`, by their ids, by the moment `by` of the monotonic clock, and hand
    each description to `keep` as soon as it is there. Returns why each of the others has none,
    `NO_TIME` for those no look was started at."""

    def look(picture: ToLookAt) -> dict[str, Any]:
        if not looking_run.has_whole_time(by, limits):
            raise NotLooked(picture_viewer.NO_TIME)
        return picture_viewer.look(root, picture, by, limits)

    return looking_run.at_once(pictures, look, limits.in_a_call, keep, NotLooked)
