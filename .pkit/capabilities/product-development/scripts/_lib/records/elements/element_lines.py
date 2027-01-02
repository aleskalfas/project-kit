"""The lines a product's elements take in the read-only commands, `show` and `status` (DEC-007 point
3): the element tree, each element under the one that contains it, with its mark and what it is for;
and what is said about one element: its name and former names, its mark and what it stands for, its
purpose, how it works, what it acts on and what acts on it, what it is a kind of, what it takes over
and its own kinds (DEC-021 point 3), its container and what it contains, its states, its history,
and the shaping points and product choices that name it (DEC-007 point 4). The sketch requests that
name it are `sketch_request_lines`'. Each is worked out from the files and never stored, and
returned as lines for the command to print."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from _lib.common import ids
from _lib.common.model import Holdings, Record
from _lib.common.phrasing import count as _count
from _lib.common.phrasing import line as _line
from _lib.common.reading import as_list, as_mapping, as_text
from _lib.records import kinds
from _lib.records.elements import (
    acts_on,
    acts_on_lines,
    elements,
    kind_of,
    kind_of_lines,
    taken_over,
)
from _lib.records.shaping import shaping

#: How the history names what changed, by the key it changed.
_CHANGED = {
    elements.NAME: "renamed",
    elements.PURPOSE: "purpose changed",
    elements.HOW_IT_WORKS: "how it works changed",
    acts_on.ACTS_ON: "what it acts on changed",
    elements.CONTAINER: "moved in the tree",
    kind_of.KIND_OF: "what it is a kind of changed",
    kind_of.IN_PLACE_OF: "what it stands in place of changed",
    kind_of.LEAVES_OUT: "what it leaves out changed",
    kind_of.NOT_BUILT: "whether it is built by itself changed",
    elements.MARK: "mark moved",
    elements.STANDS_FOR: "what it stands for changed",
}


def status_lines(held: Holdings, product: str, indent: str) -> list[str]:
    """The lines `status` gives a product's elements: how many it holds by their mark, how many are
    retired, then its tree; none where it holds none."""
    found = [record.data for record in elements.of_product(held, product).values()]
    if not found:
        return []
    marked = {
        mark: sum(each.get(elements.MARK) == mark for each in found) for mark in elements.MARKS
    }
    retired = sum(elements.is_retired(each) for each in found)
    said = [f"{marked[elements.PRODUCT]} product", f"{marked[elements.SCENE]} scene"]
    said += [f"{retired} of them retired"] if retired else []
    return [
        f"{indent}element tree: {_count(len(found), 'element', 'elements')}, {', '.join(said)}",
        *_tree(held, product, f"{indent}  "),
        *acts_on_lines.of_product(held, product, indent),
        *kind_of_lines.of_product(held, product, indent),
    ]


def product_lines(held: Holdings, product: str, indent: str) -> list[str]:
    """The lines `show` gives a product's element tree, what acts on what in it, and which are a
    kind of which."""
    tree = _tree(held, product, f"{indent}  ")
    if not tree:
        return [f"{indent}element tree: none yet"]
    return [
        f"{indent}element tree:",
        *tree,
        *acts_on_lines.of_product(held, product, indent),
        *kind_of_lines.of_product(held, product, indent),
    ]


def element_lines(held: Holdings, element_id: str, record: Record) -> list[str]:
    """The lines `show` gives the element `record`, whatever name `element_id` asks for it by:
    all that the product's shaping and choices say of it (DEC-007 point 4)."""
    data = record.data
    current = str(data["id"])
    lines = [f"{current}  {_marked(data)}"]
    former = elements.former_names(data)
    if former:
        lines.append(f"  formerly: {', '.join(former)}")
    stood = as_mapping(data.get(elements.STANDS_FOR))
    if stood:
        lines.append(f"  stands for: {_stands_for(held, stood)}")
    read = taken_over.words(held, data)
    for key, field in kinds.ELEMENT.fields.items():
        said = read.get(key)
        words = as_text(said.value) if said is not None else None
        whose = kind_of_lines.told_from(said.taken_from) if said is not None else ""
        lines.append(f"  {field.label}{whose}: {_line(words) if words else 'not written yet'}")
    lines += acts_on_lines.of_element(held, current, record)
    lines += kind_of_lines.of_element(held, current, record)
    lines.append(f"  contained by: {elements.container_of(held, data) or 'nothing'}")
    inside = elements.contained(held, current)
    lines.append("  contains:" if inside else "  contains: nothing")
    lines += [f"    {each}" for each in inside]
    lines.append("  states, the latest last:")
    lines += [f"    {each.name}{because(each.entry)}" for each in shaping.states(data)]
    history = elements.history(data)
    lines.append("  history, the latest last:" if history else "  history: no change yet")
    for entry in history:
        lines += _entry(entry)
    naming = elements.naming(held, current)
    lines.append("  named by:" if naming else "  named by: no shaping point or product choice")
    for record_id, each in naming.items():
        named = ids.named(record_id)
        kind = ids.spoken(named.kind) if named is not None else ""
        said = as_text(each.data.get(shaping.QUESTION)) or as_text(each.data.get("title")) or ""
        lines.append(f"    {record_id}  {kind}: {_line(said)}")
    return lines


