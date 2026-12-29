"""The frame of a field picture's card, on each page that shows the picture large (DEC-010 point 6;
DEC-012 point 6): its title, the picture with the numbers of its things (`picture_numbers`), or why
it has none (`picture_unnumbered`) or is not shown, any warning, and what the page says of it. Its
look is `picture_frame.css`."""

from __future__ import annotations

from _lib.pages.base import page_base
from _lib.pages.base.page_text import line, text
from _lib.pages.blocks import picture_numbers
from _lib.real_use.kept_pictures import Kept


def of(
    anchor: str,
    picture: Kept | None,
    title: str,
    said: str,
    *,
    level: int,
    unnumbered: str,
    under: str = "",
    opens: str = "",
    beneath: str = "",
) -> str:
    """The card of `picture`, None where no record holds it, which `anchor` names on the page: its
    `title` as a heading of the `level`, with the markup `under` that, and all that is `said` of it.
    Without numbers the picture leads to the address it `opens`, where that is given. What is
    `unnumbered` says why it has none, empty where nothing is to be said. That and what stands
    `beneath` the picture are left out with one that is not shown."""
    waits = (
        f'<div class="picture-frame-waits">{page_base.notice(line(picture.waits), page_base.WARN)}'
        "</div>"
        if picture is not None and picture.waits
        else ""
    )
    return page_base.box(
        '<div class="picture-frame"><header class="picture-frame-head">'
        f'<h{level} class="picture-frame-title" dir="auto">{text(title)}</h{level}>'
        f"{under}{waits}</header>\n{_figure(anchor, picture, opens, _why(unnumbered) + beneath)}\n"
        f'<div class="picture-frame-said">{said}</div></div>',
        tag="article",
        anchor=anchor,
    )


def why_not_shown(picture: Kept | None) -> str:
    """Why there is no picture to show."""
    return "no record holds it" if picture is None else picture.missing or ""


def _why(unnumbered: str) -> str:
    if not unnumbered:
        return ""
    return f'<div class="picture-frame-unnumbered">{page_base.note(text(unnumbered))}</div>'


def _figure(anchor: str, picture: Kept | None, opens: str, beneath: str) -> str:
    """The picture with what stands beneath it. One with numbers stays in view beside a long
    list."""
    look = "picture-frame-picture"
    if picture is None or picture.file is None:
        why = text(why_not_shown(picture))
        return f'<figure class="{look}"><p class="picture-frame-gone">Not shown: {why}</p></figure>'
    if picture_numbers.any_of(picture.things):
        look += " picture-frame-stays"
    framed = picture_numbers.framed(anchor, picture, picture.file, opens)
    under = f'<div class="picture-frame-beneath">{beneath}</div>' if beneath else ""
    return f'<figure class="{look}">{framed}{under}</figure>'
