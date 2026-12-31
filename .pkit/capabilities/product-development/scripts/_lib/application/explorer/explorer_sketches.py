"""A product's sketches as the sketch explorer shows them, as plain values (product-development
DEC-007 point 6): each sketch with every version, its parts and the behaviour notes it draws, and
with what the person set aside; and each version with the page its file holds."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from _lib.application.explorer import explorer_frames
from _lib.common import ids, layout
from _lib.common.model import Holdings, Record
from _lib.common.reading import as_text
from _lib.records.elements import elements
from _lib.records.shaping import shaping
from _lib.sketches import sketch_versions, sketches
from _lib.sketches.requests import sketch_requests as requests
from _lib.sketches.reviews import sketch_picture_lines


@dataclass(frozen=True)
class Version:
    """A version of a sketch: how it is cited, what the data file keeps of it, the number its page's
    file is named by, None for the latest's, and the text of that page, None where it cannot be
    read."""

    cited: str
    data: Mapping[str, Any]
    earlier: int | None
    page: str | None


@dataclass
class Shown:
    """The sketches of a product by their ids, and every version of them, each sketch's latest
    first."""

    sketches: dict[str, dict[str, Any]] = field(default_factory=dict)
    versions: list[Version] = field(default_factory=list)


def of_product(root: Path, held: Holdings, product: str) -> Shown:
    """The sketches of `product`, held in the project at `root`."""
    shown = Shown()
    of_number = elements.ids_by_number(held, product)
    for sketch_id, record in sketches.of_product(held, product).items():
        versions = _versions(root, sketch_id, record)
        shown.sketches[sketch_id] = _sketch(root, held, sketch_id, record, versions, of_number)
        shown.versions += reversed(versions)
    return shown


def _versions(root: Path, sketch_id: str, record: Record) -> list[Version]:
    """The versions of the sketch `record`, the latest last."""
    found = sketches.versions(record.data)
    numbers = [
        each.get(requests.NUMBER) if at < len(found) else None for at, each in enumerate(found, 1)
    ]
    return [
        Version(
            ids.version_cited(sketch_id, each.get(requests.NUMBER, "")),
            each,
            earlier,
            explorer_frames.saved_page(root, record, earlier),
        )
        for each, earlier in zip(found, numbers, strict=True)
    ]


def _sketch(
    root: Path,
    held: Holdings,
    sketch_id: str,
    record: Record,
    versions: list[Version],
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
        "set_aside": decided(state.entry)
        if state is not None and sketches.is_set_aside(record.data)
        else None,
        "notes_set_aside": {str(number): decided(entry) for number, entry in aside.items()},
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
                "pictures_review": sketch_picture_lines.document(root, held, record, each.data),
                "takes_after_unread": sketches.takes_after_unread(each.data),
                "annotations": sketches.annotations(each.data),
                "notes": _notes(held, record.data, at),
                "parts": [_part(part, of_number) for part in sketches.parts(each.data)],
            }
            for at, each in enumerate(versions, 1)
        ],
    }


def decided(entry: Mapping[str, Any]) -> dict[str, Any]:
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
