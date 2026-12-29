"""The lines a product's shaping takes in the read-only commands, `show` and `status` (DEC-006
points 3, 4 and 7; DEC-002 point 11): a shaping point's state in words; a product's skeleton and its
variations; the open shaping points of the skeleton and of each variation tried; a shaping point
with its question, options, states and what informs it; a variation with its whole skeleton, each
shaping point marked shared, replaced or its own; and where a product split off from a variation
came from. Each is worked out from the files and never stored, and returned as lines for the command
to print."""

from __future__ import annotations

from _lib.common import ids, layout
from _lib.common.model import Holdings, Record
from _lib.common.phrasing import count as _count
from _lib.common.phrasing import line as _line
from _lib.common.reading import as_text
from _lib.records import confirmation, record_looks
from _lib.records.elements import element_lines
from _lib.records.shaping import shaping
from _lib.records.shaping.shaping import Placed, State

#: How a whole skeleton marks each shaping point (DEC-006 point 4).
_MARKS = {shaping.SHARED: "shared", shaping.REPLACED: "replaced", shaping.OWN: "own"}


def said(state: State) -> str:
    """A state in words: its name and what it holds, who set it and when."""
    entry = state.entry
    why = as_text(entry.get(shaping.WHY))
    note = as_text(entry.get(shaping.NOTE))
    if state.name == shaping.SETTLED:
        words = f"settled: {entry.get(shaping.ANSWER, '')}{_because(why)}"
    elif state.name == shaping.OPEN:
        words = f"open{_because(why)}{f'; {_line(note)}' if note else ''}"
    elif state.name == shaping.SPLIT_OFF:
        words = f"split off as the product `{entry.get(shaping.PRODUCT, '')}`{_because(why)}"
    else:
        words = f"{shaping.called(state.name)}{_because(why)}"
    return f"{words} ({entry.get('by', '')}, {entry.get(shaping.AT, '')})"


def product_lines(held: Holdings, product: str, indent: str) -> list[str]:
    """The lines `show` gives a product's shaping: where it was split from, its skeleton, each
    shaping point with its state, and each variation with its state."""
    lines = _split_from(held, product, indent)
    skeleton = shaping.skeleton(held, product)
    lines.append(f"{indent}skeleton:" if skeleton else f"{indent}skeleton: none yet")
    for point_id, record in skeleton.items():
        lines.append(f"{indent}  {_listed_point(point_id, record)}")
    found = shaping.variations(held, product)
    lines.append(f"{indent}variations:" if found else f"{indent}variations: none yet")
    for variation_id, record in found.items():
        lines.append(f"{indent}  {_listed_variation(variation_id, record)}")
    return lines


def status_lines(held: Holdings, product: str, indent: str) -> list[str]:
    """The lines `status` gives a product's shaping: how many skeleton points and variations it
    holds, then the open shaping points of the skeleton and those of each variation tried
    (DEC-002 point 11); none where it holds no shaping point and no variation."""
    skeleton = shaping.skeleton(held, product)
    found = shaping.variations(held, product)
    if not skeleton and not found and not shaping.points_of(held, product):
        return []
    tried = {
        variation_id: record
        for variation_id, record in found.items()
        if shaping.variation_state(held, variation_id) == shaping.TRIED
    }
    variations = (
        f"{_count(len(found), 'variation', 'variations')}, {len(tried)} of them tried"
        if found
        else "no variation"
    )
    lines = [
        f"{indent}shaping: {_count(len(skeleton), 'skeleton point', 'skeleton points')}, "
        f"{variations}"
    ]
    lines += [f"{indent}  open in the skeleton: {each}" for each in _open(skeleton)]
    for variation_id in tried:
        own = {
            each.point: each.record
            for each in shaping.whole_skeleton(held, variation_id)
            if each.mark == shaping.OWN
        }
        lines += [f"{indent}  open in {variation_id}: {each}" for each in _open(own)]
    return lines


