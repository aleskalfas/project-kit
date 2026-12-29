"""How `show` and `status` tell where a report's pictures stand (DEC-010 points 6 and 7): which are
in the project and by whose yes, which stay on the computer the research ran on, which the person
removed, and which reports' pictures wait for their yes."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from _lib.common.model import Holdings
from _lib.common.reading import as_list, as_mapping
from _lib.pictures import field_pictures, project_pictures
from _lib.research import notes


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
    for picture in notes.picture_entries(record.data):
        code = project_pictures.code_of(report, picture) or "one with no code"
        lines.append(f"  {code}  {_place(code, picture, given)}")
    return lines


def waiting(held: Holdings, exploration: str, indent: str) -> list[str]:
    """The lines that list each report on `exploration` whose pictures wait for the person's yes."""
    return [f"{indent}{waits(report)}" for report in project_pictures.waiting(held, exploration)]


def waits(report: str) -> str:
    """That the pictures of `report` wait for the person's yes, and what waits with them."""
    return f"the pictures of {report} wait for your yes: until then, commit nothing its save wrote"


def _place(code: str, picture: Mapping[str, Any], given: list[Any]) -> str:
    if removed := project_pictures.removal(picture):
        return removed
    if picture.get(field_pictures.IN_PROJECT) is not True:
        return "not in the project, on the computer its research ran on"
    for each in reversed(given):
        if code in as_list(as_mapping(each).get("pictures")):
            return f"in the project, on the yes of {each.get('by', '')}, {each.get('on', '')}"
    return "in the project"
