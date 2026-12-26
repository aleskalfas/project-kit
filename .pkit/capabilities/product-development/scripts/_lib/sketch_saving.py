"""What the save of a checked page writes (product-development DEC-007 points 6 and 8), put together
from the page, its request and the request's latest start: a new sketch's id, its page with what the
save puts in, its data file, whose parts and annotations are read back from that page, and the
request, fulfilled. No act of a person's is among it: the person's words stay in the request, and
what the sketcher tells of its views is kept as its own. `sketch_add` holds and writes it."""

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
    sketches,
)
from _lib import sketch_requests as requests
from _lib.model import Holdings
from _lib.reading import as_list, as_mapping
from _lib.sketch_handed import Handed, Request
from _lib.sketch_opening import Opened
from _lib.sketches import Part
from _lib.writes import Files, Refused

#: The number of a sketch's first version.
FIRST = 1


@dataclass(frozen=True)
class NewSketch:
    """A sketch put into a write: its id, and where its page goes."""

    id: str
    page: str


def put_new(files: Files, held: Holdings, handed: Handed, opened: Opened, at: str) -> NewSketch:
    """Put into `files` the new sketch of the page `handed` over, saved at the moment `at`, which
    the check `opened` or not: its number, its folder whole, and its request fulfilled."""
    request, data = handed.request, handed.request.data
    kind = ids.STORYBOARD_KIND if handed.asked.storyboard else ids.SKETCH_KIND
    number = numbering.give(files, held, ids.numbering_of(request.product, kind))
    sketch_id = ids.slugged_id(request.product, kind, number, str(data[requests.SKETCH_SLUG]))
    page = whole(handed)
    marked = sketch_saved.read(page).marked
    parts = sketch_saved.parts(marked)
    version = {
        requests.NUMBER: FIRST,
        **sketches.FULFILS.content({ids.SKETCH_REQUEST_NAMESPACE: [request.id]}),
        shaping.AT: at,
        requests.SKETCHER: handed.start.get(requests.SKETCHER),
        requests.STYLE: handed.start.get(requests.STYLE),
        **_as_opened(opened),
        sketches.PARTS: [each.as_data(_element_id(handed, each)) for each in parts],
        **_annotated(sketch_saved.annotations(marked)),
        **_views(handed.folder.hand_back),
    }
    rel = layout.sketch_path(files.location, request.product, sketch_id)
    files.put_folder(
        {
            layout.sketch_page_path(rel): page,
            rel: {
                "pkit_schema": layout.SKETCH,
                "schema_version": 1,
                "id": sketch_id,
                sketches.VERSIONS: [version],
                fingerprint.RESTS_ON: _rests_on(handed.start, parts),
            },
        }
    )
    fulfil(files, request, sketch_id, FIRST, at)
    return NewSketch(sketch_id, layout.sketch_page_path(rel))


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


def _views(hand_back: Mapping[str, Any] | None) -> dict[str, Any]:
    """The sketcher's words for what each view shows, and the views it followed or was changed from
    (DEC-008, "Schemas")."""
    kept = (sketch_folder.SHOWS, sketch_folder.FOLLOWS, sketch_folder.CHANGED_FROM)
    told = {
        code: {key: view[key] for key in kept if key in view}
        for code, view in as_mapping((hand_back or {}).get(sketch_folder.VIEWS)).items()
    }
    return {sketches.VIEWS: told} if told else {}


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
