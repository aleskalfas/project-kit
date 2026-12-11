#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — new-principle, `pkit product new-principle --title --statement
--field --mechanism [--in-full] [--where-it-holds] [--origin]`: start a principle, its id the origin
and the next number never given, in `principles/` with the folder's `evidence.yaml`, which start
with the first principle (DEC-002 points 3, 5 and 6); the first principle records the origin
`--origin` names, and the first write records the location; content, so it asks nothing, and it
prints the id it gives."""

from __future__ import annotations

import argparse
import sys
from datetime import date

from _lib import acting, config, ids, layout, listing, model, numbering, principles, writes
from _lib.acting import Context
from _lib.writes import Refused

#: The evidence file a folder starts with: the evidence capability's shape, with no record yet.
EMPTY_EVIDENCE = "schema_version: 1\nrecords: []\n"


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product new-principle",
        description="Start a principle. The first names the origin of the repository's "
        "principles, which every principle's id begins with.",
    )
    principles.add_flags(made, required=True)
    made.add_argument(
        "--origin",
        help="The short name of this repository's principles, such as `habits-lab`: given with "
        "the first principle, and recorded once.",
    )
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    fields = principles.given(args)
    with numbering.locked(ctx.root):
        files = writes.Files(ctx.root, writes.for_writing(ctx.root))
        origin = _origin(ctx, files, args.origin)
        try:
            held = model.read(ctx.root, files.location)
        except listing.ListingFailed as exc:
            raise Refused(f"the files of `{files.location}` cannot be listed: {exc}") from exc
        name = ids.principle_numbering(origin)
        number = numbering.next_number(numbering.kept(held), held.numbered(), name)
        principle_id = ids.principle_id(origin, number)
        rel = layout.principle_path(files.location, principle_id)
        if files.value(rel) is not None:
            raise Refused(
                f"`{rel}` exists already, and holds no principle `{principle_id}`: move it"
            )
        files.put(rel, principles.content(principle_id, fields))
        files.put(layout.numbering_path(files.location), numbering.given(held, name, number))
        files.start(layout.evidence_beside(rel), EMPTY_EVIDENCE)
        acting.content(
            ctx, files, f"Started the principle `{principle_id}`, {fields['title']}: `{rel}`."
        )


def _origin(ctx: Context, files: writes.Files, named: str | None) -> str:
    """The origin of the repository's principles: the one recorded, which `named` must repeat where
    given, else `named`, which the write records."""
    try:
        recorded = config.read(ctx.root).origin
    except config.ConfigRefused as exc:
        raise Refused(str(exc)) from exc
    if recorded is not None:
        if named is not None and named != recorded:
            raise Refused(
                f"the origin of this repository's principles is recorded as `{recorded}`, and a "
                f"principle's id never changes: leave `--origin` out"
            )
        return recorded
    if named is None:
        raise Refused(
            "the first principle names the origin of this repository's principles, which every "
            "principle's id begins with: give `--origin <name>`, such as `--origin habits-lab`"
        )
    if not ids.is_segment(named):
        raise Refused(
            f"the origin `{named}` is no lower-case words joined by single hyphens, the first "
            f"beginning with a letter, such as `habits-lab`"
        )
    files.record(config.ORIGIN, named)
    return named


def main() -> int:
    return acting.main(parser(), run, date.today())


if __name__ == "__main__":
    sys.exit(main())
