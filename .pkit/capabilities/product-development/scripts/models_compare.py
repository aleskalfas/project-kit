#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — models compare, `pkit product models compare [<model>...]
[--leave-out <model>...] [--person-decided]`: choose which of a product's models stand beside one
another where a control is compared, on the person's word (product-development DEC-014 point 1),
kept with each model it changes, with who chose and the moment. The others stay as they were. All
known of a model stays, whether it is compared or not.

Refused, writing nothing: neither a model to compare nor one to leave out, one given for both, a
model the location does not hold or that is set aside, and models of two products.

Exit codes:
  0  chosen, or so already
  1  refused, nothing written
  2  usage error
  3  the person's word is needed, nothing written"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Iterable
from datetime import date, datetime

from _lib.application import running
from _lib.common import ids
from _lib.common.plain_text import capital, one_line
from _lib.common.reading import as_list
from _lib.common.writes import Refused
from _lib.real_use.models import (
    field_model_draft_lines,
    field_model_waiting,
    field_model_writes,
    field_models,
)
from _lib.real_use.models.field_models import FieldModels
from _lib.records import acting, recording
from _lib.records.acting import Context


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product models compare",
        description="Choose which models of a product's field are compared. The others stay as "
        "they were. Asked at a terminal, needed off one.",
        epilog="Example: pkit product models compare cafe--mo-002-gaggia-classica --leave-out "
        "cafe--mo-001-lever-machines",
    )
    made.add_argument(
        "models",
        nargs="*",
        metavar="model",
        help="A model to compare, by its id, such as `cafe--mo-002-gaggia-classica`.",
    )
    made.add_argument(
        "--leave-out",
        dest="left_out",
        nargs="+",
        default=[],
        metavar="MODEL",
        help="The models no longer compared, by their ids. All known of them stays.",
    )
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    chosen = {
        **dict.fromkeys(map(str, args.models), True),
        **dict.fromkeys(map(str, args.left_out), False),
    }
    if both := sorted(set(args.models) & set(args.left_out)):
        raise Refused(f"`{both[0]}` is given both to compare and to leave out")
    product = _product(chosen)
    list_id = ids.field_models_id(product)
    with recording.acting_on(ctx.root, list_id, ids.FIELD_MODELS_NAMESPACE) as acted:
        before = field_models.of_product(ctx.root, acted.held, product)
        for each in chosen:
            field_model_writes.in_use(before, product, each, "the choice")
        entries = [
            field_model_writes.written_anew(ctx, each, {field_models.COMPARED: chosen[model_id]})
            if (model_id := each.get(field_models.ID)) in chosen
            else each
            for each in as_list(acted.record.data.get(field_models.MODELS))
        ]
        after_data = {**acted.record.data, field_models.MODELS: entries}
        after = field_models.of_data(acted.record.rel, after_data, {})
        then = f"{capital(field_model_draft_lines.compared(after))}."
        if not acted.files.put(acted.record.rel, after_data):
            ctx.say(f"That is chosen already, and nothing changed. {then}")
            return
        differs = [
            each for each in before.models if chosen.get(each.id, each.chosen) != each.chosen
        ]
        taken = _named(before, (each.id for each in differs if not each.chosen))
        left = _named(before, (each.id for each in differs if each.chosen))
        said = " and ".join(
            f"{words} {named}"
            for words, named in (("compare", taken), ("no longer compare", left))
            if named
        )
        acting.act(
            ctx,
            acted.files,
            f"Chose to {said}: `{acted.record.rel}`. {then}",
            question=f"{capital(said)}? {then}",
            decided=args.person_decided,
        )
        for line in field_model_waiting.lines(acted.held, product, before):
            ctx.say(line)


def _product(chosen: Iterable[str]) -> str:
    """The one product the models `chosen` belong to. Raises Refused where there is none, or an id
    is no model's."""
    products: set[str] = set()
    for each in chosen:
        read = ids.read_model(each)
        if read is None:
            raise Refused(f"`{each}` is no model's id, such as `cafe--mo-002-gaggia-classica`")
        products.add(read.product)
    if not products:
        raise Refused("give the models to compare, or those to leave out, `--leave-out`")
    if len(products) > 1:
        raise Refused(f"the models belong to several products, {', '.join(sorted(products))}")
    return products.pop()


def _named(models: FieldModels, model_ids: Iterable[str]) -> str:
    return ", ".join(f"{one_line(models.by_id[each].name)} (`{each}`)" for each in model_ids)


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
