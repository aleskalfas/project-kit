#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — shaping variation fold-in, `pkit product shaping variation
fold-in <id> --why [--person-decided]`: fold a variation into the product's skeleton on the
person's word, with why (DEC-006 point 5). It is marked folded in, a final state, so its shaping
points not set aside count as skeleton points; each skeleton point one of its replacing points, not
set aside, takes the place of is set aside, its why naming the shaping point that took its place,
and that replacing point's fingerprint of it is taken again, since the fold-in saw the change.
Nothing is copied or renumbered, and the variation's own path stays. Refused for a variation the
location does not hold, one that is not tried, and while another variation of the product is
tried, which the refusal names, for the person to set aside or split off first. The person's
judgement: asked at a terminal, needed off one."""

from __future__ import annotations

import argparse
import sys
from datetime import date, datetime

from _lib.application import running
from _lib.application.status import looks
from _lib.common import ids, writes
from _lib.common.model import Holdings, Record
from _lib.common.writes import Refused
from _lib.records import acting, kinds, recording, resting
from _lib.records.acting import Context
from _lib.records.shaping import shaping, shaping_writes


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product shaping variation fold-in",
        description="Fold the one variation still tried into the product's skeleton, with why. "
        "The person's judgement: asked at a terminal, needed off one.",
    )
    made.add_argument("id", help="The variation's id, such as `bike-repair--va-002-cargo-bike`.")
    kinds.WHY.add_flags(made, required=True)
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    why = kinds.WHY.given(args)["why"]
    files = writes.Files(ctx.root, writes.for_writing(ctx.root))
    held = recording.held(files)
    record = shaping_writes.variation(held, args.id)
    if shaping_writes.latest_name(record.data) != shaping.TRIED:
        raise Refused(f"the variation `{args.id}` is not tried, and only one tried is folded in")
    product = shaping_writes.product_of(args.id)
    others = [
        variation_id
        for variation_id in shaping.variations(held, product)
        if variation_id != args.id and shaping.variation_state(held, variation_id) == shaping.TRIED
    ]
    if others:
        named = ", ".join(f"`{each}`" for each in others)
        raise Refused(
            f"another variation of `{product}` is tried, {named}, and folding `{args.id}` in "
            f"would change its skeleton unseen: set it aside or split it off first"
        )
    entry = {shaping.STATE: shaping.FOLDED_IN, shaping.WHY: why}
    folded = Record(
        record.rel, shaping_writes.with_state(held, record.data, shaping_writes.stamped(ctx, entry))
    )
    replaced = _replaced(ctx, held, args.id)
    named = ", ".join(f"`{aside.data['id']}`" for aside, _ in replaced)
    aside = f" Set aside, as replaced: {named}." if named else ""
    shaping_writes.write(
        ctx,
        files,
        held,
        [folded, *(each for pair in replaced for each in pair)],
        f"Folded the variation `{args.id}` into the skeleton: `{record.rel}`.{aside}",
        question=f"Fold the variation `{args.id}`, "
        f"{shaping_writes.quoted(record.data.get(shaping.IDEA, ''))}, into the skeleton of "
        f"`{product}`, because {shaping_writes.quoted(why)}?{aside}",
        decided=args.person_decided,
    )


def _replaced(ctx: Context, held: Holdings, variation_id: str) -> list[tuple[Record, Record]]:
    """For each replacing point of the variation, not set aside, the skeleton point it takes the
    place of, set aside, its why naming the point that took its place, then the replacing point,
    its fingerprint of that skeleton point taken again where it matched before."""
    found: list[tuple[Record, Record]] = []
    points = held.of_kind(ids.SHAPING_POINT_NAMESPACE)
    for point_id, point in shaping.own_points(held, variation_id).items():
        target = shaping.replaced(point.data)
        skeleton = points.get(target or "")
        if target is None or skeleton is None:
            continue
        if shaping.SET_ASIDE in (
            shaping_writes.latest_name(point.data),
            shaping_writes.latest_name(skeleton.data),
        ):
            continue
        entry = {
            shaping.STATE: shaping.SET_ASIDE,
            shaping.WHY: f"replaced by `{point_id}` when `{variation_id}` was folded in",
        }
        set_aside = Record(
            skeleton.rel,
            shaping_writes.with_state(held, skeleton.data, shaping_writes.stamped(ctx, entry)),
        )
        stood = all(
            look.ground != target
            for look in looks.of(held, ids.SHAPING_POINT_NAMESPACE, point.data)
        )
        after = held.with_record(ids.SHAPING_POINT_NAMESPACE, set_aside)
        retaken = resting.on_replaced(after, point.data) if stood else dict(point.data)
        found.append((set_aside, Record(point.rel, retaken)))
    return found


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
