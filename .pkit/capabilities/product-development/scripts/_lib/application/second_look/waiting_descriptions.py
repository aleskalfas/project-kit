"""The new descriptions a second look at a report's pictures came to, which wait on this computer
for the person's yes (product-development DEC-013 point 3): one file in the part's folder of the
agent workspace, which version control leaves out, so that no commit can hold one before that yes.
The page of a report's pictures and `show` tell each picture by the one that waits, marked so, while
it may still be taken in. All else, such as what a sketcher is given, reads the report's record.

Whoever changes the file holds the capability's lock."""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from _lib.application.second_look import second_looks
from _lib.common import ids, writes
from _lib.common.model import Holdings
from _lib.common.reading import as_mapping
from _lib.common.writes import Files, Refused
from _lib.pictures.part_pictures import PartPictures
from _lib.real_use import kept_pictures
from _lib.real_use.kept_pictures import Kept

FILE = "second-looks.json"
_VERSION = 1
_DESCRIPTIONS = "descriptions"


def of_report(root: Path, report_id: str) -> PartPictures:
    """The folder the new descriptions of the pictures of the report `report_id` wait in. Raises
    Refused where that is no report's id."""
    report = ids.read_report(report_id)
    if report is None:
        raise Refused(f"`{report_id}` is no report's id")
    return PartPictures(root, report.exploration, report.slug)


def read(part: PartPictures) -> dict[str, Mapping[str, Any]]:
    """Each description that waits, by its picture's code. Raises Refused where the file cannot be
    read."""
    path = part.folder / FILE
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if data["version"] != _VERSION:
            raise ValueError("a version this command does not know")
        return {code: dict(each) for code, each in data[_DESCRIPTIONS].items()}
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        raise _unreadable(part, exc) from exc


def keep(part: PartPictures, code: str, description: Mapping[str, Any]) -> None:
    """Have `description` wait for the picture `code`. One that waits for it already stays, since
    the person may have seen it."""
    waiting = {code: description, **read(part)}
    part.folder.mkdir(parents=True, exist_ok=True)
    writes.write_whole(part.folder / FILE, _text(waiting).encode("utf-8"))


def put(files: Files, part: PartPictures, waiting: Mapping[str, Mapping[str, Any]]) -> None:
    """Have the write `files` leave `waiting` alone to wait."""
    rel = f"{part.rel}/{FILE}"
    if waiting:
        files.put_text(rel, _text(waiting))
    else:
        files.take_away(rel)


def shown(root: Path, held: Holdings, report_id: str) -> tuple[Kept, ...]:
    """The pictures the report `report_id` keeps, as `kept_pictures.of_report` gives them, but each
    whose new description waits, and may still be taken in, by that one. Raises Refused as it does,
    and where what waits cannot be read."""
    kept = kept_pictures.of_report(root, held, report_id)
    if not kept:
        return kept
    part = of_report(root, report_id)
    waiting = read(part)
    try:
        return kept_pictures.in_order(
            kept_pictures.with_waiting(each, as_mapping(waiting[each.code]))
            if each.code in waiting
            and second_looks.why_not(held, ids.picture_id(report_id, each.code), each) is None
            else each
            for each in kept
        )
    except (KeyError, TypeError, ValueError, AttributeError) as exc:
        raise _unreadable(part, exc) from exc


def _text(waiting: Mapping[str, Mapping[str, Any]]) -> str:
    data = {"version": _VERSION, _DESCRIPTIONS: waiting}
    return json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True)


def _unreadable(part: PartPictures, exc: Exception) -> Refused:
    return Refused(
        f"`{part.rel}/{FILE}`, which holds the new descriptions that wait for a yes, cannot be "
        f"read: {exc}"
    )
