"""What is wrong in a sketcher's hand-back document (DEC-007 point 8): its shape, the request it
names, a reason for drawing nothing beside a page, a new view of the page it has no words for, or
the other way round, and a view it says a new one was drawn from that nobody could find, or that the
new one cannot follow. A view carried, a kept one or one of the version redrawn, keeps the words it
has."""

from __future__ import annotations

from collections.abc import Collection, Iterator, Mapping
from dataclasses import replace
from pathlib import Path
from typing import Any

from _lib.common.findings import ERROR, Finding
from _lib.common.reading import as_mapping
from _lib.records import holding
from _lib.sketches import sketch_marks
from _lib.sketches.checks.sketch_faults import HAND_BACK
from _lib.sketches.kept_views import kept_views
from _lib.sketches.requests import sketch_requests as requests
from _lib.sketches.requests.sketch_asked import Asked
from _lib.sketches.saving import sketch_folder
from _lib.sketches.saving.sketch_folder import Folder
from _lib.sketches.sketch_marks import Marks


def findings(
    root: Path,
    folder: Folder,
    request_id: str,
    marked: Marks | None,
    asked: Asked,
    start: Mapping[str, Any],
) -> Iterator[Finding]:
    """Everything wrong with the hand-back document of `folder`, held to the request `request_id`,
    which asks `asked`, to the latest `start` of a sketcher on it, and to what its page marks,
    `marked`, None where it has no drawing."""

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
        if asked.redraws(code):
            why = "is of the version redrawn, and keeps the words it was saved with"
        elif asked.carries(code):
            why = "is kept, and keeps the words the person gave it"
        elif code not in drawn:
            why = "the page does not place"
        if why is not None:
            message = f"it tells of the view `{code}`, which {why}"
            yield wrong(message, f"{sketch_folder.VIEWS}/{code}")
            continue
        for said in _drawn_from(code, as_mapping(told[code]), drawn, asked, start):
            yield wrong(said, f"{sketch_folder.VIEWS}/{code}")


def _drawn_from(
    code: str,
    words: Mapping[str, Any],
    drawn: Collection[str],
    asked: Asked,
    start: Mapping[str, Any],
) -> Iterator[str]:
    """What is wrong in what `words` say the new view `code` was drawn from, since the views it
    follows ask for a look at it once they are retired, and those it was changed from do not
    (DEC-008 point 7). A view barred only since the `start` is still followed, so that what changed
    while the page was drawn asks for a look as soon as it is saved."""
    its = kept_views.came_from(words)
    for each in its.all:
        if each not in drawn and not asked.carries(each):
            nor = f", nor of version {asked.redraw.version}" if asked.redraw is not None else ""
            yield (
                f"it says that `{code}` was drawn from `{each}`, which is neither of the page nor "
                f"kept{nor}"
            )
    stood = requests.offered_to_place(start)
    for each in its.follows:
        why = asked.views.get(each)
        if why is not None and each not in stood:
            yield (
                f"it says that `{code}` follows `{each}`, and {why}: name it under "
                f"`{sketch_folder.CHANGED_FROM}`, since `{code}` was drawn from it to differ"
            )
