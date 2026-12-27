"""The views of a product as the sketch explorer shows them, as plain values (product-development
DEC-008 points 1 and 8): each by its code, with what its sketcher told of it, every place it stands
in, and the page of the frame it is shown in."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from _lib import elements, explorer_frames, ids, shaping, sketch_folder, sketches
from _lib import sketch_requests as requests
from _lib.explorer_sketches import Version
from _lib.model import Holdings
from _lib.reading import as_list, as_mapping, as_text

#: Where a version stands whose file gives no moment that can be read: before all that do.
_UNDATED = datetime.min.replace(tzinfo=timezone.utc)


@dataclass
class Shown:
    """The views by their codes, and the page of each one's frame. A view no page of which can be
    read has no frame."""

    views: dict[str, dict[str, Any]] = field(default_factory=dict)
    frames: dict[str, str] = field(default_factory=dict)


def of_product(held: Holdings, product: str, versions: Iterable[Version]) -> Shown:
    """The views of `product` that `versions`, those of its sketches, each sketch's latest first,
    place."""
    shown = Shown()
    every = list(versions)
    of_number = elements.ids_by_number(held, product)
    drawn_for = {
        numbered.number: request_id
        for request_id in requests.of_product(held, product)
        if (numbered := ids.read_numbered(request_id)) is not None
    }
    for version in every:
        _take_views(shown, version, of_number, drawn_for)
    for version in sorted(every, key=_when_saved, reverse=True):
        _draw(shown, version)
    shown.views = dict(sorted(shown.views.items()))
    return shown


def _take_views(
    shown: Shown, version: Version, of_number: Mapping[int, str], drawn_for: Mapping[int, str]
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


def _when_saved(version: Version) -> datetime:
    """When `version` was saved, before all others where its file gives no moment to read."""
    return shaping.moment(version.data.get(shaping.AT)) or _UNDATED


def _draw(shown: Shown, version: Version) -> None:
    """Give each view `version` places that has no drawing yet its own from the version's page, so
    that taken from the latest first, whichever sketch each is of, a view has its latest."""
    placed = {part.view for part in sketches.parts(version.data) if part.view is not None}
    if version.page is None or placed <= shown.frames.keys():
        return
    for each in explorer_frames.views(version.page):
        if each.code in shown.views and each.code not in shown.frames:
            shown.views[each.code] |= {
                "states": list(each.states),
                "state": each.state,
                "ratio": each.ratio,
            }
            shown.frames[each.code] = each.page
