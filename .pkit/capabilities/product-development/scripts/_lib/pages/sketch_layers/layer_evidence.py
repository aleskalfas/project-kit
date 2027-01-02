"""The section under a sketch's drawing that holds all its layers rest on (product-development
DEC-018 points 5 and 7): what the review of the whole knew and did not; each sentence judged, by the
frame or the thing it is of, with the passages it rests on, what was quoted marked in them; what the
sketcher made up; and what was found in the finished pictures. It stands in the page before any
script runs. Every word on it is written as text, and only an address of the web can be tapped."""

from __future__ import annotations

from collections.abc import Iterable
from html import escape
from urllib.parse import urlsplit

from _lib.application.sketch_layers.layer_acts import Acts, Neighbour
from _lib.application.sketch_layers.layer_document import (
    Document,
    Frame,
    Rests,
    SeenInPictures,
    Thing,
)
from _lib.application.sketch_layers.layer_origins import Extent, LeftOut, RealThing
from _lib.application.sketch_layers.layer_since import Gone, Went
from _lib.application.sketch_layers.layer_statements import Signal, Statement
from _lib.pages.base import page_base
from _lib.pages.base.page_text import line, text
from _lib.pages.blocks import passage_markup
from _lib.pages.sketch_layers import layer_signs
from _lib.research.facts import fact_sites
from _lib.research.facts.fact_quoted import Quoted

#: Where the drawing stands, and what the address of each part of the section begins with.
DRAWING = "sketch-layers-drawing"
_ANCHOR = "sketch-layers-e-"

#: What the page calls the sketch as a whole.
WHOLE = "sketch"

_NOT_SAID = "Nobody has said yet where it comes from."
#: What became of a thing in the product, and the same where nothing tells that it was later.
_GONE = {
    Gone(Went.RETIRED, True): "It was retired from the product since the sketch was drawn.",
    Gone(Went.RETIRED, False): "It is retired from the product.",
    Gone(Went.MOVED, True): "It was moved to another place in the product since the sketch was "
    "drawn.",
}
_REWORDED = "This caption is in other words than those asked for, so nobody checked it."
_NOT_AS_KEPT = (
    "Only the quote stands here: the passage, as research keeps it now, does not hold these words."
)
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
            _group(
                each.key,
                f"Picture {each.number}: {text(each.caption)}",
                each.said,
                each.signal,
                reworded(each),
            )
            for each in document.frames
            if each.signal is not None
        ),
        *map(_of_thing, document.things),
        *([_all_left_out(document.left_out)] if document.left_out else []),
        *([_of_pictures(document.pictures)] if document.pictures else []),
    ]
    opens = page_base.listed([line(each) for each in document.opens], page_base.DOTS)
    real = (each for thing in document.things if thing.origin for each in thing.origin.after)
    key = layer_signs.key_of_words() if any(each.said for each in real) else ""
    return (
        f'<section class="sketch-layers-evidence" id="{anchor("all")}"><h2>{title}</h2>'
        f"{opens}{key}{''.join(groups)}</section>"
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
        layer_signs.of_origin(thing.origin)
        if thing.origin is not None
        else layer_signs.of_signal(thing.overall)
    )
    more = "".join(
        [
            _words(thing),
            whose(thing),
            origin(thing, quotes=True),
            _acts(thing.acts),
            *said,
            gone(thing),
            research(thing),
            made_up(thing),
        ]
    )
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


def whose(thing: Thing) -> str:
    """Whose words `thing` has, where it takes them over from an element it is a kind of."""
    if not thing.whose:
        return ""
    return _quiet(f"In the words of the {thing.whose}, which it is a kind of.")


def gone(thing: Thing) -> str:
    """That `thing` was retired, or moved in the product."""
    return _quiet(_GONE[thing.gone]) if thing.gone in _GONE else ""


def reworded(frame: Frame) -> str:
    """That nobody checked the caption of `frame` as drawn, before the words that were."""
    if not frame.reworded:
        return ""
    return _quiet(f"{_REWORDED}{' What was asked for:' if frame.said else ''}")


def research(thing: Thing) -> str:
    """What the research model says of the real `thing` otherwise since the sketch was drawn, and
    each line of it that the person left out."""
    ends = "" if thing.since.endswith(".”") else "."
    since = f"What research says of it changed since the sketch was drawn: {thing.since}{ends}"
    return "".join(
        [
            _quiet(since) if thing.since else "",
            *(_quiet(f"Left out by you: {each}") for each in thing.dropped),
        ]
    )


def origin(thing: Thing, *, quotes: bool) -> str:
    """Where `thing` comes from: of one of the product, how much of it from real things, which ones,
    what is new and what was left out; of an idea beside what is real, that it is one. Empty for a
    real one, which its sentences tell of. With `quotes` it is told whole, and without, as a card
    tells it: what is said of the pieces of a real thing stands in the section alone."""
    if thing.is_an_idea:
        return _quiet(_AN_IDEA)
    of = thing.origin
    if of is None:
        return ""
    unsaid = of.extent is Extent.NOT_SAID
    whose = f" As the {of.whose}, which it is a kind of." if of.whose else ""
    told = _NOT_SAID if unsaid else ""
    changed = "That changed since the sketch was drawn." if of.changed else ""
    opens = " ".join(
        each for each in (f"{layer_signs.extent_said(of.extent)}.", told, changed) if each
    )
    return "".join(
        [
            _quiet(f"{opens}{whose}"),
            *(_after(each, quotes=quotes) for each in of.after),
            _said(f"New or different: {of.new}") if of.new else "",
            _left_out(of.left_out),
        ]
    )


