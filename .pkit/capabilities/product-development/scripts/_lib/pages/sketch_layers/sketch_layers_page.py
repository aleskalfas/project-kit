"""The page that shows one sketch with its layers (product-development DEC-018): over the drawing,
which plays in a closed frame, a box at each thing with what it does and, beside its name, how well
that is backed or where the thing comes from; a card behind each box; and under the drawing all that
rests on. Who opens it sees the question, the drawing and its third layer first.

It stands on the base as a page that works, held to its own script and those of the sketch
(`page_base.works`). Without scripts it still shows the drawing and the whole section. Each word is
written by this folder's modules as text: the scripts copy, place and hide, and write none."""

from __future__ import annotations

from html import escape
from pathlib import Path

from _lib.application.sketch_layers.layer_document import Document, Frame, Rests
from _lib.application.sketch_layers.layer_frame import Framed
from _lib.pages.base import page_base
from _lib.pages.base.page_base import FramedScripts
from _lib.pages.base.page_text import text
from _lib.pages.sketch_layers import layer_cards, layer_evidence, layer_signs
from _lib.pages.sketch_layers.layer_evidence import DRAWING, WHOLE

_HERE = Path(__file__).parent
_STYLE = _HERE / "sketch_layers.css"

#: The scripts, in the order they run.
_SCRIPTS = ("1-placing.js", "2-frame.js", "3-boxes.js", "4-card.js", "5-layers.js")

_THIRD = {Rests.EVIDENCE: "Evidence", Rests.ORIGIN: "Origin"}


def of(document: Document, framed: Framed) -> str:
    """The page of `document`, with its drawing as `framed`."""
    body = "\n".join(
        [
            '<main class="sketch-layers-page">',
            _head(document),
            _layers(document.rests),
            _steps(document),
            *map(_caption, document.frames),
            _stage(document, framed),
            '<p class="sketch-layers-gone" role="status" hidden>The drawing no longer answers, so '
            "its boxes are listed here. "
            '<button type="button" class="sketch-layers-press" data-again="">Show it again'
            "</button></p>",
            '<div class="sketch-layers-list" hidden></div>',
            layer_signs.key(document.rests),
            layer_evidence.section(document),
            "</main>",
            '<div class="sketch-layers-card" role="dialog" aria-label="More about it" hidden>'
            "</div>",
            layer_cards.templates(document),
        ]
    )
    return page_base.works(
        text(document.title),
        body,
        "".join((_HERE / each).read_text(encoding="utf-8") for each in _SCRIPTS),
        _STYLE.read_text(encoding="utf-8"),
        FramedScripts(framed.scripts, framed.handlers),
    )


def _head(document: Document) -> str:
    """The sketch's title, with the sign that holds for all of it, and its question."""
    sign = _tapped(WHOLE, layer_signs.of_signal(document.signal))
    asked = document.question.rstrip("?").casefold()
    question = "" if asked in document.title.casefold() else page_base.note(text(document.question))
    return (
        f'<header class="sketch-layers-head"><div class="sketch-layers-line">'
        '<h1 class="sketch-layers-title" dir="auto">'
        f"{text(document.title)}</h1>{sign}</div>{question}</header>"
    )


def _tapped(key: str, sign: str) -> str:
    """The `sign` that opens the card named `key`; empty where there is none."""
    if not sign:
        return ""
    return f'<button type="button" class="sketch-layers-tap" data-to="{key}">{sign}</button>'


def _layers(rests: Rests) -> str:
    names = ("Drawing only", "What it does", _THIRD[rests])
    buttons = "".join(
        f'<button type="button" class="sketch-layers-layer" data-layer="{at}" '
        f'aria-pressed="{"true" if at == 2 else "false"}">{name}</button>'
        for at, name in enumerate(names)
    )
    return f'<div class="sketch-layers-layers" role="group" aria-label="Show">{buttons}</div>'


def _steps(document: Document) -> str:
    if not document.frames:
        return ""
    return (
        '<div class="sketch-layers-steps">'
        '<button type="button" class="sketch-layers-press" data-step="-1" '
        'aria-label="Previous picture">←</button><span class="sketch-layers-at"></span>'
        '<button type="button" class="sketch-layers-press" data-step="1" '
        'aria-label="Next picture">→</button></div>'
    )


def _caption(frame: Frame) -> str:
    sign = _tapped(frame.key, layer_signs.of_signal(frame.signal))
    return (
        f'<div class="sketch-layers-caption" data-in="{frame.number}" hidden>'
        f'<span dir="auto">{text(frame.caption)}</span>{sign}</div>'
    )


def _stage(document: Document, framed: Framed) -> str:
    known = " ".join(each.key for each in document.things)
    return (
        '<div class="sketch-layers-room">'
        f'<div class="sketch-layers-stage" id="{DRAWING}" data-known="{known}" '
        f'style="--sketch-layers-whole:{framed.width:g}/{framed.height:g}">'
        f'<iframe class="sketch-layers-drawn" title="The drawing" sandbox="allow-scripts" '
        f'srcdoc="{escape(framed.page)}"></iframe></div></div>'
    )
