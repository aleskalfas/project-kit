#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — models judge, `pkit product models judge <product> [--again]
[--findings] [--person-decided]`: have each tie that says a model of the product's field *is one of*
another held against the passages it cites (product-development DEC-021 point 2).

The capability's fact reviewer, an agent, says of each such tie whether a passage it cites tells it.
What is known of a more general model comes down these ties, so one that no passage tells would show
at a model what is known of another. Only the ties of the kept list are judged, and only those with
no verdict that counts: one counts until the tie, a model's name or kind, or a passage changes. What
each run came to is kept beside the list at once, in `<product>--field-models.fact-review.yaml`, so
a call cut short goes on with the rest. Nothing of the list changes.

Prints each tie no passage tells, or that was not judged, with the reviewer's reason, then how many
hold. `--findings` starts nothing, and lists them as they are kept. The person's word to the sum:
asked at a terminal, needed off one.

Refused for a product the location does not hold, and one that keeps no list of models.

Exit codes:
  0  judged, whatever was found, or no tie is to be judged
  1  refused, or a tie has no review, with why, or is left for a later call
  2  usage error
  3  the person's word to the cost is needed, nothing started"""

from __future__ import annotations

import argparse
import sys
from datetime import date, datetime

from _lib.application import running
from _lib.real_use.models import tie_judging, tie_lines
from _lib.records import acting
from _lib.records.acting import Context
from _lib.research.facts import fact_limits

PROGRAM = "pkit product models judge"


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog=PROGRAM,
        description="Have each tie that says a model of a product's field is one of another held "
        "against the passages it cites, by an agent, and keep what it found beside the list. It "
        "costs a run of an agent or more: asked at a terminal, needed off one. "
        f"{fact_limits.time_told(fact_limits.read().place_judging)}",
        epilog=f"Example: {PROGRAM} cafe",
    )
    made.add_argument("product", help="The product's id, such as `cafe`.")
    made.add_argument(
        "--again", action="store_true", help="Judge every tie once more, those judged among them."
    )
    made.add_argument(
        "--findings",
        action="store_true",
        help="Start nothing, and list what the kept review says of each tie.",
    )
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> int:
    product = str(args.product)
    models = tie_judging.read(ctx, product)
    if args.findings:
        for line in tie_lines.judged_lines(models, models.claims):
            ctx.say(line)
        return acting.DONE
    claims = tie_judging.open_claims(models, again=args.again)
    if not claims:
        ctx.say(
            "No tie is to be judged: each that says what is one of what has a verdict. `--again` "
            "has them judged once more."
            if models.claims
            else "No tie is to be judged: none says that a model is one of another."
        )
        return acting.DONE
    call = tie_judging.judge(ctx, product, claims, decided=args.person_decided, again=args.again)
    left = {(each.model, each.number) for each in call.left}
    models = tie_judging.read(ctx, product)
    told = [each for each in call.to_judge if (each.model, each.number) not in left]
    for line in tie_lines.judged_lines(models, told):
        ctx.say(line)
    if any(tie.judged in tie_lines.AGAINST for each in models.in_use for tie in each.ties):
        ctx.say(
            f"Give a tie that is contested a passage that tells it, or set it aside: `pkit product "
            f"models draft {product}`."
        )
    if call.left:
        ctx.say(
            f"Not judged yet, since the call's time or the yes ran out: {len(call.left)}. What was "
            f"judged is kept. To go on: `{PROGRAM} {product}`"
        )
    return acting.REFUSED if call.left or call.without else acting.DONE


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
