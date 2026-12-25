"""How each view on a sketch's page is placed, read from the markup's transforms and held to the
limits (DEC-008 points 2, 4 and 8; DEC-009 point 5): how large it stands beside the size it was
drawn at, through every view that holds it; whether it is tilted without saying that it is flat;
and whether it is mirrored while it carries lettering. What a style or a script sets is read only
in the open page."""

from __future__ import annotations

import re
from collections.abc import Iterator

from _lib import sketch_marks as marks
from _lib import transforms
from _lib.markup import Tag
from _lib.sketch_faults import PAGE, PLACED, Fault
from _lib.sketch_limits import Limits
from _lib.sketch_marks import Marks, view_called
from _lib.transforms import Matrix

#: A size as a tag gives it: a number of the units around it, or a share of the room it stands in.
_SIZE = re.compile(r"\s*(?P<number>\+?(?:\d+\.?\d*|\.\d+))(?P<unit>px|%|)\s*\Z", re.IGNORECASE)

#: Where a script says that it makes lettering: the name of SVG's tag for a text, in quotes.
_MAKES_LETTERING = re.compile(r"(['\"`])(?:text|tspan|textPath)\1|<text\b")

Room = tuple[float, float]


def faults(marked: Marks, limits: Limits) -> Iterator[Fault]:
    """Each view placed outside `limits`, and a drawing whose units are not theirs."""
    room = _box(marked.drawing)
    if room is None or room[0] != limits.drawing_width:
        wide = f"{room[0]:g}" if room is not None else "no"
        yield Fault(
            marked.drawing,
            f"the drawing's `viewBox` is {wide} units wide, and a drawing is "
            f"{limits.drawing_width:g} units wide, in which every size is read",
            PAGE,
        )
    if room is not None:
        yield from _within(marked.drawing, Matrix(), room, None, limits)


def _within(
    tag: Tag, stands: Matrix, room: Room, holder: Matrix | None, limits: Limits
) -> Iterator[Fault]:
    """Each fault in how what `tag` holds is placed, where `tag` stands on the drawing as `stands`
    says, in a room of the size `room`, and the view around it, if any, as `holder` says."""
    for each in tag.tags:
        moved = transforms.read(each.get("transform") or "")
        if moved is None:
            why = f"the `transform` of a `{each.name}`, `{each.get('transform')}`, cannot be read"
            yield Fault(each, why, PLACED)
            moved = Matrix()
        here, inner_room, around = stands @ moved, room, holder
        if each.name == "svg":
            scale, inner_room = _shown_at(each, room)
            here = here @ scale
        if each.has(marks.VIEW):
            yield from _placed(each, here, holder, limits)
            around = here
        yield from _within(each, here, inner_room, around, limits)


def _placed(view: Tag, stands: Matrix, holder: Matrix | None, limits: Limits) -> Iterator[Fault]:
    """What is wrong with how `view` is placed, standing as `stands` says inside one that stands as
    `holder` says. A tilt and a mirroring are the outermost view's that has them."""
    smaller, larger = stands.factors
    size, name = limits.view_size, view_called(view)
    if size.too_small(larger) and not _far(view):
        yield Fault(
            view,
            f"the view in `{name}` stands at {larger:.3g} of the size it was drawn at, and at "
            f"least {size.at_least:g} is asked: place it larger, draw a view for that size, or "
            f"mark its part `{marks.FAR}` where it stands far off",
            PLACED,
        )
    if size.too_large(larger):
        yield Fault(
            view,
            f"the view in `{name}` stands at {larger:.3g} of the size it was drawn at, and at most "
            f"{size.at_most:g} is asked: place it smaller, or draw a view for that size",
            PLACED,
        )
    held_tilted = holder is not None and limits.tilted(*holder.factors)
    if limits.tilted(smaller, larger) and not held_tilted and not view.has(marks.FLAT):
        yield Fault(
            view,
            f"the view in `{name}` is tilted, {smaller:.3g} of its size one way and {larger:.3g} "
            f"another, and does not say that it is flat, `{marks.FLAT}`: scale it evenly, or draw "
            f"a view for that angle",
            PLACED,
        )
    held_mirrored = holder is not None and holder.mirrors
    if stands.mirrors and not held_mirrored and _carries_lettering(view):
        yield Fault(
            view, f"the view in `{name}` is mirrored, and carries lettering: draw a view", PLACED
        )


def _far(view: Tag) -> bool:
    """Whether a part that holds `view`, at any depth, is marked as far off."""
    return any(each.has(marks.PART) and each.has(marks.FAR) for each in view.holders())


def _carries_lettering(view: Tag) -> bool:
    """Whether `view`, or a view inside it, holds lettering, or a script that makes some."""
    return any(
        each.name == "text"
        or (each.name == "foreignobject" and each.words)
        or (each.name == "script" and _MAKES_LETTERING.search(each.code))
        for each in view.all()
    )


# --- the room an `svg` gives what it holds ------------------------------------------------------


def _shown_at(svg: Tag, room: Room) -> tuple[Matrix, Room]:
    """How far `svg`, standing in a room of the size `room`, stretches what it holds, and the size
    of the room it gives that, in its own units."""
    across = _size(svg.get("width"), room[0])
    down = _size(svg.get("height"), room[1])
    box = _box(svg)
    if box is None:
        return Matrix(), (across, down)
    wide, high = across / box[0], down / box[1]
    fitted = (svg.get("preserveaspectratio") or "").lower().split()
    if "none" in fitted:
        return Matrix(a=wide, d=high), box
    scale = max(wide, high) if "slice" in fitted else min(wide, high)
    return Matrix(a=scale, d=scale), box


def _size(given: str | None, whole: float) -> float:
    """The size `given`, of a room that is `whole` large: the whole where none is given, or none
    that can be read in the drawing's units."""
    found = _SIZE.match(given or "")
    if found is None:
        return whole
    number = float(found["number"])
    return whole * number / 100 if found["unit"] == "%" else number


def _box(svg: Tag) -> Room | None:
    """The width and the height the `viewBox` of `svg` gives, or None where it gives none."""
    try:
        _, _, width, height = map(float, (svg.get("viewbox") or "").replace(",", " ").split())
    except ValueError:
        return None
    return (width, height) if width > 0 and height > 0 else None
