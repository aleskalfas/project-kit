"""A product's sketches as the sketch explorer shows them, as plain values (product-development
DEC-007 point 6; DEC-008 points 1 and 8): each sketch with every version, its parts and the
behaviour notes it draws, and with what the person set aside; each view a version places, by its
code, with every place it stands in; and the page of the frame each version and each view is shown
in, by the version's citation or the view's code."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from _lib import (
    elements,
    explorer_frames,
    ids,
    layout,
    shaping,
    sketch_folder,
    sketch_versions,
    sketches,
)
from _lib import sketch_requests as requests
from _lib.model import Holdings, Record
from _lib.reading import as_list, as_mapping, as_text

#: Where a version stands whose file gives no moment that can be read: before all that do.
_UNDATED = datetime.min.replace(tzinfo=timezone.utc)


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
    every: list[_Version] = []
    for sketch_id, record in sketches.of_product(held, product).items():
        versions = _versions(sketch_id, record)
        every += versions
        for version in versions:
            text = explorer_frames.saved_page(root, record, version.earlier)
            if text is not None:
                shown.frames[version.cited] = text
        shown.sketches[sketch_id] = _sketch(held, sketch_id, record, versions, of_number)
        for version in reversed(versions):
            _take_views(shown, version, of_number, drawn_for)
    for version in sorted(every, key=_when_saved, reverse=True):
        _draw(shown, version)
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
    asked = sketch_versions.purpose_of(held, record.data)
    state = shaping.latest(record.data)
    aside = sketch_versions.aside(record.data)
    return {
        "slug": ids.slug_of(sketch_id),
        "kind": asked.get(requests.KIND, requests.SKETCH),
        "question": as_text(asked.get(requests.QUESTION)),
        "serves": requests.served(asked),
        "set_aside": _decided(state.entry)
        if state is not None and sketches.is_set_aside(record.data)
        else None,
        "notes_set_aside": {str(number): _decided(entry) for number, entry in aside.items()},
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
                "notes": _notes(held, record.data, at),
                "parts": [_part(part, of_number) for part in sketches.parts(each.data)],
            }
            for at, each in enumerate(versions, 1)
        ],
    }


def _decided(entry: Mapping[str, Any]) -> dict[str, Any]:
    """Who decided what `entry` keeps, when and why."""
    return {key: as_text(entry.get(key)) for key in ("by", shaping.AT, shaping.WHY)}


def _notes(held: Holdings, data: Mapping[str, Any], upto: int) -> list[dict[str, Any]]:
    """The behaviour notes that the version of the sketch `data` numbered `upto` draws, each by its
    request and its place there: those of the requests fulfilled up to it, but the ones set aside
    before it was saved."""
    drawn = sketches.versions(data)[:upto]
    saved = shaping.moment(drawn[-1].get(shaping.AT))
    gone = sketch_versions.aside(data, before=saved)
    return [
        {"request": str(request.data["id"]), "at": requests.notes(request.data).index(note)}
        for request, note in sketch_versions.notes(held, drawn)
        if note.get(requests.NUMBER) not in gone
    ]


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
    """Take in the views `version` places: where each stands there, and what its sketcher told of
    it."""
    told = as_mapping(version.data.get(sketches.VIEWS))
    for part in sketches.parts(version.data):
        if part.view is None:
            continue
        view = shown.views.get(part.view)
        if view is None:
            view = shown.views[part.view] = _view(part, of_number, drawn_for)
        view["places"].append({"version": version.cited, "part": part.cited})
        for key, value in _told(as_mapping(told.get(part.view))).items():
            view[key] = view[key] or value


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
    """What a sketcher told of a view: what it shows, what of that nobody described, and the views
    it was drawn from."""
    return {
        "shows": as_text(words.get(sketch_folder.SHOWS)),
        "undescribed": as_list(words.get(sketch_folder.UNDESCRIBED)),
        "follows": as_list(words.get(sketch_folder.FOLLOWS)),
        "changed_from": as_list(words.get(sketch_folder.CHANGED_FROM)),
    }


def _when_saved(version: _Version) -> datetime:
    """When `version` was saved, before all others where its file gives no moment to read."""
    return shaping.moment(version.data.get(shaping.AT)) or _UNDATED


def _draw(shown: Shown, version: _Version) -> None:
    """Give each view `version` places that has no drawing yet its own from the version's page, so
    that taken from the latest first, whichever sketch each is of, a view has its latest."""
    placed = {part.view for part in sketches.parts(version.data) if part.view is not None}
    saved = shown.frames.get(version.cited)
    if saved is None or placed <= shown.frames.keys():
        return
    for each in explorer_frames.views(saved):
        if each.code in shown.views and each.code not in shown.frames:
            shown.views[each.code] |= {
                "states": list(each.states),
                "state": each.state,
                "ratio": each.ratio,
            }
            shown.frames[each.code] = each.page
