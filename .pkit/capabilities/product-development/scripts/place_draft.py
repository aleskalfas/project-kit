#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — place draft, `pkit product place draft <product> --slug <slug>`
and `pkit product place draft <place>`, the draft on standard input: show a draft of how a field
worked, a new field place of a product or a change to one, in full, before the person says yes to it
(product-development DEC-012 points 1 to 3). Each statement stands with the passage its sources
quote and its page, each mark and each part not written yet in the open, and for a change what stood
there before. `pkit product place judge` then has an agent hold what it writes, or takes away,
against what research quoted (DEC-017 point 1), and `pkit product place write` writes exactly what
was shown, on the person's yes.

Where the product has models, each statement and each mark says which it is of, *model not said* or
*not asked yet* (DEC-014 point 2). A used thing may name the pieces it was made of, how they worked
together and its other names, and what it and a piece seem to say alike is pointed out (point 3). A
piece may have pieces of its own, a statement of what a thing acted on, or of what showed its
effect, may name the used things it says so of, and a thing may say which models *had none*
(DEC-020 points 1 and 2; DEC-021 point 2).

The draft is one YAML document that names its parts as a place's file does (`field_place_document`
gives its form), so a whole place, or a change to several of its parts, is
handed over in one go. It writes nothing of the product: the draft waits in the agent workspace,
`.agent-workspace/product-development/places/`, one for each place, a new one taking an earlier
one's place. It says too which gaps the draft fills in what the links of elements that take after a
thing keep, since `place write` has the person asked about one that matters (DEC-016 point 4).

Refused, keeping no draft: a document of another form, a statement that names no source, and a mark
beside statements that names no models; a product or a place the location does not hold, a place or
a used thing set aside, and a slug of another form; a step, a statement, a piece or an answer that
names a used thing the place lacks, and how pieces worked together where none is named; an answer in
a part that holds no statement, and a question answered or dropped already; and whatever would leave
the check with an error, such as a source the product's evidence file does not hold, a thing in a
picture its description does not name, a model the product lacks, a part marked for a model it also
holds a statement of, or a used thing that is a piece of itself, at any depth.

Exit codes:
  0  shown, or nothing in it would change
  1  refused, no draft kept
  2  usage error"""

from __future__ import annotations

import argparse
import sys
from datetime import date, datetime

from _lib.application import running
from _lib.common import ids, numbering, writes
from _lib.common.writes import Refused
from _lib.real_use import drafts
from _lib.real_use.places import (
    field_place_document,
    field_place_draft_lines,
    field_place_drafts,
    field_place_writes,
)
from _lib.real_use.places.review import place_scope
from _lib.real_use.takes_after import takes_after_lines, takes_after_writes
from _lib.records import acting, recording
from _lib.records.acting import Context

EXAMPLE = """Example, a first draft of the barista's side of a café of the 1950s:

pkit product place draft cafe --slug baristas-side <<'DRAFT'
name: The barista's side
account:
  purpose:
    - words: Coffee was made there, one cup at a time.
      sources: [barista-memoir]
  steps:
    - statements:
        - words: The barista pulled the lever down.
          holds-for: Machines with a spring
          sources: [lever-manual]
      used-things: [Brewing lever]
  passed-on: not-found
used-things:
  - name: Brewing lever
    purpose:
      - words: It pressed the water through the coffee.
        sources: [lever-manual]
    acted-on: does-not-apply
    field-pictures:
      - picture: cafe--ex-001-espresso-machines--01-lever-machines--pic-003
        things: [brewing lever]
questions:
  - question: What was the second lever for?
    guess:
      words: It let the steam out
      why: It sits by the boiler
DRAFT

Where the product has models, a statement says which it is of, by their ids, or `not-said` where its
source names none. A mark that names its models stands beside the statements of others. A used thing
made of others names its pieces, in the order they worked, and what is said at a piece is not said
again at it:

used-things:
  - name: Pressing the water
    purpose:
      - words: It pressed the water through the coffee.
        models: not-said
        sources: [lever-manual]
    pieces: [What the barista moved, cafe--fp-002-the-till--ut-001]
    worked-together:
      - The barista moved a lever, or turned a switch that started the pump.
      - The water was pressed through the coffee.
    other-names:
      - name: Group
        sources: [lever-manual]
      - name: The lever group
        models: [cafe--mo-002-gaggia-classica]
        sources: [gaggia-page]
  - name: What the barista moved
    had-none:
      - words: The home machine had nothing to move.
        models: [cafe--mo-002-gaggia-classica]
        sources: [gaggia-page]
    acted-on:
      - words: It let the water in.
        models: [cafe--mo-003-faema-e61]
        used-things: [Pressing the water]
        sources: [lever-manual]
    how-worked:
      - words: A long lever was pulled down.
        models: not-said
        sources: [lever-manual]
      - mark: not-found
        models: [cafe--mo-003-faema-e61]

