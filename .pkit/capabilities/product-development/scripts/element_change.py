#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — element change, `pkit product element change <id> [--purpose]
[--how-it-works] [--clear purpose|how-it-works]... [--stands-for <id> | --stands-for-people <words>
| --stands-for-nothing] [--answers <link>...] --why [--person-decided]`: change what an element is
for, how it works, or what a scene element stands for, on the person's yes to its words (DEC-007
point 3), each field given replacing its words whole. The element's history keeps what each said
before, why, who and the moment. Its name, its container and its mark are changed by `rename`,
`move` and `mark`. An element that is a kind of another may clear its purpose too, and then takes
it over (DEC-021 point 3). The id is read by its number.

A link that says what the element takes after, and that needs a look, is answered by a change of the
element's purpose or of how it works where `--answers` names it, `<element>:<used-thing>`, one or
several (DEC-016 point 4). It then keeps what the field now says, and its history that this answered
it, with the same why. One that needs a look and is not named stays listed, and the command says so.

Refused, writing nothing: an element the location does not hold, a cleared purpose of one that is a
kind of nothing, a product element given what it
stands for, a factor of another product or none the location holds, and, with `--answers`, a link of
another element, one that needs no look, and a change of neither the purpose nor how it works. The
person's word: asked at a terminal, needed off one."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Mapping
from datetime import date, datetime
from typing import Any

from _lib.application import running
from _lib.common.writes import Refused
from _lib.real_use.takes_after import takes_after_reworded
from _lib.records import acting, kinds
from _lib.records.acting import Context
from _lib.records.elements import element_writes, elements, kind_of
from _lib.records.shaping.shaping_writes import quoted


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product element change",
        description="Change what an element is for, how it works or, for a scene element, what it "
        "stands for, with why. The person's word: asked at a terminal, needed off one.",
    )
    made.add_argument("id", help="The element's id, such as `bike-repair--el-004-spares-drawer`.")
    kinds.ELEMENT.add_flags(made, required=False, clears=(elements.PURPOSE,))
    element_writes.stands_for_flags(made, clearing=True)
    made.add_argument(
        "--answers",
        nargs="+",
        default=[],
        metavar="LINK",
        help="Each link that says what the element takes after, and that needs a look, which this "
        "change of its purpose or of how it works answers, as `<element>:<used-thing>`, the way "
        "`status` names it. One left out stays listed.",
    )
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
        if not fields[elements.PURPOSE] and not kind_of.GENERAL.ids(before):
            raise Refused(
                f"`{acted.id}` is a kind of nothing it could take over what it is for from: change "
                f"that, `--{elements.PURPOSE}`, rather than clear it"
            )
        if restood:
            fields[elements.STANDS_FOR] = stood
        changed = element_writes.changed(ctx, before, fields, why)
        reworded = elements.covered_words(before) != elements.covered_words(changed)
        if args.answers and not reworded:
            raise Refused(
                "`--answers` is for a change of the element's purpose or of how it works, and this "
                "changes neither: say that a link still holds with `pkit product confirm`"
            )
        links = (
            takes_after_reworded.of(ctx, acted, args.answers, why)
            if reworded
            else takes_after_reworded.NOTHING
        )
        question = (
            f"Change the element `{acted.id}` to read {_reads(before, changed)}, because "
            f"{quoted(why)}?"
        )
        element_writes.write(
            ctx,
            acted,
            changed,
            f"Changed the element `{acted.id}`",
            question="\n".join([question, *links.asked()]),
            decided=args.person_decided,
        )
        for line in links.told():
            ctx.say(line)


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
