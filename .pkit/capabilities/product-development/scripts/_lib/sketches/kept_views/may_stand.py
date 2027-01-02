"""Which views no new version of a sketch may place, and why (product-development DEC-008 point 7,
"What may still be placed"), worked out each time from the element tree and the kept views, here
alone: a retired view; one that shows an element since retired, or one the element whose view it
stands in neither contains nor takes over, or no longer does (DEC-021 point 3); and one that holds
either at any depth. A confirmation changes nothing of it. Any other view may stand, one that needs
a look among them."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from _lib.common import ids
from _lib.records.elements.element_values import Element
from _lib.sketches import sketches
from _lib.sketches.drawn_on import Known
from _lib.sketches.sketches import Part


def why_not(
    code: str, drawn: Sequence[Part], tree: Mapping[int, Element], views: Known
) -> str | None:
    """Why the view `code`, which stands among the parts `drawn` of a sketch or of its own page, may
    stand in no new version, as a finding says it of the view, or None where it may."""
    kept = views.kept.get(code)
    if kept is not None and kept.retired:
        return "it is retired"
    own = ids.read_view_code(code)
    element = tree.get(own.element) if own is not None else None
    if element is not None and element.retired:
        return f"it draws `{element}`, which is retired"
    drawn_as = sketches.drawn_as_parts_in(drawn, code)
    for (right_around, part), around in zip(sketches.held_in(drawn, code), drawn_as, strict=True):
        shown, holder = tree.get(part.element or 0), tree.get(right_around or 0)
        if shown is None or shown.retired:
            return f"it shows `{shown or ids.drawn_number(part.element or 0)}`, which is retired"
        above = (tree.get(each) for each in around)
        given_up = next((each for each in above if each and shown.number in each.without), None)
        if given_up is not None:
            return f"it shows `{shown}`, which `{given_up}` does not take over"
        if holder is None or shown.number not in holder.may_show:
            return f"it shows `{shown}`, which `{holder}` contains no longer"
        inside = views.kept.get(part.view or "")
        if inside is not None and inside.retired:
            return f"it holds the view `{part.view}`, which is retired"
    return None
