"""What is wrong in the views a sketch's page carries from elsewhere, a kept one or one of the
version it draws again (product-development DEC-008 points 4, 7 and 8): one whose drawing was
changed; one that shows an element the person asked to be changed or drawn afresh; and one that may
stand in no new version. And an element asked to be drawn anew that no part shows. A view of either
kind is held here, by one comparison."""

from __future__ import annotations

from collections.abc import Iterator

from _lib.common import ids
from _lib.common.markup import Tag
from _lib.sketches import sketch_marks as marks
from _lib.sketches.checks.sketch_faults import KEPT, MISSING, REDRAWN, Fault
from _lib.sketches.kept_views.kept_pages import KeptPages
from _lib.sketches.requests.sketch_asked import Asked
from _lib.sketches.saving.sketch_before import Before
from _lib.sketches.sketch_marks import Marks, view_called


def faults(marked: Marks, asked: Asked, before: Before | None, kept: KeptPages) -> Iterator[Fault]:
    """Each fault in what the page carries from `before`, the version it redraws, None for a new
    sketch, and from the pages of the views `kept`; and each element to be drawn anew that is
    not."""
    for view in marked.views:
        code = view.get(marks.VIEW) or ""
        if asked.carries(code):
            yield from _carried(marked, view, code, asked, before, kept)
    yield from _not_drawn(marked, asked)


def _carried(
    marked: Marks, view: Tag, code: str, asked: Asked, before: Before | None, kept: KeptPages
) -> Iterator[Fault]:
    """What is wrong with `view`, which has the code `code` of a view kept or of the version
    redrawn."""
    where = f"the view in `{view_called(view)}`, `{code}`,"
    earlier = before.views.get(code) if before is not None else None
    label = REDRAWN if earlier is not None else KEPT
    of = f"of version {before.version}" if before is not None and earlier is not None else "kept"
    why = asked.views[code]
    if why is not None:
        yield Fault(
            view,
            f"{where} is {of}, and {why}: draw a new view from it, under a code of this request",
            label,
        )
        return
    if earlier is not None:
        drawing = earlier.drawing
    else:
        page = kept.marked(code)
        if page is None:
            return
        drawing = marks.drawing_of(page.page, page.views[0])
    if marks.drawing_of(marked.page, view) != drawing:
        stood = f"as in version {before.version}" if before and earlier else "as it was kept"
        yield Fault(view, f"{where} is not drawn {stood}: place it there unchanged", label)


def _not_drawn(marked: Marks, asked: Asked) -> Iterator[Fault]:
    """Each element the request asks to be drawn anew that no part shows, but those it names to
    draw, which `sketch_part_checks` finds."""
    shown = {marks.shown(part) for part in marked.parts}
    label = REDRAWN if asked.redraw is not None else MISSING
    for number in sorted(asked.anew):
        if number not in shown and number not in asked.named:
            named = asked.held.get(number) or ids.drawn_number(number)
            why = f"the request asks for `{named}` to be drawn anew, and no part shows it"
            yield Fault(marked.drawing, why, label)
