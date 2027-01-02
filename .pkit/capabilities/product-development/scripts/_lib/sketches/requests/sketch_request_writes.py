"""What the commands that write a product's sketch requests share (product-development DEC-007 point
5): what a request serves; the elements it draws and those its behaviour notes name, none of them
retired, and each a note names among those the request brings; its annotations and its notes, each
with its number; the request itself, open under its number and slug; and a start of a sketcher,
which keeps the fingerprint of the shaping point or the variation the request serves, that of the
style the sketcher draws in (DEC-008 point 4), and, for each element it brings, its words as they
stand and the fingerprints of its words and of its place, held by the element's number, so a rename
makes nothing kept here stale (DEC-008 point 7), and the kept views the sketcher is offered (point
8)."""

from __future__ import annotations

from collections.abc import Collection, Iterable, Mapping, Sequence
from typing import Any

from _lib.common import ids, layout, numbering
from _lib.common.model import Holdings, Record
from _lib.common.reading import as_mapping
from _lib.common.writes import Files, Refused
from _lib.records import fingerprint, kinds, recording
from _lib.records.acting import Context
from _lib.records.elements import element_fingerprints, element_values, elements, taken_over
from _lib.records.references import Refs
from _lib.records.shaping import shaping, shaping_writes
from _lib.records.shaping.shaping_writes import quoted
from _lib.records.words import words_of
from _lib.sketches import sketch_versions, sketches
from _lib.sketches.requests import sketch_element_words
from _lib.sketches.requests import sketch_requests as requests
from _lib.sketches.sketch_style import Style


def serving(held: Holdings, product: str, given: str) -> dict[str, Any]:
    """What a request of `product` serves, as it keeps it: the shaping point or the variation
    `given` names, or the product as a whole where `given` is its id. Raises Refused for any
    other id."""
    if given == product:
        return {requests.PRODUCT: product}
    return recording.referenced(held, product, kinds.SERVES, [given])


def drawing(held: Holdings, product: str, given: Iterable[str]) -> dict[str, Any]:
    """The elements `given` names, of `product`, as a request keeps those it draws. Raises Refused
    for one the product does not hold, or one retired."""
    return in_tree(held, product, kinds.DRAWS, given)


def annotations(given: Sequence[str], first: int = 1) -> list[dict[str, Any]]:
    """The annotations `given` in words, each with its number, from `first`. Raises Refused for one
    with no words."""
    return [
        {requests.NUMBER: number, requests.WORDS: words_of("--annotation", each)}
        for number, each in enumerate(given, first)
    ]


def notes(
    held: Holdings,
    product: str,
    given: Sequence[Sequence[str]],
    brought: Collection[str],
    first: int = 1,
) -> list[dict[str, Any]]:
    """The behaviour notes `given`, each its words and then the ids of the elements it names, with
    its number, from `first`. Raises Refused for one with no words or naming no element, and for an
    element the product does not hold, one retired, or one not among `brought`, those the request
    brings."""
    found: list[dict[str, Any]] = []
    for number, (said, *element_ids) in enumerate(given, first):
        words = words_of(f"--{kinds.INVOLVES.flag}", said)
        if not element_ids:
            raise Refused(
                f"the note {quoted(words)} names no element: give, after its words, the id of each "
                f"element it involves"
            )
        named = in_tree(held, product, kinds.INVOLVES, element_ids)
        for element_id in kinds.INVOLVES.ids(named):
            if element_id not in brought:
                raise Refused(
                    f"the note {quoted(words)} names `{element_id}`, which the request does not "
                    f"bring: have it drawn too, `--elements`, or leave it out of the note"
                )
        found.append({requests.NUMBER: number, requests.WORDS: words, **named})
    return found


def put_open(
    ctx: Context, files: Files, held: Holdings, product: str, slug: str, content: Mapping[str, Any]
) -> Record:
    """Put into `files` a new request of `product`, open on the person's yes: the next number never
    given, `slug` after it, and its `content`."""
    number = numbering.give(files, held, ids.numbering_of(product, ids.SKETCH_REQUEST_KIND))
    request_id = ids.slugged_id(product, ids.SKETCH_REQUEST_KIND, number, slug)
    data = {
        "pkit_schema": layout.SKETCH_REQUEST,
        "schema_version": 1,
        "id": request_id,
        **content,
        shaping.STATES: [shaping_writes.stamped(ctx, {shaping.STATE: requests.OPEN})],
    }
    rel = layout.product_record_path(files.location, product, request_id)
    files.put_new(rel, data)
    return Record(rel, data)


