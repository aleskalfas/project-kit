"""Kept pictures looked at once more in one call (product-development DEC-013 point 3), as many at
once as one call may ask for, and the next as soon as one ends. A look is started only while its
whole time is left, so that none is paid for and then cut short."""

from __future__ import annotations

import time
from collections.abc import Callable, Mapping
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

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
    each description to `keep` as soon as it is there, so that a call cut short loses none that
    ended. Returns why each of the others has none, `NO_TIME` for those no look was started at."""
    missing: dict[str, NotLooked] = {}
    with ThreadPoolExecutor(max_workers=limits.in_a_call) as looks:
        started = {
            looks.submit(_look, root, picture, by, limits): picture_id
            for picture_id, picture in pictures.items()
        }
        try:
            for ended in as_completed(started):
                try:
                    description = ended.result()
                except NotLooked as exc:
                    missing[started[ended]] = exc
                else:
                    keep(started[ended], description)
        except BaseException:
            looks.shutdown(wait=False, cancel_futures=True)
            raise
    return missing


def _look(root: Path, picture: ToLookAt, by: float, limits: LookLimits) -> dict[str, Any]:
    if by - time.monotonic() < limits.seconds + limits.ending:
        raise NotLooked(picture_viewer.NO_TIME)
    return picture_viewer.look(root, picture, by, limits)
