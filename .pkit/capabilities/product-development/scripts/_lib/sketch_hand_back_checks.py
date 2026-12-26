"""What is wrong in a sketcher's hand-back document (DEC-007 point 8): its shape, the request it
names, a reason for drawing nothing beside a page, and a new view of the page it has no words for,
or the other way round. A view carried from the version redrawn keeps the words it was saved
with."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import replace
from pathlib import Path

from _lib import holding, sketch_folder, sketch_marks
from _lib.findings import ERROR, Finding
from _lib.reading import as_mapping
from _lib.sketch_asked import Asked
from _lib.sketch_faults import HAND_BACK
from _lib.sketch_folder import Folder
from _lib.sketch_marks import Marks


def findings(
    root: Path, folder: Folder, request_id: str, marked: Marks | None, asked: Asked
) -> Iterator[Finding]:
    """Everything wrong with the hand-back document of `folder`, held to the request `request_id`,
    which asks `asked`, and to what its page marks, `marked`, None where it has no drawing."""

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
        if code and code not in told and not asked.carries(code):
            yield wrong(f"it has no words for the view `{code}`, which the page places")
    for code in told:
        why = None
        if asked.carries(code):
            why = "is of the version redrawn, and keeps the words it was saved with"
        elif code not in drawn:
            why = "the page does not place"
        if why is not None:
            message = f"it tells of the view `{code}`, which {why}"
            yield wrong(message, f"{sketch_folder.VIEWS}/{code}")