def in_tree(held: Holdings, product: str, refs: Refs, given: Iterable[str]) -> dict[str, Any]:
    """The elements `given` names, as `refs` has a request keep them. Raises Refused for one
    retired, or one `recording.referenced` refuses."""
    named = recording.referenced(held, product, refs, given)
    for element_id in refs.ids(named):
        record = held.element(element_id)
        if record is not None and elements.is_retired(record.data):
            raise Refused(f"the element `{element_id}` is retired, and no new request names one")
    return named


def started(
    ctx: Context,
    held: Holdings,
    product: str,
    data: Mapping[str, Any],
    sketcher: str,
    style: Style,
    offered: Sequence[Mapping[str, str]],
) -> dict[str, Any]:
    """The start of `sketcher` on the request `data` of `product`, as the request keeps it: who
    recorded it and the moment, the fingerprint of the shaping point or the variation it serves,
    none for the product as a whole, that of the style it draws in, `style`, or, for a sketch drawn
    again in the style it had, that of the version redrawn, each element it brings as it now stands,
    and the kept views it is `offered`, each with its use. Raises Refused where the location no
    longer holds what it serves."""
    brought = requests.brought(held, product, data)
    takers = taken_over.takers(held, product, brought)
    return shaping_writes.stamped(
        ctx,
        {
            requests.SKETCHER: sketcher,
            **_served_as_it_stands(held, data),
            requests.STYLE: _style(held, data) or style.fingerprint(),
            requests.BROUGHT: [
                {**_as_it_stands(held, data, each.data), **_taken_over_by(takers.get(element_id))}
                for element_id, each in brought.items()
            ],
            **({requests.OFFERED: list(offered)} if offered else {}),
        },
    )


def _style(held: Holdings, data: Mapping[str, Any]) -> Mapping[str, Any] | None:
    """The fingerprint of the style the request `data` keeps the sketch it draws again in, or None
    where it draws in the product's as that stands."""
    sketch = sketch_versions.redrawn(held, data)
    if sketch is None or data.get(requests.NEW_STYLE):
        return None
    return as_mapping(sketches.latest(sketch.data).get(requests.STYLE))


def _served_as_it_stands(held: Holdings, data: Mapping[str, Any]) -> dict[str, Any]:
    purpose = sketch_versions.purpose(held, data)
    named = kinds.SERVES.ids(as_mapping(purpose.get(requests.SERVES)))
    if not named:
        return {}
    hit = recording.found(held, named[0], kinds.SERVES.kinds)
    taken = fingerprint.of_record(shaping.SERVED_OF[hit.kind], hit.record.data)
    return {requests.SERVED: taken.as_data()}


def _taken_over_by(takers: Iterable[tuple[str, str]] | None) -> dict[str, Any]:
    """The elements that take over a part the start brings, each with the general one it is taken
    over from, by their numbers; nothing where there are none. The sketcher draws the part inside
    each (DEC-021 point 4)."""
    named = [
        {
            requests.NUMBER: element_values.number(kind),
            requests.TAKEN_FROM: element_values.number(general),
        }
        for kind, general in takers or ()
    ]
    return {requests.TAKEN_OVER_BY: named} if named else {}


def _as_it_stands(
    held: Holdings, request: Mapping[str, Any], element: Mapping[str, Any]
) -> dict[str, Any]:
    """The element `element` as a start on `request` keeps it: its number and the words it has
    there, its own, taken over or of the research model, which the page's outline shows (DEC-007
    point 2), and its fingerprints: of its place, and, where a drawing rests on them, of its
    words."""
    words = sketch_element_words.of(held, request, element)
    taken = {requests.WORDS: words.fingerprint().as_data()} if words.rested_on else {}
    return {
        **words.as_brought(),
        requests.FINGERPRINTS: {
            **taken,
            requests.PLACE: element_fingerprints.of_place(element).as_data(),
        },
    }
