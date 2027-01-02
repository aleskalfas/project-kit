"""The lines a product's saved sketches take in the read-only commands, `show` and `status`
(product-development DEC-007 points 4 and 6; DEC-002 point 11): a product's sketches, and those
saved unopened; one sketch, gathered from its data file and its requests: what it serves, its
question, whether its latest request shows how it was or an idea, whether it is set aside or needs a
look, its notes, what that request said of each frame, its parts, what its views show, its
annotations and its versions, each as it is cited; and the sketches that show an element, with the
parts that do. Each is worked out from the files and never stored, and returned as lines for the
command to print."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

from _lib.common import ids, layout
from _lib.common.model import Holdings, Record
from _lib.common.phrasing import count
from _lib.common.phrasing import line as _line
from _lib.common.plain_text import plain
from _lib.common.reading import as_list, as_mapping, as_text
from _lib.real_use.places.field_places import Around
from _lib.records import kinds
from _lib.records.elements import element_lines, elements
from _lib.records.shaping import shaping
from _lib.sketches import sketch_looks, sketch_versions, sketches
from _lib.sketches.kept_views import kept_views
from _lib.sketches.real_words import real_word_file, real_word_offers, real_word_since
from _lib.sketches.requests import sketch_request_lines
from _lib.sketches.requests import sketch_requests as requests
from _lib.sketches.saving import sketch_folder

#: What is said of a sketch whose hand-back does not say so (DEC-016 point 3).
_UNREAD = "its sketcher did not say that it read what its request brings of real things"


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


def older_lines(root: Path, held: Holdings, product: str, indent: str) -> list[str]:
    """The lines that count and list the sketches of `product`, none set aside, of whose real things
    the research model says something else since their request brought its words: told, and asked
    about by nothing (DEC-020 point 5). None where there are none."""
    found = {
        sketch_id: request
        for sketch_id, record in sketches.of_product(held, product).items()
        if not sketches.is_set_aside(record.data)
        and (request := sketches.request_of(held, sketches.latest(record.data))) is not None
        and real_word_file.of_request(held, request.data)
    }
    if not found:
        return []
    research = real_word_offers.of_product(root, held, product)
    since = {
        sketch_id: real_word_since.named(held, request.data, changed)
        for sketch_id, request in found.items()
        if (changed := real_word_since.of_request(research, held, request.data))
    }
    if not since:
        return []
    many = count(len(since), "sketch", "sketches")
    return [
        f"{indent}{many} drawn from words the research model has changed since:",
        *(f"{indent}  {sketch_id}  {', '.join(names)}" for sketch_id, names in since.items()),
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


def sketch_lines(held: Holdings, sketch_id: str, record: Record, read_by: Around) -> list[str]:
    """The lines `show` gives the sketch `record`: all it was asked, all it draws, and each of its
    versions. `read_by` is what its product keeps of its field, which names the real things it
    shows."""
    data = record.data
    latest = sketches.latest(data)
    request = sketches.request_of(held, latest)
    asked = request.data if request is not None else {}
    purpose = sketch_versions.purpose_of(held, data)
    aside = ", set aside" if sketches.is_set_aside(data) else ""
    lines = [f"{sketch_id}  a {purpose.get(requests.KIND, 'sketch')}{aside}"]
    lines += sketch_request_lines.purpose_lines(held, purpose)
    lines += sketch_request_lines.shown_lines(asked, read_by)
    lines += [f"  needs a look: {each.said()}" for each in sketch_looks.reasons(held, data)]
    lines += decided_lines(data)
    lines += _notes(held, sketch_id, data)
    lines += sketch_request_lines.frame_lines(asked)
    lines += _parts(held, sketch_id, latest)
    lines += _views(held, sketch_id, latest)
    lines += _annotations(latest, asked)
    lines.append("  versions, the latest last:")
    for version in sketches.versions(data):
        lines += _version(sketch_id, version)
        if version.get(requests.NUMBER) != latest.get(requests.NUMBER):
            page = layout.sketch_page_path(record.rel, version.get(requests.NUMBER))
            lines.append(f"      page: {page}")
    return [*lines, f"  page: {layout.sketch_page_path(record.rel)}"]


def decided_lines(data: Mapping[str, Any]) -> list[str]:
    """What the person decided of the sketch or the kept view `data` since it was drawn: each state
    they set, each mark they made that a change broke it, and each time they said that it still
    holds."""
    return [
        *(
            f"  {shaping.called(each.name)}{element_lines.because(each.entry)}"
            for each in shaping.states(data)
        ),
        *(
            f"  mark {each.get(requests.NUMBER, '')}, broken by a change"
            f"{element_lines.because(each)}"
            for each in sketches.marks_of_a_break(data)
        ),
        *(
            f"  still holds, confirmed by {each.get('by', '')}, {each.get(shaping.AT, '')}: "
            f"{_line(as_text(each.get(sketches.BECAUSE)) or '')}"
            for each in map(as_mapping, as_list(data.get(sketches.CONFIRMATIONS)))
        ),
    ]


def _listed(held: Holdings, sketch_id: str, record: Record) -> str:
    latest = sketches.latest(record.data)
    asked = sketch_versions.purpose_of(held, record.data)
    aside = "set aside; " if sketches.is_set_aside(record.data) else ""
    question = _line(as_text(asked.get(requests.QUESTION)) or "")
    unread = f"; {_UNREAD}" if sketches.takes_after_unread(latest) else ""
    return (
        f"{sketch_id}  a {asked.get(requests.KIND, 'sketch')}: {question}  ({aside}serves "
        f"{requests.served(asked)}; version {latest.get(requests.NUMBER, '')}, saved "
        f"{latest.get(shaping.AT, '')}{unread})"
    )


def _notes(held: Holdings, sketch_id: str, data: Mapping[str, Any]) -> list[str]:
    """Each behaviour note of the sketch `data`, with why it was set aside, where it was."""
    notes = [note for _, note in sketch_versions.notes(held, sketches.versions(data))]
    aside = sketch_versions.aside(data)
    lines = ["  behaviour notes:" if notes else "  behaviour notes: none"]
    for note in notes:
        number = note.get(requests.NUMBER, "")
        cited = ids.sketch_note_cited(sketch_id, number)
        lines.append(f"    {cited}  {_line(as_text(note.get(requests.WORDS)) or '')}")
        lines.append(f"      names {', '.join(kinds.INVOLVES.ids(note))}")
        if number in aside:
            lines.append(f"      set aside{element_lines.because(aside[number])}")
    return lines


def _views(held: Holdings, sketch_id: str, version: Mapping[str, Any]) -> list[str]:
    """What each view of `version` shows: a kept one in the person's words, with its id, and any
    other in its sketcher's, with the views it was drawn from and what of it nobody described."""
    kept = kept_views.of_product(held, _product_of(sketch_id))
    placed = dict.fromkeys(part.view for part in sketches.parts(version))
    lines = [
        f"    {code}  kept as {kept[code].id}{', retired' if kept[code].retired else ''}: "
        f"{_line(kept[code].shows)}"
        for code in placed
        if code in kept
    ]
    lines = ["  views kept:", *lines] if lines else []
    told = as_mapping(version.get(sketches.VIEWS))
    unkept = {code: as_mapping(told[code]) for code in told if code not in kept}
    if unkept:
        lines.append("  views nobody kept, in the sketcher's words:")
    for code, words in unkept.items():
        lines.append(f"    {code}  {_line(plain(as_text(words.get(sketch_folder.SHOWS)) or ''))}")
        lines += drawn_from_lines(words, "      ")
    return lines


