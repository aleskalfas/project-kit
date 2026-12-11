"""How a command adds a numbered record to a product, a factor or a quality (DEC-002 points 3, 6 and
8): the product must be one the location holds; the record's id is the product's, its kind's and the
next number never given, `<product>--<kind>-<NNN>`, given under the capability's lock; its file goes
in the product's folder, named by its id; and a record that rests on another keeps its fingerprint
as it is written. Content, so it asks nothing, and it says the id it gives."""

from __future__ import annotations

import argparse
from dataclasses import dataclass

from _lib import acting, ids, kinds, layout, numbering, recording, writes
from _lib.acting import Context
from _lib.editing import Retake
from _lib.words import Words


@dataclass(frozen=True)
class Kind:
    """A kind of a product's numbered records: its fields, its namespace, and how it takes what it
    rests on, where it rests on something."""

    words: Words
    of: str
    retake: Retake | None = None


FACTOR = Kind(kinds.FACTOR, ids.FACTOR_NAMESPACE)
QUALITY = Kind(kinds.QUALITY, ids.QUALITY_NAMESPACE, recording.on_experience)


def parser(kind: Kind, description: str) -> argparse.ArgumentParser:
    """The parser of the command that adds a record of `kind`."""
    made = argparse.ArgumentParser(prog=f"pkit product new-{kind.of}", description=description)
    made.add_argument("product", help="The product's id, such as `habit-app`.")
    kind.words.add_flags(made, required=True)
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
        rel = layout.product_record_path(files.location, product, record_id)
        files.put_new(rel, content)
        acting.content(
            ctx, files, f"Added the {kind.of} `{record_id}`, {fields['title']}: `{rel}`."
        )
