"""What the check reads of field pictures (DEC-002 point 11; DEC-010 points 1 and 5): a record of
pictures whose report, or a yes to pictures whose exploration, the location holds none of, which the
core's data validation only warns of."""

from __future__ import annotations

from _lib import ids
from _lib.findings import ERROR, Finding
from _lib.model import Holdings


def findings(held: Holdings) -> list[Finding]:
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
