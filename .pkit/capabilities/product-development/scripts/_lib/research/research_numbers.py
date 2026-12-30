"""A number the check finds given twice among a product's explorations, or among the reports of one
exploration (product-development DEC-002 point 11), as where two branches each wrote one: a
picture's label holds both numbers and no name (DEC-010 point 10), so it would lead to two pictures.
The finding's label is listed in the README's "The check"."""

from __future__ import annotations

from collections.abc import Mapping

from _lib.common import ids
from _lib.common.findings import ERROR, Finding
from _lib.common.model import Holdings, Record


def findings(held: Holdings) -> list[Finding]:
    """Every exploration and every report whose number another before it by id has."""
    reports = {each: note for each, note in held.notes.items() if ids.read_report(each)}
    return [
        *_twice(held.of_kind(ids.EXPLORATION_NAMESPACE), "explorations"),
        *_twice(reports, "reports"),
    ]


def _twice(records: Mapping[str, Record], what: str) -> list[Finding]:
    owners: dict[ids.Numbered | None, str] = {}
    found: list[Finding] = []
    for record_id, record in sorted(records.items()):
        owner = owners.setdefault(ids.read_numbered(record_id), record_id)
        if owner == record_id:
            continue
        message = (
            f"the {what} `{owner}` and `{record_id}` have one number, and a picture's label, such "
            f"as `pic-1-2-14`, tells them apart by it alone: give one of them another number, in "
            f"its file, its file's name and each id and reference that holds it"
        )
        found.append(Finding(ERROR, record.rel, message, "number"))
    return found
