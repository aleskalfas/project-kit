"""The Markdown copy of a product's shaping, beside its records, for the person to read
(product-development DEC-006 point 8): where it was split from, where it was; its skeleton; each
variation tried, with its whole skeleton marked; the shaping points and the variations set aside;
and the variations folded in or split off, each with its latest state and why. It says that it is
generated and never edited, as a report's copy does (DEC-005 point 2). The commands that write a
product's shaping points and variations write it, and the check rebuilds it and warns of one that
differs, so both build it here, from the location's files and nothing else. It is no record: no
command reads it."""

from __future__ import annotations

from _lib.common import ids, layout
from _lib.common.model import Holdings, Record
from _lib.common.phrasing import block, generated_from, line
from _lib.common.reading import as_text
from _lib.records.shaping import shaping, shaping_lines
from _lib.records.shaping.shaping import State


def expected(held: Holdings) -> dict[str, str]:
    """The copy of the shaping of each product that holds a shaping point, a variation or the
    record of where it was split from, by its path, with the text it is built as."""
    found: dict[str, str] = {}
    for product in sorted(held.products):
        if has_shaping(held, product):
            found[layout.shaping_copy_path(held.location, product)] = of_product(held, product)
    return found


def has_shaping(held: Holdings, product: str) -> bool:
    """Whether `product` holds anything its shaping copy shows."""
    return bool(
        shaping.points_of(held, product)
        or shaping.variations(held, product)
        or ids.split_from_id(product) in held.of_kind(ids.SPLIT_FROM_NAMESPACE)
    )


def of_product(held: Holdings, product: str) -> str:
    """The copy of the shaping of `product`."""
    lines = [
        generated_from("this product's shaping points and variations, beside it"),
        "",
        f"# The shaping of `{product}`",
        "",
    ]
    origin = held.of_kind(ids.SPLIT_FROM_NAMESPACE).get(ids.split_from_id(product))
    if origin is not None:
        lines += [_origin(origin), ""]
    lines += [
        "## The skeleton",
        "",
        "What any version of the product does, and what every version must answer.",
        "",
    ]
    standing = shaping.standing(held, product)
    lines += [_point(point_id, record) for point_id, record in standing.items()] or ["None yet."]
    found = shaping.variations(held, product)
    tried = {
        variation_id: record
        for variation_id, record in found.items()
        if shaping.variation_state(held, variation_id) == shaping.TRIED
    }
    lines += ["", "## Variations tried"]
    if not tried:
        lines += ["", "None."]
    for variation_id, record in tried.items():
        lines += ["", *_tried(held, variation_id, record)]
    aside_points = {
        point_id: record
        for point_id, record in shaping.points_of(held, product).items()
        if _name(shaping.latest(record.data)) == shaping.SET_ASIDE
    }
    aside = {
        variation_id: record
        for variation_id, record in found.items()
        if shaping.variation_state(held, variation_id) == shaping.SET_ASIDE
    }
    lines += ["", "## Set aside", "", "Kept with why, so what was tried stays.", ""]
    lines += [_point(point_id, record) for point_id, record in aside_points.items()]
    lines += [_variation(variation_id, record) for variation_id, record in aside.items()]
    if not aside_points and not aside:
        lines.append("None.")
    ended = {
        variation_id: record
        for variation_id, record in found.items()
        if shaping.variation_state(held, variation_id) in shaping.ENDED
    }
    if ended:
        lines += ["", "## Folded in or split off", ""]
        lines += [_variation(variation_id, record) for variation_id, record in ended.items()]
    return "\n".join(lines) + "\n"


def _origin(record: Record) -> str:
    data = record.data
    return (
        f"Split off from the variation `{data.get(shaping.VARIATION, '')}` of the product "
        f"`{data.get(shaping.PRODUCT, '')}`, because {line(as_text(data.get(shaping.WHY)) or '')} "
        f"({data.get('by', '')}, {data.get(shaping.AT, '')})."
    )


def _tried(held: Holdings, variation_id: str, record: Record) -> list[str]:
    lines = [
        f"### `{variation_id}`",
        "",
        block(as_text(record.data.get(shaping.IDEA)) or ""),
        "",
        "Its whole skeleton:",
        "",
    ]
    placed = shaping.whole_skeleton(held, variation_id)
    if not placed:
        lines.append("None yet.")
    for each in placed:
        question = line(as_text(each.record.data.get(shaping.QUESTION)) or "")
        said = shaping_lines.said(each.state)
        if each.mark == shaping.REPLACED:
            lines.append(f"- Replaced by `{each.other}`: `{each.point}`, {question}")
        elif each.mark == shaping.OWN:
            replacing = f", replacing `{each.other}`" if each.other else ""
            lines.append(f"- Its own{replacing}: `{each.point}`, {question} {said}.")
        else:
            lines.append(f"- Shared: `{each.point}`, {question} {said}.")
    return lines


def _point(point_id: str, record: Record) -> str:
    question = line(as_text(record.data.get(shaping.QUESTION)) or "")
    state = shaping.latest(record.data)
    said = shaping_lines.said(state) if state is not None else "with no state"
    return f"- `{point_id}`: {question} {said[0].upper()}{said[1:]}."


def _variation(variation_id: str, record: Record) -> str:
    idea = line(as_text(record.data.get(shaping.IDEA)) or "")
    state = shaping.latest(record.data)
    said = shaping_lines.said(state) if state is not None else "with no state"
    return f"- The variation `{variation_id}`: {idea} {said[0].upper()}{said[1:]}."


def _name(state: State | None) -> str | None:
    return state.name if state is not None else None
