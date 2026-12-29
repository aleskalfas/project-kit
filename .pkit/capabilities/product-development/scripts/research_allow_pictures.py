#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — research allow-pictures, `pkit product research allow-pictures
<exploration> --part <slug>... --keep <number> [--person-decided]`: record the person's yes to
pictures for parts of an exploration (DEC-010 point 5): which parts, how many pictures each may
keep, who said so and the day, in a file beside the exploration, `<exploration>.pictures-yes.yaml`.
Until it stands, no look runs for a part. It asks with what the yes may cost at most, in looks and
in US dollars, and says that each picture looked at goes to the model's provider. A later yes to a
part replaces its number.

It then puts the pinned imaging library on this computer, asking the network for it, so that no look
waits for it. Where that fails, nothing is recorded.

Refused for an exploration the location does not hold, a part of another form or whose report is
saved, and a number below one. The person's word: asked at a terminal, needed off one."""

from __future__ import annotations

import argparse
import sys
from datetime import date

from _lib.application import running
from _lib.common import ids, layout
from _lib.common.model import Holdings
from _lib.common.writes import Refused
from _lib.pictures import picture_limits, picture_yes
from _lib.pictures.taking import redrawing
from _lib.records import acting, fingerprint, recording
from _lib.records.acting import Context
from _lib.research import notes


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product research allow-pictures",
        description="Record your yes to pictures for parts of an exploration, with how many each "
        "may keep, and put the imaging library on this computer. Asked at a terminal, needed off "
        "one.",
        epilog="Example: pkit product research allow-pictures cafe--ex-001-espresso-machines "
        "--part lever-machines --part how-they-were-sold --keep 20",
    )
    made.add_argument(
        "id", help="The id of the exploration, such as `cafe--ex-001-espresso-machines`."
    )
    made.add_argument(
        "--part",
        dest="parts",
        action="append",
        required=True,
        metavar="SLUG",
        help="A part of the exploration, by its slug, such as `lever-machines`. Give it once for "
        "each part.",
    )
    made.add_argument(
        "--keep",
        type=int,
        required=True,
        metavar="NUMBER",
        help="How many pictures each part may keep. It may look at three times as many.",
    )
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    keep, parts = int(args.keep), list(dict.fromkeys(str(each) for each in args.parts))
    if keep < 1:
        raise Refused("`--keep` is the number of pictures each part may keep, one at least")
    with recording.acting_on(ctx.root, args.id, ids.EXPLORATION_NAMESPACE) as acted:
        for part in parts:
            _open(acted.held, acted.id, part)
        judged = {fingerprint.BY: ctx.who, fingerprint.ON: ctx.on.isoformat()}
        rel = layout.pictures_yes_path(acted.record.rel)
        acted.files.put(rel, picture_yes.file_with(acted.held, acted.id, parts, keep, judged))
        acting.consent(ctx, _question(acted.id, parts, keep), args.person_decided)
        try:
            redrawing.install()
        except redrawing.NoLibrary as exc:
            raise Refused(f"{exc}, so your yes is not recorded: run it again once it can") from exc
        acting.content(
            ctx,
            acted.files,
            f"Recorded your yes to at most {keep} pictures for {_named(parts)} of the "
            f"exploration `{acted.id}`: `{rel}`. The imaging library is on this computer.",
        )


def _open(held: Holdings, exploration: str, part: str) -> None:
    """Refuse a slug of another form, and a part whose report is saved."""
    if not ids.is_segment(part):
        raise Refused(
            f"`{part}` is no slug: lower-case words of letters and digits, the first beginning "
            f"with a letter, joined by single hyphens, such as `lever-machines`"
        )
    saved = notes.report_on(held, exploration, part)
    if saved is not None:
        raise Refused(f"the report on `{part}` is saved, `{saved}`, and keeps no more pictures")


def _question(exploration: str, parts: list[str], keep: int) -> str:
    """The question that takes the person's yes, with what it may cost at most."""
    limits = picture_limits.read_looks()
    looks = len(parts) * keep * limits.looks
    dollars = looks * limits.cents / 100
    return (
        f"Let the researchers of `{exploration}` have pictures looked at, and keep at most {keep} "
        f"for {_named(parts)}? That is at most {looks} looks in all, about {dollars:.2f} US "
        f"dollars at the most, and each picture looked at goes to the model's provider. A look "
        f"that did not end in its time, as on a busy computer, is not counted the first time, "
        f"which may at most double that. The project holds no picture until you have seen "
        f"them and say yes to that: until then they lie on this computer, and in any conversation "
        f"you ask to have one sent to."
    )


def _named(parts: list[str]) -> str:
    named = ", ".join(f"`{part}`" for part in parts)
    return f"each of the parts {named}" if len(parts) > 1 else f"the part {named}"


def main() -> int:
    return running.main(parser(), run, date.today())


if __name__ == "__main__":
    sys.exit(main())
