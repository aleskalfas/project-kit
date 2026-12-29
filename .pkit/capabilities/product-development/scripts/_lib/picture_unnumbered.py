"""Why a field picture that stands large has no numbers beside it, and what can bring them
(product-development DEC-013 points 2 and 3), in one line for the person. An agent may have looked
at it before a description said where things are, or looked since and could point at nothing. Only
the first can change, by a second look, and the line says so only where `second_looks` allows
one."""

from __future__ import annotations

from collections.abc import Mapping

from _lib import second_looks
from _lib.kept_pictures import Kept
from _lib.model import Holdings

_BEFORE = "No numbers yet: this picture was looked at before they existed."
_SINCE = "No numbers: the agent that looked could not point at any one thing in this picture."


def why(held: Holdings, pictures: Mapping[str, Kept]) -> dict[str, str]:
    """The line for each of `pictures` that needs one, by its id. One with numbers needs none, nor
    one that is not shown, nor one nobody looked at, whose warning says that."""
    return {
        picture_id: _line(held, picture_id, picture)
        for picture_id, picture in pictures.items()
        if picture.file is not None
        and picture.seen
        and not any(thing.number for thing in picture.things)
    }


def _line(held: Holdings, picture_id: str, picture: Kept) -> str:
    # The viewer gives a title since it gives places, so a description without one is older.
    if picture.title is not None:
        return _SINCE
    refused = second_looks.why_not(held, picture_id, picture)
    if refused is None:
        return f"{_BEFORE} A second look can add them, if you say yes to one."
    # The reason is written for a terminal, where an id stands in backticks.
    return f"{_BEFORE} A second look cannot add them: {refused.replace('`', '')}."
