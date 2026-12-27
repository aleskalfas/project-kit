"""How `show` and `status` tell where a report's pictures stand (DEC-010 points 6 and 7): which are
in the project and by whose yes, which stay on the computer the research ran on, which the person
removed, the owner and the licence they stated, and which reports' pictures wait for their yes."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from _lib import field_pictures, picture_rights, project_pictures
from _lib.model import Holdings
from _lib.plain_text import plain
from _lib.reading import as_list, as_mapping


def of_report(held: Holdings, report: str) -> list[str]:
    """Where each picture the report `report` keeps stands; none where it keeps none."""
    record = held.pictures.get(report)
    if record is None:
        return []
    given = as_list(record.data.get(project_pictures.GIVEN))
    lines = [
        "where these pictures stand:"
        if given
        else "where these pictures stand, none yet on your yes:"
    ]
    for picture in project_pictures.entries(record):
        code = project_pictures.code_of(report, picture) or "one with no code"
        lines.append(f"  {code}  {'; '.join([_place(code, picture, given), *_stated(picture)])}")
    return lines


def waiting(held: Holdings, exploration: str, indent: str) -> list[str]:
    """The lines that list each report on `exploration` whose pictures wait for the person's yes."""
    return [
        f"{indent}the pictures of {report} wait for your yes: until then, commit nothing its save "
        f"wrote"
        for report in project_pictures.waiting(held, exploration)
    ]


def _place(code: str, picture: Mapping[str, Any], given: list[Any]) -> str:
    if removed := as_mapping(picture.get(field_pictures.REMOVED)):
        return f"removed by {removed.get('by', '')}, {removed.get('on', '')}"
    if picture.get(field_pictures.IN_PROJECT) is not True:
        return "on the computer its research ran on alone"
    for each in reversed(given):
        if code in as_list(as_mapping(each).get("pictures")):
            return f"in the project, on the yes of {each.get('by', '')}, {each.get('on', '')}"
    return "in the project"


def _stated(picture: Mapping[str, Any]) -> list[str]:
    """The owner and the licence the person stated."""
    return [
        f"{key} by your word: {plain(name)}"
        for key in (field_pictures.OWNER, field_pictures.LICENCE)
        if (name := picture_rights.stated(picture, key))
    ]
