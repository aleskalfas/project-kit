"""What a request's write puts down of what it brings (product-development DEC-016 point 2): a file
of its own beside the request, which the request names, holding for each link what the question
showed that the sketcher is given, and no more. And, of a statement of another model that a link did
not keep yet, that the link keeps it, since from then on the link is compared by it (point 4)."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from pathlib import Path, PurePosixPath
from typing import Any

from _lib.common import ids, layout
from _lib.common.model import Holdings, Record
from _lib.common.plain_text import one_line
from _lib.common.reading import as_list, as_mapping
from _lib.common.writes import Files
from _lib.real_use.places import field_place_lines
from _lib.real_use.takes_after import field_said, takes_after, takes_after_commits
from _lib.real_use.takes_after import takes_after_brought as brought
from _lib.real_use.takes_after.field_said import OfAThing
from _lib.real_use.takes_after.takes_after import Link
from _lib.records.shaping import shaping_writes
from _lib.sketches.brings import sketch_brings_lines
from _lib.sketches.brings.sketch_brings import Brings, ForLink, Line
from _lib.sketches.requests import sketch_requests as requests

_VERSION = 1


def put(files: Files, held: Holdings, request: Record, brings: Brings) -> Record:
    """Put into `files` what the new request `request` `brings`, in the file beside it, and return
    the request, naming that file; the request as it is where it brings nothing."""
    if not brings.links:
        return request
    request_id = str(request.data["id"])
    rel = layout.brought_path(request.rel)
    files.put_new(
        rel,
        {
            "pkit_schema": layout.TAKES_AFTER_BROUGHT,
            "schema_version": _VERSION,
            brought.REQUEST: ids.reference(ids.SKETCH_REQUEST_NAMESPACE, request_id),
            brought.TAKES_AFTER: [_link(each) for each in brings.links],
        },
    )
    named = Record(request.rel, {**request.data, requests.TAKES_AFTER: PurePosixPath(rel).name})
    files.put(named.rel, named.data)
    _keep_what_was_brought(files, held, shaping_writes.product_of(request_id), brings)
    return named


def beside(request: Record) -> str:
    """What the write of `request` says, after a space, of the file beside it; empty where there is
    none."""
    if requests.takes_after(request.data) is None:
        return ""
    return (
        f" What its sketcher is given of what its elements take after lies beside it, in "
        f"`{layout.brought_path(request.rel)}`."
    )


def waits(root: Path, held: Holdings, product: str, request: Record, brings: Brings) -> list[str]:
    """What to say of the files that the file beside `request` goes into one commit with: the
    request, and each that holds what it names and no commit does. Raises Refused where git does not
    say what is committed."""
    if not brings.links:
        return []
    links = [each.link for each in brings.links]
    rel = layout.brought_path(request.rel)
    return takes_after_commits.lines(root, held, product, rel, links, [request.rel])


def _link(of: ForLink) -> dict[str, Any]:
    link = of.link
    models = [each.id for each in link.models]
    meant = "; ".join(field_place_lines.called(each) for each in link.models)
    against = {each.name for each in of.against}
    lines = [
        {**_line(link, each), **({brought.GOES_AGAINST: True} if each.key in against else {})}
        for each in of.lines
    ]
    return {
        brought.ELEMENT: link.element,
        brought.USED_THING: link.thing.id,
        brought.NAME: field_place_lines.called(link.thing),
        **({brought.MODELS: models, brought.OF: meant} if models else {}),
        brought.TAKE: one_line(link.take),
        **({brought.LINES: lines} if lines else {}),
        brought.LINK: link.fingerprint().as_data(),
    }


def _line(link: Link, line: Line) -> dict[str, Any]:
    question = {brought.ASKED: line.asked, brought.QUESTION: line.words} if line.asked else {}
    if line.statement is None:
        assert line.nothing is not None, "a line with no statement says that nothing answers"
        return {**question, brought.NOTHING: line.nothing.nothing}
    statement = line.statement
    thing = statement.thing
    piece = {brought.USED_THING: thing.id, brought.NAME: field_place_lines.called(thing)}
    of = sketch_brings_lines.of_models(link, statement)
    # One set aside is told by the model that takes its place, as the question told it.
    models = {brought.MODELS: sorted(statement.said.models)} if statement.said.models else {}
    return {
        **question,
        brought.PART: statement.part,
        **(piece if thing.id != link.thing.id else {}),
        **field_said.statement_data(statement.said),
        **models,
        **({brought.OF: of} if of else {}),
    }


# --- what a link keeps of another model -----------------------------------------------------------


def _keep_what_was_brought(files: Files, held: Holdings, product: str, brings: Brings) -> None:
    """Have each link keep each statement of another model brought for it that it does not keep as
    the field now says it."""
    record = held.of_kind(ids.TAKES_AFTER_NAMESPACE)[ids.takes_after_id(product)]
    field = field_said.of_product(files.root, held, product)
    entries = [as_mapping(each) for each in as_list(record.data.get(takes_after.LINKS))]
    others = {
        each.link.at: {
            line.statement.said
            for line in each.lines
            if line.statement is not None and not line.statement.meant
        }
        for each in brings.links
    }
    for index, link in enumerate(takes_after.read(held, record.data, field)):
        kept = _with(link.said, field.says(link.thing.id), others.get(link.at, set()))
        if kept != link.said:
            entries[index] = {**entries[index], takes_after.SAID: field_said.as_data(kept)}
    files.put(record.rel, {**record.data, takes_after.LINKS: entries})


def _with(
    kept: tuple[OfAThing, ...], now: Iterable[OfAThing], others: Iterable[field_said.Said]
) -> tuple[OfAThing, ...]:
    """What a link kept, `kept`, with each statement of `now`, what the field says, that is one of
    `others` as a person is shown it, where the link keeps none like it."""
    wanted = frozenset(others)
    held: Mapping[str, OfAThing] = takes_after.by_thing(kept)
    found = dict(held)
    for each in now:
        before = held[each.thing.id].parts if each.thing.id in held else {}
        parts = {
            part: (
                *before.get(part, ()),
                *(
                    said
                    for said in each.parts.get(part, ())
                    if field_said.shown(said) in wanted and said not in before.get(part, ())
                ),
            )
            for part in field_said.PARTS
        }
        found[each.thing.id] = field_said.of_a_thing(each.thing, parts)
    return tuple(found.values())
