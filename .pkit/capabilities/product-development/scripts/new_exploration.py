#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — new-exploration, `pkit product new-exploration <product> --slug
--field --cover --depth [--bounds] --purpose [--follows <report> --lead <number>]
[--person-decided]`: write an exploration of a product on the person's yes to its words
(DEC-005 point 1). Its task, the field, what to cover, how deep and the bounds, is what researchers
are given; its purpose is for the person and the guide alone, and never given to one. It may follow
a report of the product and one of its leads, so a deep dive keeps the path that led to it. Its id
is the product's, `ex`, the next number never given within the product, and the slug the person
said yes to, `<product>--ex-<NNN>-<slug>`, written to the product's folder with its Markdown copy
beside it, `<id>.md`. It is written once: a changed task is a new exploration. Refused for a product
the location does not hold, a slug of another form, and a report or a lead the product does not
hold. The person's word: asked at a terminal, needed off one, and recorded with who and the day."""

from __future__ import annotations

import argparse
import sys
from datetime import date
from typing import Any

from _lib.application import running
from _lib.common import ids, layout, model, numbering, writes
from _lib.common.model import Holdings, Record
from _lib.common.reading import as_list, as_mapping, as_text
from _lib.common.writes import Refused
from _lib.records import acting, kinds, recording
from _lib.records.acting import Context
from _lib.research import copies


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product new-exploration",
        description="Write an exploration of a product, on your yes to its words: the "
        "task researchers are given, and its purpose, which none is given. Asked at a terminal, "
        "needed off one.",
    )
    made.add_argument("product", help="The product's id, such as `bike-repair`.")
    made.add_argument(
        "--slug",
        required=True,
        help="The slug that names its subject in its id, lower-case words joined by single "
        "hyphens, such as `battery-failures`.",
    )
    kinds.EXPLORATION.add_flags(made, required=True)
    made.add_argument(
        "--follows",
        metavar="REPORT",
        help="The report of the product it follows from, by its id; given with --lead.",
    )
    made.add_argument(
        "--lead",
        type=int,
        metavar="NUMBER",
        help="The number of the report's lead it follows from; given with --follows.",
    )
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    fields = kinds.EXPLORATION.given(args)
    product = str(args.product)
    slug = str(args.slug)
    if not ids.is_segment(slug):
        raise Refused(
            f"`{slug}` is no slug: lower-case words of letters and digits, the first beginning "
            f"with a letter, joined by single hyphens, such as `battery-failures`"
        )
    if (args.follows is None) != (args.lead is None):
        raise Refused("`--follows` and `--lead` are given together: the report and its lead")
    with numbering.locked(ctx.root):
        files = writes.Files(ctx.root, writes.for_writing(ctx.root))
        held = recording.held(files)
        recording.product_held(held, product)
        follows = _follows(held, product, args.follows, args.lead)
        number = numbering.give(files, held, ids.numbering_of(product, ids.EXPLORATION_KIND))
        exploration_id = ids.exploration_id(product, number, slug)
        content = acting.judged(ctx, _content(exploration_id, fields, follows))
        rel = layout.product_record_path(files.location, product, exploration_id)
        files.put_new(rel, content)
        record = Record(rel, content)
        copies.put(files, held.with_record(ids.EXPLORATION_NAMESPACE, record), record)
        copy = layout.copy_path(rel)
        acting.act(
            ctx,
            files,
            f"Wrote the exploration `{exploration_id}`: `{rel}`, and its Markdown copy, `{copy}`.",
            question=_question(exploration_id, product, content),
            decided=args.person_decided,
        )


def _follows(
    held: Holdings, product: str, report_id: str | None, lead: int | None
) -> dict[str, Any] | None:
    """What the exploration follows from, as its file keeps it, or None where it follows nothing.
    Raises Refused for a report the location does not hold, one of another product, one answering
    no exploration, or a lead it does not hold."""
    if report_id is None or lead is None:
        return None
    report = held.notes.get(report_id)
    if report is None:
        raise Refused(f"`{held.location}/` holds no report `{report_id}`")
    served = model.served_by(report)
    if served is None or served[0] != ids.EXPLORATION_NAMESPACE:
        raise Refused(f"`{report_id}` answers no exploration, so it holds no lead to follow")
    named = ids.named(served[1])
    if named is None or named.product != product:
        owner = named.product if named is not None else "another"
        raise Refused(
            f"`{report_id}` is a report of the product `{owner}`, and a product's records name "
            f"only its own records"
        )
    numbers = [as_mapping(each).get("number") for each in as_list(report.data.get("leads"))]
    if lead not in numbers:
        held_leads = ", ".join(str(each) for each in numbers) or "none"
        raise Refused(f"the report `{report_id}` holds no lead {lead}: its leads are {held_leads}")
    return {"report": ids.reference(ids.NOTE_NAMESPACE, report_id), "lead": lead}


def _content(
    exploration_id: str, fields: dict[str, str], follows: dict[str, Any] | None
) -> dict[str, Any]:
    """The exploration's file: its binding, its id, its task, its purpose and what it follows."""
    content: dict[str, Any] = {
        "pkit_schema": layout.EXPLORATION,
        "schema_version": 1,
        "id": exploration_id,
        "task": {key: fields[key] for key in kinds.TASK if key in fields},
        "purpose": fields["purpose"],
    }
    if follows is not None:
        content["follows"] = follows
    return content


def _question(exploration_id: str, product: str, content: dict[str, Any]) -> str:
    """The question that takes the person's yes to the exploration's words."""
    task = as_mapping(content.get("task"))
    said = [
        f'{kinds.EXPLORATION.fields[key].label} "{task[key]}"' for key in kinds.TASK if key in task
    ]
    follows = as_mapping(content.get("follows"))
    after = ""
    if follows:
        report = ids.referred(follows.get("report"), ids.NOTE_NAMESPACE)
        after = f", following lead {follows.get('lead')} of the report `{report}`"
    purpose = as_text(content.get("purpose")) or ""
    return (
        f"Write the exploration `{exploration_id}` of the product `{product}`, its task "
        f"given to researchers: {'; '.join(said)}; and its purpose, kept from them, "
        f'"{purpose}"{after}? It is written once: a changed task is a new exploration.'
    )


def main() -> int:
    return running.main(parser(), run, date.today())


if __name__ == "__main__":
    sys.exit(main())
