#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""lean-business capability — set-first-build: say what a product's first build needs to test
an assumption, or clear it (lean-business DEC-008 point 2).

Content the person writes, like the assumption's statement, so it asks nothing and records
no who or when, and takes no fingerprint, since nothing rests on it. One of three kinds, in
the person's words: `--to-build`, what the first build must hold to test it;
`--tested-without-building`, how it is tested instead; or `--accepted-risk`, why it is left
untested. Each replaces what the assumption held; `--clear` removes it. It is no state of
the assumption, whose outcome still follows from its experiments, and it stays when the
assumption is settled, though the specification shows it only while the assumption is open.
The assumption is named as every command names one (`naming.named`).

Usage:
  pkit lean set-first-build <assumption>
                            (--to-build <what> | --tested-without-building <how>
                             | --accepted-risk <why> | --clear)

Exit codes:
  0  written
  1  refused: nothing was written
  2  usage
"""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

_HERE = Path(__file__).parent
sys.path.insert(0, str(_HERE))

from _lib import acting, assumptions, editing, first_build, ids, naming, writes
from _lib.acting import Context
from _lib.writes import Refused


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit lean set-first-build",
        description="Say what a product's first build needs to test an assumption, or clear it.",
    )
    made.add_argument(
        "assumption",
        help="The assumption, by its id, `<idea>--<variant>--<assumption>`, the part after the "
        "idea, or its own part.",
    )
    said = made.add_mutually_exclusive_group(required=True)
    said.add_argument(
        "--to-build",
        metavar="WHAT",
        help="What the first build must hold to test it, in your words.",
    )
    said.add_argument(
        "--tested-without-building",
        metavar="HOW",
        help="How it is tested instead of building, in your words.",
    )
    said.add_argument(
        "--accepted-risk",
        metavar="WHY",
        help="Why it is left untested in the first build, in your words.",
    )
    said.add_argument("--clear", action="store_true", help="Remove what it says.")
    return made


def _given(args: argparse.Namespace) -> tuple[str, str] | None:
    """The kind and the words given, or None for --clear."""
    for kind, words in (
        (first_build.TO_BUILD, args.to_build),
        (first_build.WITHOUT_BUILDING, args.tested_without_building),
        (first_build.ACCEPTED_RISK, args.accepted_risk),
    ):
        if words is not None:
            text = str(words).strip()
            if not text:
                raise Refused("what the first build needs is said in words")
            return kind, text
    return None


def run(args: argparse.Namespace, ctx: Context) -> None:
    given = _given(args)
    files = writes.Files(ctx.root, writes.for_writing(ctx.root))
    assumption_id = naming.named(files, naming.ASSUMPTION, str(args.assumption))
    listed = assumptions.open_list(files, ids.qualifier(assumption_id))
    _, assumption = listed.find(assumption_id)
    if given is None:
        if first_build.FIELD not in assumption:
            raise Refused(
                f"`{assumption_id}` says nothing of what the first build needs, so there is "
                f"nothing to clear"
            )
        del assumption[first_build.FIELD]
        done = f"Cleared what the first build needs for `{assumption_id}`."
    else:
        kind, text = given
        answer = editing.mapping([("kind", kind), ("text", text)])
        editing.place(assumption, first_build.FIELD, answer, assumptions.ORDER)
        done = (
            f"Set what the first build needs for `{assumption_id}`: "
            f"{first_build.Answer(kind, text).words()}."
        )
    files.put(listed.rel, listed.doc)
    acting.content(ctx, files, done)


def main() -> int:
    return acting.main(parser(), run, date.today())


if __name__ == "__main__":
    sys.exit(main())
