"""What the check reads of field pictures (DEC-002 point 11; DEC-010 points 1, 5 and 6): a record of
pictures whose report, or a yes to pictures whose exploration, the location holds none of, which the
core's data validation only warns of; a file among a report's pictures that its record does not
place there, or that differs from it; a picture there while nobody said whether others can read the
project, or, where others can, without an open licence the person stated; and, as a warning, one its
record places in the project and the project lacks. A picture is read as bytes, and never opened as
one."""

from __future__ import annotations

from pathlib import Path

from _lib.common import ids, layout
from _lib.common.config import Visibility
from _lib.common.findings import ERROR, WARNING, Finding
from _lib.common.model import Holdings
from _lib.common.reading import as_mapping
from _lib.pictures import field_pictures, picture_rights, project_pictures
from _lib.pictures.project_pictures import Standing


def findings(root: Path, held: Holdings, visibility: Visibility | None) -> list[Finding]:
    standing = project_pictures.standing(held)
    there = [each for each in standing if each.there]
    return [
        *_serving(held),
        *(_unplaced(file) for file in project_pictures.unplaced(held)),
        *(_lacking(each) for each in standing if not each.there),
        *(_differing(each) for each in there if _digest(root / each.file) != _recorded(each)),
        *(_unasked(there) if visibility is None else []),
        *(_not_open(there) if visibility is not None and visibility.public else []),
    ]


def _serving(held: Holdings) -> list[Finding]:
    found: list[Finding] = []
    for records, key, kind, there, what in (
        (held.pictures, "report", ids.NOTE_NAMESPACE, held.notes, "record of pictures"),
        (
            held.pictures_yes,
            "exploration",
            ids.EXPLORATION_NAMESPACE,
            held.of_kind(ids.EXPLORATION_NAMESPACE),
            "yes to pictures",
        ),
    ):
        if there:
            continue
        for served_id, record in records.items():
            message = (
                f"the {what} names `{ids.reference(kind, served_id)}`, and the location holds no "
                f"{ids.spoken(kind)}"
            )
            found.append(Finding(ERROR, f"{record.rel}#/{key}", message, "serves"))
    return found


def _unplaced(file: str) -> Finding:
    message = (
        f"no record places this file among the pictures of the report "
        f"`{layout.pictures_report(file)}`: take it away. A picture the report keeps goes in "
        f"through `pkit product research take-in-pictures`"
    )
    return Finding(ERROR, file, message, "picture")


def _lacking(picture: Standing) -> Finding:
    message = (
        f"the record places `{picture.code}` in the project, which lacks `{picture.file}`: restore "
        f"it from version control, or remove it, `pkit product research remove-pictures`"
    )
    return Finding(WARNING, picture.place, message, "picture")


def _differing(picture: Standing) -> Finding:
    message = (
        "the picture differs from what its record holds of it: restore it from version control, or "
        "remove it, `pkit product research remove-pictures`"
    )
    return Finding(ERROR, picture.file, message, "picture")


def _digest(path: Path) -> str | None:
    try:
        return field_pictures.digest(path.read_bytes())
    except OSError:
        return None


def _recorded(picture: Standing) -> object:
    return as_mapping(picture.picture.get(field_pictures.FILE)).get(field_pictures.SHA256)


def _unasked(there: list[Standing]) -> list[Finding]:
    """One finding for each report, since one answer mends them all."""
    folders = dict.fromkeys(each.file.rpartition("/")[0] for each in there)
    message = (
        "pictures stand in the project, and nobody said whether others can read it: "
        "`pkit product record-visibility public|private`"
    )
    return [Finding(ERROR, folder, message, "rights") for folder in folders]


def _not_open(there: list[Standing]) -> list[Finding]:
    return [
        Finding(
            ERROR,
            each.file,
            f"others can read this project, and {why}: state what its page says, `pkit product "
            f"research state-rights`, or remove it, `pkit product research remove-pictures`",
            "rights",
        )
        for each in there
        if (why := picture_rights.closed(each.picture)) is not None
    ]
