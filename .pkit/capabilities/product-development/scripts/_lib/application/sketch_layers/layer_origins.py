"""How much of a thing of the product comes from something real, as the page of a sketch with its
layers takes it (product-development DEC-018 point 7): one of four values, and nothing else. The
product keeps nothing of origins yet, so each thing reads *not said yet*. Once it does, `of` asks
there, and no reader of these values changes."""

from __future__ import annotations

from enum import Enum


class Extent(Enum):
    """How much of a thing comes from something real: in `FULL`, where the person named nothing new
    in it; `PARTLY`, where something is new or different; none, where it is `INVENTED`; or
    `NOT_SAID`, where nobody has said yet."""

    FULL = "full"
    PARTLY = "partly"
    INVENTED = "invented"
    NOT_SAID = "not-said"


def of(_element: int) -> Extent:
    """How much of the element numbered `_element` comes from something real."""
    return Extent.NOT_SAID
