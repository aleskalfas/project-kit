#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — new-assignment, `pkit product new-assignment <product> --slug
--field --cover --depth [--bounds] --purpose [--follows <report> --lead <number>]
[--person-decided]`: write a research assignment of a product on the person's yes to its words
(DEC-005 point 1). Its task, the field, what to cover, how deep and the bounds, is what researchers
are given; its purpose is for the person and the guide alone, and never given to one. It may follow
a report of the product and one of its leads, so a deep dive keeps the path that led to it. Its id
is the product's, `ra`, the next number never given within the product, and the slug the person
said yes to, `<product>--ra-<NNN>-<slug>`, written to the product's folder with its Markdown copy
beside it, `<id>.md`. It is written once: a changed task is a new assignment. Refused for a product
the location does not hold, a slug of another form, and a report or a lead the product does not
hold. The person's word: asked at a terminal, needed off one, and recorded with who and the day."""

from __future__ import annotations

import argparse
import sys
from datetime import date
from typing import Any

from _lib import acting, ids, kinds, layout, model, numbering, recording, writes
from _lib.acting import Context
from _lib.model import Holdings, Record
from _lib.reading import as_list, as_mapping, as_text
from _lib.writes import Refused


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product new-assignment",
        description="Write a research assignment of a product, on your yes to its words: the "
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
    kinds.ASSIGNMENT.add_flags(made, required=True)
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
    fields = kinds.ASSIGNMENT.given(args)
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
        number = numbering.give(files, held, ids.numbering_of(product, ids.ASSIGNMENT_KIND))
        assignment_id = ids.assignment_id(product, number, slug)
        content = acting.judged(ctx, _content(assignment_id, fields, follows))
        rel = layout.product_record_path(files.location, product, assignment_id)
        files.put_new(rel, content)
        record = Record(rel, content)
        recording.put_copies(files, held.with_record(ids.ASSIGNMENT_NAMESPACE, record), record)
        copy = layout.copy_path(rel)
        acting.act(
            ctx,
            files,
            f"Wrote the research assignment `{assignment_id}`: `{rel}`, and its Markdown copy, "
            f"`{copy}`.",
            question=_question(assignment_id, product, content),
            decided=args.person_decided,
        )


def _follows(
    held: Holdings, product: str, report_id: str | None, lead: int | None
) -> dict[str, Any] | None:
    """What the assignment follows from, as its file keeps it, or None where it follows nothing.
    Raises Refused for a report the location does not hold, one of another product, one answering
    no research assignment, or a lead it does not hold."""
    if report_id is None or lead is None:
        return None
    report = held.notes.get(report_id)
    if report is None:
        raise Refused(f"`{held.location}/` holds no report `{report_id}`")
    served = model.served_by(report)
    if served is None or served[0] != ids.ASSIGNMENT_NAMESPACE:
        raise Refused(
            f"`{report_id}` answers no research assignment, so it holds no lead to follow"
        )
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
    assignment_id: str, fields: dict[str, str], follows: dict[str, Any] | None
) -> dict[str, Any]:
    """The assignment's file: its binding, its id, its task, its purpose and what it follows."""
    content: dict[str, Any] = {
        "pkit_schema": layout.ASSIGNMENT,
        "schema_version": 1,
        "id": assignment_id,
        "task": {key: fields[key] for key in kinds.TASK if key in fields},
        "purpose": fields["purpose"],
    }
    if follows is not None:
        content["follows"] = follows
    return content


def _question(assignment_id: str, product: str, content: dict[str, Any]) -> str:
    """The question that takes the person's yes to the assignment's words."""
    task = as_mapping(content.get("task"))
    said = [
        f'{kinds.ASSIGNMENT.fields[key].label} "{task[key]}"' for key in kinds.TASK if key in task
    ]
    follows = as_mapping(content.get("follows"))
    after = ""
    if follows:
        report = ids.referred(follows.get("report"), ids.NOTE_NAMESPACE)
        after = f", following lead {follows.get('lead')} of the report `{report}`"
    purpose = as_text(content.get("purpose")) or ""
    return (
        f"Write the research assignment `{assignment_id}` of the product `{product}`, its task "
        f"given to researchers: {'; '.join(said)}; and its purpose, kept from them, "
        f'"{purpose}"{after}? It is written once: a changed task is a new assignment.'
    )


def main() -> int:
    return acting.main(parser(), run, date.today())


if __name__ == "__main__":
    sys.exit(main())
