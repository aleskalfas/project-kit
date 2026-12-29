#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — shaping point drop-element, `pkit product shaping point
drop-element <id> <element> --why [--person-decided]`: have a shaping point no longer name an
element it concerns, on the person's word, with why (DEC-006 point 2; DEC-007 point 3). The shaping
point keeps the element it named, why, who and the moment, so the path stays; `shaping point add`
may name it again. Its question, options and states are left as they are, and nothing needs a look.
Refused for a shaping point the location does not hold, and an element it does not name. The
person's word: asked at a terminal, needed off one."""

from __future__ import annotations

import argparse
import sys
from datetime import date, datetime

from _lib.application import running
from _lib.common import ids, writes
from _lib.common.model import Record
from _lib.common.reading import as_list
from _lib.common.writes import Refused
from _lib.records import acting, kinds, recording
from _lib.records.acting import Context
from _lib.records.elements import elements
from _lib.records.shaping import shaping, shaping_writes
from _lib.records.shaping.shaping_writes import quoted


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product shaping point drop-element",
        description="Have a shaping point no longer name an element it concerns, with why. The "
        "person's word: asked at a terminal, needed off one.",
    )
    made.add_argument("id", help="The shaping point's id, such as `bike-repair--sp-004-how-fast`.")
    made.add_argument(
        "element", help="The element's id, such as `bike-repair--el-004-spares-drawer`."
    )
    kinds.WHY.add_flags(made, required=True)
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    why = kinds.WHY.given(args)["why"]
    files = writes.Files(ctx.root, writes.for_writing(ctx.root))
    held = recording.held(files)
    record = shaping_writes.point(held, args.id)
    if not elements.concerns(record.data, args.element):
        raise Refused(f"the shaping point `{args.id}` names no element `{args.element}`")
    dropped = str(recording.found(held, args.element, [ids.ELEMENT_NAMESPACE]).record.data["id"])
    number = ids.read_numbered(dropped)
    kept = [each for each in kinds.CONCERNS.ids(record.data) if ids.read_numbered(each) != number]
    data = kinds.CONCERNS.replaced(
        record.data, kinds.CONCERNS.content({ids.ELEMENT_NAMESPACE: kept})
    )
    entry = {elements.ELEMENT: ids.reference(ids.ELEMENT_NAMESPACE, dropped), shaping.WHY: why}
    data[elements.DROPPED] = [
        *as_list(data.get(elements.DROPPED)),
        shaping_writes.stamped(ctx, entry),
    ]
    shaping_writes.write(
        ctx,
        files,
        held,
        [Record(record.rel, data)],
        f"The shaping point `{args.id}` no longer names `{dropped}`: `{record.rel}`.",
        question=f"Have the shaping point `{args.id}`, "
        f"{quoted(record.data.get(shaping.QUESTION, ''))}, no longer name the element "
        f"`{dropped}`, because {quoted(why)}?",
        decided=args.person_decided,
    )


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
