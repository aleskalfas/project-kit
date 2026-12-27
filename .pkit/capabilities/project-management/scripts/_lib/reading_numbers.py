"""A number of readings: how many times a reviewer reads a change
([project-management:DEC-106-readings-of-one-reviewer] point 1).

A rule of a capability's reviewer contribution may name one, 1 where it names none
(`_lib.review_contributions`), and so may the project (`_lib.project_readings`). One
that cannot be read is an error, never read as 1.
"""

from __future__ import annotations

from typing import Any

#: What a number must be, in a message.
EXPECTED = "a whole number of 1 or more"


def whole_number(raw: Any) -> int | None:
    """`raw` as a number of readings, or None where it is none."""
    if isinstance(raw, bool) or not isinstance(raw, int) or raw < 1:
        return None
    return raw