A piece may have pieces of its own. Only a statement under `acted-on` or `showed-effect` names
`used-things`, those it says so of and no others. `had-none` says which models had no such thing.
Another name with no `models` is the trade's word. `pieces`, `worked-together`, `other-names` and
`had-none` are each taken away by an empty list, `[]`.

A change names only what it writes anew, each part whole, a used thing there already by its
`number`. A step, a statement, a piece and an answer name a used thing by its id, such as
`cafe--fp-001-baristas-side--ut-003`, or, at this place, by its name; all but an answer may name
one at another place. A question there already is ended by its `number`, with `answered-in`, a list
of the parts its answer stands in, each a `part` and, for a used thing's, the `used-thing`, or with
`dropped`, why. What a finding claims beyond its passage stands in a question under `claimed`, with
the `report` and its `words`."""


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product place draft",
        description="Show a draft of a field place, how people worked at one place of a field, or "
        "of a change to\none, each statement with its passage, before it is judged and you say yes "
        "to it. The draft "
        "is a YAML document on\nstandard input. Writes nothing of the product.",
        epilog=EXAMPLE,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    made.add_argument(
        "id",
        help="The product's id, such as `cafe`, for a new place, or the id of the place to change, "
        "such as `cafe--fp-001-baristas-side`.",
    )
    made.add_argument(
        "--slug",
        help="For a new place, the slug that names it in its id, lower-case words joined by single "
        "hyphens, such as `baristas-side`. It never changes, though the place's name may.",
    )
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    target, slug = str(args.id), args.slug
    named = ids.named(target)
    is_place = named is not None and named.kind == ids.FIELD_PLACE_NAMESPACE
    _slug_fits(slug, is_place=is_place)
    handed = drafts.handed(ctx, field_place_drafts.COMMAND)
    document = field_place_document.read(handed)
    with numbering.locked(ctx.root):
        files = writes.Files(ctx.root, writes.for_writing(ctx.root))
        held = recording.held(files)
        if is_place:
            record = recording.found(held, target, [ids.FIELD_PLACE_NAMESPACE]).record
            planned = field_place_writes.changed(ctx, files, held, record, document)
        else:
            planned = field_place_writes.new(ctx, files, held, target, slug, document)
        if planned is None:
            field_place_drafts.remove(ctx.root, target)
            ctx.say(f"The field place `{target}` says that already: there is nothing to write.")
            return
        acting.without_errors(ctx, files)
        shown = field_place_draft_lines.lines(planned)
        field_place_drafts.keep(ctx.root, planned.after.id, handed, shown)
        judged = place_scope.of_change(
            ctx.root, held, planned.product, planned.before, planned.after
        ).subjects
        after = held.with_record(ids.FIELD_PLACE_NAMESPACE, planned.record)
        filled = takes_after_writes.fill(files, after, planned.product)
    for line in shown:
        ctx.say(line)
    for line in takes_after_lines.fills(filled) if filled is not None else []:
        ctx.say(line)
    ctx.say()
    write = f"`pkit product place write {planned.after.id}`"
    if judged:
        ctx.say(
            f"Nothing is written yet. Have it judged first, `pkit product place judge "
            f"{planned.after.id}`, once what research quoted was read for it, `pkit product "
            f"research read-passages {planned.product} --place {planned.after.id}`. Then {write} "
            f"writes exactly this."
        )
        return
    says = field_place_draft_lines.yes_says(planned, is_reviewed=False)
    ctx.say(f"Nothing is written yet. {says} Then {write} writes exactly this.")


def _slug_fits(slug: str | None, *, is_place: bool) -> None:
    """Refuse a slug beside a place's id, and a new place without one, or with one of another
    form."""
    if is_place:
        if slug is not None:
            raise Refused("`--slug` names a new place, and a place's slug never changes")
        return
    if slug is None:
        raise Refused(
            "a new field place takes a slug, `--slug`, such as `baristas-side`; to change one, "
            "give its id, such as `cafe--fp-001-baristas-side`"
        )
    if not ids.is_segment(slug):
        raise Refused(
            f"`{slug}` is no slug: lower-case words of letters and digits, the first beginning "
            f"with a letter, joined by single hyphens, such as `baristas-side`"
        )


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
