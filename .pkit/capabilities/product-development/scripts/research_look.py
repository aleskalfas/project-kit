#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — research look, `pkit product research look <id> --from <file>`:
have pictures of a field looked at while a researcher still searches, for one part of the
exploration `<id>`, on the person's yes to pictures (DEC-010 points 2 to 5).

It reads one document, which a researcher wrote in product-development's folder of the agent
workspace, `.agent-workspace/product-development/research/` (`_lib/look_document.py` gives its
shape), and removes it once it answered. The document asks for one of two things:

- **A page's pictures,** which it lists with the words beside each. Nobody looks at one.
- **Up to three pictures,** each by its page and its caption or address there, with what is looked
  for. It takes each from its page, its pixels alone (`_lib/picture_taking.py`), and has each looked
  at in a run of its own by the capability's picture viewer (`_lib/picture_viewer.py`), all at once.
  It answers with a code for each and, in short, what the picture shows, or why there is none, and
  keeps each picture it took, with the whole description, in the part's folder of the agent
  workspace, until the part's report is saved.

It names each site on standard error before it first asks it. All of a call is done, or given up,
within the time `pictures/limits.yaml` gives it.

It refuses, asking no site for anything: without the person's yes to pictures for that part; past
the count of pages or of looks that yes allows; once the part's report is saved; for a document
outside the researcher's folder; while version control does not leave the pictures' folder out; and
where the imaging library is not on this computer. It judges nothing and records no one.

Usage:
  pkit product research look <id> --from <file>

Exit codes:
  0  answered: each picture, or why one was not taken or not looked at
  1  refused: no site was asked for anything
  2  usage
"""

from __future__ import annotations

import argparse
import contextlib
import sys
import time
from collections.abc import Iterator
from datetime import date, datetime
from pathlib import Path

from _lib import (
    acting,
    field_picture_lines,
    ids,
    listing,
    look_document,
    note_document,
    notes,
    numbering,
    part_pictures,
    picture_limits,
    picture_taking,
    picture_yes,
    recording,
    redrawing,
    writes,
)
from _lib.acting import Context
from _lib.fetching import Turn
from _lib.look_document import Look
from _lib.model import Holdings
from _lib.part_pictures import Ledger, PartPictures
from _lib.picture_limits import LookLimits
from _lib.picture_looking import Ended, Looking
from _lib.picture_taking import NotTaken
from _lib.site_turns import SiteTurns
from _lib.writes import Files, Refused


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product research look",
        description="Have pictures of a field looked at, for one part of an exploration, on the "
        "person's yes to pictures, or list the pictures a page shows, from a document in "
        f"{note_document.WORKSPACE}/. Asks nothing, and records no one.",
        epilog="Example: pkit product research look cafe--ex-001-espresso-machines --from "
        f"{note_document.WORKSPACE}/lever.yaml",
    )
    made.add_argument(
        "id", help="The id of the exploration, such as `cafe--ex-001-espresso-machines`."
    )
    made.add_argument(
        "--from",
        dest="source",
        required=True,
        help=f"The document that says what to look at, a file in {note_document.WORKSPACE}/. It "
        "is removed once the look answered, and left after a refusal.",
    )
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    by = time.monotonic() + picture_limits.read().call
    limits = picture_limits.read_looks()
    source = note_document.source(ctx.root, Path(args.source))
    try:
        text = source.read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise Refused(f"`{args.source}` cannot be read: {exc}") from exc
    asked = look_document.read(text, str(args.source), limits.in_a_call)
    part = PartPictures(ctx.root, str(args.id), asked.part)
    _left_out(ctx.root)
    keep, codes = _counted(ctx, part, asked, limits)
    turns = SiteTurns(ctx.root / part_pictures.WORKSPACE / part_pictures.TURNS)
    turn = _naming_each_site(ctx, turns.turn)
    if asked.page is not None:
        said = _listed(asked.page, by, turn, limits)
    else:
        looking = Looking(ctx.root, part.folder, ctx.moment, by, turn, limits)
        said = _looked(ctx, part, asked, codes, looking)
    ledger = part.read()
    for line in (field_picture_lines.DATA, *said):
        ctx.say(line)
    ctx.say(
        f"Left for this part: {keep * limits.looks - ledger.looks} looks and "
        f"{keep * limits.pages - ledger.pages} pages. Its report may keep {keep} pictures."
    )
    source.unlink(missing_ok=True)


def _naming_each_site(ctx: Context, turn: Turn) -> Turn:
    """`turn`, with each site named before it is first asked (DEC-010 point 5)."""
    named: set[str] = set()

    @contextlib.contextmanager
    def naming(site: str, by: float) -> Iterator[None]:
        if site not in named:
            named.add(site)
            print(f"asks `{site}`", file=ctx.err, flush=True)
        with turn(site, by):
            yield

    return naming


def _left_out(root: Path) -> None:
    """Refuse where version control would take the pictures in."""
    try:
        left_out = listing.left_out(root, f"{part_pictures.WORKSPACE}/{part_pictures.LEDGER}")
    except listing.ListingFailed as exc:
        raise Refused(f"it cannot be told whether git leaves the pictures out: {exc}") from exc
    if not left_out:
        raise Refused(
            f"git does not leave `{part_pictures.WORKSPACE}/` out, so a commit could take in "
            f"pictures the person has not seen: `pkit sync` leaves the agent workspace out"
        )


def _counted(
    ctx: Context, part: PartPictures, asked: Look, limits: LookLimits
) -> tuple[int, list[str]]:
    """Count what is asked, before any site is, and return how many pictures the part may keep, and
    a code for each picture asked for. Raises Refused where the part may ask for nothing, or for
    less."""
    with numbering.locked(ctx.root):
        held = recording.held(Files(ctx.root, writes.recorded_alone(ctx.root, "a look")))
        recording.found(held, part.exploration, [ids.EXPLORATION_NAMESPACE])
        keep = picture_yes.keeps(held, part.exploration, part.part)
        if keep is None:
            raise Refused(
                f"the person gave no yes to pictures for the part `{part.part}` of "
                f"`{part.exploration}`: link its pictures by their pages instead"
            )
        ledger = part.read()
        _still_open(held, part, ledger)
        codes = ledger.take(keep, asked.pages, len(asked.pictures), limits)
        part.write(ledger)
    return keep, codes


def _still_open(held: Holdings, part: PartPictures, ledger: Ledger) -> None:
    """Refuse once the part's report is saved."""
    saved = ledger.report or notes.report_on(held, part.exploration, part.part)
    if saved is not None:
        raise Refused(f"the part's report is saved, `{saved}`, and it keeps no more pictures")


