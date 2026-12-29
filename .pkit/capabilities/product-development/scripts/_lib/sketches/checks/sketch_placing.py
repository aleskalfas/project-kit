"""How a view that stands on a sketch is held to the limits (DEC-008 points 2 and 4; DEC-009 point
5): its size beside the size it was drawn at, a tilt it does not say it may take, and a mirroring
where it carries lettering. The check of a page's text and that of the open page both judge a view
here, so the two say one thing in the same words."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass

from _lib.sketches import sketch_marks as marks
from _lib.sketches.checks.sketch_limits import Limits
from _lib.sketches.checks.transforms import Matrix


@dataclass(frozen=True)
class Placed:
    """A view as it is `called` and `stands` on the drawing, inside a view that stands as `holder`
    says, None where none holds it; whether it says that it is `flat`, whether a part that holds it
    stands `far` off, and whether it is `lettered`."""

    called: str
    stands: Matrix
    holder: Matrix | None
    flat: bool
    far: bool
    lettered: bool


def wrong(view: Placed, limits: Limits) -> Iterator[str]:
    """What is wrong with how `view` is placed. A tilt and a mirroring are the outermost view's that
    has them."""
    smaller, larger = view.stands.factors
    size, name = limits.view_size, view.called
    if size.too_small(larger) and not view.far:
        yield (
            f"the view in `{name}` stands at {larger:.3g} of the size it was drawn at, and at "
            f"least {size.at_least:g} is asked: place it larger, draw a view for that size, or "
            f"mark its part `{marks.FAR}` where it stands far off"
        )
    if size.too_large(larger):
        yield (
            f"the view in `{name}` stands at {larger:.3g} of the size it was drawn at, and at most "
            f"{size.at_most:g} is asked: place it smaller, or draw a view for that size"
        )
    held_tilted = view.holder is not None and limits.tilted(*view.holder.factors)
    if limits.tilted(smaller, larger) and not held_tilted and not view.flat:
        yield (
            f"the view in `{name}` is tilted, {smaller:.3g} of its size one way and {larger:.3g} "
            f"another, and does not say that it is flat, `{marks.FLAT}`: scale it evenly, or draw "
            f"a view for that angle"
        )
    held_mirrored = view.holder is not None and view.holder.mirrors
    if view.stands.mirrors and not held_mirrored and view.lettered:
        yield f"the view in `{name}` is mirrored, and carries lettering: draw a view"
