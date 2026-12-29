"""How a command adds a numbered record to a product, a factor, a quality, a principle use or a
product choice (DEC-002 points 3, 6 to 9): the product must be one the location holds; the record's
id is the product's, its kind's and the next number never given, `<product>--<kind>-<NNN>`, given
under the capability's lock; its file goes in the product's folder, named by its id; the records it
names must be the location's and of no other product; a record that rests on another keeps its
fingerprint as it is written; and a principle use starts its findings file beside its argument,
empty. A kind whose words hold a judgement of the person's, a factor's, a principle use's and a
product choice's, is added only on their word, with who gave it and the day (DEC-001 point 3;
DEC-002 points 2 and 10); any other is content, so it asks nothing. It says the id it gives."""

from __future__ import annotations

import argparse
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from _lib.common import ids, layout, numbering, writes
from _lib.common.model import Holdings
from _lib.records import acting, kinds, recording, resting
from _lib.records.acting import Context
from _lib.records.editing import Retake
from _lib.records.references import Refs
from _lib.records.words import Words

#: The question that takes the person's word for a new record, given the location's files, its id,
#: its product and its content.
Asks = Callable[[Holdings, str, str, Mapping[str, Any]], str]


@dataclass(frozen=True)
class Kind:
    """A kind of a product's numbered records: its fields, its namespace, how it takes what it
    rests on, where it rests on something, the question that takes the person's word for a new
    record, where adding one is their judgement, what it names among the location's records, each
    through a flag of its own, and whether it starts a findings file beside it."""

    words: Words
    of: str
    retake: Retake | None = None
    asks: Asks | None = None
    refs: tuple[Refs, ...] = ()
    findings: bool = False


def _bears_on(held: Holdings, record_id: str, product: str, content: Mapping[str, Any]) -> str:
    return (
        f"Record that the factor `{record_id}`, {content['title']}, bears on the product "
        f'`{product}`, as it says "{content["statement"]}"?'
    )


def _argued(held: Holdings, record_id: str, product: str, content: Mapping[str, Any]) -> str:
    [principle] = kinds.USES.ids(content)
    hit = held.find(principle)
    title = f", {hit.record.data.get('title', '')}," if hit is not None else ""
    return (
        f"Record that the principle `{principle}`{title} works in the product `{product}` as the "
        f'principle use `{record_id}` argues: why it works here "{content["mechanism"]}", the '
        f'outcome expected "{content["outcome"]}"?'
    )


def _chosen(held: Holdings, record_id: str, product: str, content: Mapping[str, Any]) -> str:
    return (
        f"Record the product choice `{record_id}`, {content['title']}, of `{product}`"
        f"{kinds.RESTS.clause(content)}{kinds.CONCERNS.clause(content)}?"
    )


FACTOR = Kind(kinds.FACTOR, ids.FACTOR_NAMESPACE, asks=_bears_on)
QUALITY = Kind(kinds.QUALITY, ids.QUALITY_NAMESPACE, resting.on_experience)
PRINCIPLE_USE = Kind(
    kinds.PRINCIPLE_USE,
    ids.PRINCIPLE_USE_NAMESPACE,
    resting.on_argument,
    asks=_argued,
    refs=(kinds.USES,),
    findings=True,
)
CHOICE = Kind(
    kinds.CHOICE,
    ids.CHOICE_NAMESPACE,
    resting.on_choice,
    asks=_chosen,
    refs=(kinds.RESTS, kinds.CONCERNS),
)


def parser(kind: Kind, description: str) -> argparse.ArgumentParser:
    """The parser of the command that adds a record of `kind`."""
    made = argparse.ArgumentParser(prog=f"pkit product new-{kind.of}", description=description)
    made.add_argument("product", help="The product's id, such as `habit-app`.")
    kind.words.add_flags(made, required=True)
    for refs in kind.refs:
        refs.add_flag(made, required=refs.required)
    if kind.asks is not None:
        acting.person_decided(made)
    return made


def start(ctx: Context, args: argparse.Namespace, kind: Kind) -> None:
    """Add a record of `kind` to the product `args.product`, with the fields `args` gives."""
    fields = kind.words.given(args)
    product = str(args.product)
    with numbering.locked(ctx.root):
        files = writes.Files(ctx.root, writes.for_writing(ctx.root))
        held = recording.held(files)
        recording.product_held(held, product)
        short = ids.PRODUCT_KINDS[kind.of]
        number = numbering.give(files, held, ids.numbering_of(product, short))
        record_id = ids.numbered_id(product, short, number)
        content = kind.words.content(record_id, fields)
        for refs in kind.refs:
            named = recording.referenced(held, product, refs, refs.given(args) or [])
            content = refs.replaced(content, named)
        if kind.retake is not None:
            content = kind.retake(held, content)
        if kind.asks is not None:
            content = acting.judged(ctx, content)
        rel = layout.product_record_path(files.location, product, record_id)
        files.put_new(rel, content)
        called = f", {fields['title']}" if "title" in fields else ""
        done = f"Added the {ids.spoken(kind.of)} `{record_id}`{called}: `{rel}`."
        if kind.findings:
            findings = layout.findings_path(rel)
            files.put_new(findings, _no_findings(record_id))
            done += f" Its findings file starts empty: `{findings}`."
        if kind.asks is None:
            acting.content(ctx, files, done)
        else:
            question = kind.asks(held, record_id, product, content)
            acting.act(ctx, files, done, question=question, decided=args.person_decided)


def _no_findings(use_id: str) -> dict[str, Any]:
    """A principle use's findings file as it starts: naming the principle use, and holding no
    linked experiment (DEC-002 point 9)."""
    return {
        "pkit_schema": layout.FINDINGS,
        "schema_version": 1,
        ids.PRINCIPLE_USE_NAMESPACE: ids.reference(ids.PRINCIPLE_USE_NAMESPACE, use_id),
        "experiments": [],
    }
