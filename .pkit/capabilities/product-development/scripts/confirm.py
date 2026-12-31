#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — confirm, `pkit product confirm <id>... --because <reason>
[--study <slug>] [--person-decided]`: record the person's word that a judgement still holds, or
several, with one reason and one yes (DEC-002 points 7 and 10; DEC-008 point 7). For a record that
needs a look, an intended experience, a quality, a principle use's argument or a product choice, it
takes again the fingerprint of each record it rests on and keeps the reason, who gave it and the day
under `confirmed`, beside the content, where no fingerprint covers it, so nothing that rests on the
record needs a look for it. With `--study`, for a verdict a principle's or a factor's research file
keeps on that study, given on an earlier version of it, it takes the verdict's fingerprint again, so
the verdict counts once more, and keeps the confirmation beside the verdict. One that needs no look
is left as it is, and a principle or a factor, which rests on nothing, is refused without `--study`.
The person's judgement: asked at a terminal, needed off one. A shaping point that needs a look is
confirmed as any record is, its fingerprints taken again where its latest state and its replacement
keep them, and its product's shaping copy written again (DEC-006 points 7 and 8). A sketch or a kept
view that needs a look is confirmed so too, a mark of a break on it answered with the rest, each
confirmation kept after those before it with the moment, and refused where what it was drawn from is
gone (DEC-007 point 6; DEC-008 point 7). A link that says what an element takes after is named by
the two it joins, `<element>:<used-thing>`, as `status` names it. Confirmed, it keeps what the field
now says and what is set aside, and each confirmation with the moment, and is quiet until that
changes again (DEC-016 point 4). Several are recorded all or none."""

from __future__ import annotations

import argparse
import sys
from datetime import date, datetime
from typing import Any

from _lib.application import running
from _lib.application.status import looks
from _lib.common import ids, model, numbering, writes
from _lib.common.reading import as_list, as_mapping
from _lib.common.writes import Refused
from _lib.real_use.takes_after import takes_after, takes_after_answers, takes_after_commits
from _lib.records import acting, fingerprint, recording, resting, support
from _lib.records.acting import Context
from _lib.records.confirmation import KEY, Confirmation
from _lib.sketches import drawing_decided


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product confirm",
        description="Record that a record that needs a look still holds, or several with one "
        "reason, or, with --study, that a verdict given on an earlier version of a principle or a "
        "factor still holds. The person's judgement: asked at a terminal, needed off one.",
        epilog="Example: pkit product confirm bike-repair--el-007-slot-picker--vw-001-a-two-slots "
        "bike-repair--sk-001-booking-screen --because 'The order of the slots does not show'",
    )
    made.add_argument(
        "ids",
        nargs="+",
        metavar="id",
        help="The record's id, such as `habit-app--pu-001`, a sketch's or a kept view's among "
        "them, one or more, or, with --study, the principle's or the factor's. What an element "
        "takes after is named by the two, `<element>:<used-thing>`, as `status` names it.",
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
        if args.study is None:
            _records(ctx, args, files, held, because)
        elif len(args.ids) == 1:
            _verdict(ctx, args, args.ids[0], files, held, because)
        else:
            raise Refused(
                "`--study` confirms one verdict: give the one principle or factor it is on"
            )


def _records(
    ctx: Context, args: argparse.Namespace, files: writes.Files, held: model.Holdings, because: str
) -> None:
    """Confirm that each record `args.ids` names that needs a look still holds, all or none."""
    done: list[str] = []
    asked: list[str] = []
    links = [each for each in args.ids if takes_after.is_name(each)]
    others = [each for each in args.ids if not takes_after.is_name(each)]
    hits = (recording.found(held, each, model.KINDS.values()) for each in others)
    # One record may be given by several names, such as a kept view's before and after a rename.
    for hit in {str(hit.record.data["id"]): hit for hit in hits}.values():
        said = f"the {ids.spoken(hit.kind)} `{hit.record.data['id']}`"
        if hit.kind == ids.ELEMENT_NAMESPACE:
            raise Refused(
                f"{said} rests on no other record: what it takes after is named with the used "
                f"thing, `{hit.record.data['id']}:<used-thing>`, as `status` names it"
            )
        if hit.kind not in (*resting.RETAKE, *drawing_decided.KINDS):
            raise Refused(
                f"{said} rests on no other record, so it never needs a look: to confirm a verdict "
                f"given on an earlier version of it, give `--study <slug>`"
            )
        found = looks.of(held, hit.kind, hit.record.data)
        if not found:
            ctx.say(f"{said[0].upper()}{said[1:]} {_needs_none(hit)}. Nothing recorded.")
            continue
        record = model.Record(hit.record.rel, _confirmed(ctx, held, hit, because))
        files.put(record.rel, record.data)
        recording.put_shaping_copies(files, held.with_record(hit.kind, record), record)
        title = hit.record.data.get("title") or hit.record.data.get("question")
        called = f", {title}," if isinstance(title, str) and title else ""
        reasons = "; ".join(look.said() for look in found)
        done.append(f"{said} still holds: `{hit.record.rel}`")
        asked.append(f"{said}{called} still holds, though {reasons}")
    linked = takes_after_answers.confirmed(ctx, files, held, links, because)
    for rel, each in ((file.record.rel, each) for file in linked for each in file.asked):
        said = f"the {takes_after.SPOKEN} `{each.link.name}`"
        if not each.looks:
            ctx.say(f"T{said[1:]} needs no look. Nothing recorded.")
            continue
        reasons = "; ".join(look.said() for look in each.looks)
        done.append(f"{said} still holds: `{rel}`")
        asked.append(f"{said} still holds, though {reasons}")
    if not done:
        return
    waits = [
        line
        for file in linked
        for line in takes_after_commits.lines(
            ctx.root, held, file.product, file.record.rel, file.links
        )
    ]
    acting.act(
        ctx,
        files,
        f"Recorded that {'; '.join(done)}.",
        question=f'Record that {"; that ".join(asked)}, because "{because}"?',
        decided=args.person_decided,
    )
    for line in waits:
        ctx.say(line)


def _needs_none(hit: model.Found) -> str:
    """Why the record `hit` needs no look, after its name."""
    done = drawing_decided.no_look_needed(hit.record.data)
    if done is not None and hit.kind in drawing_decided.KINDS:
        return f"is {done}, so it needs no look"
    return "needs no look: each record it rests on stands as it was last written or confirmed"


def _confirmed(
    ctx: Context, held: model.Holdings, hit: model.Found, because: str
) -> dict[str, Any]:
    """The record `hit` with the person's word that it still holds, `because`, and its fingerprints
    taken again."""
    data = hit.record.data
    if hit.kind in drawing_decided.KINDS:
        return drawing_decided.confirmed(ctx, held, hit.kind, data, because)
    confirmed = Confirmation(because, ctx.who, ctx.on.isoformat())
    return {**resting.RETAKE[hit.kind](held, data), KEY: confirmed.as_data()}


def _verdict(
    ctx: Context,
    args: argparse.Namespace,
    judged_id: str,
    files: writes.Files,
    held: model.Holdings,
    because: str,
) -> None:
    """Confirm that the verdict on the study `args.study`, given on an earlier version of the
    principle or factor `judged_id`, still holds."""
    hit = recording.found(held, judged_id, model.SERVED)
    research = held.research_of(judged_id)
    studies = list(as_list(research.data.get("studies"))) if research is not None else []
    at = next(
        (n for n, kept in enumerate(studies) if as_mapping(kept).get("study") == args.study), None
    )
    if research is None or at is None:
        raise Refused(
            f"no verdict on `{args.study}` is kept for `{judged_id}`: give one, `pkit product "
            f"judge-study {judged_id} {args.study} <verdict>`"
        )
    verdicts = support.verdicts(hit.kind, hit.record.data, research)
    if verdicts[at].current:
        ctx.say(
            f"Your verdict on `{args.study}` judged the {hit.kind} `{judged_id}` as it now stands, "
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
        f"Recorded that your verdict on `{args.study}` still holds for `{judged_id}`: "
        f"`{research.rel}`.",
        question=f"Record that your verdict that the study `{args.study}` {verdict} the "
        f"{hit.kind} `{judged_id}`, given on an earlier version of it, still holds, because "
        f'"{because}"?',
        decided=args.person_decided,
    )


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
