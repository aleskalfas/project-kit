"""One picture on the page of a report's pictures (DEC-010 point 6): small on top, leading to its
card; and its card, which tells at a glance what the picture shows and folds away all that is said
of it, word for word. Each thing the agent that looked pointed at has a number beside the picture
and on its line, and what a field place says it was for stands under that (`picture_purposes`).
The card's frame, with the picture in it, is `picture_frame`'s.
Whose word a text is stands with it, and a warning stands in the open on both."""

from __future__ import annotations

import posixpath
from collections.abc import Iterable, Sequence
from html import escape
from urllib.parse import quote

from _lib.common.plain_text import capital
from _lib.pages.base import page_base
from _lib.pages.base.page_text import link, picture_address, text
from _lib.pages.blocks import picture_frame, picture_numbers
from _lib.pages.pictures import picture_purposes
from _lib.real_use import kept_pictures
from _lib.real_use.kept_pictures import Kept, Said
from _lib.real_use.places.things_at_places import AtPlace
from _lib.research import sentences


def _state(words: str, look: str) -> str:
    """The `words` in the page's own `look` for them."""
    return f'<span class="pictures-state pictures-state-{look}">{words}</span>'


#: How a picture is said to show what was looked for, or that nobody looked.
_STATES = {
    "clearly": _state("Shows it clearly", "full"),
    "in-part": _state("Shows part of it", "part"),
    kept_pictures.UNSEEN: page_base.warning("Nobody looked at it", "span"),
    "not": page_base.note("Does not show it", "span"),
    kept_pictures.REMOVED: page_base.note("Removed", "span"),
}

#: That what is told of a picture is by a new description, which waits.
_AWAITS = _state("New description, waiting for your yes", "new")

#: The most characters of the name cut for a picture without a title.
_NAMED = 60

#: How many of the report's sentences stand open on a card.
_OPEN = 3

_AGENT = "by the agent that looked"


def small(picture: Kept) -> str:
    """The picture small, leading to its card, with its name, its warning and its code."""
    shown = (
        '<img class="pictures-tile-image" alt="" '
        f'src="{picture_address(picture.kind, picture.file.image)}">'
        if picture.file
        else '<span class="pictures-tile-image pictures-tile-gone">Not shown</span>'
    )
    warned = (
        page_base.warning("Words in it address whoever looks", "span")
        if picture.waits and picture.shown != kept_pictures.UNSEEN
        else ""
    )
    return (
        f'<li><a class="pictures-tile" href="#{picture.code}">{shown}'
        '<span class="pictures-tile-about">'
        f'<b class="pictures-tile-name" dir="auto">{escape(_name(picture))}</b>'
        f"{_STATES[picture.shown]}{warned}{_awaits(picture)}{_which(picture)}"
        f"{page_base.note(picture.code, 'span')}</span></a></li>"
    )


def card(
    picture: Kept, folder: str, told: Sequence[str], shown: Sequence[AtPlace], unnumbered: str
) -> str:
    """The card of `picture` on a page that lies in `folder`; the report's sentences that cite its
    page are `told`, the used things of field places it shows are `shown`, and what is `unnumbered`
    says why it has no numbers, empty where nothing is to be said."""
    by = "named from what an agent saw" if picture.seen else "named from its page's words"
    named = "named by the agent that looked" if picture.title else by
    under = (
        f'<p class="pictures-states">{page_base.note(picture.code, "span")}'
        f"{_STATES[picture.shown]}{_awaits(picture)}{page_base.note(named, 'span')}</p>"
        f"{_shows(picture)}"
    )
    source = page_base.note(
        f"From {_words(picture.page)}. {escape(picture.licence.what)}: {_words(picture.licence)}."
    )
    said = (
        f"{_told(told)}{_things(picture, shown)}{_against(picture)}{source}"
        f'<div class="pictures-details">{_all(picture.said)}</div>'
    )
    way = quote(posixpath.relpath(picture.file.rel, folder)) if picture.file else ""
    return picture_frame.of(
        picture.code,
        picture,
        _name(picture),
        said,
        level=2,
        unnumbered=unnumbered,
        under=under,
        opens=way,
        beneath=page_base.way(way, f"Open {picture.code} alone, in its full size"),
    )


def _name(picture: Kept) -> str:
    """The title the agent that looked gave the picture or, where it gave none, a name that no
    record holds: the start of what it saw or, where nobody looked, of its page's words, cut at a
    word."""
    if picture.title:
        return picture.title
    said = picture.seen[0] if picture.seen else picture.caption
    words = next(iter(sentences.split(said.words)), picture.code)
    if len(words) <= _NAMED:
        return words.rstrip(".")
    cut = words[: _NAMED + 1].rpartition(" ")[0] or words[:_NAMED]
    return cut.rstrip(" ,;:.") + "\u2026"


def _which(picture: Kept) -> str:
    """The models it shows by their names alone, or that they are not said, or nobody was asked,
    where its product has any."""
    if picture.of is None:
        return ""
    if picture.of.missing:
        asked = "" if picture.of.asked else "which model: "
        return page_base.note(escape(capital(asked + picture.of.missing)), "span")
    words = escape(capital("; ".join(picture.of.names)))
    return f'<span class="pictures-tile-models" dir="auto">{words}</span>'


def _shows(picture: Kept) -> str:
    """Which models it shows, with where that came from, in the open under its name."""
    if picture.models is None:
        return ""
    what, words = picture.models.what, picture.models.words
    return (
        '<p class="pictures-models" dir="auto">'
        f'<b class="pictures-models-what">{escape(what)}:</b> {escape(words)}</p>'
    )


def _awaits(picture: Kept) -> str:
    return _AWAITS if picture.awaits_yes else ""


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
        f'<section><h3 class="pictures-part-head">{head} '
        f'<span class="pictures-whose">{whose}</span></h3>{body}</section>'
    )


def _all(said: Iterable[Said]) -> str:
    """All that is said of the picture, each after whose word it is, folded away."""
    return page_base.fold(
        "All details",
        page_base.facts(page_base.fact(escape(each.what), _words(each)) for each in said),
    )


def _words(said: Said) -> str:
    return link(said.address, said.words) if said.address else text(said.words)
