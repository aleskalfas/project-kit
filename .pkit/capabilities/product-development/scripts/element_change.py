#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — element change, `pkit product element change <id> [--purpose]
[--how-it-works] [--clear how-it-works] [--stands-for <id> | --stands-for-people <words> |
--stands-for-nothing] --why [--person-decided]`: change what an element is for, how it works, or
what a scene element stands for, on the person's yes to its words (DEC-007 point 3), each field
given replacing its words whole. The element's history keeps what each said before, why, who and the
moment. Its name, its container and its mark are changed by `rename`, `move` and `mark`. The id is
read by its number. Refused for an element the location does not hold, a product element given what
it stands for, and a factor of another product or none the location holds. The person's word: asked
at a terminal, needed off one."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Mapping
from datetime import date, datetime
from typing import Any

from _lib.application import running
from _lib.records import acting, kinds
from _lib.records.acting import Context
from _lib.records.elements import element_writes, elements
from _lib.records.shaping.shaping_writes import quoted


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product element change",
        description="Change what an element is for, how it works or, for a scene element, what it "
        "stands for, with why. The person's word: asked at a terminal, needed off one.",
    )
    made.add_argument("id", help="The element's id, such as `bike-repair--el-004-spares-drawer`.")
    kinds.ELEMENT.add_flags(made, required=False)
    element_writes.stands_for_flags(made, clearing=True)
    kinds.WHY.add_flags(made, required=True)
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    why = kinds.WHY.given(args)["why"]
    with element_writes.acting_on(ctx, args.id) as acted:
        before = acted.record.data
        stood = element_writes.stands_for(acted.held, acted.product, args)
        element_writes.scene_only(before.get(elements.MARK), stood)
        restood = stood is not None or args.stands_for_nothing
        after = kinds.ELEMENT.changed(before, args, more=restood)
        fields = {key: after.get(key) for key in kinds.ELEMENT.fields}
        if restood:
            fields[elements.STANDS_FOR] = stood
        changed = element_writes.changed(ctx, before, fields, why)
        element_writes.write(
            ctx,
            acted,
            changed,
            f"Changed the element `{acted.id}`",
            question=f"Change the element `{acted.id}` to read {_reads(before, changed)}, because "
            f"{quoted(why)}?",
            decided=args.person_decided,
        )


def _reads(before: Mapping[str, Any], after: Mapping[str, Any]) -> str:
    """Each field that differs between `before` and `after`, as it now reads and as it did."""
    said = [
        f"{field.label} {_words(after.get(key))}, where it read {_words(before.get(key))}"
        for key, field in kinds.ELEMENT.fields.items()
        if before.get(key) != after.get(key)
    ]
    stood, stands = before.get(elements.STANDS_FOR), after.get(elements.STANDS_FOR)
    if stood != stands:
        now = elements.stood_said(stands or {})
        said.append(f"standing for {now}, where it stood for {elements.stood_said(stood or {})}")
    return "; ".join(said)


def _words(text: object) -> str:
    return quoted(text) if text else "nothing"


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
