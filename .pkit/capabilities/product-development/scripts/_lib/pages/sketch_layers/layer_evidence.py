"""The section under a sketch's drawing that holds all its layers rest on (product-development
DEC-018 points 5 and 7): what the review of the whole knew and did not; each sentence judged, by the
frame or the thing it is of, with its quotes; what the sketcher made up; and what was found in the
finished pictures. It stands in the page before any script runs. Every word on it is written as
text, and only an address of the web can be tapped."""

from __future__ import annotations

from collections.abc import Iterable
from html import escape
from urllib.parse import urlsplit

from _lib.application.sketch_layers.layer_document import Document, Rests, SeenInPictures, Thing
from _lib.application.sketch_layers.layer_statements import Signal, Statement
from _lib.pages.base import page_base
from _lib.pages.base.page_text import line, text
from _lib.pages.sketch_layers import layer_signs
from _lib.research.facts import fact_sites
from _lib.research.facts.fact_findings import Quote

#: Where the drawing stands, and what the address of each part of the section begins with.
DRAWING = "sketch-layers-drawing"
_ANCHOR = "sketch-layers-e-"

#: What the page calls the sketch as a whole.
WHOLE = "sketch"

_NOT_SAID = "Nobody has said yet where it comes from."
_AN_IDEA = "It is an idea, and nothing real, so there is nothing to check."


def anchor(key: str) -> str:
    """The address of what the section holds of the frame or the thing named `key`."""
    return f"{_ANCHOR}{key}"


def section(document: Document) -> str:
    """The whole section of `document`."""
    evidence = document.rests is Rests.EVIDENCE
    title = "The evidence" if evidence else "Where each thing comes from"
    groups = [
        *([_group(WHOLE, "The sketch as a whole", document.said)] if document.said else []),
        *(
            _group(each.key, f"Picture {each.number}: {text(each.caption)}", each.said, each.signal)
            for each in document.frames
            if each.said
        ),
        *map(_of_thing, document.things),
        *([_of_pictures(document.pictures)] if document.pictures else []),
    ]
    opens = page_base.listed([line(each) for each in document.opens], page_base.DOTS)
    return (
        f'<section class="sketch-layers-evidence" id="{anchor("all")}"><h2>{title}</h2>'
        f"{opens}{''.join(groups)}</section>"
    )


def _group(
    key: str, title: str, said: Iterable[Statement], signal: Signal | None = None, more: str = ""
) -> str:
    held = "".join(statement(each, quotes=True) for each in said)
    back = (
        f'<a class="sketch-layers-way" href="#{DRAWING}" data-back="{key}">Back to the drawing</a>'
    )
    return page_base.box(
        f'<div class="sketch-layers-group"><h3 class="sketch-layers-group-name">{title} '
        f"{layer_signs.of_signal(signal)}</h3>{more}{held}{back}</div>",
        "section",
        anchor(key),
    )


def _of_thing(thing: Thing) -> str:
    said = [
        statement(each, quotes=True, at=f"In picture {frame}: " if frame is not None else "")
        for frame, each in thing.said
    ]
    sign = (
        layer_signs.of_extent(thing.origin)
        if thing.origin is not None
        else layer_signs.of_signal(thing.signal(None))
    )
    more = "".join([_words(thing), origin(thing), *said, made_up(thing)])
    back = (
        f'<a class="sketch-layers-way" href="#{DRAWING}" data-back="{thing.key}">'
        "Back to the drawing</a>"
    )
    return page_base.box(
        f'<div class="sketch-layers-group"><h3 class="sketch-layers-group-name">'
        f"{text(thing.name)} {sign}</h3>{more}{back}</div>",
        "section",
        anchor(thing.key),
    )


def _words(thing: Thing) -> str:
    """What the thing is for, where no sentence judged says it."""
    if thing.said or not thing.purpose:
        return ""
    return f'<p class="sketch-layers-said" dir="auto">{text(thing.purpose)}</p>'


