"""The lines a product's saved sketches take in the read-only commands, `show` and `status`
(product-development DEC-007 points 4 and 6; DEC-002 point 11): a product's sketches, and those
saved unopened; one sketch, gathered from its data file and its requests: what it serves, its
question, its notes, its parts, its annotations and its versions, each as it is cited; and the
sketches that show an element, with the parts that do. Each is worked out from the files and never
stored, and returned as lines for the command to print."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from _lib import (
    element_lines,
    elements,
    ids,
    kinds,
    layout,
    shaping,
    sketch_request_lines,
    sketches,
)
from _lib import sketch_requests as requests
from _lib.copies import line as _line
from _lib.model import Holdings, Record
from _lib.reading import as_text


def product_lines(held: Holdings, product: str, indent: str) -> list[str]:
    """The lines that list the sketches of `product`; none where it has none."""
    found = sketches.of_product(held, product)
    if not found:
        return []
    return [f"{indent}sketches:", *(f"{indent}  {_listed(held, *each)}" for each in found.items())]


def unopened_lines(held: Holdings, product: str, indent: str) -> list[str]:
    """The lines that list the sketches of `product` whose latest page no browser opened before it
    was saved, each with why; none where each was opened."""
    found = {
        sketch_id: sketches.latest(record.data)
        for sketch_id, record in sketches.of_product(held, product).items()
        if sketches.latest(record.data).get(sketches.OPENED) is False
    }
    if not found:
        return []
    return [
        f"{indent}sketches saved unopened, so nothing only an open page shows was looked for:",
        *(f"{indent}  {sketch_id}  {_why_not(version)}" for sketch_id, version in found.items()),
    ]


def showing_lines(held: Holdings, element_id: str, indent: str) -> list[str]:
    """The lines that list each sketch whose latest version shows the element `element_id`, with
    each part that does, as it is cited; none in a product with no sketch."""
    named = ids.named(element_id)
    if named is None or named.product is None or not sketches.of_product(held, named.product):
        return []
    found = sketches.showing(held, element_id)
    lines = [f"{indent}shown by:" if found else f"{indent}shown by: no sketch"]
    for sketch_id, parts in found.items():
        record = held.of_kind(ids.SKETCH_NAMESPACE)[sketch_id]
        lines.append(f"{indent}  {_listed(held, sketch_id, record)}")
        lines += [f"{indent}    {sketch_id}--{part.cited}" for part in parts]
    return lines


def sketch_lines(held: Holdings, sketch_id: str, record: Record) -> list[str]:
    """The lines `show` gives the sketch `record`: all it was asked, all it draws, and each of its
    versions."""
    data = record.data
    latest = sketches.latest(data)
    request = sketches.request_of(held, latest)
    asked = request.data if request is not None else {}
    lines = [f"{sketch_id}  a {asked.get(requests.KIND, 'sketch')}"]
    lines += sketch_request_lines.purpose_lines(held, asked)
    lines += _notes(sketch_id, asked)
    lines += _parts(held, sketch_id, latest)
    lines += _annotations(latest, asked)
    lines.append("  versions, the latest last:")
    for version in sketches.versions(data):
        lines += _version(sketch_id, version)
    return [*lines, f"  page: {layout.sketch_page_path(record.rel)}"]


def _listed(held: Holdings, sketch_id: str, record: Record) -> str:
    latest = sketches.latest(record.data)
    request = sketches.request_of(held, latest)
    asked = request.data if request is not None else {}
    question = _line(as_text(asked.get(requests.QUESTION)) or "")
    return (
        f"{sketch_id}  a {asked.get(requests.KIND, 'sketch')}: {question}  (serves "
        f"{requests.served(asked)}; version {latest.get(requests.NUMBER, '')}, saved "
        f"{latest.get(shaping.AT, '')})"
    )


def _notes(sketch_id: str, asked: Mapping[str, Any]) -> list[str]:
    notes = requests.notes(asked)
    lines = ["  behaviour notes:" if notes else "  behaviour notes: none"]
    for note in notes:
        cited = ids.sketch_note_cited(sketch_id, note.get(requests.NUMBER, ""))
        lines.append(f"    {cited}  {_line(as_text(note.get(requests.WORDS)) or '')}")
        lines.append(f"      names {', '.join(kinds.INVOLVES.ids(note))}")
    return lines


def _parts(held: Holdings, sketch_id: str, version: Mapping[str, Any]) -> list[str]:
    """Each part of `version`, as it is cited, those a view holds under the part that holds it, with
    the element it shows as that now stands."""
    named = ids.named(sketch_id)
    product = named.product if named is not None and named.product else ""
    tree = {
        numbered.number: record
        for element_id, record in elements.of_product(held, product).items()
        if (numbered := ids.read_numbered(element_id)) is not None
    }
    lines = ["  parts, each with the element it shows:"]
    for part in sketches.parts(version):
        element = tree.get(part.element or 0)
        shown = element_lines.listed(element) if element is not None else "(not held)"
        lines.append(f"    {'  ' * len(part.within)}{sketch_id}--{part.cited}  {shown}")
    return lines


def _annotations(version: Mapping[str, Any], asked: Mapping[str, Any]) -> list[str]:
    words = {each.get(requests.NUMBER): each for each in requests.annotations(asked)}
    drawn = sketches.annotations(version)
    lines = ["  annotations:" if drawn else "  annotations: none"]
    for number in drawn:
        said = _line(as_text(words.get(number, {}).get(requests.WORDS)) or "")
        lines.append(f"    {number}. {said}")
    return lines


def _version(sketch_id: str, version: Mapping[str, Any]) -> list[str]:
    cited = ids.version_cited(sketch_id, version.get(requests.NUMBER, ""))
    fulfilled = ", ".join(sketches.FULFILS.ids(version))
    opened = (
        "opened by the check"
        if version.get(sketches.OPENED)
        else f"not opened by the check: {_why_not(version)}"
    )
    sketcher = version.get(requests.SKETCHER) or "a sketcher its file does not name"
    return [
        f"    {cited}  drawn by {sketcher} for {fulfilled}, saved {version.get(shaping.AT, '')}",
        f"      {opened}",
    ]


def _why_not(version: Mapping[str, Any]) -> str:
    return _line(as_text(version.get(sketches.NOT_OPENED)) or "")
