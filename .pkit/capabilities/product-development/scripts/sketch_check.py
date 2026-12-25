#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — sketch check, `pkit product sketch check <request> --from
<folder>`: hold the page a sketcher drew to its request, from the page's text (DEC-007 point 8;
DEC-008 point 8), and list everything wrong with it, each with its line, the part it concerns and,
where a size breaks a limit, the size and the limit. The folder is the sketcher's own, in
`.agent-workspace/product-development/sketches/`, and holds `page.html` and `hand-back.yaml`. The
page is put together as the save would write it, and not opened, so what only an open page shows is
not looked for, and the command says so. It writes nothing. Refused for a folder anywhere else or
with no page, and for a request the location does not hold, one withdrawn, one no sketcher was
started on, and one whose page could no longer be saved.

Exit codes:
  0  nothing found
  1  something found, or refused, with nothing checked
  2  usage
"""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

from _lib import (
    acting,
    ids,
    record_lines,
    recording,
    sketch_asked,
    sketch_checks,
    sketch_folder,
    sketch_request_writes,
)
from _lib import sketch_requests as requests
from _lib.acting import Context
from _lib.writes import Refused

#: What the check says each time of what it did not do, since a sketcher and a guide read it
#: (DEC-007 point 8).
NOT_OPENED = (
    "The page was read from its text and not opened, so what shows only in an open page, such as "
    "lettering too small to read, or a script that fails, was not looked for."
)


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product sketch check",
        description="Check the page a sketcher drew against its request, from the page's text, "
        "and list everything wrong with it. The page is not opened. Read-only. Exits 0 with "
        "nothing found, and 1 with something found, or refused.",
        epilog="Example: pkit product sketch check bike-repair--rq-001-booking-screen --from "
        f"{sketch_folder.WORKSPACE}/booking-screen",
    )
    made.add_argument(
        "id", help="The id of the request it was drawn for, such as `bike-repair--rq-001-booking`."
    )
    made.add_argument(
        "--from",
        dest="source",
        required=True,
        metavar="FOLDER",
        help=f"The sketcher's folder, in {sketch_folder.WORKSPACE}/, with its page, "
        f"`{sketch_folder.PAGE}`, and its hand-back document, `{sketch_folder.HAND_BACK}`.",
    )
    return made


def run(args: argparse.Namespace, ctx: Context) -> int:
    seen = record_lines.seen(ctx.root)
    if seen is None:
        raise Refused("the location holds no sketch request")
    found = recording.found(seen.held, str(args.id), [ids.SKETCH_REQUEST_NAMESPACE])
    data = found.record.data
    request_id = str(data["id"])
    named = ids.named(request_id)
    assert named is not None and named.product is not None
    sketch_request_writes.still_open(request_id, data)
    sketch_request_writes.still_drawable(seen.held, named.product, request_id, data)
    starts = requests.starts(data)
    if not starts:
        raise Refused(
            f"no start of a sketcher is recorded on `{request_id}`, and the page shows its "
            f"elements' words as they stood then: `pkit product sketch request record-start`"
        )
    folder = sketch_folder.read(ctx.root, Path(args.source))
    asked = sketch_asked.read(seen.held, named.product, data)
    wrong = sketch_checks.findings(ctx.root, folder, request_id, asked, starts[-1])
    for each in wrong:
        ctx.say(each.text())
    count = record_lines.count(len(wrong), "thing", "things")
    ctx.say(
        f"{count} to mend in `{folder.rel}/` before it could be saved for `{request_id}`."
        if wrong
        else f"Nothing is wrong in the text of `{folder.page_rel}`, held to `{request_id}`."
    )
    ctx.say(NOT_OPENED)
    return acting.REFUSED if wrong else acting.DONE


def main() -> int:
    return acting.main(parser(), run, date.today())


if __name__ == "__main__":
    sys.exit(main())
