"""The boxes and cards of a sketch's layers (product-development DEC-018 points 2, 4 and 5), each
written whole into the page, unseen, as a template its scripts copy. So every word of a request, a
review or a sketcher is written once, here, as text, and no script writes one. Each box and card
says of which thing it is and, in a storyboard, in which frame."""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from html import escape

from _lib.application.sketch_layers.layer_acts import Acts, Neighbour
from _lib.application.sketch_layers.layer_document import Document, Frame, Rests, Thing
from _lib.application.sketch_layers.layer_since import Went
from _lib.application.sketch_layers.layer_statements import Statement, least_sure_first
from _lib.common import ids
from _lib.pages.base.page_text import line, text
from _lib.pages.sketch_layers import layer_evidence, layer_signs
from _lib.pages.sketch_layers.layer_evidence import WHOLE


def templates(document: Document) -> str:
    """Every box and card of `document`."""
    evidence = document.rests is Rests.EVIDENCE
    made: list[str] = []
    for thing in document.things:
        for frame in thing.frames:
            if thing.has_a_box:
                made.append(
                    _template("box", thing.key, frame, _box(thing, frame, evidence=evidence))
                )
                made.append(
                    _template("card", thing.key, frame, _of_thing(thing, frame, evidence=evidence))
                )
    made += [
        _template("card", each.key, each.number, _of_frame(each))
        for each in document.frames
        if each.signal is not None
    ]
    if document.signal is not None:
        made.append(_template("card", WHOLE, None, _of_the_whole(document)))
    return "".join(made)


def _template(what: str, key: str, frame: int | None, held: str) -> str:
    at = "" if frame is None else str(frame)
    return f'<template data-{what}="{key}" data-in="{at}">{held}</template>'


def _box(thing: Thing, frame: int | None, *, evidence: bool) -> str:
    signal = thing.signal(frame)
    sign = (
        layer_signs.of_origin(thing.origin)
        if thing.origin is not None
        else layer_signs.of_signal(signal)
    )
    doubtful = ' data-look=""' if signal is not None and signal.look else ""
    signless = "" if sign else ' data-signless=""'
    words = f"{_opens(thing, evidence=evidence)}{thing.purpose}".strip()
    said = f'<span class="sketch-layers-words" dir="auto">{text(words)}</span>' if words else ""
    return (
        f'<button type="button" class="sketch-layers-box" data-to="{thing.key}"'
        f'{doubtful}{signless} aria-expanded="false">'
        f'<span class="sketch-layers-name">{text(thing.name)}</span>{sign}'
        f'<i class="sketch-layers-more" aria-hidden="true">i</i>{said}</button>'
    )


def _opens(thing: Thing, *, evidence: bool) -> str:
    """What a box says before its thing's words: that it is an idea; or, in a sketch of one, in
    place of the circle, that it was retired."""
    if thing.is_an_idea:
        return "An idea. "
    retired = thing.gone is not None and thing.gone.went is Went.RETIRED
    return "Retired. " if retired and not evidence else ""


def _of_thing(thing: Thing, frame: int | None, *, evidence: bool) -> str:
    sign = (
        layer_signs.of_origin(thing.origin)
        if thing.origin is not None
        else layer_signs.of_signal(thing.signal(frame))
    )
    purpose = f"<p>{text(thing.purpose)}</p>" if thing.purpose else ""
    does = "".join([purpose, *_does(thing), _acts(thing.acts)])
    rests = "".join(
        [
            _said(thing.said_in(frame)) or purpose,
            layer_evidence.origin(thing, quotes=False),
            _acts(thing.acts),
            layer_evidence.gone(thing),
            _changed(thing),
            layer_evidence.research(thing),
            layer_evidence.made_up(thing),
            _to_the_section(thing.key, evidence=evidence),
        ]
    )
    return _card(text(thing.name), sign, does, rests)