def concerned(held: Holdings, data: Mapping[str, Any], indent: str) -> list[str]:
    """The lines that list the elements the shaping point or the product choice `data` concerns,
    each with its mark and what it is for, and those it no longer does, each with why; none where it
    never named one."""
    named = kinds.CONCERNS.ids(data)
    lines = [f"{indent}concerns:"] if named else []
    lines += [f"{indent}  {listed_by_id(held, each)}" for each in named]
    for entry in map(as_mapping, as_list(data.get(elements.DROPPED))):
        dropped = ids.referred(entry.get(elements.ELEMENT), ids.ELEMENT_NAMESPACE)
        lines.append(f"{indent}no longer concerns {dropped}{because(entry)}")
    return lines


def _tree(held: Holdings, product: str, indent: str) -> list[str]:
    return [
        f"{indent}{'  ' * each.depth}{_listed(held, each.record)}"
        for each in elements.tree(held, product)
    ]


def listed_by_id(held: Holdings, element_id: str) -> str:
    """The line the element `element_id` takes in a list of those a record names."""
    record = held.element(element_id)
    return _listed(held, record) if record is not None else f"{element_id}  (not held)"


def _listed(held: Holdings, record: Record) -> str:
    """The line an element takes in a list, with what it is for in its own words or those it takes
    over."""
    purpose = taken_over.as_read(held, record.data).get(elements.PURPOSE)
    return listed(record, as_text(purpose) or "")


def listed(record: Record, purpose: str) -> str:
    """The line an element takes in a list: its id, its mark, whether it is retired, and what it is
    for, `purpose`, which in a sketch request `sketch_element_words` tells."""
    data = record.data
    retired = ", retired" if elements.is_retired(data) else ""
    return f"{data.get('id', '')}  {data.get(elements.MARK, '')}{retired}: {_line(purpose)}"


def _marked(data: Mapping[str, Any]) -> str:
    retired = ", retired" if elements.is_retired(data) else ""
    return f"a {data.get(elements.MARK, '')} element{retired}"


def _stands_for(held: Holdings, stood: Mapping[str, Any]) -> str:
    """What a scene element stands for, with the title of the factor or the principle it names."""
    hit = next((held.find(each) for each in kinds.STANDS_FOR.ids(stood)), None)
    titled = f", {hit.record.data.get('title', '')}" if hit is not None else ""
    return f"{elements.stood_said(stood)}{titled}"


def _entry(entry: Mapping[str, Any]) -> list[str]:
    """The lines an entry of an element's history takes: what changed, why, who and when, then what
    stood before under each."""
    was = as_mapping(entry.get(elements.BEFORE))
    changed = [str(each) for each in as_list(entry.get(elements.CHANGED))]
    said = " and ".join(_CHANGED.get(each, f"{each} changed") for each in changed)
    lines = [f"    {said}{because(entry)}"]
    return lines + [f"      before: {_was(key, was)}" for key in changed]


def _was(key: str, was: Mapping[str, Any]) -> str:
    """What stood under `key` before a change."""
    if was.get(key) is None:
        return "nothing"
    if key == elements.CONTAINER:
        return f"contained by {kinds.CONTAINER.said(was)}"
    if key == elements.STANDS_FOR:
        return f"standing for {elements.stood_said(as_mapping(was[key]))}"
    if key in kind_of.KEYS:
        return kind_of.said(key, was[key])
    if key == acts_on.ACTS_ON:
        return acts_on.said(was[key])
    return _line(str(was[key]))


def because(entry: Mapping[str, Any]) -> str:
    """Why a state was set or a change was made, where the entry says, who made it and when."""
    why = as_text(entry.get(shaping.WHY))
    said = f", because {_line(why)}" if why else ""
    return f"{said} ({entry.get('by', '')}, {entry.get(shaping.AT, '')})"
