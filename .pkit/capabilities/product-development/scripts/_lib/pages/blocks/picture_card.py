"""The card of a field picture, on each page that tells all that is said of it (DEC-010 points 6 and
10): it tells at a glance what the picture shows and folds away the rest, word for word. Each thing
the agent that looked pointed at has a number beside the picture and on its line, and what a field
place says it was for stands under that (`picture_purposes`). The card's frame, with the picture in
it, is `picture_frame`'s, and its own look is `picture_card.css`.
Whose word a text is stands with it, and a warning stands in the open."""

from __future__ import annotations

import posixpath
from collections.abc import Iterable, Sequence
from html import escape
from urllib.parse import quote

from _lib.pages.base import page_base
from _lib.pages.base.page_text import link, text
from _lib.pages.blocks import picture_frame, picture_numbers, picture_purposes, picture_state
from _lib.real_use.kept_pictures import Kept, Said
from _lib.real_use.places.things_at_places import AtPlace

#: How many of the report's sentences stand open on a card.
_OPEN = 3

_AGENT = "by the agent that looked"

_SMALLER = page_base.note(
    "The full size opens only on the computer its file lies on. This page holds a smaller copy."
)


def of(
    picture: Kept,
    name: str,
    folder: str,
    told: Sequence[str],
    shown: Sequence[AtPlace],
    unnumbered: str,
    *,
    level: int,
    under: str = "",
    smaller: bool = False,
    listed: bool = False,
) -> str:
    """The card of `picture`, headed by its `name` as a heading of the `level`, on a page that
    lies in `folder`; the report's sentences that cite its page are `told`, the used things of field
    places it shows are `shown`, and what is `unnumbered` says why it has no numbers, empty where
    nothing is to be said. The markup `under` its name is the page's own. Where the page holds a
    `smaller` copy, the card says so where it leads to the file, and the picture itself leads
    nowhere, since a page that is sent is opened where no file of the computer's is. Where asked,
    what the details say of several things is `listed`, one to a line."""
    by = "named from what an agent saw" if picture.seen else "named from its page's words"
    named = "named by the agent that looked" if picture.title else by
    states = (
        f'<p class="picture-card-states">{page_base.note(picture.code, "span")}'
        f"{picture_state.of(picture)}{picture_state.awaits(picture)}"
        f"{page_base.note(named, 'span')}</p>"
    )
    source = page_base.note(
        f"From {_words(picture.page)}. {escape(picture.licence.what)}: {_words(picture.licence)}."
    )
    said = (
        f"{_told(told)}{_things(picture, shown)}{_against(picture)}{source}"
        f'<div class="picture-card-details">{_all(picture.said, listed)}</div>'
    )
    way = quote(posixpath.relpath(picture.file.rel, folder)) if picture.file else ""
    alone = page_base.way(way, f"Open {picture.code} alone, in its full size")
    return picture_frame.of(
        picture.code,
        picture,
        name,
        said,
        level=level,
        unnumbered=unnumbered,
        under=f"{states}{_shows(picture)}{under}",
        opens="" if smaller else way,
        beneath=f"{alone}{_SMALLER}" if smaller else alone,
    )


def _shows(picture: Kept) -> str:
    """Which models it shows, with where that came from, in the open under its name."""
    if picture.models is None:
        return ""
    what, words = picture.models.what, picture.models.words
    return (
        '<p class="picture-card-models" dir="auto">'
        f'<b class="picture-card-models-what">{escape(what)}:</b> {escape(words)}</p>'
    )


def _told(told: Sequence[str]) -> str:
    """What the report says, citing the picture's page, the first few sentences open."""
    if not told:
        return ""
    lines = [escape(each) for each in told]
    more = (
        page_base.fold(
            f"{len(lines) - _OPEN} more", page_base.listed(lines[_OPEN:], page_base.DOTS)
        )
        if len(lines) > _OPEN
        else ""
    )
    return _section(
        "What it tells you",
        "from the report, citing this picture's page",
        f"{page_base.listed(lines[:_OPEN], page_base.DOTS)}{more}",
    )


def _things(picture: Kept, shown: Sequence[AtPlace]) -> str:
    """The things in the picture, each with what it was for where a field place says so."""
    lists = picture_numbers.lists(
        picture.code, picture, lambda thing: picture_purposes.of(thing.name, shown)
    )
    return "".join(_section(head, _AGENT, things) for head, things in lists)


def _against(picture: Kept) -> str:
    """Why the agent finds that the picture shows what was looked for so."""
    if picture.against is None:
        return ""
    clearly = picture.against.shown == "clearly"
    head = "How it shows what was looked for" if clearly else "What is missing"
    return _section(head, _AGENT, f'<p dir="auto">{escape(picture.against.why)}</p>')


def _section(head: str, whose: str, body: str) -> str:
    return (
        f'<section class="picture-card-part"><h3 class="picture-card-part-head">{head} '
        f'<span class="picture-card-whose">{whose}</span></h3>{body}</section>'
    )


def _all(said: Iterable[Said], listed: bool) -> str:
    """All that is said of the picture, each after whose word it is, folded away."""
    return page_base.fold(
        "All details",
        page_base.facts(
            page_base.fact(
                escape(each.what),
                page_base.listed(map(escape, each.apart), page_base.DOTS)
                if listed and each.apart
                else _words(each),
            )
            for each in said
        ),
    )


def _words(said: Said) -> str:
    return link(said.address, said.words) if said.address else text(said.words)
