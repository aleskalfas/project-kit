"""The whole check of a sketch (DEC-007 point 8; DEC-008 point 8): what its page's text shows, then
what the page shows once it is opened as the save would write it, where a browser works here. The
check and the save run it. What the text showed is not said again of the open page. It writes
nothing, and hands back the pictures for whoever runs it to write."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from _lib.common import ids, markup
from _lib.common.findings import ERROR, Finding
from _lib.common.reading import as_list, as_mapping
from _lib.sketches import sketch_marks
from _lib.sketches.checks import sketch_checks
from _lib.sketches.opening import sketch_opening
from _lib.sketches.opening.sketch_opening import NewView, Opened
from _lib.sketches.requests.sketch_asked import Asked
from _lib.sketches.saving import sketch_page
from _lib.sketches.saving.sketch_folder import CHANGED_FROM, FOLLOWS, VIEWS, Folder
from _lib.sketches.saving.sketch_handed import Handed
from _lib.sketches.sketch_marks import Marks


@dataclass(frozen=True)
class Checked:
    """What the check found, everything at once, and what came of opening the page."""

    findings: tuple[Finding, ...]
    opened: Opened


def check(root: Path, handed: Handed) -> Checked:
    """Check what the sketcher `handed` over: the page and the hand-back in its folder, against its
    request, the latest start of a sketcher on it and the version it redraws, if any."""
    in_text = sketch_checks.findings(root, handed)
    opened = _opened(root, handed, [each.message for each in in_text])
    page = handed.folder.page_rel
    in_the_open = [Finding(ERROR, page, each.message, each.label) for each in opened.faults]
    return Checked((*in_text, *in_the_open), opened)


def _opened(root: Path, handed: Handed, said: Sequence[str]) -> Opened:
    folder, asked = handed.folder, handed.asked
    page = markup.read(folder.page)
    drawings = sketch_marks.drawings(page)
    if not drawings:
        return Opened(why_not="it has no drawing")
    try:
        whole = sketch_page.put_together(folder.page, sketch_page.outline_words(handed.start))
    except sketch_page.Unfit:
        return Opened(why_not="it cannot take what the save puts in")
    new = _new(sketch_marks.read(page, drawings[0]), folder, asked)
    return sketch_opening.opened(
        root,
        whole,
        annotations=asked.annotations,
        new=new,
        said=said,
        elsewhere=_elsewhere(handed, new),
    )


def _elsewhere(handed: Handed, new: Sequence[NewView]) -> list[Marks]:
    """What marks the views those of `new` were drawn from and the page may not place: the page of
    the version redrawn, and that of each kept one."""
    before = [handed.before.marked] if handed.before is not None else []
    codes = dict.fromkeys(code for view in new for code in view.followed)
    kept = (handed.kept.marked(code) for code in codes)
    return [*before, *(each for each in kept if each is not None)]


def _new(marked: sketch_marks.Marks, folder: Folder, asked: Asked) -> list[NewView]:
    """Each view of the page drawn for this request, with those its hand-back says it followed or
    was changed from. One whose code is wrong is the sketcher's too, unless it is another
    request's."""
    told = as_mapping((folder.hand_back or {}).get(VIEWS))
    codes = dict.fromkeys(view.get(sketch_marks.VIEW) or "" for view in marked.views)
    found = []
    for given in codes:
        code = ids.read_view_code(given)
        if not given or (code is not None and code.request != asked.number):
            continue
        its = as_mapping(told.get(given))
        followed = [each for key in (FOLLOWS, CHANGED_FROM) for each in as_list(its.get(key))]
        found.append(NewView(given, tuple(dict.fromkeys(map(str, followed)))))
    return found
