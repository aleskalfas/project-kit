#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — shaping variation split-off, `pkit product shaping variation
split-off <id> --product <new> --why [--person-decided]`: split a variation off as a product of its
own on the person's word, with the new product's id and why (DEC-006 point 6). A variation tried
splits from its whole skeleton as it stands; one set aside, from its whole skeleton as it stood when
it was set aside, worked out from the states kept with their moments, so nothing the product settled
or set aside since reaches the new product. The new product takes, all or none, as `splitting` says:
that skeleton, renumbered as its own, each shaping point naming the one it came from; copies of the
original's intended experience, qualities, factors, elements and kept views as they stand, the
factors with no research file, each element with its number and each kept view with its page; a copy
of how its sketches look, where the product has it, with the reference drawing; of where its
elements come from, which are invented, and the name of each real thing one takes after, as text,
while what was left out on purpose stays with the original (DEC-020 point 3); and the record of
where it came from, `<new>--split-from`, all in its own folder with an evidence file of its own. The
variation is marked split off, naming the new product, a final state, and both products' shaping
copies are written. Refused for a variation the location does not hold, one folded in or split off,
a new product's id of another form, and one the location holds or whose folder exists. The person's
judgement: asked at a terminal, needed off one."""

from __future__ import annotations

import argparse
import sys
from datetime import date, datetime

from _lib.application import running, splitting
from _lib.common import ids, layout, numbering, writes
from _lib.common.model import Record
from _lib.common.writes import Refused
from _lib.real_use.origins import kept_name_writes
from _lib.records import acting, kinds, recording
from _lib.records.acting import Context
from _lib.records.shaping import shaping, shaping_writes
from _lib.sketches import sketch_style
from _lib.sketches.kept_views import view_writes

#: What the question adds where the elements' origins are known.
WHENCE = (
    " Of where the elements come from it keeps what is invented, and each real thing by its name "
    "alone."
)


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product shaping variation split-off",
        description="Split a variation off as a product of its own, with the new product's id "
        "and why. The person's judgement: asked at a terminal, needed off one.",
    )
    made.add_argument("id", help="The variation's id, such as `bike-repair--va-001-repair-van`.")
    made.add_argument(
        "--product",
        required=True,
        help="The new product's id, lower-case words joined by single hyphens, such as "
        "`repair-van`.",
    )
    kinds.WHY.add_flags(made, required=True)
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    why = kinds.WHY.given(args)["why"]
    new = str(args.product)
    if not ids.is_segment(new):
        raise Refused(
            f"the new product's id `{new}` is no lower-case words of letters and digits joined "
            f"by single hyphens, the first beginning with a letter, such as `repair-van`"
        )
    with numbering.locked(ctx.root):
        files = writes.Files(ctx.root, writes.for_writing(ctx.root))
        held = recording.held(files)
        record = shaping_writes.variation(held, args.id)
        state = shaping.latest(record.data)
        if state is None or state.name not in (shaping.TRIED, shaping.SET_ASIDE):
            said = shaping.called(state.name if state is not None else None)
            raise Refused(
                f"the variation `{args.id}` is {said}, and only one tried or set aside is split off"
            )
        upto = None
        if state.name == shaping.SET_ASIDE:
            upto = state.at
            if upto is None:
                raise Refused(
                    f"the variation `{args.id}` keeps no moment it was set aside that can be read, "
                    f"so its whole skeleton as it stood then cannot be worked out"
                )
        folder = layout.product_folder(files.location, new)
        if new in held.products or (ctx.root / folder).exists():
            raise Refused(f"`{folder}/` exists already: choose another id for the new product")
        product = shaping_writes.product_of(args.id)
        origin = shaping_writes.stamped(
            ctx,
            {
                "pkit_schema": layout.SPLIT_FROM,
                "schema_version": 1,
                shaping.PRODUCT: product,
                shaping.VARIATION: args.id,
                shaping.WHY: why,
            },
        )
        split = splitting.taken(held, args.id, new, origin, upto)
        files.start(f"{folder}/{layout.EVIDENCE}", writes.EMPTY_EVIDENCE)
        for each in split.records:
            files.put_new(each.rel, each.data)
        view_writes.copy_pages(files, held, product, split.views)
        styled = sketch_style.copied(files, product, new)
        whence = kept_name_writes.split_off(files, held, product, new)
        if split.numbers:
            files.put(
                layout.numbering_path(files.location), numbering.given_all(held, split.numbers)
            )
        entry = {shaping.STATE: shaping.SPLIT_OFF, shaping.PRODUCT: new, shaping.WHY: why}
        marked = Record(
            record.rel,
            shaping_writes.with_state(held, record.data, shaping_writes.stamped(ctx, entry)),
        )
        points = sum(
            1 for each in split.records if each.data.get("pkit_schema") == layout.SHAPING_POINT
        )
        when = " as it stood when it was set aside" if upto is not None else ""
        shaping_writes.write(
            ctx,
            files,
            held,
            [marked, *split.records],
            f"Split the variation `{args.id}` off as the product `{new}`: `{folder}/`, with "
            f"{points} shaping point{'' if points == 1 else 's'} of its whole skeleton{when}.",
            question=f"Split the variation `{args.id}`, "
            f"{shaping_writes.quoted(record.data.get(shaping.IDEA, ''))}, off as the product "
            f"`{new}`, because {shaping_writes.quoted(why)}? It takes the variation's whole "
            f"skeleton{when}, and copies of the intended experience, the qualities, the factors, "
            f"the elements and the kept views of `{product}`, the factors' verdicts left behind"
            + (", and of how its sketches look." if styled else ".")
            + (WHENCE if whence else ""),
            decided=args.person_decided,
        )


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
