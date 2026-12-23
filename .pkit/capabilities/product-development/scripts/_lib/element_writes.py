"""What the commands that write a product's elements share (product-development DEC-007 point 3):
the element a command acts on, told by its number; the name a new or a renamed element takes, which
no other element of the product has or had; what a scene element stands for, a factor of the
product's context or a group of its people in words; the elements that may contain it; a new
element as it starts, with who wrote it and the moment; a change, its history keeping what stood
before, why, who and the moment; the words a question puts to the person; and the write itself, on
their word."""

from __future__ import annotations

import argparse
from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any

from _lib import (
    acting,
    elements,
    ids,
    kinds,
    layout,
    numbering,
    recording,
    shaping,
    shaping_writes,
    writes,
)
from _lib.acting import Context
from _lib.model import Holdings, Record
from _lib.reading import as_list, as_mapping
from _lib.shaping_writes import quoted
from _lib.writes import Files, Refused


@dataclass(frozen=True)
class Acted:
    """The element a command acts on: the files it writes, the location's files, the element's
    record, and its id and product as they now stand."""

    files: Files
    held: Holdings
    record: Record
    id: str
    product: str


@contextmanager
def acting_on(ctx: Context, element_id: str) -> Iterator[Acted]:
    """The element whose number `element_id` gives, under the capability's lock. Raises Refused
    where the location holds none."""
    with numbering.locked(ctx.root):
        files = Files(ctx.root, writes.for_writing(ctx.root))
        held = recording.held(files)
        record = recording.found(held, element_id, [ids.ELEMENT_NAMESPACE]).record
        found = str(record.data["id"])
        yield Acted(files, held, record, found, shaping_writes.product_of(found))


# --- what an element may be ----------------------------------------------------------------------


def free_name(held: Holdings, product: str, name: str, own: str | None = None) -> str:
    """`name`, where an element of `product` may take it. Raises Refused for one of another form,
    or one that belongs, or belonged, to an element other than `own`."""
    if not ids.is_name(name):
        raise Refused(
            f"`{name}` is no element's name: lower-case words of letters and digits, the first "
            f"beginning with a letter, joined by single hyphens, never ending in a hyphen and "
            f"digits alone, such as `arrival-notice`"
        )
    for element_id, record in elements.of_product(held, product).items():
        if element_id == own:
            continue
        had = (elements.name_of(record.data), *elements.former_names(record.data))
        if elements.alike(name) in {elements.alike(each) for each in had}:
            raise Refused(
                f"the name `{name}` belongs, or belonged, to `{element_id}`, and a name belongs to "
                f"one element of the product: choose another"
            )
    return name


def stands_for_flags(parser: argparse.ArgumentParser, *, clearing: bool = False) -> None:
    """Add the flags that say what a scene element stands for, one of them at most, and, where
    `clearing`, the flag for nothing."""
    group = parser.add_mutually_exclusive_group()
    group.add_argument(f"--{kinds.STANDS_FOR.flag}", metavar="ID", help=kinds.STANDS_FOR.asks)
    group.add_argument(
        "--stands-for-people",
        metavar="WORDS",
        help="For a scene element, the group of the product's people it stands for, in words, such "
        "as `riders`: it refers to no record.",
    )
    if clearing:
        group.add_argument(
            "--stands-for-nothing",
            action="store_true",
            help="Have a scene element name nothing it stands for any longer.",
        )


def stands_for(held: Holdings, product: str, args: argparse.Namespace) -> dict[str, Any] | None:
    """What `args` says a scene element of `product` stands for, or None where it says nothing.
    Raises Refused for a factor or a principle the location does not hold, a factor of another
    product, or a group with no words."""
    named = kinds.STANDS_FOR.given(args)
    if named is not None:
        return recording.referenced(held, product, kinds.STANDS_FOR, named)
    if args.stands_for_people is None:
        return None
    words = str(args.stands_for_people).strip()
    if not words:
        raise Refused("`--stands-for-people` is given with no words: write some, or leave it out")
    return {elements.PEOPLE: words}


def scene_only(mark: object, stood: object) -> None:
    """Refuse a product element that names what it stands for."""
    if mark == elements.PRODUCT and stood:
        raise Refused("a product element names nothing it stands for: only a scene element does")


def contained_by(held: Holdings, product: str, given: str) -> dict[str, Any]:
    """The container `given` names, of `product`, as an element keeps it."""
    return recording.referenced(held, product, kinds.CONTAINER, [given])


