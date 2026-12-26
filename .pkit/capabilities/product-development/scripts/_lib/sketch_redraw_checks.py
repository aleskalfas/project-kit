"""What is wrong in how a page that draws a sketch again treats the version it redraws (DEC-008
points 4, 7 and 8): a view of that version whose drawing was changed; one carried though the person
asked for a change of what it shows, or though it may stand in no new version; one nobody asked to
change that is left out, or drawn anew; and an element asked to be drawn anew that no part shows."""

from __future__ import annotations

from collections.abc import Iterator

from _lib import ids
from _lib import sketch_marks as marks
from _lib.markup import Tag
from _lib.sketch_asked import Asked
from _lib.sketch_before import Before, Placed
from _lib.sketch_faults import REDRAWN, Fault
from _lib.sketch_marks import Marks, view_called


def faults(marked: Marks, asked: Asked, before: Before) -> Iterator[Fault]:
    """Each fault in what the page takes from `before`, the version it redraws."""
    placed: dict[str, Tag] = {}
    for view in marked.views:
        code = view.get(marks.VIEW) or ""
        placed.setdefault(code, view)
        if code in before.views:
            yield from _carried(marked, view, asked, before)
    for each in before.views.values():
        if each.code not in placed:
            yield from _left_out(marked, each, asked, before)
    yield from _not_drawn(marked, asked)


def _carried(marked: Marks, view: Tag, asked: Asked, before: Before) -> Iterator[Fault]:
    """What is wrong with `view`, which has the code of one of the version redrawn."""
    code = view.get(marks.VIEW) or ""
    where = f"the view in `{view_called(view)}`, `{code}`,"
    why = before.why_not_carried(code, asked)
    if why is not None:
        yield Fault(
            view,
            f"{where} is of version {before.version}, and {why}: draw a new view from it, under a "
            f"code of this request",
            REDRAWN,
        )
    elif marks.drawing_of(marked.page, view) != before.views[code].drawing:
        yield Fault(
            view,
            f"{where} is not drawn as in version {before.version}: place it there unchanged",
            REDRAWN,
        )


def _left_out(marked: Marks, view: Placed, asked: Asked, before: Before) -> Iterator[Fault]:
    """Where the page leaves out `view`, of the version redrawn, though nobody asked for a change of
    it. One that stood only inside views that are drawn anew may go with them, and is then not drawn
    anew itself; and in the new style, any view may be."""
    element = asked.held.get(view.element or 0)
    new_style = asked.redraw is not None and asked.redraw.new_style
    if element is None or element.retired or element.number not in asked.brought or new_style:
        return
    if before.why_not_carried(view.code, asked) is not None:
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
    elif any(_all_carried(around, asked, before) for around in view.inside):
        yield Fault(
            marked.drawing,
            f"version {before.version} places a view of `{element}` that the page leaves out, "
            f"{unchanged}",
            REDRAWN,
        )


def _all_carried(around: frozenset[str], asked: Asked, before: Before) -> bool:
    """Whether every view `around` a place of the version redrawn may be carried, none among
    them."""
    return all(before.why_not_carried(code, asked) is None for code in around)


def _not_drawn(marked: Marks, asked: Asked) -> Iterator[Fault]:
    """Each element the request asks to be drawn anew that no part shows."""
    shown = {marks.shown(part) for part in marked.parts}
    for number in sorted(asked.redraw.anew if asked.redraw is not None else ()):
        if number not in shown and number not in asked.named:
            named = asked.held.get(number) or ids.drawn_number(number)
            why = f"the request asks for `{named}` to be drawn anew, and no part shows it"
            yield Fault(marked.drawing, why, REDRAWN)
