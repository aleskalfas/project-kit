"""The views of a product as the sketch explorer shows them, as plain values (product-development
DEC-008 points 1, 3, 7 and 8): each by its code, those a sketch places and those the person kept,
retired ones among them. Each has what it was told to show, by the person where they kept it and
else by its sketcher, and a short name; the views it was drawn from and those drawn from it; every
place it stands in; what the person decided of it; and the page of the frame it is shown in."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from _lib.application.explorer import explorer_frames, explorer_names
from _lib.application.explorer.explorer_sketches import Version, decided
from _lib.common import ids
from _lib.common.model import Holdings
from _lib.common.reading import as_list, as_mapping, as_text
from _lib.records.elements import element_values, elements
from _lib.records.elements.element_values import Element
from _lib.records.shaping import shaping
from _lib.sketches import drawn_on, sketches
from _lib.sketches.drawn_on import Known
from _lib.sketches.kept_views import kept_views, may_stand
from _lib.sketches.kept_views.kept_pages import KeptPages
from _lib.sketches.kept_views.kept_views import View
from _lib.sketches.requests import sketch_requests as requests
from _lib.sketches.saving import sketch_folder

#: Where a version stands whose file gives no moment that can be read: before all that do.
_UNDATED = datetime.min.replace(tzinfo=timezone.utc)

#: How a view leads to each that was drawn from it, by how that one names it.
_DRAWN_FROM_IT = {"follows": "followed_by", "changed_from": "changed_into"}


@dataclass
class Shown:
    """The views by their codes, and the page of each one's frame. A view no page of which can be
    read has no frame."""

    views: dict[str, dict[str, Any]] = field(default_factory=dict)
    frames: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class _Named:
    """The ids of the elements and of the requests, by the numbers a view's code gives."""

    elements: Mapping[int, str]
    requests: Mapping[int, str]


def of_product(root: Path, held: Holdings, product: str, versions: Iterable[Version]) -> Shown:
    """The views of `product`, held in the project at `root`: those that `versions`, its sketches',
    each sketch's latest first, place, and those kept."""
    shown = Shown()
    every = list(versions)
    of_requests = {
        numbered.number: request_id
        for request_id in requests.of_product(held, product)
        if (numbered := ids.read_numbered(request_id)) is not None
    }
    named = _Named(elements.ids_by_number(held, product), of_requests)
    known = drawn_on.known(held, product)
    tree = element_values.of_product(held, product)
    for version in every:
        _take_placed(shown, version, named)
    for view in known.kept.values():
        _take_kept(shown, view, known, tree, named)
    _lead_on(shown.views)
    _name(shown.views)
    pages = KeptPages(root, known.kept)
    for code in known.kept:
        _give(shown, code, explorer_frames.kept(pages, code))
    for version in sorted(every, key=_when_saved, reverse=True):
        _draw(shown, version)
    shown.views = dict(sorted(shown.views.items()))
    return shown


# --- what is said of a view -----------------------------------------------------------------------


def _take_placed(shown: Shown, version: Version, named: _Named) -> None:
    """Take in the views `version` places: where each stands there, and what its sketcher told of
    it."""
    told = as_mapping(version.data.get(sketches.VIEWS))
    for part in sketches.parts(version.data):
        if part.view is None:
            continue
        view = _entry(shown, part.view, part.element, named)
        view["places"].append({"version": version.cited, "part": part.cited})
        for key, value in _told(as_mapping(told.get(part.view))).items():
            view[key] = view[key] or value


def _take_kept(
    shown: Shown, view: View, known: Known, tree: Mapping[int, Element], named: _Named
) -> None:
    """Take in the kept view `view`, whose file's words hold over its sketcher's (DEC-008 point 3),
    and where the views inside it stand there."""
    entry = _entry(shown, view.code, None, named)
    entry |= {**_told(view.data), "kept": _kept(view, known, tree)}
    for part in sketches.parts(view.data):
        if part.view is not None and part.view != view.code:
            inside = _entry(shown, part.view, part.element, named)
            inside["held_in"].append({"view": view.code, "part": part.cited})


def _kept(view: View, known: Known, tree: Mapping[int, Element]) -> dict[str, Any]:
    """What the file of the kept view `view` says of it alone, and why no new sketch may place it,
    where that is so of one not retired."""
    state = shaping.latest(view.data)
    retired = decided(state.entry) if view.retired and state is not None else None
    drawn = sketches.parts(view.data)
    return {
        "id": str(view.id),
        "came_from": as_text(view.data.get(kept_views.CAME_FROM)),
        "retired": retired,
        "barred": None if retired else may_stand.why_not(view.code, drawn, tree, known),
    }


def _entry(shown: Shown, code: str, element: int | None, named: _Named) -> dict[str, Any]:
    """What is `shown` of the view `code`, begun where nothing is yet with what its code tells: its
    element, or the one numbered `element` where the code cannot be read, and the request it was
    drawn for."""
    if code not in shown.views:
        read = ids.read_view_code(code)
        shown.views[code] = {
            "element": named.elements.get((read.element if read is not None else element) or 0),
            "request": named.requests.get(read.request) if read is not None else None,
            "kept": None,
            **_told({}),
            **{key: [] for key in _DRAWN_FROM_IT.values()},
            "states": [],
            "state": "",
            "ratio": None,
            "places": [],
            "held_in": [],
        }
    return shown.views[code]


def _told(words: Mapping[str, Any]) -> dict[str, Any]:
    """What is told of a view: what it shows, what of that nobody described, and the views it was
    drawn from."""
    came_from = kept_views.came_from(words)
    return {
        "shows": as_text(words.get(sketch_folder.SHOWS)),
        "undescribed": as_list(words.get(sketch_folder.UNDESCRIBED)),
        "follows": list(came_from.follows),
        "changed_from": list(came_from.changed_from),
    }


def _lead_on(views: Mapping[str, dict[str, Any]]) -> None:
    """Have each of `views` name those that were drawn from it."""
    for code, view in sorted(views.items()):
        for key, back in _DRAWN_FROM_IT.items():
            for each in view[key]:
                if each in views:
                    views[each][back].append(code)


def _name(views: Mapping[str, dict[str, Any]]) -> None:
    """Give each of `views` the short name a list gives it under its element."""
    for view in views.values():
        kept = ids.read_kept(view["kept"]["id"]) if view["kept"] else None
        element = ids.element_name(view["element"])
        view["name"] = explorer_names.of_view(kept and kept.short, view["shows"], element)


# --- its drawing ----------------------------------------------------------------------------------


def _give(shown: Shown, code: str, drawn: explorer_frames.View | None) -> None:
    """Give the view `code` the drawing `drawn`, where there is one."""
    if drawn is not None:
        entry = {"states": list(drawn.states), "state": drawn.state, "ratio": drawn.ratio}
        shown.views[code] |= entry
        shown.frames[code] = drawn.page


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
            _give(shown, each.code, each)