def _after(real: RealThing, *, quotes: bool) -> str:
    """The real thing `real`, what is taken from it, and what research says of it."""
    level = f", {real.level}" if real.level else ""
    shown = [each for each in real.said if quotes or not each.of_a_piece]
    return "".join(
        [
            f'<p class="sketch-layers-strong" dir="auto">After a real thing: {text(real.name)}'
            f"{text(level)}</p>",
            _said(f"What it takes: {real.take}") if real.take else "",
            _quiet("That real thing was set aside since.") if real.set_aside else "",
            _quiet(real.changed) if real.changed else "",
            *(statement(each.statement, quotes=quotes, at=f"{each.at}: ") for each in shown),
        ]
    )


def _left_out(found: Iterable[LeftOut]) -> str:
    """Each real thing of `found`, left out on purpose, with why where that is known."""
    entries = [
        text(f"{each.name}: {each.because}" if each.because else f"{each.name}, no reason given")
        for each in found
    ]
    if not entries:
        return ""
    return f"{_said('Left out on purpose:')}{page_base.listed(entries, page_base.DOTS)}"


def _acts(acts: Acts) -> str:
    """What a thing acts on, and what acts on it, in words."""
    rows = (("It acts on", acts.on), ("What acts on it", acts.by))
    return "".join(
        f'<p class="sketch-layers-said" dir="auto">{head}: {", ".join(map(acting, each))}</p>'
        for head, each in rows
        if each
    )


def acting(each: Neighbour) -> str:
    """The element `each` at the other end, and how the one that acts does."""
    return text(f"{each.name} ({each.how})" if each.how else each.name)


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
    held = "".join(map(_passage, said.quotes)) if quotes else ""
    back = (
        _quiet("A passage that addresses an AI, or a reason that rests on one, is held back here.")
        if said.held_back
        else ""
    )
    sign = layer_signs.of_signal(Signal(said.backed, said.doubtful))
    return (
        f'<div class="sketch-layers-statement"><div class="sketch-layers-statement-sign">{sign}'
        f'</div><div class="sketch-layers-statement-held"><p class="sketch-layers-strong" '
        f'dir="auto">{text(f"{at}{said.words}")}</p><p class="sketch-layers-said" dir="auto">'
        f"{text(said.found)}.{reason}</p>{despite}{back}{held}</div></div>"
    )


def _passage(passage: Quoted) -> str:
    """The `passage`: its page's title, its site to tap, the model it is of, and its words."""
    title = (
        f'<p class="sketch-layers-said" dir="auto">{text(passage.title)}</p>'
        if passage.title
        else ""
    )
    return (
        f'<div class="sketch-layers-passage"><div class="sketch-layers-of">{title}'
        f"{_address(passage.source)}{_quiet(f'Of {passage.model}') if passage.model else ''}</div>"
        f"{passage_markup.of(passage.pieces)}{'' if passage.as_kept else _quiet(_NOT_AS_KEPT)}"
        "</div>"
    )


def _address(address: str) -> str:
    """The site of `address`, to tap where that is one of the web, and `address` as words where it
    is not."""
    try:
        parts = urlsplit(address)
        leads = parts.scheme in ("https", "http") and bool(parts.hostname)
    except ValueError:
        leads = False
    if not leads:
        return _quiet(address) if address else ""
    return (
        f'<a class="sketch-layers-way sketch-layers-site" href="{escape(address)}" '
        f'target="_blank" rel="noopener noreferrer">{text(fact_sites.site_of(address))}</a>'
    )


def _of_pictures(found: Iterable[SeenInPictures]) -> str:
    """What was found in the finished pictures, by what they are of."""
    entries = []
    for each in found:
        why = f" The reviewer says: {text(each.why)}" if each.why else ""
        entries.append(
            '<div class="sketch-layers-picture-fault"><p class="sketch-layers-strong" dir="auto">'
            f'{line(each.where)}: {text(each.words)}</p><p class="sketch-layers-said" dir="auto">'
            f"{line(each.found)}.{why}</p>{''.join(map(_passage, each.quotes))}</div>"
        )
    return page_base.box(
        '<div class="sketch-layers-group"><h3 class="sketch-layers-group-name">'
        f"What was found in the drawing itself</h3>{''.join(entries)}</div>",
        "section",
        anchor("pictures"),
    )


def _all_left_out(found: Iterable[LeftOut]) -> str:
    """What the product leaves out on purpose of all its real things."""
    return page_base.box(
        '<div class="sketch-layers-group"><h3 class="sketch-layers-group-name">'
        f"What the product leaves out</h3>{_left_out(found)}</div>",
        "section",
        anchor("left-out"),
    )


def _said(words: str) -> str:
    return f'<p class="sketch-layers-said" dir="auto">{text(words)}</p>'


def _quiet(words: str) -> str:
    return f'<p class="sketch-layers-quiet" dir="auto">{text(words)}</p>'
