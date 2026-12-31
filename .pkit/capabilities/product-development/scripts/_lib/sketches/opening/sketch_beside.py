"""A picture of each new view beside those it followed (DEC-008 point 8), for the sketcher to see
whether it still shows the same thing. Each stands at the size it was drawn, under its code, on a
page of the check's own."""

from __future__ import annotations

import html
from collections.abc import Sequence

from _lib.sketches import sketch_marks as marks
from _lib.sketches.opening import sketch_reading
from _lib.sketches.opening.browser import AskFailed, Browser, PageGone
from _lib.sketches.opening.sketch_alone import AIR, Alone
from _lib.sketches.saving import page_encoding, sketch_page

#: The width the views are laid out in, and the height given to a view's code, in px.
WIDE = 1600
CODE_HIGH = 40

#: The highest window the views are laid out in, in px.
HIGHEST = 8000

#: Where each view's place ends, across and down.
_ENDS = """() => [...document.querySelectorAll('figure')].map(each => {
  const { right, bottom } = each.getBoundingClientRect();
  return [right, bottom];
})"""


def picture(browser: Browser, views: Sequence[Alone]) -> bytes | None:
    """`views` beside each other, or None where the page they stand on left."""
    high = min(sum(_high(view) for view in views) + AIR, HIGHEST)
    opened = browser.open(_page(views), (WIDE, high))
    try:
        sketch_reading.begin(opened)
        sketch_reading.hold(opened)
        ends = opened.ask(_ENDS)
        return opened.picture((0, 0, max(x for x, _ in ends) + AIR, max(y for _, y in ends) + AIR))
    except (PageGone, AskFailed):
        return None


def _high(view: Alone) -> int:
    return round(view.height) + CODE_HIGH + AIR


def _page(views: Sequence[Alone]) -> str:
    figures = "".join(
        f'<figure style="margin:0"><figcaption style="height:{CODE_HIGH}px;font:20px sans-serif">'
        f"{html.escape(view.code)}</figcaption>"
        f'<svg {marks.DRAWING} width="{view.width:g}" height="{view.height:g}">'
        f'<g {marks.PART}="beside" {marks.ELEMENT}="{html.escape(view.element)}" '
        f'transform="translate({-view.left:g} {-view.top:g})">{view.source}</g></svg></figure>'
        for view in views
    )
    return (
        "<!DOCTYPE html>\n<html><head>"
        f'<meta http-equiv="Content-Security-Policy" content="{sketch_page.POLICY}">'
        f"{page_encoding.TAG}<title>A view beside those it followed</title></head>"
        f'<body style="margin:0;padding:{AIR}px 0 0 {AIR}px;background:#fff;display:flex;'
        f'flex-wrap:wrap;gap:{AIR}px;align-items:flex-start">{figures}</body></html>'
    )
