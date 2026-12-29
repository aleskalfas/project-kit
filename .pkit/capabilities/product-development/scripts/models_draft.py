#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — models draft, `pkit product models draft <product>`, the draft
on standard input: show a draft of the models a product's field knows, the first list of them or a
change to it, before the person says yes to it (product-development DEC-014 points 1 and 5). Each
model stands with what it is and whether it is compared, each tie with the passage its sources quote
and its page, and for a change what stood there before; and each model or tie set aside with why,
what takes its place, and every field place, picture and tie that still names it. `pkit product
models write` then writes exactly what was shown, on the person's yes.

The draft is one YAML document that names its parts as the list's file does (`field_model_document`
gives its form), so many models are handed over in one go. It writes
nothing of the product: the draft waits in the agent workspace,
`.agent-workspace/product-development/models/`, one for each product, a new one taking an earlier
one's place.

Refused, keeping no draft: a document of another form, and a tie that names no source; a product the
location does not hold; a model named that the list lacks or that is set aside, and one written of
once set aside; a name two models would then have, and two ties of one model that say the same; a
tie that says what cannot be, as of a model to itself, that something but a device was built into
another, that a group is one of a type, or that two are each one of the other; and whatever would
leave the check with an error, such as a source the product's evidence file does not hold.

Exit codes:
  0  shown, or nothing in it would change
  1  refused, no draft kept
  2  usage error"""

from __future__ import annotations

import argparse
import sys
from datetime import date, datetime

from _lib.application import running
from _lib.common import numbering, writes
from _lib.real_use import drafts
from _lib.real_use.models import (
    field_model_document,
    field_model_draft_lines,
    field_model_drafts,
    field_model_writes,
)
from _lib.records import acting, recording
from _lib.records.acting import Context

EXAMPLE = """Example, the first models of a café's espresso machines:

pkit product models draft cafe <<'DRAFT'
models:
  - name: Faema E61
    slug: faema-e61
    kind: type
    compared: true
  - name: The E61 in the museum
    slug: museum-e61
    kind: single
    ties:
      - tie: is-one-of
        model: Faema E61
        sources: [museum-page]
DRAFT

A `kind` is `type`, such as the Faema E61; `group`, of types, such as lever machines; `single`, one
single thing, such as the E61 in a museum; or `device`, one built into others, such as a brewing
group. A tie is `is-one-of`, or `was-built-into` for a device. A model is not compared unless
`compared: true` says so. The slug never changes, though the name may.

A change names only what it writes anew, a model there already by its `id`. This one gives a tie a
better source, by setting it aside for a new one, numbered after those there, and sets aside a model
found double:

models:
  - id: cafe--mo-002-museum-e61
    ties:
      - tie: is-one-of
        model: Faema E61
        sources: [museum-label]
      - number: 1
        set-aside:
          why: The label says it plainly
          replaced-by: 2
  - id: cafe--mo-003-e61
    set-aside:
      why: It is the Faema E61
      replaced-by: Faema E61"""


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog=field_model_drafts.COMMAND,
        description="Show a draft of the models a product's field knows, or of a change to them, "
        "each tie with its passage,\nbefore you say yes to it. The draft is a YAML document on "
        "standard input. Writes nothing of the product.",
        epilog=EXAMPLE,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    made.add_argument("product", help="The product's id, such as `cafe`.")
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    product = str(args.product)
    handed = drafts.handed(ctx, field_model_drafts.COMMAND)
    document = field_model_document.read(handed)
    with numbering.locked(ctx.root):
        files = writes.Files(ctx.root, writes.for_writing(ctx.root))
        held = recording.held(files)
        planned = field_model_writes.planned(ctx, files, held, product, document)
        rel = field_model_drafts.lies_at(product)
        if planned is None:
            drafts.remove(ctx.root, rel)
            ctx.say(f"The models of `{product}` say that already: there is nothing to write.")
            return
        acting.without_errors(ctx, files)
        shown = field_model_draft_lines.lines(planned)
        drafts.keep(ctx.root, rel, handed, shown)
    for line in shown:
        ctx.say(line)
    ctx.say()
    ctx.say(
        f"Nothing is written yet. {field_model_draft_lines.YES_SAYS} Then `pkit product models "
        f"write {product}` writes exactly this."
    )


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
