"""The check of a sketch's page against its request, from the page's text (DEC-007 point 8, "Always,
from the page's text"; DEC-008 point 8, "in what is placed" and "inside a new view"): everything it
finds, each with the line of the page it stands on and the part it concerns; and what is wrong in
the sketcher's hand-back document. It opens no page and writes nothing. The save runs it too."""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from dataclasses import replace
from pathlib import Path
from typing import Any

from _lib import (
    holding,
    markup,
    sketch_folder,
    sketch_limits,
    sketch_marks,
    sketch_note_checks,
    sketch_outside_checks,
    sketch_page,
    sketch_part_checks,
    sketch_placing_checks,
    sketch_view_checks,
    sketch_view_names,
)
from _lib.findings import ERROR, Finding
from _lib.markup import Tag
from _lib.reading import as_mapping
from _lib.sketch_asked import Asked
from _lib.sketch_faults import HAND_BACK, PAGE, Fault
from _lib.sketch_folder import Folder
from _lib.sketch_marks import Marks


def findings(
    root: Path, folder: Folder, request_id: str, asked: Asked, start: Mapping[str, Any]
) -> list[Finding]:
    """Everything wrong with the page and the hand-back of `folder`, held to the request
    `request_id`, which asks `asked`, and to `start`, the latest start of a sketcher on it: the
    page's in the order it reads, then the hand-back's."""
    page = markup.read(folder.page)
    drawings = sketch_marks.drawings(page)
    marked = sketch_marks.read(page, drawings[0]) if drawings else None
    faults = [*_page(page, drawings, start), *sketch_outside_checks.faults(page)]
    if marked is not None:
        faults += _drawing(marked, asked)
    faults.sort(key=lambda fault: fault.at.start)
    return [
        *dict.fromkeys(_finding(folder, fault) for fault in faults),
        *_hand_back(root, folder, request_id, marked),
    ]


def _drawing(marked: Marks, asked: Asked) -> Iterator[Fault]:
    yield from sketch_part_checks.faults(marked, asked)
    yield from sketch_note_checks.faults(marked, asked)
    yield from sketch_view_checks.faults(marked, asked)
    yield from sketch_view_names.faults(marked)
    yield from sketch_placing_checks.faults(marked, sketch_limits.read())


def _page(page: markup.Page, drawings: list[Tag], start: Mapping[str, Any]) -> Iterator[Fault]:
    """What keeps the page from being put together as the save writes it, or read as a drawing."""
    whole = page.root
    try:
        sketch_page.put_together(page.text, sketch_page.outline_words(start))
    except sketch_page.Unfit as exc:
        yield Fault(whole, f"the page cannot take what the save puts in: {exc}", PAGE)
    if not drawings:
        yield Fault(
            whole, f"the page has no drawing, one `svg` marked `{sketch_marks.DRAWING}`", PAGE
        )
    for each in drawings[1:]:
        yield Fault(each, "the page has a second drawing, and a page has one", PAGE)
    for each in drawings[:1]:
        if each.name != "svg":
            yield Fault(each, f"the drawing is a `{each.name}`, and a drawing is one `svg`", PAGE)
    for tag in whole.all():
        if tag.has(sketch_page.WORDS):
            yield Fault(tag, f"the page holds `{sketch_page.WORDS}`, which the save puts in", PAGE)
        for name in tag.classes:
            if name.startswith(sketch_page.SHIPPED_CLASSES):
                why = f"the class `{name}` is the shipped script's: give the page's another name"
                yield Fault(tag, why, PAGE)


def _finding(folder: Folder, fault: Fault) -> Finding:
    """`fault` as the check gives it, with the part that holds what it is found at where its words
    name none."""
    part = fault.at if fault.at.has(sketch_marks.PART) else fault.at.around(sketch_marks.PART)
    name = f"`{sketch_marks.called(part)}`" if part is not None else ""
    where = f", in the part {name}" if name and name not in fault.message else ""
    return Finding(ERROR, f"{folder.page_rel}:{fault.at.line}", fault.message + where, fault.label)


# --- the hand-back document -------------------------------------------------------------------


def _hand_back(
    root: Path, folder: Folder, request_id: str, marked: Marks | None
) -> Iterator[Finding]:
    """What is wrong in the hand-back document: its shape, the request it names, a reason for
    drawing nothing beside a page, and a view of the page it has no words for, or the other way
    round."""

    def wrong(message: str, pointer: str = "") -> Finding:
        place = f"{folder.hand_back_rel}{f'#/{pointer}' if pointer else ''}"
        return Finding(ERROR, place, message, HAND_BACK)

    data = folder.hand_back
    if data is None:
        yield wrong("the folder holds no hand-back document that can be read")
        return
    if data.get("pkit_schema") != sketch_folder.SCHEMA:
        yield wrong(f"the hand-back document names no `pkit_schema: {sketch_folder.SCHEMA}`")
        return
    shape = [
        replace(each, label=HAND_BACK)
        for each in holding.data_validation(root, root, folder.rel)
        if each.severity == ERROR
    ]
    if shape:
        yield from shape
        return
    if data.get(sketch_folder.REQUEST) != request_id:
        given = data.get(sketch_folder.REQUEST)
        yield wrong(f"it is of the request `{given}`, not `{request_id}`", sketch_folder.REQUEST)
    if data.get(sketch_folder.NOT_DRAWN):
        yield wrong("it says why nothing was drawn, beside a page", sketch_folder.NOT_DRAWN)
    told = as_mapping(data.get(sketch_folder.VIEWS))
    drawn = dict.fromkeys(
        view.get(sketch_marks.VIEW) or "" for view in (marked.views if marked is not None else ())
    )
    for code in drawn:
        if code and code not in told:
            yield wrong(f"it has no words for the view `{code}`, which the page places")
    for code in told:
        if code not in drawn:
            why = f"it tells of the view `{code}`, which the page does not place"
            yield wrong(why, f"{sketch_folder.VIEWS}/{code}")
