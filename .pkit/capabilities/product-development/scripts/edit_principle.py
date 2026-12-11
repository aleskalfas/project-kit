#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — edit-principle, `pkit product edit-principle <id> [--title]
[--statement] [--field] [--mechanism] [--in-full] [--where-it-holds] [--clear <field>]`: change a
principle's words, each given field replacing its words whole, its id never changing (DEC-002 points
5 and 7); the file is written only where its content changes, and each verdict that judged it as it
stood then counts for nothing until the person gives it again, which the command says; content, so
it asks nothing."""

from __future__ import annotations

import argparse
import sys
from datetime import date

from _lib import acting, listing, model, principles, support, writes
from _lib.acting import Context
from _lib.writes import Refused


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product edit-principle",
        description="Change a principle's words. Its id never changes.",
    )
    made.add_argument("id", help="The principle's id, such as `habits-lab--pri-007`.")
    principles.add_flags(made, required=False)
    made.add_argument(
        "--clear",
        action="append",
        choices=principles.OPTIONAL,
        default=[],
        help="Take out a field a principle may leave out.",
    )
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    fields = principles.given(args)
    cleared = list(dict.fromkeys(args.clear))
    if not fields and not cleared:
        raise Refused("give a field to change, such as `--statement <words>`, or `--clear <field>`")
    both = [name for name in cleared if name in fields]
    if both:
        raise Refused(f"`{both[0]}` is both given and cleared: do one")
    files = writes.Files(ctx.root, writes.for_writing(ctx.root))
    try:
        held = model.read(ctx.root, files.location)
    except listing.ListingFailed as exc:
        raise Refused(f"the files of `{files.location}` cannot be listed: {exc}") from exc
    record = held.principle(args.id)
    if record is None:
        raise Refused(f"`{files.location}/` holds no principle `{args.id}`")
    changed = {key: value for key, value in record.data.items() if key not in cleared}
    changed.update(fields)
    if not files.put(record.rel, changed):
        ctx.say(f"The principle `{args.id}` says that already; nothing changed.")
        return
    acting.content(ctx, files, f"Changed the principle `{args.id}`: `{record.rel}`.")
    _say_what_stops_counting(ctx, args.id, record, held.research_of(args.id))


def _say_what_stops_counting(
    ctx: Context, principle_id: str, before: model.Record, research: model.Record | None
) -> None:
    """Name each verdict that judged the principle as it stood before the change, and now counts for
    nothing."""
    if research is None:
        return
    stopped = [each for each in support.verdicts(before.data, research) if each.current]
    if not stopped:
        return
    studies = ", ".join(f"`{each.study}`" for each in stopped)
    ctx.say(
        f"The verdicts on {studies} judged the principle as it stood, and count for nothing until "
        f"you give each again, `pkit product judge-study {principle_id} <study> "
        f"<verdict>`, or the principle goes back to what they judged."
    )


def main() -> int:
    return acting.main(parser(), run, date.today())


if __name__ == "__main__":
    sys.exit(main())
