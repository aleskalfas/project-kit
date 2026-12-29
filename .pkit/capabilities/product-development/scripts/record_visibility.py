#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — record-visibility, `pkit product record-visibility
public|private [--person-decided]`: record the person's word whether others than those who work on
the project can read it, with who said so and the day, in the capability's configuration (DEC-010
point 6). Nothing works it out for them, and no field picture goes into the project before it is
recorded.

`public` is refused while a picture stands in the project that others may not be given, one with no
open licence the person stated, and each is named with why. The files alone cannot mend what was
committed before, so the command says that history keeps it.

Exit codes:
  0  recorded, or recorded so already
  1  refused, nothing written
  2  usage error
  3  the person's word is needed, nothing written"""

from __future__ import annotations

import argparse
import sys
from datetime import date

from _lib.application import running
from _lib.common import config, numbering, writes
from _lib.common.config import Visibility
from _lib.common.writes import Files, Refused
from _lib.pictures import picture_acts, project_pictures
from _lib.records import acting, recording
from _lib.records.acting import Context


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product record-visibility",
        description="Record whether others than those who work on this project can read it, which "
        "decides which field pictures may stand in it. It changes nothing where the project is "
        "hosted. Asked at a terminal, needed off one.",
        epilog="Example: pkit product record-visibility private",
    )
    made.add_argument(
        "state",
        choices=config.VISIBILITIES,
        help="`public` where others can read the project, `private` where nobody but those who "
        "work on it can.",
    )
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    with numbering.locked(ctx.root):
        before = picture_acts.visibility(ctx.root)
        if before is not None and before.state == args.state:
            ctx.say(f"Recorded already, and nothing changed: {before.said()}.")
            return
        files = Files(ctx.root, writes.for_writing(ctx.root))
        now = Visibility(str(args.state), ctx.who, ctx.on.isoformat())
        if now.public:
            _refuse_closed(files)
        files.record(config.VISIBILITY, now.as_data())
        acting.act(
            ctx,
            files,
            _done(now),
            question=_question(now, before),
            decided=args.person_decided,
        )


def _refuse_closed(files: Files) -> None:
    """Refuse while a picture stands in the project that others may not be given."""
    closed = project_pictures.closed(recording.held(files))
    if not closed:
        return
    named = "\n".join(f"  {file}: {why}" for file, why in closed)
    raise Refused(
        f"others may not be given each picture that stands in the project:\n{named}\n"
        f"State the licence you found on a picture's page, `pkit product research state-rights`, "
        f"or remove the picture, `pkit product research remove-pictures`. "
        f"{project_pictures.HISTORY}"
    )


def _question(now: Visibility, before: Visibility | None) -> str:
    earlier = f" Until now: {before.said()}." if before is not None else ""
    if now.public:
        return (
            f"Record that others can read this project? Then only the pictures you found openly "
            f"licensed go in.{earlier} {project_pictures.HISTORY}"
        )
    return (
        f"Record that nobody but those who work on this project can read it? Then every picture "
        f"you do not leave out goes in, one with no known licence too.{earlier}"
    )


def _done(now: Visibility) -> str:
    said = f"Recorded in `{config.CONFIG}`: {now.said()}."
    if now.public:
        return f"{said} {project_pictures.HISTORY}"
    return f"{said} Before others come to read it, record `public` first."


def main() -> int:
    return running.main(parser(), run, date.today())


if __name__ == "__main__":
    sys.exit(main())
