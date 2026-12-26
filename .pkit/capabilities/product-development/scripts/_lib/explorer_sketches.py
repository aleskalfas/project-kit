"""A product's sketches as the sketch explorer shows them, as plain values (product-development
DEC-007 point 6; DEC-008 points 1 and 8): each sketch with every version and its parts, read from
its data file; each view a version places, by its code, with every place it stands in; and the page
of the frame each version and each view is shown in, by the version's citation or the view's
code."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from _lib import elements, explorer_frames, ids, layout, shaping, sketch_folder, sketches
from _lib import sketch_requests as requests
from _lib.model import Holdings, Record
from _lib.reading import as_list, as_mapping, as_text


@dataclass
class Shown:
    """The sketches of a product by their ids, the views they place by their codes, and the page of
    each frame. A version or a view whose page cannot be read has no frame."""

    sketches: dict[str, dict[str, Any]] = field(default_factory=dict)
    views: dict[str, dict[str, Any]] = field(default_factory=dict)
    frames: dict[str, str] = field(default_factory=dict)


def of_product(root: Path, held: Holdings, product: str) -> Shown:
    """The sketches of `product`, held in the project at `root`."""
    shown = Shown()
    of_number = {
        number: str(record.data["id"])
        for number, record in elements.by_number(held, product).items()
    }
    drawn_for = {
        numbered.number: request_id
        for request_id in requests.of_product(held, product)
        if (numbered := ids.read_numbered(request_id)) is not None
    }
    for sketch_id, record in sketches.of_product(held, product).items():
        versions = _versions(sketch_id, record)
        for version in versions:
            text = explorer_frames.saved_page(root, record, version.earlier)
            if text is not None:
                shown.frames[version.cited] = text
        shown.sketches[sketch_id] = _sketch(held, sketch_id, record, versions, of_number)
        for version in reversed(versions):
            _take_views(shown, version, of_number, drawn_for)
    shown.views = dict(sorted(shown.views.items()))
    return shown


@dataclass(frozen=True)
class _Version:
    """A version of a sketch: how it is cited, what the data file keeps of it, and the number its
    page's file is named by, None for the latest's."""

    cited: str
    data: Mapping[str, Any]
    earlier: int | None


def _versions(sketch_id: str, record: Record) -> list[_Version]:
    """The versions of the sketch `record`, the latest last."""
    found = sketches.versions(record.data)
    return [
        _Version(
            ids.version_cited(sketch_id, each.get(requests.NUMBER, "")),
            each,
            each.get(requests.NUMBER) if at < len(found) else None,
        )
        for at, each in enumerate(found, 1)
    ]


def _sketch(
    held: Holdings,
    sketch_id: str,
    record: Record,
    versions: list[_Version],
    of_number: Mapping[int, str],
) -> dict[str, Any]:
    request = sketches.request_of(held, sketches.latest(record.data))
    asked = request.data if request is not None else {}
    return {
        "slug": ids.slug_of(sketch_id),
        "kind": asked.get(requests.KIND, requests.SKETCH),
        "question": as_text(asked.get(requests.QUESTION)),
        "serves": requests.served(asked),
        "versions": [
            {
                "id": each.cited,
                "number": each.data.get(requests.NUMBER),
                "request": next(iter(sketches.FULFILS.ids(each.data)), None),
                "sketcher": as_text(each.data.get(requests.SKETCHER)),
                "at": as_text(each.data.get(shaping.AT)),
                "opened": bool(each.data.get(sketches.OPENED)),
                "not_opened_because": as_text(each.data.get(sketches.NOT_OPENED)),
                "file": layout.sketch_page_path(record.rel, each.earlier),
                "annotations": sketches.annotations(each.data),
                "parts": [_part(part, of_number) for part in sketches.parts(each.data)],
            }
            for each in versions
        ],
    }


def _part(part: sketches.Part, of_number: Mapping[int, str]) -> dict[str, Any]:
    return {
        "name": part.name,
        "cited": part.cited,
        "depth": len(part.within),
        "frame": part.frame,
        "element": of_number.get(part.element or 0),
        "view": part.view,
    }


# --- the views --------------------------------------------------------------------------------


def _take_views(
    shown: Shown, version: _Version, of_number: Mapping[int, str], drawn_for: Mapping[int, str]
) -> None:
    """Take in the views `version` places: where each stands there, what its sketcher told of it,
    and, for one with no drawing yet, its drawing from the version's page."""
    told = as_mapping(version.data.get(sketches.VIEWS))
    undrawn = False
    for part in sketches.parts(version.data):
        if part.view is None:
            continue
        view = shown.views.get(part.view)
        if view is None:
            view = shown.views[part.view] = _view(part, of_number, drawn_for)
        view["places"].append({"version": version.cited, "part": part.cited})
        for key, value in _told(as_mapping(told.get(part.view))).items():
            view[key] = view[key] or value
        undrawn = undrawn or part.view not in shown.frames
    text = shown.frames.get(version.cited)
    if undrawn and text is not None:
        _draw(shown, text)


def _view(
    part: sketches.Part, of_number: Mapping[int, str], drawn_for: Mapping[int, str]
) -> dict[str, Any]:
    """The view `part` holds, as its code tells it: its element, and the request it was drawn
    for."""
    code = ids.read_view_code(part.view or "")
    return {
        "element": of_number.get((code.element if code is not None else part.element) or 0),
        "request": drawn_for.get(code.request) if code is not None else None,
        **_told({}),
        "states": [],
        "state": "",
        "ratio": None,
        "places": [],
    }


def _told(words: Mapping[str, Any]) -> dict[str, Any]:
    """What a sketcher told of a view: what it shows, and the views it was drawn from."""
    return {
        "shows": as_text(words.get(sketch_folder.SHOWS)),
        "follows": as_list(words.get(sketch_folder.FOLLOWS)),
        "changed_from": as_list(words.get(sketch_folder.CHANGED_FROM)),
    }


def _draw(shown: Shown, saved: str) -> None:
    """Give each view that has no drawing yet its own from the saved page `saved`."""
    for each in explorer_frames.views(saved):
        if each.code in shown.views and each.code not in shown.frames:
            shown.views[each.code] |= {
                "states": list(each.states),
                "state": each.state,
                "ratio": each.ratio,
            }
            shown.frames[each.code] = each.page
