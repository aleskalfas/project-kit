#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — element rename, `pkit product element rename <id> --name <name>
--why [--person-decided]`: rename an element on the person's yes, with why (DEC-007 point 3). Its
number stays and says which element is meant, so an id with an earlier name still leads to it. The
name changes in the element's file, in that file's name and in every data file of the product that
refers to the element, all or none, and the command says first which files it will change. Its
history keeps the name before, why, who and the moment. No fingerprint covers a name, so nothing
needs a look. Refused for an element the location does not hold, a name of another form, and one
another element of the product has or had; the element may take back a name of its own. The person's
word: asked at a terminal, needed off one."""

from __future__ import annotations

import argparse
import sys
from datetime import date, datetime
from pathlib import PurePosixPath

from _lib import acting, element_writes, elements, ids, kinds, layout
from _lib.acting import Context
from _lib.element_writes import Acted
from _lib.references import retargeted
from _lib.shaping_writes import quoted


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product element rename",
        description="Rename an element, with why, in its file, its file's name and every data "
        "file of the product that refers to it. The person's word: asked at a terminal, needed "
        "off one.",
    )
    made.add_argument("id", help="The element's id, such as `bike-repair--el-004-spares-drawer`.")
    made.add_argument(
        "--name", required=True, help="Its new name, of the form `element new` takes."
    )
    kinds.WHY.add_flags(made, required=True)
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    why = kinds.WHY.given(args)["why"]
    with element_writes.acting_on(ctx, args.id) as acted:
        name = element_writes.free_name(acted.held, acted.product, str(args.name), own=acted.id)
        was = elements.name_of(acted.record.data)
        if name == was:
            ctx.say(f"The element `{acted.id}` has that name already; nothing changed.")
            return
        renamed, rel, referring = _renamed(ctx, acted, name, was, why)
        ctx.say(f"Renaming `{acted.id}` to `{renamed}` changes these files:")
        ctx.say(f"  `{acted.record.rel}`, renamed `{rel}`")
        for each in referring:
            ctx.say(f"  `{each}`, which refers to it")
        acting.act(
            ctx,
            acted.files,
            f"Renamed the element `{acted.id}` to `{renamed}`: `{rel}`.",
            question=f"Rename the element `{acted.id}` to `{renamed}`, because {quoted(why)}?",
            decided=args.person_decided,
        )


def _renamed(
    ctx: Context, acted: Acted, name: str, was: str, why: str
) -> tuple[str, str, list[str]]:
    """Put the element, its file and each data file of the product that refers to it, by whatever
    name, into the write under the new name. Returns its new id, its new file, and each other file
    the write changes."""
    number = ids.read_numbered(acted.id)
    assert number is not None
    new = ids.element_id(acted.product, number.number, name)

    def current(named: str) -> str:
        return new if ids.read_numbered(named) == number else named

    data = element_writes.with_history(
        ctx,
        {**acted.record.data, "id": new},
        [elements.NAME],
        {elements.NAME: was},
        why,
    )
    rel = PurePosixPath(acted.record.rel).with_name(f"{new}{layout.SUFFIX}").as_posix()
    acted.files.move(acted.record.rel, rel, retargeted(data, current))
    referring = [
        record.rel
        for kind in acted.held.records
        for record_id, record in acted.held.of_product(acted.product, kind).items()
        if record_id != acted.id and acted.files.put(record.rel, retargeted(record.data, current))
    ]
    return new, rel, sorted(referring)


def main() -> int:
    return acting.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