def drawn_from_lines(words: Mapping[str, Any], indent: str) -> list[str]:
    """What `words` say a view was drawn from, by code, and what of it nobody described."""
    its = kept_views.came_from(words)
    return [
        *([f"{indent}follows {', '.join(its.follows)}"] if its.follows else []),
        *([f"{indent}changed from {', '.join(its.changed_from)}"] if its.changed_from else []),
        *(
            f"{indent}nobody described: {_line(plain(str(each)))}"
            for each in as_list(words.get(sketch_folder.UNDESCRIBED))
        ),
    ]


def _product_of(sketch_id: str) -> str:
    named = ids.named(sketch_id)
    return named.product if named is not None and named.product else ""


def _parts(held: Holdings, sketch_id: str, version: Mapping[str, Any]) -> list[str]:
    """Each part of `version`, as it is cited, those a view holds under the part that holds it, with
    the element it shows as that now stands."""
    tree = elements.by_number(held, _product_of(sketch_id))
    made_for = sketches.request_of(held, version)
    request = made_for.data if made_for is not None else None
    lines = ["  parts, each with the element it shows:"]
    for part in sketches.parts(version):
        element = tree.get(part.element or 0)
        shown = (
            sketch_request_lines.listed(held, request, element)
            if element is not None
            else "(not held)"
        )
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
        *([f"      {_UNREAD}"] if sketches.takes_after_unread(version) else []),
    ]


def _why_not(version: Mapping[str, Any]) -> str:
    return _line(as_text(version.get(sketches.NOT_OPENED)) or "")
