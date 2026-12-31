"""A field picture small, as it stands among many on each page that shows it large too (DEC-010
points 6 and 10): the picture, its name, how it shows what was looked for, its warning, and its
code. All of it answers a finger as one, and leads to the picture large. Its look is
`picture_tile.css`."""

from __future__ import annotations

from html import escape

from _lib.common.plain_text import capital
from _lib.pages.base import page_base
from _lib.pages.base.page_text import picture_address
from _lib.pages.blocks import picture_state
from _lib.real_use import kept_pictures
from _lib.real_use.kept_pictures import Kept


def leading(picture: Kept, name: str) -> str:
    """The picture small, by its `name`, leading to the card its code names, with the models it
    shows, where its product has any."""
    about = _about(picture, name, _models(picture))
    return f'<a class="picture-tile" href="#{picture.code}">{about}</a>'


def opening(picture: Kept, name: str, choice: str) -> str:
    """The picture small, by its `name`, which makes the `choice` that opens it: the id of a field
    of the page that a tap here ticks, so that it needs no script."""
    return f'<label class="picture-tile" for="{choice}">{_about(picture, name)}</label>'


def _about(picture: Kept, name: str, models: str = "") -> str:
    shown = (
        '<img class="picture-tile-image" alt="" '
        f'src="{picture_address(picture.kind, picture.file.image)}">'
        if picture.file
        else '<span class="picture-tile-image picture-tile-gone">Not shown</span>'
    )
    warned = (
        page_base.warning("Words in it address whoever looks", "span")
        if picture.waits and picture.shown != kept_pictures.UNSEEN
        else ""
    )
    return (
        f'{shown}<span class="picture-tile-about">'
        f'<b class="picture-tile-name" dir="auto">{escape(name)}</b>'
        f"{picture_state.of(picture)}{warned}{picture_state.awaits(picture)}{models}"
        f"{page_base.note(picture.code, 'span')}</span>"
    )


def _models(picture: Kept) -> str:
    """The models it shows by their names alone, or that they are not said, or nobody was asked,
    where its product has any."""
    if picture.of is None:
        return ""
    if picture.of.missing:
        asked = "" if picture.of.asked else "which model: "
        return page_base.note(escape(capital(asked + picture.of.missing)), "span")
    words = escape(capital("; ".join(picture.of.names)))
    return f'<span class="picture-tile-models" dir="auto">{words}</span>'
