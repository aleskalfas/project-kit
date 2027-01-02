"""The signs of a sketch's layers (product-development DEC-018 points 3 and 7): bars that count
websites, a question mark for what was not checked, an exclamation mark that says to look, and a
circle for how much of a thing comes from something real. Shape alone tells them apart, each says
what it means to whoever cannot see it, and the key explains them. Their look is
`sketch_layers.css`."""

from __future__ import annotations

from collections.abc import Iterable

from _lib.application.sketch_layers.layer_document import Rests
from _lib.application.sketch_layers.layer_origins import Extent, Origin
from _lib.application.sketch_layers.layer_statements import Backed, Signal

_BARS = {Backed.TWO: 2, Backed.ONE: 1, Backed.NONE: 0}
_BACKED_SAID = {
    Backed.TWO: "Two websites or more",
    Backed.ONE: "One website",
    Backed.NONE: "No website",
    Backed.NOT_CHECKED: "Not checked",
}
_EXTENT_SAID = {
    Extent.FULL: "Based on something real",
    Extent.PARTLY: "Partly based on something real",
    Extent.INVENTED: "Invented",
    Extent.NOT_SAID: "Not said yet",
}
_LOOK_SAID = "Look here"


def of_signal(signal: Signal | None) -> str:
    """The sign of `signal`; empty where there is nothing to show."""
    if signal is None or (signal.backed is None and not signal.look):
        return ""
    drawn, said = "", []
    if signal.backed is not None:
        drawn = _bars(signal.backed)
        said.append(_BACKED_SAID[signal.backed])
    if signal.look:
        drawn += '<i class="sketch-layers-look">!</i>'
        said.append(_LOOK_SAID)
    return _sign(drawn, ". ".join(said))


def of_origin(origin: Origin) -> str:
    """The circle of how much of a thing comes from something real."""
    return _of_extent(origin.extent)


def _of_extent(extent: Extent) -> str:
    return _sign(_circle(extent), _EXTENT_SAID[extent])


def extent_said(extent: Extent) -> str:
    return _EXTENT_SAID[extent]


def key(rests: Rests) -> str:
    """What the signs of a page whose third layer shows `rests` mean."""
    if rests is Rests.ORIGIN:
        about = "How much of each thing comes from something real:"
        entries = [
            (_of_extent(extent), words)
            for extent, words in (
                (Extent.FULL, "all of it"),
                (Extent.PARTLY, "part of it"),
                (Extent.INVENTED, "none, it is invented"),
                (Extent.NOT_SAID, "not said yet"),
            )
        ]
    else:
        about = "How many websites say the words in a box. It says nothing of how a thing is drawn."
        entries = _of_words()
    return f'<div class="sketch-layers-key">{_explained(about, entries)}</div>'


def key_of_words() -> str:
    """What the signs beside the words of real things mean, where the key tells of circles."""
    about = "How many websites say what is said here of a real thing:"
    return f"<div>{_explained(about, _of_words())}</div>"


def _of_words() -> list[tuple[str, str]]:
    backed = (
        (Backed.TWO, "two or more"),
        (Backed.ONE, "one"),
        (Backed.NONE, "none"),
        (Backed.NOT_CHECKED, "not checked"),
    )
    return [
        *((of_signal(Signal(each, look=False)), words) for each, words in backed),
        (of_signal(Signal(None, look=True)), "look here, something is less sure"),
    ]


def _explained(about: str, entries: Iterable[tuple[str, str]]) -> str:
    shown = "".join(
        f'<li class="sketch-layers-key-entry">{sign}{words}</li>' for sign, words in entries
    )
    return (
        f'<p class="sketch-layers-quiet">{about}</p><ul class="sketch-layers-key-list">{shown}</ul>'
    )


def _sign(drawn: str, said: str) -> str:
    return f'<span class="sketch-layers-sign" role="img" aria-label="{said}">{drawn}</span>'


def _ask() -> str:
    return '<i class="sketch-layers-ask">?</i>'


def _bars(backed: Backed) -> str:
    if backed is Backed.NOT_CHECKED:
        return _ask()
    bars = "".join(
        f'<rect class="sketch-layers-{"on" if at < _BARS[backed] else "off"}" '
        f'x="{1.25 + at * 9}" y="{10 - at * 8}" width="6" height="{8.5 + at * 8}" rx="1"/>'
        for at in range(2)
    )
    return f'<svg class="sketch-layers-bars" viewBox="0 0 18 20" aria-hidden="true">{bars}</svg>'


def _circle(extent: Extent) -> str:
    if extent is Extent.NOT_SAID:
        return _ask()
    look = "on" if extent is Extent.FULL else "off"
    half = (
        '<path class="sketch-layers-on" d="M10 2.5A7.5 7.5 0 0 0 10 17.5Z"/>'
        if extent is Extent.PARTLY
        else ""
    )
    return (
        '<svg class="sketch-layers-bars" viewBox="0 0 20 20" aria-hidden="true">'
        f'<circle class="sketch-layers-{look}" cx="10" cy="10" r="7.5"/>{half}</svg>'
    )
