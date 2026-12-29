#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — element new, `pkit product element new <product> --name --mark
product|scene --purpose [--how-it-works] [--container <id>] [--stands-for <id> |
--stands-for-people <words>] [--person-decided]`: write an element of a product, one thing its ideas
are made of, on the person's yes to its words (DEC-007 point 3): its name, its mark, product or
scene, what it is for, how it works, once that is known, the element that contains it, none for a
root of the tree, and, for a scene element, what it stands for, a factor of the product's context or
a group of its people in words. Its id is the product's, `el`, the next number never given within
the product and its name, `<product>--el-<NNN>-<name>`, its file named by it. Refused for a product
the location does not hold, a name of another form or one another element of the product has or had,
a container or a factor of another product or none the location holds, and a product element that
names what it stands for. The person's word: asked at a terminal, needed off one."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Mapping
from datetime import date, datetime
from typing import Any

from _lib.application import running
from _lib.common.model import Holdings
from _lib.records import acting, kinds
from _lib.records.acting import Context
from _lib.records.elements import element_writes, elements


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product element new",
        description="Write an element of a product, one thing its ideas are made of, on your yes "
        "to its words. Asked at a terminal, needed off one.",
    )
    made.add_argument("product", help="The product's id, such as `bike-repair`.")
    made.add_argument(
        "--name",
        required=True,
        help="Its name, lower-case words joined by single hyphens, never ending in a hyphen and "
        "digits alone. It says what the element is for, unique within the product: "
        "`arrival-notice`, never `notice`.",
    )
    made.add_argument(
        "--mark",
        required=True,
        choices=elements.MARKS,
        help="`product`, a piece of what the product is, or `scene`, shown around the product to "
        "set the moment it is used.",
    )
    kinds.ELEMENT.add_flags(made, required=True)
    kinds.CONTAINER.add_flag(made, required=False)
    element_writes.stands_for_flags(made)
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    words = kinds.ELEMENT.given(args)
    product = str(args.product)

    def drafts(held: Holdings) -> Mapping[str, Mapping[str, Any]]:
        stood = element_writes.stands_for(held, product, args)
        element_writes.scene_only(args.mark, stood)
        container = args.container
        fields = {
            elements.MARK: args.mark,
            **({elements.STANDS_FOR: stood} if stood else {}),
            **(element_writes.contained_by(held, product, container) if container else {}),
            **words,
        }
        return {str(args.name): fields}

    element_writes.write_new(ctx, product, drafts, decided=args.person_decided)


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
