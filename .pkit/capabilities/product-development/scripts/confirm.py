#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — confirm, `pkit product confirm <id> --because <reason> [--study
<slug>] [--person-decided]`: record the person's word that a judgement still holds (DEC-002 points 7
and 10). For a record that needs a look, an intended experience, a quality, a principle use's
argument or a product choice, it takes again the fingerprint of each record it rests on and keeps
the reason, who gave it and the day under `confirmed`, beside the content, where no fingerprint
covers it, so nothing that rests on the record needs a look for it. With `--study`, for a verdict a
principle's or a factor's research file keeps on that study, given on an earlier version of it, it
takes the verdict's fingerprint again, so the verdict counts once more, and keeps the confirmation
beside the verdict. One that needs no look is left as it is, and a principle or a factor, which
rests on nothing, is refused without `--study`. The person's judgement: asked at a terminal, needed
off one. A shaping point that needs a look is confirmed as any record is, its fingerprints taken
again where its latest state and its replacement keep them, and its product's shaping copy written
again (DEC-006 points 7 and 8). A sketch that needs a look is confirmed so too, each confirmation
kept after those before it with the moment, and refused where what it was drawn from is gone
(DEC-007 point 6)."""

from __future__ import annotations

import argparse
import sys
from datetime import date, datetime
from typing import Any

from _lib import (
    acting,
    fingerprint,
    ids,
    looks,
    model,
    numbering,
    recording,
    resting,
    sketch_decided,
    sketches,
    support,
    writes,
)
from _lib.acting import Context
from _lib.confirmation import KEY, Confirmation
from _lib.reading import as_list, as_mapping
from _lib.writes import Refused


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product confirm",
        description="Record that a record that needs a look still holds, or, with --study, that "
        "a verdict given on an earlier version of a principle or a factor still holds. The "
        "person's judgement: asked at a terminal, needed off one.",
    )
    made.add_argument(
        "id",
        help="The record's id, such as `habit-app--pu-001`, a sketch's among them, or, with "
        "--study, the principle's or the factor's.",
    )
    made.add_argument(
        "--because", required=True, help="Why it still holds, in a short sentence of your own."
    )
    made.add_argument(
        "--study",
        help="The study whose verdict, given on an earlier version of the principle or factor, "
        "still holds.",
    )
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    because = str(args.because).strip()
    if not because:
        raise Refused("`--because` is given with no words: say why it still holds")
    with numbering.locked(ctx.root):
        files = writes.Files(ctx.root, writes.for_writing(ctx.root))
        held = recording.held(files)
        if args.study is not None:
            _verdict(ctx, args, files, held, because)
        else:
            _record(ctx, args, files, held, because)


def _record(
    ctx: Context, args: argparse.Namespace, files: writes.Files, held: model.Holdings, because: str
) -> None:
    """Confirm that the record `args.id`, which needs a look, still holds."""
    hit = recording.found(held, args.id, model.KINDS.values())
    said = ids.spoken(hit.kind)
    if hit.kind not in (*resting.RETAKE, ids.SKETCH_NAMESPACE):
        raise Refused(
            f"the {said} `{args.id}` rests on no other record, so it never needs a look: to "
            f"confirm a verdict given on an earlier version of it, give `--study <slug>`"
        )
    found = looks.of(held, hit.kind, hit.record.data)
    if not found and hit.kind == ids.SKETCH_NAMESPACE and sketches.is_set_aside(hit.record.data):
        ctx.say(f"The sketch `{args.id}` is set aside, so it needs no look. Nothing recorded.")
        return
    if not found:
        ctx.say(
            f"The {said} `{args.id}` needs no look: each record it rests on stands as it was last "
            f"written or confirmed. Nothing recorded."
        )
        return
    record = model.Record(hit.record.rel, _confirmed(ctx, held, hit, because))
    files.put(record.rel, record.data)
    recording.put_copies(files, held.with_record(hit.kind, record), record)
    title = hit.record.data.get("title") or hit.record.data.get("question")
    called = f", {title}," if isinstance(title, str) and title else ""
    reasons = "; ".join(look.said() for look in found)
    acting.act(
        ctx,
        files,
        f"Recorded that the {said} `{args.id}` still holds: `{hit.record.rel}`.",
        question=f"Record that the {said} `{args.id}`{called} still holds, though {reasons}, "
        f'because "{because}"?',
        decided=args.person_decided,
    )


def _confirmed(
    ctx: Context, held: model.Holdings, hit: model.Found, because: str
) -> dict[str, Any]:
    """The record `hit` with the person's word that it still holds, `because`, and its fingerprints
    taken again."""
    data = hit.record.data
    if hit.kind == ids.SKETCH_NAMESPACE:
        return sketch_decided.confirmed(ctx, held, str(data["id"]), data, because)
    confirmed = Confirmation(because, ctx.who, ctx.on.isoformat())
    return {**resting.RETAKE[hit.kind](held, data), KEY: confirmed.as_data()}


def _verdict(
    ctx: Context, args: argparse.Namespace, files: writes.Files, held: model.Holdings, because: str
) -> None:
    """Confirm that the verdict on the study `args.study`, given on an earlier version of the
    principle or factor `args.id`, still holds."""
    hit = recording.found(held, args.id, model.SERVED)
    research = held.research_of(args.id)
    studies = list(as_list(research.data.get("studies"))) if research is not None else []
    at = next(
        (n for n, kept in enumerate(studies) if as_mapping(kept).get("study") == args.study), None
    )
    if research is None or at is None:
        raise Refused(
            f"no verdict on `{args.study}` is kept for `{args.id}`: give one, `pkit product "
            f"judge-study {args.id} {args.study} <verdict>`"
        )
    verdicts = support.verdicts(hit.kind, hit.record.data, research)
    if verdicts[at].current:
        ctx.say(
            f"Your verdict on `{args.study}` judged the {hit.kind} `{args.id}` as it now stands, "
            f"so it counts already. Nothing recorded."
        )
        return
    confirmed = Confirmation(because, ctx.who, ctx.on.isoformat())
    entry: dict[str, Any] = {
        **as_mapping(studies[at]),
        "judged": fingerprint.of_record(hit.kind, hit.record.data).as_data(),
        KEY: confirmed.as_data(),
    }
    studies[at] = entry
    files.put(research.rel, {**research.data, "studies": studies})
    verdict = support.SAID.get(verdicts[at].verdict, verdicts[at].verdict)
    acting.act(
        ctx,
        files,
        f"Recorded that your verdict on `{args.study}` still holds for `{args.id}`: "
        f"`{research.rel}`.",
        question=f"Record that your verdict that the study `{args.study}` {verdict} the "
        f"{hit.kind} `{args.id}`, given on an earlier version of it, still holds, because "
        f'"{because}"?',
        decided=args.person_decided,
    )


def main() -> int:
    return acting.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
