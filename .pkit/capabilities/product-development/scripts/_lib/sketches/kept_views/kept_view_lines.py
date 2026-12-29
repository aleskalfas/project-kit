"""The lines a product's kept views take in the read-only command `show` (product-development
DEC-007 point 4; DEC-008 points 3 and 7): those of an element, kept and retired, each with what
shows it, whether a new sketch may place it, and why not, and whether it is drawn in an earlier
style than the product's; and one view, with all its file says of it. Each is worked out from the
files and never stored, and returned as lines for the command to print."""

from __future__ import annotations

from collections.abc import Mapping

from _lib.common import ids, layout
from _lib.common.model import Holdings, Record
from _lib.common.phrasing import line as _line
from _lib.common.reading import as_list, as_mapping, as_text
from _lib.records.elements import element_lines, element_values
from _lib.records.elements.element_values import Element
from _lib.records.shaping import shaping
from _lib.sketches import drawn_on, sketch_lines, sketch_looks, sketches
from _lib.sketches.drawn_on import Known
from _lib.sketches.kept_views import kept_views, may_stand
from _lib.sketches.kept_views.kept_views import View
from _lib.sketches.saving import sketch_folder


def of_element(held: Holdings, element_id: str, indent: str) -> list[str]:
    """The lines that list the views kept of the element `element_id`, its collection first, then
    those retired; none in a product that keeps no view."""
    numbered, named = ids.read_numbered(element_id), ids.named(element_id)
    if numbered is None or named is None or named.product is None:
        return []
    known = drawn_on.known(held, named.product)
    if not known.kept:
        return []
    own = [view for view in known.kept.values() if view.id.code.element == numbered.number]
    if not own:
        return [f"{indent}kept views: none"]
    tree = element_values.of_product(held, named.product)
    lines = []
    for head, retired in (("kept views, its collection:", False), ("views retired:", True)):
        found = [view for view in own if view.retired is retired]
        lines += [f"{indent}{head}"] if found else []
        for view in found:
            lines.append(f"{indent}  {view.id}  {_line(view.shows)}")
            lines += _standing(held, view, known, tree, f"{indent}    ")
    return lines


def view_lines(held: Holdings, view_id: str, record: Record) -> list[str]:
    """The lines `show` gives the kept view `record`, whatever names `view_id` asks for it by."""
    view = View.of(record)
    data = view.data
    known = drawn_on.known(held, view.id.product)
    tree = element_values.of_product(held, view.id.product)
    retired = ", retired" if view.retired else ""
    lines = [
        f"{view.id}  a kept view{retired}",
        f"  shows: {_line(view.shows)}",
        f"  code: {view.code}",
        f"  draws: {element_lines.listed_by_id(held, view.id.element)}",
        f"  kept from: {data.get(kept_views.CAME_FROM, '')}",
        *sketch_lines.drawn_from_lines(data, "  "),
        *(f"  needs a look: {each.said()}" for each in sketch_looks.reasons(held, data, known)),
        *_standing(held, view, known, tree, "  "),
        *sketch_lines.decided_lines(data),
    ]
    for entry in map(as_mapping, as_list(data.get(kept_views.CORRECTIONS))):
        before = as_mapping(entry.get("before"))
        said = "; ".join(
            f"{what} {_line(as_text(before[key]) or '')}"
            for key, what in ((sketch_folder.SHOWS, "words"), (kept_views.SHORT, "short name"))
            if key in before
        )
        lines.append(f"  corrected{element_lines.because(entry)}, before: {said}")
    lines.append("  parts, each with the element it shows:")
    for part in sketches.parts(data):
        shown = tree.get(part.element or 0)
        lines.append(f"    {'  ' * len(part.within)}{part.cited}  {shown or '(not held)'}")
    return [*lines, f"  page: {layout.view_page_path(record.rel)}"]


def _standing(
    held: Holdings, view: View, known: Known, tree: Mapping[int, Element], indent: str
) -> list[str]:
    """Why `view` was retired, or else why no new sketch may place it, where that is so; and each
    sketch, by its latest version, and each other kept view that shows it."""
    state = shaping.latest(view.data)
    lines = []
    if view.retired and state is not None:
        lines.append(f"{indent}retired{element_lines.because(state.entry)}")
    else:
        why = may_stand.why_not(view.code, sketches.parts(view.data), tree, known)
        lines += [f"{indent}no new sketch may place it: {why}"] if why is not None else []
    shown_by = [
        *(
            f"{sketch_id}{', set aside' if sketches.is_set_aside(record.data) else ''}"
            for sketch_id, record in sketches.of_product(held, view.id.product).items()
            if view.code in drawn_on.drawing(record.data).views
        ),
        *(
            f"{other.id}{', retired' if other.retired else ''}"
            for other in known.kept.values()
            if other.code != view.code and view.code in drawn_on.drawing(other.data).views
        ),
    ]
    return [*lines, f"{indent}shown by: {', '.join(shown_by) or 'nothing'}"]
