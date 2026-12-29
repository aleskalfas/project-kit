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

from _lib.application import running
from _lib.common import config, ids, layout, numbering, writes
from _lib.common.writes import Refused
from _lib.records import acting, kinds, recording
from _lib.records.acting import Context


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product new-principle",
        description="Start a principle. The first names the origin of the repository's "
        "principles, which every principle's id begins with.",
    )
    kinds.PRINCIPLE.add_flags(made, required=True)
    made.add_argument(
        "--origin",
        help="The short name of this repository's principles, such as `habits-lab`: given with "
        "the first principle, and recorded once.",
    )
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    fields = kinds.PRINCIPLE.given(args)
    with numbering.locked(ctx.root):
        files = writes.Files(ctx.root, writes.for_writing(ctx.root))
        origin = _origin(ctx, files, args.origin)
        held = recording.held(files)
        principle_id = ids.principle_id(
            origin, numbering.give(files, held, ids.principle_numbering(origin))
        )
        rel = layout.principle_path(files.location, principle_id)
        files.put_new(rel, kinds.PRINCIPLE.content(principle_id, fields))
        files.start(layout.evidence_beside(rel), writes.EMPTY_EVIDENCE)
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
    return running.main(parser(), run, date.today())


if __name__ == "__main__":
    sys.exit(main())
