"""What the save of a checked page writes (product-development DEC-007 points 6 and 8), put together
from the page, its request and the request's latest start: a new sketch, with its id and its folder,
or the next version of the one the request draws again, the version before it kept beside it as it
was; the page with what the save puts in; the data file, whose parts and annotations are read back
from that page; and the request, fulfilled. No act of a person's is among it: the person's words
stay in the request, and what the sketcher tells of its views is kept as its own. `sketch_add` holds
and writes it."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from _lib import (
    fingerprint,
    ids,
    layout,
    numbering,
    shaping,
    sketch_folder,
    sketch_page,
    sketch_saved,
    sketch_versions,
    sketches,
)
from _lib import sketch_requests as requests
from _lib.model import Holdings, Record
from _lib.reading import as_list, as_mapping
from _lib.sketch_handed import Handed, Request
from _lib.sketch_opening import Opened
from _lib.sketches import Part
from _lib.writes import Files, Refused

#: The number of a sketch's first version.
FIRST = 1


@dataclass(frozen=True)
class Made:
    """A version put into a write: its sketch's id, its number, and where its page goes."""

    sketch: str
    number: int
    page: str


def put(files: Files, held: Holdings, handed: Handed, opened: Opened, at: str) -> Made:
    """Put into `files` what the page `handed` over, saved at the moment `at`, which the check
    `opened` or not, makes: a new sketch, or the next version of the one its request draws again."""
    sketch = sketch_versions.redrawn(held, handed.request.data)
    if sketch is None:
        return _put_new(files, held, handed, opened, at)
    return _put_next(files, held, sketch, handed, opened, at)


def _put_new(files: Files, held: Holdings, handed: Handed, opened: Opened, at: str) -> Made:
    """Put a new sketch into `files`: its number, its folder whole, and its request fulfilled."""
    request, data = handed.request, handed.request.data
    kind = ids.STORYBOARD_KIND if handed.asked.storyboard else ids.SKETCH_KIND
    number = numbering.give(files, held, ids.numbering_of(request.product, kind))
    sketch_id = ids.slugged_id(request.product, kind, number, str(data[requests.SKETCH_SLUG]))
    page = whole(handed)
    rel = layout.sketch_path(files.location, request.product, sketch_id)
    drawn = _drawn(handed, page, opened, FIRST, at)
    start = {"pkit_schema": layout.SKETCH, "schema_version": 1, "id": sketch_id}
    files.put_folder({layout.sketch_page_path(rel): page, rel: _with_version(start, drawn)})
    fulfil(files, request, sketch_id, FIRST, at)
    return Made(sketch_id, FIRST, layout.sketch_page_path(rel))


def _put_next(
    files: Files, held: Holdings, sketch: Record, handed: Handed, opened: Opened, at: str
) -> Made:
    """Put the next version of `sketch` into `files`: the page of the version before it, under that
    version's number, then its own page, then the data file, and its request fulfilled. In that
    order, a save cut short anywhere leaves each version the data file names with its page
    (`sketch_saved.page_of`), and the same command saves the new one again from the start."""
    latest = sketches.latest(sketch.data)
    before, sketch_id = int(latest[requests.NUMBER]), str(sketch.data["id"])
    was = sketch_saved.text(files.root, sketch_saved.page_of(files.root, sketch, latest))
    files.put_text(layout.sketch_page_path(sketch.rel, before), was)
    page = whole(handed)
    files.put_text(layout.sketch_page_path(sketch.rel), page)
    told = as_mapping(latest.get(sketches.VIEWS))
    drawn = _drawn(handed, page, opened, before + 1, at, told)
    files.put(sketch.rel, _with_version(sketch.data, drawn))
    fulfil(files, handed.request, sketch_id, before + 1, at)
    return Made(sketch_id, before + 1, layout.sketch_page_path(sketch.rel))


@dataclass(frozen=True)
class _Drawn:
    """A version as the data file keeps it, and the fingerprints of what it rests on."""

    version: dict[str, Any]
    rests_on: dict[str, Any]


