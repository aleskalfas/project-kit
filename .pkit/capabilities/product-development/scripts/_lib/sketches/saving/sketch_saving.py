"""What the save of a checked page writes (product-development DEC-007 points 6 and 8), put together
from the page, its request and the request's latest start: a new sketch, with its id and its folder,
or the next version of the one the request draws again, the version before it kept beside it as it
was; the page with what the save puts in; the data file, whose parts and annotations are read back
from that page, with the fingerprints of what it rests on; and the request, fulfilled. No act of a
person's is among it: the person's words stay in the request, and what the sketcher tells of its
views is kept as its own. `sketch_add` holds and writes it."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any

from _lib.common import ids, layout, numbering
from _lib.common.model import Holdings, Record
from _lib.common.reading import as_list, as_mapping
from _lib.common.writes import Files, Refused
from _lib.records import fingerprint
from _lib.records.shaping import shaping
from _lib.sketches import drawn_on, sketch_versions, sketches
from _lib.sketches.drawn_on import Drawing
from _lib.sketches.kept_views import kept_views
from _lib.sketches.opening.sketch_opening import Opened
from _lib.sketches.requests import sketch_requests as requests
from _lib.sketches.saving import sketch_folder, sketch_page, sketch_saved
from _lib.sketches.saving.sketch_handed import Handed, Request
from _lib.sketches.sketches import Part

#: The number of a sketch's first version.
FIRST = 1


@dataclass(frozen=True)
class Made:
    """A version put into a write: its sketch's id, its number, where its page goes, and whether its
    sketcher left unsaid that it read what the request brings of real things."""

    sketch: str
    number: int
    page: str
    takes_after_unread: bool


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
    drawn = _drawn(held, handed, page, opened, FIRST, at)
    start = {"pkit_schema": layout.SKETCH, "schema_version": 1, "id": sketch_id}
    files.put_folder({layout.sketch_page_path(rel): page, rel: _with_version(start, drawn)})
    fulfil(files, request, sketch_id, FIRST, at)
    unread = sketches.takes_after_unread(drawn.version)
    return Made(sketch_id, FIRST, layout.sketch_page_path(rel), unread)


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
    drawn = _drawn(held, handed, page, opened, before + 1, at, told)
    files.put(sketch.rel, _with_version(sketch.data, drawn))
    fulfil(files, handed.request, sketch_id, before + 1, at)
    unread = sketches.takes_after_unread(drawn.version)
    return Made(sketch_id, before + 1, layout.sketch_page_path(sketch.rel), unread)


@dataclass(frozen=True)
class _Drawn:
    """A version as the data file keeps it, and the fingerprints of what it rests on."""

    version: dict[str, Any]
    rests_on: dict[str, Any]


def _drawn(
    held: Holdings,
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
        **_as_read(handed),
        sketches.PARTS: [each.as_data(_element_id(handed, each)) for each in parts],
        **_annotated(sketch_saved.annotations(marked)),
        **_views(parts, handed, told or {}),
    }
    return _Drawn(version, _rests_on(held, handed, version))


def _with_version(data: Mapping[str, Any], drawn: _Drawn) -> dict[str, Any]:
    """The sketch `data` with the version `drawn` as its latest, resting on what that rests on. A
    mark of a break answered before stays so."""
    before = as_list(as_mapping(data.get(fingerprint.RESTS_ON)).get(sketches.ANSWERED))
    answered = list(dict.fromkeys([*before, *as_list(drawn.rests_on.get(sketches.ANSWERED))]))
    return {
        **data,
        sketches.VERSIONS: [*sketches.versions(data), drawn.version],
        fingerprint.RESTS_ON: {
            **drawn.rests_on,
            **({sketches.ANSWERED: answered} if answered else {}),
        },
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


def _as_read(handed: Handed) -> dict[str, Any]:
    """Whether the sketcher said that it read what the request brings of what its elements take
    after; nothing where the request brings nothing of it (DEC-016 point 3)."""
    if requests.takes_after(handed.request.data) is None:
        return {}
    said = (handed.folder.hand_back or {}).get(sketch_folder.READ_TAKES_AFTER)
    return {sketches.READ_TAKES_AFTER: said is True}


def _annotated(numbers: Sequence[int]) -> dict[str, Any]:
    return {requests.ANNOTATIONS: [{requests.NUMBER: each} for each in numbers]} if numbers else {}


def _views(parts: Sequence[Part], handed: Handed, told: Mapping[str, Any]) -> dict[str, Any]:
    """The sketcher's words for each view the `parts` hold that nobody kept: what it shows, the
    views it followed or was changed from, and what it shows that nobody described (DEC-008,
    "Schemas"), a new view's from the hand-back and a carried one's as `told` with the version
    before. A kept one's are in its own file."""
    shown = dict.fromkeys(part.view for part in parts if part.view is not None)
    drawn = [code for code in shown if code not in handed.kept.views]
    words = {**told, **as_mapping((handed.folder.hand_back or {}).get(sketch_folder.VIEWS))}
    kept = {code: words[code] for code in drawn if code in words}
    return {sketches.VIEWS: kept} if kept else {}


def _rests_on(held: Holdings, handed: Handed, version: Mapping[str, Any]) -> dict[str, Any]:
    """The fingerprints of what `version` rests on, as each stood when the sketcher was started
    (DEC-007 point 6; DEC-008 point 7): of what the request serves, none for the product as a whole;
    of each element the version shows, held by its number; and of each kept view it rests on, or may
    come to; and the marks of a break that the request answered."""
    start = handed.start
    drawn = drawn_on.drawing({sketches.VERSIONS: [version]})
    shown = {part.element for part in drawn.parts}
    brought = map(as_mapping, as_list(start.get(requests.BROUGHT)))
    answered = [
        requests.about(each)
        for each in requests.looks(handed.request.data)
        if each.get(requests.OF) == requests.BROKEN
    ]
    views = _views_rested_on(held, handed, drawn, as_mapping(version.get(sketches.VIEWS)))
    return {
        **({requests.SERVED: start[requests.SERVED]} if requests.SERVED in start else {}),
        sketches.ELEMENTS: [
            {key: each.get(key) for key in (requests.NUMBER, requests.FINGERPRINTS)}
            for each in brought
            if each.get(requests.NUMBER) in shown
        ],
        **({sketches.VIEWS: views} if views else {}),
        **({sketches.ANSWERED: answered} if answered else {}),
    }


def _views_rested_on(
    held: Holdings, handed: Handed, drawn: Drawing, told: Mapping[str, Any]
) -> list[dict[str, Any]]:
    """The fingerprint of each kept view that `drawn` rests on, or may come to, as it stood when the
    sketcher was started. What each new view of it was drawn from is in `told`."""
    begun = shaping.moment(handed.start.get(shaping.AT))
    known = drawn_on.known(held, handed.request.product)
    new = {code: kept_views.came_from(as_mapping(words)) for code, words in told.items()}
    views = replace(known, line={**known.line, **new}).may_rest_on(drawn)
    return [
        {
            sketches.VIEW: view.code,
            sketches.FINGERPRINT: fingerprint.of_record(
                ids.VIEW_NAMESPACE,
                kept_views.as_of(view.data, begun) if begun is not None else view.data,
            ).as_data(),
        }
        for view in views
    ]