def origin(thing: Thing) -> str:
    """What is known of where `thing` comes from: of one of the product, or an idea beside what is
    real. Empty for a real one, which its sentences tell of."""
    if thing.is_an_idea:
        return _quiet(_AN_IDEA)
    if thing.origin is not None:
        return _quiet(f"{layer_signs.extent_said(thing.origin)}. {_NOT_SAID}")
    return ""


def made_up(thing: Thing) -> str:
    """What the sketcher made up of `thing`."""
    if not thing.made_up:
        return ""
    return (
        '<div class="sketch-layers-made-up"><p class="sketch-layers-said">The sketcher made up:</p>'
        f"{page_base.listed(map(line, thing.made_up), page_base.DOTS)}</div>"
    )


def statement(said: Statement, *, quotes: bool, at: str = "") -> str:
    """The sentence `said`, after where it was told, `at`: its sign, what was found, whose reason
    that is, why the person went on, and, where asked, the `quotes` it rests on."""
    reason = f" The reviewer says: {text(said.reason)}" if said.reason else ""
    despite = (
        f'<p class="sketch-layers-said">Why it was drawn all the same: {text(said.despite)}</p>'
        if said.despite
        else ""
    )
    held = "".join(map(_quote, said.quotes)) if quotes else ""
    back = (
        _quiet("A passage that addresses an AI, or a reason that rests on one, is held back here.")
        if said.held_back
        else ""
    )
    sign = layer_signs.of_signal(Signal(said.backed, said.doubtful))
    return (
        f'<div class="sketch-layers-statement"><div class="sketch-layers-statement-sign">{sign}'
        f'</div><div class="sketch-layers-statement-held"><p class="sketch-layers-strong" '
        f'dir="auto">{text(at)}{text(said.words)}</p><p class="sketch-layers-said" dir="auto">'
        f"{text(said.found)}.{reason}</p>{despite}{back}{held}</div></div>"
    )


def _quote(quote: Quote) -> str:
    site = fact_sites.site_of(quote.source) if fact_sites.is_website(quote.source) else ""
    whose = ", ".join(each for each in (site, quote.model and f"of {quote.model}") if each)
    return (
        f'<blockquote class="sketch-layers-quote" dir="auto">“{text(quote.quote)}”'
        f'<span class="sketch-layers-quiet">{text(whose)}</span>{_address(quote.source)}'
        "</blockquote>"
    )


def _address(address: str) -> str:
    """`address`, to tap where it is one of the web, and as words where it is not."""
    try:
        parts = urlsplit(address)
        leads = parts.scheme in ("https", "http") and bool(parts.hostname)
    except ValueError:
        leads = False
    if not leads:
        return f'<span class="sketch-layers-quiet">{text(address)}</span>'
    return (
        f'<a class="sketch-layers-way" href="{escape(address)}" target="_blank" '
        f'rel="noopener noreferrer">{text(address)}</a>'
    )


def _of_pictures(found: Iterable[SeenInPictures]) -> str:
    """What was found in the finished pictures, by what they are of."""
    entries = []
    for each in found:
        why = f" The reviewer says: {text(each.why)}" if each.why else ""
        entries.append(
            '<div class="sketch-layers-picture-fault"><p class="sketch-layers-strong" dir="auto">'
            f'{line(each.where)}: {text(each.words)}</p><p class="sketch-layers-said" dir="auto">'
            f"{line(each.found)}.{why}</p>{''.join(map(_quote, each.quotes))}</div>"
        )
    return page_base.box(
        '<div class="sketch-layers-group"><h3 class="sketch-layers-group-name">'
        f"What was found in the drawing itself</h3>{''.join(entries)}</div>",
        "section",
        anchor("pictures"),
    )


def _quiet(words: str) -> str:
    return f'<p class="sketch-layers-quiet" dir="auto">{text(words)}</p>'
