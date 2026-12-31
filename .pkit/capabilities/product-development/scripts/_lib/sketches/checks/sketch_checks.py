"""The check of a sketch's page against its request, from the page's text (DEC-007 point 8, "Always,
from the page's text"; DEC-008 point 8, "in what is placed" and "inside a new view"), against the
views it carries and the product's field pictures, none of which it may hold, and, where it draws a
sketch again, against the version it redraws: everything it finds, each with the line of the page it
stands on and the part it concerns; and what is wrong in the sketcher's hand-back document. It opens
no page, which `sketch_whole_check` does, and writes nothing."""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import Any

from _lib.common import markup
from _lib.common.findings import ERROR, Finding
from _lib.common.markup import Tag
from _lib.sketches import sketch_marks
from _lib.sketches.checks import (
    sketch_carried_checks,
    sketch_field_picture_checks,
    sketch_hand_back_checks,
    sketch_limits,
    sketch_note_checks,
    sketch_outside_checks,
    sketch_part_checks,
    sketch_placing_checks,
    sketch_redraw_checks,
    sketch_view_checks,
    sketch_view_names,
)
from _lib.sketches.checks.sketch_faults import PAGE, Fault
from _lib.sketches.requests import sketch_requests as requests
from _lib.sketches.requests.sketch_asked import Asked
from _lib.sketches.saving import page_encoding, sketch_page
from _lib.sketches.saving.sketch_folder import Folder
from _lib.sketches.saving.sketch_handed import Handed
from _lib.sketches.sketch_marks import Marks


def findings(root: Path, handed: Handed) -> list[Finding]:
    """Everything wrong with the page and the hand-back that a sketcher `handed` over, held to its
    request, to the latest start of a sketcher on it, to the kept views and to the version it
    redraws, if any: the page's in the order it reads, then the hand-back's."""
    folder, asked, start = handed.folder, handed.asked, handed.start
    page = markup.read(folder.page)
    drawings = sketch_marks.drawings(page)
    marked = sketch_marks.read(page, drawings[0]) if drawings else None
    faults = [*_page(page, drawings, start), *sketch_outside_checks.faults(page)]
    faults += sketch_field_picture_checks.faults(page, handed.pictures)
    if marked is not None:
        faults += _drawing(marked, asked)
        brought = requests.numbers_brought(start)
        faults += sketch_part_checks.not_yet_brought(marked, asked, brought)
        faults += sketch_carried_checks.faults(marked, asked, handed.before, handed.kept)
        if handed.before is not None:
            faults += sketch_redraw_checks.faults(marked, asked, handed.before)
    faults.sort(key=lambda fault: fault.at.start)
    return [
        *dict.fromkeys(_finding(folder, fault) for fault in faults),
        *sketch_hand_back_checks.findings(root, folder, handed.request.id, marked, asked, start),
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
    for tag, name in page_encoding.others(page):
        why = (
            f"the page says that its text is `{name}`, and it is saved as UTF-8, so a browser "
            f"would show some letters as wrong ones: write `{page_encoding.TAG}` in its place, "
            f"or leave it out, and the save puts that in"
        )
        yield Fault(tag, why, PAGE)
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
