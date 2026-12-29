#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — research state-rights, `pkit product research state-rights
<report> --picture <code>... [--licence <licence>] [--owner <name>] [--person-decided]`: record the
owner or the licence of a report's pictures by the person's word, once they opened the page that
shows them, with who said so and the day, before what the page's text and the file name (DEC-010
point 7). One said before is replaced.

Only a licence stated so lets a picture into a project others can read, and only an open one, which
the command tells by its name alone: the public domain, CC0, CC BY or CC BY-SA, each but the first
with its version where the person gives one. Any other is recorded in the person's words, and the
command says that it is not open. CC BY and CC BY-SA ask for the owner's name.

Refused, writing nothing: neither an owner nor a licence; a report or a picture the location does
not hold; a picture that was removed; and a statement that would leave a picture standing against
the rule in a project others can read.

Exit codes:
  0  recorded
  1  refused, nothing written
  2  usage error
  3  the person's word is needed, nothing written"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Mapping
from datetime import date
from typing import Any

from _lib.application import running
from _lib.common.plain_text import plain
from _lib.common.reading import as_mapping
from _lib.common.writes import Refused
from _lib.pictures import field_pictures, picture_acts, picture_rights
from _lib.pictures.picture_acts import Acted, quoted
from _lib.records import acting
from _lib.records.acting import Context


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product research state-rights",
        description="Record the licence or the owner of pictures a report keeps, as you found it "
        "on the page that shows them. Where others can read the project, a picture goes in only "
        f"under an open licence you stated: {picture_rights.OPEN}. Asked at a terminal, needed "
        "off one.",
        epilog="Example: pkit product research state-rights "
        "cafe--ex-001-espresso-machines--01-lever-machines --picture pic-003 "
        '--licence "CC BY-SA 4.0" --owner "A. Baker"',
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
    made.add_argument(
        "--licence",
        help="The licence, such as `CC BY 4.0`, `CC0`, `public domain`, or another in its own "
        "words.",
    )
    made.add_argument("--owner", help="Who owns the picture, as its page names them.")
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    said = {
        key: " ".join(words.split())
        for key, words in (
            (field_pictures.LICENCE, args.licence),
            (field_pictures.OWNER, args.owner),
        )
        if words is not None
    }
    if not said or not all(said.values()):
        raise Refused("give the licence, `--licence`, the owner, `--owner`, or both, in words")
    if (words := said.get(field_pictures.LICENCE)) and (
        known := picture_rights.open_licence(words)
    ):
        said[field_pictures.LICENCE] = known.name
    with picture_acts.acting_on(ctx.root, str(args.report)) as acted:
        codes = acted.named(args.codes)
        if removed := [code for code in codes if acted.pictures[code].get(field_pictures.REMOVED)]:
            raise Refused(f"{quoted(removed)} of `{acted.report}` was removed")
        changed = {code: acted.pictures[code] for code in codes}
        for key, name in said.items():
            changed = {
                code: picture_rights.stating(picture, key, name, ctx.who, ctx.on.isoformat())
                for code, picture in changed.items()
            }
        acted.put(changed)
        named = " and ".join(f"the {key} {name}" for key, name in said.items())
        opens = " ".join(_opens(code, picture) for code, picture in changed.items())
        acting.act(
            ctx,
            acted.files,
            f"Recorded {named} for {quoted(codes)} of `{acted.report}`, by your word, in "
            f"`{acted.record.rel}`. {opens}{acted.copied}",
            question=f"Record {named} for {_pages(acted, codes)}, as you found it there? {opens}",
            decided=args.person_decided,
        )


def _opens(code: str, picture: Mapping[str, Any]) -> str:
    """Whether `picture` may now stand in a project others can read."""
    why = picture_rights.closed(picture)
    if why is None:
        return f"`{code}` may stand in a project others can read."
    return f"`{code}` may not stand in a project others can read: {why}."


def _pages(acted: Acted, codes: list[str]) -> str:
    """Each picture `codes` names, with the page that shows it, which the person opened."""
    return ", ".join(
        f"`{code}` on {plain(str(page.get(field_pictures.ADDRESS, 'its page')))}"
        for code in codes
        for page in [as_mapping(acted.pictures[code].get(field_pictures.PAGE))]
    )


def main() -> int:
    return running.main(parser(), run, date.today())


if __name__ == "__main__":
    sys.exit(main())
