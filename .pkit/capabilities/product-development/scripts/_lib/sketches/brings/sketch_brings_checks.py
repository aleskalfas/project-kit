"""What the check finds broken in what a sketch request brings of the real things its elements take
after, as errors, whether a command or a hand edit wrote it (product-development DEC-016 point 2;
DEC-002 point 11): a request whose file of it is missing; and in such a file an element, a used
thing or a model the product does not hold, or one of another product, and an
element that shows another real thing there than its request says. What it says of a thing is
as it was let through, and is held to nothing: whether a sketcher may still be given it is the
start's to say. Each finding's label is listed in the README's "The check"."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

from _lib.common import ids
from _lib.common.findings import ERROR, Finding
from _lib.common.model import Holdings, Record
from _lib.common.reading import as_list, as_text
from _lib.real_use.models import field_model_checks, field_models
from _lib.real_use.takes_after import field_said, takes_after_brought, takes_after_checks
from _lib.real_use.takes_after.field_said import Field
from _lib.records.elements import elements
from _lib.sketches.real_words import real_word_file
from _lib.sketches.requests import sketch_requests as requests


def findings(root: Path, held: Holdings) -> list[Finding]:
    """Every finding of what the location's sketch requests bring."""
    found = [*_missing(held), *_of_none(held)]
    fields: dict[str, Field] = {}
    for request_id, record in held.brought.items():
        named = ids.named(request_id)
        if named is None or named.product is None:
            continue
        if named.product not in fields:
            fields[named.product] = field_said.of_product(root, held, named.product)
        found += _named(held, fields[named.product], record)
        found += _real(held, fields[named.product], record)
        found += _otherwise(held, fields[named.product], request_id, record)
    return found


def _missing(held: Holdings) -> Iterator[Finding]:
    """Each request that names a file of what it brings that the location does not hold."""
    for request_id, record in held.of_kind(ids.SKETCH_REQUEST_NAMESPACE).items():
        named = requests.takes_after(record.data)
        if named is not None and request_id not in held.brought:
            message = (
                f"the sketch request `{request_id}` brings what its elements take after in "
                f"`{named}`, and that file is missing: restore it from version control"
            )
            place = f"{record.rel}#/{requests.TAKES_AFTER}"
            yield Finding(ERROR, place, message, "takes-after")


def _of_none(held: Holdings) -> Iterator[Finding]:
    """Each such file where the location holds no sketch request at all, which the core's data
    validation only warns of."""
    if held.of_kind(ids.SKETCH_REQUEST_NAMESPACE):
        return
    for request_id, record in held.brought.items():
        named = ids.reference(ids.SKETCH_REQUEST_NAMESPACE, request_id)
        message = (
            f"it holds what `{named}` brings of what its elements take after, and the location "
            f"holds no sketch request"
        )
        place = f"{record.rel}#/{takes_after_brought.REQUEST}"
        yield Finding(ERROR, place, message, "serves")


def _named(held: Holdings, field: Field, record: Record) -> Iterator[Finding]:
    """Each element, used thing and model the file `record` names that its product does not
    hold."""
    present = elements.by_number(held, field.product)
    for each in takes_after_brought.read(record, field):
        at = f"{record.rel}#{each.at}"
        if each.element not in present:
            message = (
                f"it brings what the element {each.element} takes after, and the product "
                f"`{field.product}` holds no element of that number"
            )
            yield Finding(ERROR, f"{at}/{takes_after_brought.ELEMENT}", message, "refers")
        for thing in dict.fromkeys((each.thing, *(line.thing for line in each.lines))):
            wrong = takes_after_checks.wrong_thing(field, thing)
            if wrong is not None:
                place = f"{at}/{takes_after_brought.USED_THING}"
                yield Finding(ERROR, place, f"it brings what is said of {wrong.said}", wrong.label)
        for model in dict.fromkeys((*each.models, *_models(each))):
            wrong = field_model_checks.wrong(field.models, field.product, model)
            if wrong is not None:
                place = f"{at}/{field_models.MODELS}"
                yield Finding(ERROR, place, f"it brings what is said of {wrong.said}", wrong.label)


def _otherwise(held: Holdings, field: Field, request_id: str, record: Record) -> Iterator[Finding]:
    """Each element of which the file `record` and its request say otherwise what real thing it
    shows, but where the request names one the product does not hold, which is a finding of its own.
    A file that holds no real thing is of a request written before any did."""
    request = held.of_kind(ids.SKETCH_REQUEST_NAMESPACE).get(request_id)
    brought = real_word_file.read(record)
    if request is None or not brought:
        return
    asked = {
        numbered.number: as_text(entry.get(requests.USED_THING))
        for entry in requests.real(request.data)
        for element_id in requests.IS_REAL.ids(entry)
        if (numbered := ids.read_numbered(element_id)) is not None
    }
    for each in brought:
        at = f"{record.rel}#{each.at}"
        if each.number not in asked:
            message = (
                f"it brings what the element {each.number} shows, which its request does not call "
                f"real"
            )
            yield Finding(ERROR, f"{at}/{takes_after_brought.ELEMENT}", message, "takes-after")
            continue
        shows = asked[each.number]
        if each.thing != shows and (
            shows is None or takes_after_checks.wrong_thing(field, shows) is None
        ):
            by_request = f"`{shows}`" if shows is not None else "no used thing"
            message = (
                f"it brings what is said of `{each.thing}` for the element {each.number}, which by "
                f"its request shows {by_request}"
            )
            yield Finding(ERROR, f"{at}/{takes_after_brought.USED_THING}", message, "takes-after")
    for number in sorted(asked.keys() - {each.number for each in brought}):
        message = f"it brings nothing of the element {number}, which its request calls real"
        yield Finding(ERROR, f"{record.rel}#/{real_word_file.REAL}", message, "takes-after")


def _real(held: Holdings, field: Field, record: Record) -> Iterator[Finding]:
    """Each element, used thing and model the file `record` names of a real thing that its product
    does not hold."""
    present = elements.by_number(held, field.product)
    for each in real_word_file.read(record):
        at = f"{record.rel}#{each.at}"
        if each.number not in present:
            message = (
                f"it brings what the element {each.number} shows, and the product "
                f"`{field.product}` holds no element of that number"
            )
            yield Finding(ERROR, f"{at}/{takes_after_brought.ELEMENT}", message, "refers")
        lines = (*each.lines, *each.dropped)
        named = (
            each.thing,
            *(line.thing for line in lines),
            *(o for line in lines for o in line.on),
        )
        for thing in dict.fromkeys(named):
            wrong = takes_after_checks.wrong_thing(field, thing)
            if wrong is not None:
                place = f"{at}/{takes_after_brought.USED_THING}"
                yield Finding(ERROR, place, f"it brings what is said of {wrong.said}", wrong.label)
        of_lines = (line.said(field).of for line in lines)
        models = (one.id for of in of_lines if of is not None for one in of.models)
        for model in dict.fromkeys((*map(str, as_list(each.models)), *models)):
            wrong = field_model_checks.wrong(field.models, field.product, model)
            if wrong is not None:
                place = f"{at}/{field_models.MODELS}"
                yield Finding(ERROR, place, f"it brings what is said of {wrong.said}", wrong.label)


def _models(brought: takes_after_brought.Brought) -> Iterator[str]:
    """The id of each model a line of `brought` is of, as the file gives it."""
    for line in brought.lines:
        if line.said is not None and line.said.of is not None:
            yield from (each.id for each in line.said.of.models)
