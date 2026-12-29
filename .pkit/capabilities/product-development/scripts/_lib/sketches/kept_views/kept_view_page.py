"""The page of a kept view (product-development DEC-008 point 3): the policy of a sketch's page
first in its head, then the view and nothing else, as it stood on the page it was kept from, in a
part that shows its element, which a view reads its state from. So it is as safe to open as a
sketch, and plays as it does there. Read back, it is held to that form, and its drawing is told by a
digest, since it is never changed."""

from __future__ import annotations

import functools
import html
from typing import Any

from _lib.common import ids, markup
from _lib.common.markup import Tag
from _lib.records import fingerprint
from _lib.sketches import sketch_marks as marks
from _lib.sketches.opening import sketch_alone
from _lib.sketches.opening.sketch_alone import Alone
from _lib.sketches.saving import sketch_page
from _lib.sketches.sketch_marks import Marks

#: The tags a kept view's page has around its drawing.
_AROUND = frozenset(("html", "head", "meta", "title", "body"))

#: What the page of a kept view is not where it holds anything more.
_NOTHING_ELSE = "it holds more than one part with the view in it, or none"


def of(view: Alone) -> str:
    """The page of `view`, which stands on it at the size it was drawn."""
    box = (view.left, view.top, view.width, view.height)
    size = f'width="{view.width:g}" height="{view.height:g}"'
    return sketch_page.under_policy(
        '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        f"<title>{html.escape(view.code)}</title>\n</head>\n"
        '<body style="margin:0;background:#fff">\n'
        f"{_placed(view, box, size)}\n</body>\n</html>\n"
    )


def on_a_sketch(view: Alone, wide: float) -> str:
    """A page as a save writes it, with nothing on it but `view`, at the size it was drawn on a
    drawing `wide` units wide, for what opens a sketch's page to open."""
    air = sketch_alone.AIR
    box = (view.left - air, view.top - air, wide, view.height + 2 * air)
    drawn = (
        '<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"><title>A view</title></head>'
        f"<body>{_placed(view, box)}</body></html>"
    )
    return sketch_page.put_together(drawn, {})


def _placed(view: Alone, box: tuple[float, ...], more: str = "") -> str:
    shows = html.escape(view.element)
    named = ids.read_drawn(view.element)
    part = html.escape(named[1] if named is not None else view.called)
    return (
        f'<svg {marks.DRAWING} viewBox="{" ".join(f"{each:g}" for each in box)}"'
        f"{f' {more}' if more else ''}>\n"
        f'<g {marks.PART}="{part}" {marks.ELEMENT}="{shows}">\n{view.source}\n</g>\n</svg>'
    )


@functools.lru_cache(maxsize=1024)
def read(text: str) -> Marks:
    """What the page `text` of a kept view marks. Raises `sketch_page.Unfit` where it is not as this
    module writes one."""
    page = markup.read(sketch_page.from_under_policy(text))
    drawings = marks.drawings(page)
    if not drawings:
        raise sketch_page.Unfit("it has no drawing")
    drawing = drawings[0]
    parts = drawing.tags
    if len(parts) != 1 or not parts[0].has(marks.PART):
        raise sketch_page.Unfit(_NOTHING_ELSE)
    held = parts[0].tags
    if len(held) != 1 or not held[0].has(marks.VIEW):
        raise sketch_page.Unfit(_NOTHING_ELSE)
    inside = set(drawing.all())
    if any(
        each is not drawing and each not in inside and each.name not in _AROUND
        for each in page.root.all()
    ):
        raise sketch_page.Unfit("something stands on it beside its drawing")
    return marks.read(page, drawing)


def the_view(marked: Marks) -> Tag:
    """The view the page of a kept view holds, those inside it left out."""
    return marked.views[0]


def alone(marked: Marks) -> Alone:
    """The view the page of a kept view holds, as it is opened by itself."""
    code = the_view(marked).get(marks.VIEW) or ""
    return sketch_alone.views(marked, [code])[0]


def digest(page: markup.Page, view: Tag) -> dict[str, Any]:
    """The digest of what `view`, on `page`, draws, whatever size it stands at: two views with one
    digest are one drawing, as `sketch_marks.drawing_of` compares them."""
    attributes, inside = marks.drawing_of(page, view)
    return fingerprint.take({"attributes": attributes, "inside": inside}).as_data()