def _does(thing: Thing) -> Iterator[str]:
    """How the thing works, whose words these are where it takes them over, the person's notes on
    it, and a button for each state it can be shown in."""
    if thing.how:
        yield f'<p dir="auto">{text(thing.how)}</p>'
    yield layer_evidence.whose(thing)
    yield from (f'<p dir="auto">Your note: {text(each)}</p>' for each in thing.notes)
    if thing.states:
        buttons = "".join(
            f'<button type="button" class="sketch-layers-press" data-of="{thing.key}" '
            f'data-state="{escape(each)}">{text(each.replace("-", " "))}</button>'
            for each in thing.states
        )
        yield f'<div class="sketch-layers-row"><span>Show it:</span>{buttons}</div>'


def _acts(acts: Acts) -> str:
    """What the thing acts on, and what acts on it: each that is drawn a button, which the page
    lights in the drawing and which leads to its card; each that is not, its name alone."""
    rows = (("It acts on:", acts.on), ("What acts on it:", acts.by))
    return "".join(
        f'<div class="sketch-layers-row"><span>{head}</span>{"".join(map(_neighbour, each))}</div>'
        for head, each in rows
        if each
    )


def _neighbour(each: Neighbour) -> str:
    words = layer_evidence.acting(each)
    if each.drawn is None:
        return f'<span dir="auto">{words}, not drawn here</span>'
    return (
        f'<button type="button" class="sketch-layers-press" '
        f'data-to="{ids.drawn_number(each.drawn)}" data-near="">{words}</button>'
    )


def _of_frame(frame: Frame) -> str:
    rests = (
        layer_evidence.reworded(frame)
        + _said(frame.said)
        + _to_the_section(frame.key, evidence=True)
    )
    title = f"Picture {frame.number}: {text(frame.caption)}"
    return _card(title, layer_signs.of_signal(frame.signal), rests, rests)


def _of_the_whole(document: Document) -> str:
    """What is said of the sketch as a whole, and which of its things and frames to look at."""
    look = [
        *(_leads_to(each) for each in document.things if each.overall and each.overall.look),
        *(
            _leads_to_box(each.key, each.number, f"Picture {each.number}")
            for each in document.frames
            if each.signal is not None and each.signal.look
        ),
    ]
    rests = "".join(
        [
            *(f"<p>{line(each)}</p>" for each in document.opens if not document.reviewed),
            _said(document.said),
            f'<div class="sketch-layers-row"><span>Look at:</span>{"".join(look)}</div>'
            if look
            else "",
            _to_the_section("all", evidence=True),
        ]
    )
    sign = layer_signs.of_signal(document.signal)
    return _card("The sketch as a whole", sign, rests, rests)


def _leads_to(thing: Thing) -> str:
    """What leads to the first picture in which the box of `thing` says to look, or to its sources
    where the doubt is of a picture that does not draw it."""
    if thing.to_look_at_in:
        return _leads_to_box(thing.key, thing.to_look_at_in[0], thing.name)
    way = layer_evidence.anchor(thing.key)
    return f'<a class="sketch-layers-way" href="#{way}" data-go="">{text(thing.name)}</a>'


def _leads_to_box(key: str, picture: int | None, name: str) -> str:
    at = "" if picture is None else f' data-picture="{picture}"'
    return (
        f'<button type="button" class="sketch-layers-press" data-to="{key}"{at}>'
        f"{text(name)}</button>"
    )


def _card(title: str, sign: str, does: str, rests: str) -> str:
    """A card: what it holds while the layer of what things do is on, and else."""
    return (
        f'<div class="sketch-layers-card-head"><h2 class="sketch-layers-card-name" tabindex="-1" '
        f'dir="auto">{title}</h2>{sign}<button type="button" class="sketch-layers-shut" '
        'aria-label="Close">×</button></div>'
        f'<div class="sketch-layers-does">{does}</div>'
        f'<div class="sketch-layers-rests">{rests}</div>'
    )


def _said(said: Iterable[Statement]) -> str:
    return "".join(layer_evidence.statement(each, quotes=False) for each in least_sure_first(said))


def _changed(thing: Thing) -> str:
    if not thing.changed:
        return ""
    return '<p class="sketch-layers-quiet">Its words changed since the sketch was drawn.</p>'


def _to_the_section(key: str, *, evidence: bool) -> str:
    words = "See the sources" if evidence else "See where it comes from"
    return (
        f'<a class="sketch-layers-way" href="#{layer_evidence.anchor(key)}" data-go="">{words}</a>'
    )
