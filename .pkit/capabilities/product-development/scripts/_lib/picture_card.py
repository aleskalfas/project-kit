"""One picture on the page of a report's pictures (DEC-010 point 6): small on top, leading to its
card; and its card, which tells at a glance what the picture shows and folds away all that is said
of it, word for word. Each thing the agent that looked pointed at has a number beside the picture
and on its line, and what a field place says it was for stands under that (`picture_purposes`).
Whose word a text is stands with it, and a warning stands in the open on both."""

from __future__ import annotations

import posixpath
from collections.abc import Iterable, Sequence
from html import escape
from urllib.parse import quote

from _lib import (
    kept_pictures,
    picture_numbers,
    picture_purposes,
    picture_thing_lines,
    sentences,
)
from _lib.kept_pictures import Kept, Said
from _lib.page_text import link, picture_address, text
from _lib.plain_text import capital
from _lib.things_at_places import AtPlace

#: How a picture is said to show what was looked for, and the name its look has in the style.
_STATES = {
    "clearly": ("Shows it clearly", "full"),
    "in-part": ("Shows part of it", "part"),
    kept_pictures.UNSEEN: ("Nobody looked at it", "warn"),
    "not": ("Does not show it", "none"),
    kept_pictures.REMOVED: ("Removed", "none"),
}

#: The most characters of a picture's short name.
_NAMED = 60

#: How many of the report's sentences stand open on a card.
_OPEN = 3

_AGENT = "by the agent that looked"

#: That what is told of a picture is by a new description, which waits.
_AWAITS = '<span class="state new">New description, waiting for your yes</span>'


def small(picture: Kept) -> str:
    """The picture small, leading to its card, with its name, its warning and its code."""
    shown = (
        f'<img alt="" src="{picture_address(picture.kind, picture.file.image)}">'
        if picture.file
        else '<span class="gone">Not shown</span>'
    )
    warned = (
        '<span class="state warn">Words in it address whoever looks</span>'
        if picture.waits and picture.shown != kept_pictures.UNSEEN
        else ""
    )
    return (
        f'<li><a href="#{picture.code}">{shown}<span class="about">'
        f'<b dir="auto">{escape(_name(picture))}</b>{_state(picture)}{warned}'
        f"{_awaits(picture)}{_which(picture)}"
        f'<span class="code">{picture.code}</span></span></a></li>'
    )


def card(picture: Kept, folder: str, told: Sequence[str], shown: Sequence[AtPlace]) -> str:
    """The card of `picture` on a page that lies in `folder`; the report's sentences that cite its
    page are `told`, and the used things of field places it shows are `shown`."""
    by = "named from what an agent saw" if picture.seen else "named from its page's words"
    named = "named by the agent that looked" if picture.title else by
    waits = (
        f'<p class="waits" dir="auto">{escape(capital(picture.waits))}</p>' if picture.waits else ""
    )
    return (
        f'<article class="picture" id="{picture.code}">\n'
        f'<header><h2 dir="auto">{escape(_name(picture))}</h2>'
        f'<p><span class="code">{picture.code}</span>{_state(picture)}'
        f'{_awaits(picture)}<span class="soft">{named}</span></p>'
        f"{_shows(picture)}{waits}</header>\n"
        f'{_large(picture, folder)}\n<div class="said">'
        f"{_told(told)}{_things(picture, shown)}{_against(picture)}"
        f'<p class="soft" dir="auto">From {_words(picture.page)}. '
        f"{escape(picture.licence.what)}: {_words(picture.licence)}.</p>"
        f"{_all(picture.said)}</div>\n</article>"
    )


def _name(picture: Kept) -> str:
    """The title the agent that looked gave the picture or, where it gave none, a short name that no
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


def _state(picture: Kept) -> str:
    """How it shows what was looked for, or that nobody looked."""
    words, look = _STATES[picture.shown]
    return f'<span class="state {look}">{words}</span>'


def _which(picture: Kept) -> str:
    """The models it shows by their names alone, or that they are not said, or nobody was asked,
    where its product has any."""
    if picture.of is None:
        return ""
    asked = "which model: " if not picture.of.asked else ""
    words = picture.of.missing or "; ".join(picture.of.names)
    look = " none" if picture.of.missing else ""
    return f'<span class="which{look}" dir="auto">{escape(capital(asked + words))}</span>'


def _shows(picture: Kept) -> str:
    """Which models it shows, with where that came from, in the open under its name."""
    if picture.models is None:
        return ""
    what, words = picture.models.what, picture.models.words
    return f'<p class="which" dir="auto"><b>{escape(what)}:</b> {escape(words)}</p>'


def _awaits(picture: Kept) -> str:
    return _AWAITS if picture.awaits_yes else ""


def _large(picture: Kept, folder: str) -> str:
    """The picture itself with a link to its file from `folder`, or why it is not shown. One with
    numbers leads nowhere itself, so that a finger beside a number opens no file."""
    if picture.file is None:
        return f'<figure><p class="gone">Not shown: {escape(picture.missing or "")}</p></figure>'
    way = escape(quote(posixpath.relpath(picture.file.rel, folder)))
    in_its_place = escape(picture.seen[0].words if picture.seen else picture.waits or "")
    data = picture_address(picture.kind, picture.file.image)
    image = f'<img alt="{in_its_place}" src="{data}">'
    numbered = picture_numbers.any_of(picture.things)
    shown = image if numbered else f'<a href="{way}">{image}</a>'
    look = ' class="numbered"' if numbered else ""
    framed = picture_numbers.framed(picture.code, picture.file, picture.things, shown)
    return (
        f"<figure{look}>{framed}"
        f'<p><a href="{way}">Open {picture.code} alone, in its full size</a></p></figure>'
    )


def _told(told: Sequence[str]) -> str:
    """What the report says, citing the picture's page, the first few sentences open."""
    if not told:
        return ""
    lines = [f'<li dir="auto">{escape(each)}</li>' for each in told]
    more = (
        f"<details><summary>{len(lines) - _OPEN} more</summary>"
        f'<ul class="told">{"".join(lines[_OPEN:])}</ul></details>'
        if len(lines) > _OPEN
        else ""
    )
    return _section(
        "What it tells you",
        "from the report, citing this picture's page",
        f'<ul class="told">{"".join(lines[:_OPEN])}</ul>{more}',
    )


def _things(picture: Kept, shown: Sequence[AtPlace]) -> str:
    """The things in the picture, each with what it was for where a field place says so."""
    lists = picture_thing_lines.of(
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
    return f'<section><h3>{head} <span class="whose">{whose}</span></h3>{body}</section>'


def _all(said: Iterable[Said]) -> str:
    """All that is said of the picture, each after whose word it is, folded away."""
    lines = "".join(
        f'<div><dt>{escape(each.what)}</dt><dd dir="auto">{_words(each)}</dd></div>'
        for each in said
    )
    return f"<details><summary>All details</summary><dl>{lines}</dl></details>"


def _words(said: Said) -> str:
    return link(said.address, said.words) if said.address else text(said.words)
