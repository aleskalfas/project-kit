"""The lines a product's sketch requests take in the read-only commands, `show` and `status`
(product-development DEC-007 point 5; DEC-002 point 11): the open requests of a product, each with
what it asks for and whether a sketcher was started on it; and one request, with what it serves, its
question, the elements it names and those they bring, its annotations and behaviour notes, its
states and each start of a sketcher. Each is worked out from the files and never stored, and
returned as lines for the command to print."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from _lib import element_lines, ids, kinds, shaping
from _lib import sketch_requests as requests
from _lib.copies import line as _line
from _lib.model import Holdings, Record
from _lib.reading import as_list, as_text
from _lib.record_lines import count as _count


def open_lines(held: Holdings, product: str, indent: str) -> list[str]:
    """The lines that list the open sketch requests of `product`; none where it has none."""
    found = requests.open_ones(held, product)
    if not found:
        return []
    lines = [f"{indent}open sketch requests:"]
    for request_id, record in found.items():
        data = record.data
        begun = requests.starts(data)
        last = (
            f"{begun[-1].get(requests.SKETCHER, '')} started {begun[-1].get(shaping.AT, '')}"
            if begun
            else "no sketcher started yet"
        )
        lines.append(
            f"{indent}  {request_id}  a {data.get(requests.KIND, '')}: {_question(data)}  "
            f"(serves {requests.served(data)}; {last})"
        )
    return lines


def request_lines(held: Holdings, request_id: str, record: Record) -> list[str]:
    """The lines `show` gives the sketch request `record`: everything it asks for, its states and
    its starts."""
    data = record.data
    named = ids.named(request_id)
    product = named.product if named is not None and named.product else ""
    lines = [
        f"{request_id}  a request for a {data.get(requests.KIND, '')}, "
        f"{shaping.called(requests.state(data))}",
        f"  the sketch's slug: {data.get(requests.SKETCH_SLUG, '')}",
        *purpose_lines(held, data),
        "  elements to draw:",
    ]
    asked = kinds.DRAWS.ids(data)
    lines += [f"    {element_lines.listed_by_id(held, each)}" for each in asked]
    contained = [
        element for element in requests.brought(held, product, data) if element not in asked
    ]
    lines.append("  which bring with them:" if contained else "  which bring no other element")
    lines += [f"    {element_lines.listed_by_id(held, each)}" for each in contained]
    annotations = requests.annotations(data)
    lines.append("  annotations:" if annotations else "  annotations: none asked for")
    lines += [f"    {_numbered(each)}" for each in annotations]
    notes = requests.notes(data)
    lines.append("  behaviour notes:" if notes else "  behaviour notes: none")
    for note in notes:
        lines.append(f"    {_numbered(note)}")
        lines.append(f"      names {', '.join(kinds.INVOLVES.ids(note))}")
    lines.append("  states, the latest last:")
    lines += [f"    {_state(each)}" for each in shaping.states(data)]
    starts = requests.starts(data)
    lines.append("  sketchers started, the latest last:" if starts else "  sketchers started: none")
    for start in starts:
        kept = _count(len(as_list(start.get(requests.BROUGHT))), "element", "elements")
        lines.append(
            f"    {start.get(requests.SKETCHER, '')}{element_lines.because(start)}, with the words "
            f"of {kept} as they stood"
        )
    return lines


def purpose_lines(held: Holdings, data: Mapping[str, Any]) -> list[str]:
    """The lines that say what the request `data`, and so its sketch, serves, and its question."""
    return [f"  serves: {_serves(held, data)}", f"  question: {_question(data)}"]


def _state(state: shaping.State) -> str:
    """A state of a request, with who set it, or, where a save did, what it made."""
    if state.name != requests.FULFILLED:
        return f"{shaping.called(state.name)}{element_lines.because(state.entry)}"
    made = ", ".join(requests.MADE_IN.ids(state.entry))
    cited = ids.version_cited(made, state.entry.get(requests.VERSION, ""))
    return f"fulfilled by {cited} ({state.entry.get(shaping.AT, '')})"


def _question(data: Mapping[str, Any]) -> str:
    return _line(as_text(data.get(requests.QUESTION)) or "")


def _numbered(entry: Mapping[str, Any]) -> str:
    return f"{entry.get(requests.NUMBER, '')}. {_line(as_text(entry.get(requests.WORDS)) or '')}"


def _serves(held: Holdings, data: Mapping[str, Any]) -> str:
    """What the request `data` serves, with the question of the shaping point or the idea of the
    variation it names."""
    served = requests.served(data) or ""
    hit = held.find(served)
    if hit is None:
        return f"{served}, the product as a whole" if served in held.products else served
    words = as_text(hit.record.data.get(shaping.QUESTION)) or as_text(
        hit.record.data.get(shaping.IDEA)
    )
    return f"{served}, {_line(words or '')}"