def _drawn(
    handed: Handed,
    page: str,
    opened: Opened,
    number: int,
    at: str,
    told: Mapping[str, Any] | None = None,
) -> _Drawn:
    """The version `number` that `page`, as the save writes it, makes. What each view carried from
    the version before shows is in `told`, that version's words."""
    marked = sketch_saved.read(page).marked
    parts = sketch_saved.parts(marked)
    version = {
        requests.NUMBER: number,
        **sketches.FULFILS.content({ids.SKETCH_REQUEST_NAMESPACE: [handed.request.id]}),
        shaping.AT: at,
        requests.SKETCHER: handed.start.get(requests.SKETCHER),
        requests.STYLE: handed.start.get(requests.STYLE),
        **_as_opened(opened),
        sketches.PARTS: [each.as_data(_element_id(handed, each)) for each in parts],
        **_annotated(sketch_saved.annotations(marked)),
        **_views(parts, handed.folder.hand_back, told or {}),
    }
    return _Drawn(version, _rests_on(handed.start, parts))


def _with_version(data: Mapping[str, Any], drawn: _Drawn) -> dict[str, Any]:
    """The sketch `data` with the version `drawn` as its latest, resting on what that rests on."""
    return {
        **data,
        sketches.VERSIONS: [*sketches.versions(data), drawn.version],
        fingerprint.RESTS_ON: drawn.rests_on,
    }


def whole(handed: Handed) -> str:
    """The page `handed` over as the save writes it, which is the page the check opened."""
    return sketch_page.put_together(handed.folder.page, sketch_page.outline_words(handed.start))


def fulfil(files: Files, request: Request, sketch_id: str, version: int, at: str) -> None:
    """Put `request` into `files` as fulfilled, by the version `version` of the sketch `sketch_id`,
    saved at the moment `at`."""
    state = {
        shaping.STATE: requests.FULFILLED,
        **requests.MADE_IN.content({ids.SKETCH_NAMESPACE: [sketch_id]}),
        requests.VERSION: version,
        shaping.AT: at,
    }
    states = [*as_list(request.data.get(shaping.STATES)), state]
    files.put(request.record.rel, {**request.data, shaping.STATES: states})


def _element_id(handed: Handed, part: Part) -> str:
    """The id, by its present name, of the element `part` shows. Raises Refused for a part that
    names none the product holds, which the check finds before."""
    element = handed.asked.held.get(part.element) if part.element is not None else None
    if element is None:
        raise Refused(f"the part `{part.cited}` shows no element the product holds")
    return ids.element_id(handed.request.product, element.number, element.name)


def _as_opened(opened: Opened) -> dict[str, Any]:
    if opened.by is not None:
        return {sketches.OPENED: True}
    return {sketches.OPENED: False, sketches.NOT_OPENED: opened.why_not_kept}


def _annotated(numbers: Sequence[int]) -> dict[str, Any]:
    return {requests.ANNOTATIONS: [{requests.NUMBER: each} for each in numbers]} if numbers else {}


def _views(
    parts: Sequence[Part], hand_back: Mapping[str, Any] | None, told: Mapping[str, Any]
) -> dict[str, Any]:
    """The sketcher's words for each view the `parts` hold: what it shows, the views it followed or
    was changed from, and what it shows that nobody described (DEC-008, "Schemas"), a new view's
    from the `hand_back` and a carried one's as `told` with the version before."""
    drawn = dict.fromkeys(part.view for part in parts if part.view is not None)
    words = {**told, **as_mapping((hand_back or {}).get(sketch_folder.VIEWS))}
    kept = {code: words[code] for code in drawn if code in words}
    return {sketches.VIEWS: kept} if kept else {}


def _rests_on(start: Mapping[str, Any], parts: Sequence[Part]) -> dict[str, Any]:
    """The fingerprints `start` took: of what the request serves, none for the product as a whole,
    and of each element `parts` show, held by its number (DEC-007 point 6; DEC-008 point 7)."""
    shown = {part.element for part in parts}
    brought = map(as_mapping, as_list(start.get(requests.BROUGHT)))
    return {
        **({requests.SERVED: start[requests.SERVED]} if requests.SERVED in start else {}),
        sketches.ELEMENTS: [
            {key: each.get(key) for key in (requests.NUMBER, requests.FINGERPRINTS)}
            for each in brought
            if each.get(requests.NUMBER) in shown
        ],
    }
