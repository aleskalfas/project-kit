"""What is wrong in what a page that draws a sketch again leaves of the version it redraws (DEC-008
points 4, 7 and 8): a view nobody asked to change that is left out, or drawn anew. How a view it
carries must stand is `sketch_carried_checks`'."""

from __future__ import annotations

from collections.abc import Iterator

from _lib.sketches import sketch_marks as marks
from _lib.sketches.checks.sketch_faults import REDRAWN, Fault
from _lib.sketches.requests.sketch_asked import Asked
from _lib.sketches.saving.sketch_before import Before, Placed
from _lib.sketches.sketch_marks import Marks, view_called


def faults(marked: Marks, asked: Asked, before: Before) -> Iterator[Fault]:
    """Each view of `before`, the version redrawn, that the page does not place, and should."""
    placed = {view.get(marks.VIEW) or "" for view in marked.views}
    for each in before.views.values():
        if each.code not in placed:
            yield from _left_out(marked, each, asked, before)


def _left_out(marked: Marks, view: Placed, asked: Asked, before: Before) -> Iterator[Fault]:
    """Where the page leaves out `view`, of the version redrawn, though nobody asked for a change of
    it. One that stood only inside views that are drawn anew may go with them, and is then not drawn
    anew itself; and in the new style, any view may be."""
    element = asked.held.get(view.element or 0)
    new_style = asked.redraw is not None and asked.redraw.new_style
    if element is None or element.retired or element.number not in asked.brought or new_style:
        return
    if not _may_be_carried(view.code, asked):
        return
    unchanged = f"which the request asks no change of: place `{view.code}` unchanged"
    anew = next((each for each in marked.views if marks.element_of(each) == element.number), None)
    if anew is not None:
        yield Fault(
            anew,
            f"the view in `{view_called(anew)}`, `{anew.get(marks.VIEW)}`, draws `{element}` anew, "
            f"{unchanged}",
            REDRAWN,
        )
    elif any(all(_may_be_carried(code, asked) for code in around) for around in view.inside):
        yield Fault(
            marked.drawing,
            f"version {before.version} places a view of `{element}` that the page leaves out, "
            f"{unchanged}",
            REDRAWN,
        )


def _may_be_carried(code: str, asked: Asked) -> bool:
    return asked.views.get(code) is None