def _listed(page: str, by: float, turn: Turn, limits: LookLimits) -> list[str]:
    try:
        shown = picture_taking.shown(page, by, turn=turn)
    except NotTaken as exc:
        return field_picture_lines.not_taken(page, exc, limits)
    return [
        f"{len(shown.pictures)} pictures on {shown.address}:",
        *field_picture_lines.listed(shown.pictures, limits, more=shown.more),
    ]


def _looked(
    ctx: Context, part: PartPictures, asked: Look, codes: list[str], looking: Looking
) -> list[str]:
    """Look at the pictures asked for, keep those that were taken under their codes, and say what
    became of each."""
    try:
        ended = looking.at_all(asked.pictures, codes)
    except redrawing.NoLibrary as exc:
        with numbering.locked(ctx.root):
            ledger = part.read()
            ledger.pages -= asked.pages
            ledger.looks -= len(codes)
            part.write(ledger)
        raise Refused(
            f"{exc}. The person's yes, given again through `pkit product research "
            f"allow-pictures`, puts it there; until then, link the pictures by their pages"
        ) from exc
    _keep(ctx, part, dict(zip(codes, ended, strict=True)))
    lines: list[str] = []
    for code, each, wanted in zip(codes, ended, asked.pictures, strict=True):
        if isinstance(each.picture, NotTaken):
            which = wanted.asked.caption or wanted.asked.address
            named = f"{which}, on {wanted.asked.page}"
            lines += field_picture_lines.not_taken(named, each.picture, looking.limits)
        else:
            lines += field_picture_lines.looked_at(code, each.picture)
    return lines


def _keep(ctx: Context, part: PartPictures, ended: dict[str, Ended]) -> None:
    """Keep each picture that was taken in the part's ledger, and give back the looks that did not
    start. Raises Refused where the part's report was saved meanwhile, and removes their files."""
    taken = {code: e.picture for code, e in ended.items() if not isinstance(e.picture, NotTaken)}
    with numbering.locked(ctx.root):
        ledger = part.read()
        if ledger.report is not None:
            for code, picture in taken.items():
                part.file(code, picture).unlink(missing_ok=True)
            raise Refused(f"the part's report was saved meanwhile, `{ledger.report}`")
        ledger.looks -= sum(not each.looked for each in ended.values())
        ledger.pictures.update(taken)
        part.write(ledger)


def main() -> int:
    return acting.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
