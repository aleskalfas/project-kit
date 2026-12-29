"""The person's yes to pictures (DEC-010 point 5), read from the file kept beside the exploration it
is given on: how many pictures each part of it may keep. A later yes to a part replaces the earlier
one, and the file keeps both. No file, no yes."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from _lib.common import ids, layout
from _lib.common.model import Holdings
from _lib.common.reading import as_list, as_mapping

#: The keys of the file, and of each yes in it.
GIVEN = "given"
PARTS = "parts"
KEEP = "keep"


def file_with(
    held: Holdings, exploration: str, parts: Sequence[str], keep: int, judged: Mapping[str, Any]
) -> dict[str, Any]:
    """The content of the file once the yes that `parts` of `exploration` may each keep `keep`
    pictures is added to it, with who gave it and when, `judged`."""
    before = held.pictures_yes.get(exploration)
    earlier = as_list(before.data.get(GIVEN)) if before is not None else []
    return {
        "pkit_schema": layout.PICTURES_YES,
        "schema_version": 1,
        ids.EXPLORATION_NAMESPACE: ids.reference(ids.EXPLORATION_NAMESPACE, exploration),
        GIVEN: [*earlier, {PARTS: list(parts), KEEP: keep, **judged}],
    }


def keeps(held: Holdings, exploration: str, part: str) -> int | None:
    """How many pictures the person lets `part` of `exploration` keep, None without a yes."""
    record = held.pictures_yes.get(exploration)
    if record is None:
        return None
    for each in reversed(as_list(record.data.get(GIVEN))):
        keep = as_mapping(each).get(KEEP)
        if part in as_list(as_mapping(each).get(PARTS)) and isinstance(keep, int):
            return keep
    return None
