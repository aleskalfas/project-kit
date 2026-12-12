"""How a command adds a numbered record to a product, a factor or a quality (DEC-002 points 3, 6 and
8): the product must be one the location holds; the record's id is the product's, its kind's and the
next number never given, `<product>--<kind>-<NNN>`, given under the capability's lock; its file goes
in the product's folder, named by its id; and a record that rests on another keeps its fingerprint
as it is written. A kind whose words hold a judgement of the person's, a factor's, is added only on
their word, with who gave it and the day (DEC-001 point 3; DEC-002 points 2 and 10); any other is
content, so it asks nothing. It says the id it gives."""

from __future__ import annotations

import argparse
from collections.abc import Callable, Mapping
from dataclasses import dataclass

from _lib import acting, ids, kinds, layout, numbering, recording, writes
from _lib.acting import Context
from _lib.editing import Retake
from _lib.words import Words


@dataclass(frozen=True)
class Kind:
    """A kind of a product's numbered records: its fields, its namespace, how it takes what it
    rests on, where it rests on something, and the question that takes the person's word for a new
    record, given its id, its product and its fields, where adding one is their judgement."""

    words: Words
    of: str
    retake: Retake | None = None
    asks: Callable[[str, str, Mapping[str, str]], str] | None = None


def _bears_on(record_id: str, product: str, fields: Mapping[str, str]) -> str:
    return (
        f"Record that the factor `{record_id}`, {fields['title']}, bears on the product "
        f'`{product}`, as it says "{fields["statement"]}"?'
    )


FACTOR = Kind(kinds.FACTOR, ids.FACTOR_NAMESPACE, asks=_bears_on)
QUALITY = Kind(kinds.QUALITY, ids.QUALITY_NAMESPACE, recording.on_experience)


def parser(kind: Kind, description: str) -> argparse.ArgumentParser:
    """The parser of the command that adds a record of `kind`."""
    made = argparse.ArgumentParser(prog=f"pkit product new-{kind.of}", description=description)
    made.add_argument("product", help="The product's id, such as `habit-app`.")
    kind.words.add_flags(made, required=True)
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
        if kind.retake is not None:
            content = kind.retake(held, content)
        if kind.asks is not None:
            content = acting.judged(ctx, content)
        rel = layout.product_record_path(files.location, product, record_id)
        files.put_new(rel, content)
        done = f"Added the {kind.of} `{record_id}`, {fields['title']}: `{rel}`."
        if kind.asks is None:
            acting.content(ctx, files, done)
        else:
            question = kind.asks(record_id, product, fields)
            acting.act(ctx, files, done, question=question, decided=args.person_decided)
