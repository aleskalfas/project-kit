#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — research remove-pictures, `pkit product research
remove-pictures <report> --picture <code>... [--person-decided]`: remove pictures a report keeps, on
the person's word (DEC-010 point 6): each one's file in the project, its copy on this computer, and
the pages built to look through the report's pictures, through all those of its exploration or of
the product, and through the product's field places, which hold copies too. The report's record
keeps what is said of each, marks who removed it and the day, and never takes it in again; its
number is never given to another. A removed picture whose file or whose page still lies here, as in
another checkout, is taken away again.

It says that history keeps what was committed: a file taken away stays in every earlier commit.

Refused, writing nothing, for a report or a picture the location does not hold.

Exit codes:
  0  removed, or removed already
  1  refused, nothing written
  2  usage error
  3  the person's word is needed, nothing written"""

from __future__ import annotations

import argparse
import sys
from datetime import date

from _lib.application import all_pictures, running
from _lib.common import ids
from _lib.pages import person_page
from _lib.pictures import field_pictures, picture_acts, project_pictures
from _lib.pictures.picture_acts import Acted, quoted
from _lib.real_use.places import field_places
from _lib.records import acting
from _lib.records.acting import Context


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product research remove-pictures",
        description="Remove pictures a report keeps, from the project and from this computer. "
        "History keeps what was committed. Asked at a terminal, needed off one.",
        epilog="Example: pkit product research remove-pictures "
        "cafe--ex-001-espresso-machines--01-lever-machines --picture pic-003",
    )
    made.add_argument(
        "report",
        help="The report's id, such as `cafe--ex-001-espresso-machines--01-lever-machines`.",
    )
    made.add_argument(
        "--picture",
        dest="codes",
        action="append",
        required=True,
        metavar="CODE",
        help="A picture of the report, by its code, such as `pic-003`. Give it once for each.",
    )
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    with picture_acts.acting_on(ctx.root, str(args.report)) as acted:
        codes = acted.named(args.codes)
        kept = [code for code in codes if not acted.pictures[code].get(field_pictures.REMOVED)]
        files = _files(acted, codes)
        if not kept and not files:
            ctx.say(f"{quoted(codes)} of `{acted.report}` is removed already; nothing changed.")
            return
        removed = {"by": ctx.who, "on": ctx.on.isoformat()}
        acted.put(
            {
                code: {
                    **acted.pictures[code],
                    field_pictures.IN_PROJECT: False,
                    field_pictures.REMOVED: removed,
                }
                for code in kept
            }
        )
        for file in files:
            acted.files.take_away(file)
        acting.act(
            ctx,
            acted.files,
            f"Removed {quoted(codes)} of `{acted.report}`. {_gone(files)} "
            f"{project_pictures.HISTORY}{acted.copied}",
            question=f"Remove {quoted(codes)} of the report `{acted.report}`, for good? What is "
            f"said of each stays in the report. {project_pictures.HISTORY}",
            decided=args.person_decided,
        )


def _files(acted: Acted, codes: list[str]) -> list[str]:
    """Each file that may hold one of the pictures `codes` names, in the project and on this
    computer: its own, and the pages built to look through the report's pictures, through all those
    of its exploration or of the product, and through the product's field places, each with a copy
    of those it was built with."""
    root = acted.files.root
    named = ids.named(acted.part.exploration)
    products = [named.product] if named is not None and named.product else []
    held = [
        *(acted.file(code) for code in codes),
        *(
            acted.part.file(code, acted.pictures[code]).relative_to(root).as_posix()
            for code in codes
        ),
        person_page.lies_at(acted.part.rel, acted.report),
        *(
            person_page.lies_at(all_pictures.WORKSPACE, name)
            for name in (acted.part.exploration, *products)
        ),
        *(person_page.lies_at(field_places.WORKSPACE, product) for product in products),
    ]
    return [rel for rel in held if (root / rel).is_file()]


def _gone(files: list[str]) -> str:
    if not files:
        return "No file of it lies in this checkout; one may lie where its research ran."
    return f"Took away {', '.join(f'`{file}`' for file in files)}."


def main() -> int:
    return running.main(parser(), run, date.today())


if __name__ == "__main__":
    sys.exit(main())
