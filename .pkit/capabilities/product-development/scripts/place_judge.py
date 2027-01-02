#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — place judge, `pkit product place judge <place> [--as-it-stands]
[--again] [--findings] [--person-decided]`: have the draft of a field place held against what
research quoted, before the person's yes to it (product-development DEC-017 points 1 to 4).

The capability's fact reviewer, an agent, judges each statement, other name, explanation and mark
the draft writes, by the passages it cites and by what was read for its thing, `pkit product
research read-passages`, without the draft. It looks for what those answers say and the place leaves
out, too, also where the draft only takes something away. Of a statement it judges too whether its
models are of the right level, and whether its passages mean each used thing it names (DEC-020 point
2, DEC-021 point 2). No thing is split between runs, and only what has no verdict yet is judged, so
of a draft that was mended only what changed is. What each run came to waits in the agent workspace,
in `.agent-workspace/product-development/places/<place>.review.json`, and a call cut short goes on
with the rest. `pkit product place write` then writes the draft with it.

With `--as-it-stands` a place kept already is judged, where something in it was not reviewed, a
level or a thing named among it, or passages were added since. Nothing is written by hand then, so
its review is kept beside it at once.

Prints what is open, the worst first: what takes the person's why, always, each with its passages;
of the rest five lines, and how many more; then how much holds. `--findings` starts nothing, and
lists all; of a place as it stands, from the review kept beside it once nothing waits. The person's
word to the sum: asked at a terminal, needed off one, and asked again once that sum has no room for
what is to be judged.

Refused for a place no draft waits for, or that the location does not hold, one set aside, and one
with a thing nothing was read for, with the command that has it read.

Exit codes:
  0  judged, whatever was found, or nothing in it is to be judged
  1  refused, or something has no review, with why, or is left for a later call
  2  usage error
  3  the person's word is needed, and no run was started"""

from __future__ import annotations

import argparse
import sys
from datetime import date, datetime

from _lib.application import running
from _lib.common import ids, numbering, writes
from _lib.common.model import Holdings
from _lib.common.writes import Files, Refused
from _lib.real_use.places import field_place_drafted, field_place_drafts, field_places
from _lib.real_use.places.review import (
    place_commands,
    place_judge_told,
    place_kept_review,
    place_review_flags,
    place_scope,
    place_waiting,
)
from _lib.real_use.places.review.place_commands import AGAIN, AS_IT_STANDS
from _lib.real_use.places.review.place_subjects import Scope
from _lib.real_use.places.review.place_waiting import Which
from _lib.records import acting, recording
from _lib.records.acting import Context
from _lib.research.facts import fact_limits

PROGRAM = "pkit product place judge"


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog=PROGRAM,
        description="Have the draft of a field place, or one kept already, held against what "
        "research quoted, by an agent: each statement and mark, and what the place leaves out. "
        "Prints what is open, the worst first. Writes nothing of a draft. It costs a run of an "
        "agent or more: asked at a terminal, needed off one. "
        f"{fact_limits.time_told(fact_limits.read().place_judging)}",
        epilog=f"Example: {PROGRAM} cafe--fp-001-baristas-side",
    )
    made.add_argument(
        "id",
        help="The id of the place, as its draft gives it, such as `cafe--fp-001-baristas-side`.",
    )
    made.add_argument(
        AS_IT_STANDS,
        action="store_true",
        help="Judge the place as it is kept, and no draft, where something in it was not reviewed "
        "or passages were added since. Its review is kept beside it at once.",
    )
    place_review_flags.judging(made)
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> int:
    which = Which(str(args.id), as_it_stands=args.as_it_stands)
    with numbering.locked(ctx.root):
        # A draft is worked out into files that nothing writes.
        files = Files(ctx.root, writes.for_writing(ctx.root))
        held = recording.held(files)
        scope, draft = _asked(ctx, files, held, which, again=args.again)
    of = place_commands.as_it_stands if which.as_it_stands else place_commands.of_draft
    commands = of(which.place)
    if args.findings:
        return place_judge_told.tell_all(ctx, held, scope, which, commands)
    if not scope.subjects:
        ctx.say(_nothing_to_judge(which))
        return acting.DONE
    code = place_judge_told.judge(
        ctx,
        held,
        scope,
        which,
        commands,
        draft=draft,
        decided=args.person_decided,
        again=args.again,
    )
    if which.as_it_stands and not _is_left(ctx, scope, which):
        place_kept_review.keep(ctx, which)
    return code


def _asked(
    ctx: Context, files: Files, held: Holdings, which: Which, *, again: bool
) -> tuple[Scope, str]:
    """What is to be judged, and the digest of what was shown of the draft, empty for a place as it
    stands."""
    if not which.as_it_stands:
        kept = field_place_drafts.read(ctx.root, which.place)
        planned = field_place_drafted.planned(ctx, files, held, which.place, kept)
        scope = place_scope.of_change(
            ctx.root, held, planned.product, planned.before, planned.after
        )
        return scope, kept.shown
    record = recording.found(held, which.place, [ids.FIELD_PLACE_NAMESPACE]).record
    place = field_places.read(ctx.root, held, record)
    if place.set_aside is not None:
        raise Refused(f"the field place `{which.place}` is set aside, so nothing of it is judged")
    product = field_places.product_of(record)
    waits = place_waiting.read(ctx.root, which)
    # One judged by an earlier call that was cut short is still of this judging.
    scope = place_scope.as_it_stands(ctx.root, held, product, place, again=again)
    bases = {each.basis for each in scope.subjects} | waits.tried.keys() | waits.once_more
    return place_scope.of_these(scope, frozenset(bases)), ""


def _nothing_to_judge(which: Which) -> str:
    if which.as_it_stands:
        return (
            f"All that `{which.place}` says was judged, and no passage was added since. `{AGAIN}` "
            f"has it judged once more, such as once more of the passages were read for it."
        )
    return (
        f"The draft of `{which.place}` writes no statement and no mark, and takes none away, so "
        f"there is nothing to judge: `pkit product place write {which.place}` writes it."
    )


def _is_left(ctx: Context, scope: Scope, which: Which) -> bool:
    """Whether something is left for a later call, so that nothing is kept yet."""
    waiting = place_waiting.read(ctx.root, which)
    return bool(waiting.once_more) or any(
        each.basis not in waiting.tried for each in scope.subjects
    )


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
