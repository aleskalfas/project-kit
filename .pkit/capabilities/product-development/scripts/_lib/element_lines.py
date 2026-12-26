"""The lines a product's elements take in the read-only commands, `show` and `status` (DEC-007 point
3): the element tree, each element under the one that contains it, with its mark and what it is for;
and what is said about one element: its name and former names, its mark and what it stands for, its
purpose, how it works, its container and what it contains, its states, its history, the shaping
points and product choices that name it, and the sketch requests that do, each with its behaviour
notes that name it (DEC-007 points 4 and 5). Each is worked out from the files and never stored, and
returned as lines for the command to print."""

from __future__ import annotations

from collections.abc import Collection, Mapping
from typing import Any

from _lib import elements, ids, kinds, shaping, sketch_requests, sketch_versions
from _lib.copies import line as _line
from _lib.model import Holdings, Record
from _lib.reading import as_list, as_mapping, as_text
from _lib.record_lines import count as _count

#: How the history names what changed, by the key it changed.
_CHANGED = {
    elements.NAME: "renamed",
    elements.PURPOSE: "purpose changed",
    elements.HOW_IT_WORKS: "how it works changed",
    elements.CONTAINER: "moved in the tree",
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
    ]


def product_lines(held: Holdings, product: str, indent: str) -> list[str]:
    """The lines `show` gives a product's element tree."""
    tree = _tree(held, product, f"{indent}  ")
    return [f"{indent}element tree:", *tree] if tree else [f"{indent}element tree: none yet"]


def element_lines(held: Holdings, element_id: str, record: Record) -> list[str]:
    """The lines `show` gives the element `record`, whatever name `element_id` asks for it by:
    everything said about it (DEC-007 point 4)."""
    data = record.data
    current = str(data["id"])
    lines = [f"{current}  {_marked(data)}"]
    former = elements.former_names(data)
    if former:
        lines.append(f"  formerly: {', '.join(former)}")
    stood = as_mapping(data.get(elements.STANDS_FOR))
    if stood:
        lines.append(f"  stands for: {_stands_for(held, stood)}")
    for key, field in kinds.ELEMENT.fields.items():
        words = as_text(data.get(key))
        lines.append(f"  {field.label}: {_line(words) if words else 'not written yet'}")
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
    return [*lines, *_requests(held, current)]


def _requests(held: Holdings, element_id: str) -> list[str]:
    """The lines that list the sketch requests that name the element `element_id`, each with its
    state, its question and each of its behaviour notes that names the element."""
    found = sketch_requests.naming(held, element_id)
    lines = ["  sketch requests naming it:" if found else "  sketch requests naming it: none"]
    for request_id, record in found.items():
        state = shaping.called(sketch_requests.state(record.data))
        purpose = sketch_versions.purpose(held, record.data)
        question = _line(as_text(purpose.get(sketch_requests.QUESTION)) or "")
        aside = _set_aside(held, record)
        lines.append(f"    {request_id}  {state}: {question}")
        for note in sketch_requests.notes_naming(record.data, element_id):
            words = _line(as_text(note.get(sketch_requests.WORDS)) or "")
            number = note.get(sketch_requests.NUMBER, "")
            gone = ", set aside" if number in aside else ""
            lines.append(f"      behaviour note {number}{gone}: {words}")
    return lines


def _set_aside(held: Holdings, request: Record) -> Collection[int]:
    """The numbers of the notes set aside of the sketch `request` made a version of, if any."""
    state = shaping.latest(request.data)
    made = sketch_requests.MADE_IN.ids(state.entry) if state is not None else []
    sketch = held.of_kind(ids.SKETCH_NAMESPACE).get(made[0]) if made else None
    return sketch_versions.aside(sketch.data) if sketch is not None else ()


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
        f"{indent}{'  ' * each.depth}{listed(each.record)}" for each in elements.tree(held, product)
    ]


def listed_by_id(held: Holdings, element_id: str) -> str:
    """The line the element `element_id` takes in a list of those a record names."""
    record = held.element(element_id)
    return listed(record) if record is not None else f"{element_id}  (not held)"


def listed(record: Record) -> str:
    """The line an element takes in a list: its id, its mark, whether it is retired, and what it is
    for."""
    data = record.data
    retired = ", retired" if elements.is_retired(data) else ""
    purpose = _line(as_text(data.get(elements.PURPOSE)) or "")
    return f"{data.get('id', '')}  {data.get(elements.MARK, '')}{retired}: {purpose}"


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
    return _line(str(was[key]))


def because(entry: Mapping[str, Any]) -> str:
    """Why a state was set or a change was made, where the entry says, who made it and when."""
    why = as_text(entry.get(shaping.WHY))
    said = f", because {_line(why)}" if why else ""
    return f"{said} ({entry.get('by', '')}, {entry.get(shaping.AT, '')})"