def point_lines(held: Holdings, point_id: str, record: Record) -> list[str]:
    """The lines `show` gives a shaping point: what it belongs to, its question, its options, what
    it replaces, what informs it, where it came from, its states, whether it needs a look and the
    person's confirmation that it still holds."""
    data = record.data
    belongs = shaping.variations_of(data)
    where = (
        "of the skeleton"
        if shaping.is_skeleton(held, data)
        else f"of the variation{'s' if len(belongs) > 1 else ''} {', '.join(belongs)}"
    )
    lines = [
        f"{point_id}  a shaping point {where}",
        f"  question: {data.get(shaping.QUESTION, '')}",
    ]
    options = shaping.options_of(data)
    lines.append("  options:" if options else "  options: none yet")
    lines += [f"    - {_line(each)}" for each in options]
    target = shaping.replaced(data)
    if target is not None:
        lines.append(f"  replaces: {target}")
    informing = [*shaping.explorations_of(data), *shaping.reports_of(data)]
    if informing:
        lines.append(f"  informed by: {', '.join(informing)}")
    lines += element_lines.concerned(held, data, "  ")
    came_from = as_text(data.get(shaping.CAME_FROM))
    if came_from:
        lines.append(f"  came from: {came_from}, in the product it was split from")
    lines.append("  states, the latest last:")
    for state in shaping.states(data):
        lines.append(f"    {said(state)}")
        qualities = shaping.qualities_of(state.entry)
        if state.name == shaping.SETTLED and qualities:
            lines.append(f"      answers the qualities {', '.join(qualities)}")
    for look in record_looks.of(held, ids.SHAPING_POINT_NAMESPACE, data):
        lines.append(f"  needs a look: {look.said()}")
    confirmed = confirmation.of(data)
    if confirmed is not None:
        lines.append(f"  still holds, {confirmed.said()}")
    return [*lines, _copy_line(held, point_id)]


def variation_lines(held: Holdings, variation_id: str, record: Record) -> list[str]:
    """The lines `show` gives a variation: its idea, its states and its whole skeleton, each
    shaping point marked shared, replaced, with what replaced it, or its own (DEC-006 point 4)."""
    state = shaping.latest(record.data)
    name = shaping.called(state.name if state is not None else None)
    lines = [
        f"{variation_id}  a variation, {name}",
        f"  idea: {_line(as_text(record.data.get(shaping.IDEA)) or '')}",
        "  states, the latest last:",
    ]
    lines += [f"    {said(each)}" for each in shaping.states(record.data)]
    placed = shaping.whole_skeleton(held, variation_id)
    lines.append("  whole skeleton:" if placed else "  whole skeleton: none yet")
    lines += [f"    {_placed(each)}" for each in placed]
    return [*lines, _copy_line(held, variation_id)]


def split_from_lines(held: Holdings, record_id: str, record: Record) -> list[str]:
    """The lines `show` gives the record of where a product split off from a variation came
    from."""
    data = record.data
    named = ids.named(data.get("id"))
    product = named.product if named is not None else ""
    return [
        f"{data.get('id', '')}  where the product {product} came from",
        f"  split off from the variation {data.get(shaping.VARIATION, '')} of the product "
        f"{data.get(shaping.PRODUCT, '')}",
        f"  why: {_line(as_text(data.get(shaping.WHY)) or '')}",
        f"  by: {data.get('by', '')}, {data.get(shaping.AT, '')}",
        _copy_line(held, record_id),
    ]


def _copy_line(held: Holdings, record_id: str) -> str:
    """Where the Markdown copy of the shaping of the product the record `record_id` belongs to
    lies."""
    named = ids.named(record_id)
    product = named.product if named is not None and named.product else ""
    return f"  copy: {layout.shaping_copy_path(held.location, product)}"


def _split_from(held: Holdings, product: str, indent: str) -> list[str]:
    record = held.of_kind(ids.SPLIT_FROM_NAMESPACE).get(ids.split_from_id(product))
    if record is None:
        return []
    return [
        f"{indent}split off from the variation {record.data.get(shaping.VARIATION, '')} of "
        f"the product {record.data.get(shaping.PRODUCT, '')}"
    ]


def _listed_point(point_id: str, record: Record) -> str:
    state = shaping.latest(record.data)
    name = state.name if state is not None else "no state"
    return f"{point_id}  {name}  {_line(as_text(record.data.get(shaping.QUESTION)) or '')}"


def _listed_variation(variation_id: str, record: Record) -> str:
    state = shaping.latest(record.data)
    name = state.name if state is not None else "no state"
    return f"{variation_id}  {name}  {_line(as_text(record.data.get(shaping.IDEA)) or '')}"


def _placed(placed: Placed) -> str:
    question = _line(as_text(placed.record.data.get(shaping.QUESTION)) or "")
    head = f"{_MARKS[placed.mark]:<9} {placed.point}  {placed.state.name}  {question}"
    if placed.mark == shaping.REPLACED:
        return f"{head}  (replaced by {placed.other})"
    if placed.mark == shaping.OWN and placed.other is not None:
        return f"{head}  (replaces {placed.other})"
    return head


def _open(points: dict[str, Record]) -> list[str]:
    return [
        f"{point_id}  {_line(as_text(record.data.get(shaping.QUESTION)) or '')}"
        for point_id, record in points.items()
        if (state := shaping.latest(record.data)) is not None and state.name == shaping.OPEN
    ]


def _because(why: str | None) -> str:
    return f", because {_line(why)}" if why else ""
