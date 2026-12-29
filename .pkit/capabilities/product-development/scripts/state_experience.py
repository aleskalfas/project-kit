#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — state-experience, `pkit product state-experience <product>
[--intended] [--interaction] [--answers <id>...] [--person-decided]`: state a product's intended
experience, what it means its people to feel, understand or be able to do and the interaction that
brings it about, and the factors and principles it answers, each of the location and none of
another product (DEC-002 points 6 to 8); the first statement needs both texts, and a later one
replaces the words of each field given, and the answers where `--answers` is given, its id
`<product>--experience` never changing; the file keeps the fingerprint of each factor and principle
it answers, taken again whenever its content changes, and is written only then. The intended
experience is the person's judgement (DEC-001 point 3), so each change is asked at a terminal and
needed off one, and records who gave it and the day (DEC-002 points 2 and 10)."""

from __future__ import annotations

import argparse
import sys
from datetime import date
from typing import Any

from _lib.application import running
from _lib.common import ids, layout, writes
from _lib.common.writes import Refused
from _lib.records import acting, fingerprint, kinds, recording, resting
from _lib.records.acting import Context


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product state-experience",
        description="State a product's intended experience, or change it. Its id, "
        "`<product>--experience`, never changes. The person's judgement: asked at a terminal, "
        "needed off one.",
    )
    made.add_argument("product", help="The product's id, such as `habit-app`.")
    kinds.EXPERIENCE.add_flags(made, required=False)
    kinds.ANSWERS.add_flag(made, required=False)
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    product = str(args.product)
    files = writes.Files(ctx.root, writes.for_writing(ctx.root))
    held = recording.held(files)
    recording.product_held(held, product)
    experience_id = ids.experience_id(product)
    existing = held.of_kind(ids.EXPERIENCE_NAMESPACE).get(experience_id)
    before: dict[str, Any] = dict(existing.data) if existing is not None else {}
    answers = kinds.ANSWERS.given(args)
    asked_more = answers is not None or existing is None
    changed = kinds.EXPERIENCE.changed(before, args, more=asked_more)
    if existing is None:
        missing = [f"`--{name}`" for name in kinds.EXPERIENCE.fields if name not in changed]
        if missing:
            raise Refused(
                f"the product `{product}` states no intended experience yet: give "
                f"{' and '.join(missing)}"
            )
        changed = kinds.EXPERIENCE.content(experience_id, changed)
    if answers is not None:
        answered = recording.referenced(held, product, kinds.ANSWERS, answers)
        changed = kinds.ANSWERS.replaced(changed, answered)
    if existing is not None and _content(changed) == _content(before):
        ctx.say(f"The intended experience of `{product}` says that already; nothing changed.")
        return
    changed = acting.judged(ctx, resting.on_answers(held, changed))
    rel = (
        existing.rel
        if existing is not None
        else layout.product_record_path(files.location, product, experience_id)
    )
    files.put(rel, changed)
    acting.act(
        ctx,
        files,
        f"{'Changed' if existing else 'Stated'} the intended experience: `{rel}`.",
        question=_question(product, changed),
        decided=args.person_decided,
    )


def _question(product: str, data: dict[str, Any]) -> str:
    """The question that takes the person's word for the intended experience `data`, whole."""
    return (
        f'Record as the intended experience of `{product}` "{data["intended"]}", brought '
        f'about by "{data["interaction"]}", answering {kinds.ANSWERS.said(data)}?'
    )


def _content(data: dict[str, Any]) -> Any:
    """What the person wrote, as a fingerprint covers it."""
    return fingerprint.normalised(fingerprint.covers(ids.EXPERIENCE_NAMESPACE, data))


def main() -> int:
    return running.main(parser(), run, date.today())


if __name__ == "__main__":
    sys.exit(main())