# --- a new element, and a change to one ---------------------------------------------------------


def started(ctx: Context, element_id: str, fields: Mapping[str, Any]) -> dict[str, Any]:
    """The element `element_id` as it starts: `fields`, and its first state, with who wrote it and
    the moment."""
    return {
        "pkit_schema": layout.ELEMENT,
        "schema_version": 1,
        "id": element_id,
        **fields,
        shaping.STATES: [shaping_writes.stamped(ctx, {shaping.STATE: elements.ACTIVE})],
    }


def write_new(
    ctx: Context,
    product: str,
    drafts: Callable[[Holdings], Mapping[str, Mapping[str, Any]]],
    *,
    decided: bool,
) -> None:
    """Write the new elements of `product` that `drafts`, given the location's files, names, each
    by its name with its fields, on one word of the person's to all their words."""
    with numbering.locked(ctx.root):
        files = Files(ctx.root, writes.for_writing(ctx.root))
        held = recording.held(files)
        recording.product_held(held, product)
        drafted = {free_name(held, product, name): each for name, each in drafts(held).items()}
        first = numbering.give(
            files, held, ids.numbering_of(product, ids.ELEMENT_KIND), len(drafted)
        )
        written: list[str] = []
        asked: list[str] = []
        for number, (name, fields) in enumerate(drafted.items(), first):
            element_id = ids.element_id(product, number, name)
            data = started(ctx, element_id, fields)
            rel = layout.product_record_path(files.location, product, element_id)
            files.put_new(rel, data)
            written.append(f"`{element_id}`: `{rel}`")
            asked.append(f"`{element_id}`, {described(data)}")
        noun = "element" if len(drafted) == 1 else "elements"
        acting.act(
            ctx,
            files,
            f"Wrote the {noun} {'; '.join(written)}.",
            question=f"Write the {noun} of the product `{product}`: {'; '.join(asked)}?",
            decided=decided,
        )


def changed(
    ctx: Context, data: Mapping[str, Any], fields: Mapping[str, Any], why: str
) -> dict[str, Any]:
    """The element `data` with each of `fields` that differs from what it holds, None taking the
    field out, and one entry added to its history: which changed, what stood before, where anything
    did, `why`, who and the moment. The element as it is where none differs."""
    differs = {key: value for key, value in fields.items() if data.get(key) != value}
    if not differs:
        return dict(data)
    before = {key: data[key] for key in differs if key in data}
    kept = {key: value for key, value in {**data, **differs}.items() if value is not None}
    return with_history(ctx, kept, list(differs), before, why)


def with_history(
    ctx: Context,
    data: Mapping[str, Any],
    keys: list[str],
    before: Mapping[str, Any],
    why: str,
) -> dict[str, Any]:
    """The element `data` with an entry added to its history: `keys` changed, `before` holding what
    stood under each that held anything."""
    entry = {
        elements.CHANGED: keys,
        **({elements.BEFORE: dict(before)} if before else {}),
        shaping.WHY: why,
    }
    listed = [*as_list(data.get(elements.HISTORY)), shaping_writes.stamped(ctx, entry)]
    return {**data, elements.HISTORY: listed}


def write(
    ctx: Context,
    acted: Acted,
    data: Mapping[str, Any],
    done: str,
    *,
    question: str,
    decided: bool,
) -> None:
    """Write the element `acted` as `data`, on the person's word; where nothing in it changes, say
    so and write nothing."""
    if not acted.files.put(acted.record.rel, data):
        ctx.say(f"The element `{acted.id}` says that already; nothing changed.")
        return
    acting.act(
        ctx, acted.files, f"{done}: `{acted.record.rel}`.", question=question, decided=decided
    )


# --- as a question says it -----------------------------------------------------------------------


def described(data: Mapping[str, Any]) -> str:
    """The words of the element `data` as a question puts them to the person."""
    parts = [f"marked {data.get(elements.MARK)}"]
    stood = as_mapping(data.get(elements.STANDS_FOR))
    if stood:
        parts.append(f"standing for {elements.stood_said(stood)}")
    container = kinds.CONTAINER.ids(data)
    if container:
        parts.append(f"contained by `{container[0]}`")
    for key, field in kinds.ELEMENT.fields.items():
        if data.get(key):
            parts.append(f"{field.label} {quoted(data[key])}")
    return ", ".join(parts)
