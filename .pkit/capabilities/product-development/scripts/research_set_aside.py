#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — research set-aside, `pkit product research set-aside <note>
[--person-decided]`: record that the person set a research note aside, so it waits on them no
longer, in the research file of the principle, factor or exploration it serves, which it
starts where there is none, with who set it aside and the day, since the note itself is written
once (DEC-002 points 5 and 10; DEC-003 point 3). A report, a note serving an exploration,
waits until the person sets it aside once read, and its exploration's Markdown copy, which lists
whether each report waits, is written again (DEC-005 points 2 and 3). Setting a note aside moves no
support, which only verdicts move. Refused for a note the location does not hold, or one serving
what it does not hold. The person's act: asked at a terminal, needed off one."""

from __future__ import annotations

import argparse
import sys
from datetime import date

from _lib.application import running
from _lib.common import ids, layout, model, writes
from _lib.common.reading import as_list, as_text
from _lib.common.writes import Refused
from _lib.records import acting, recording
from _lib.records.acting import Context
from _lib.research import copies, notes


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product research set-aside",
        description="Set a research note aside, so it waits on you no longer. The person's act: "
        "asked at a terminal, needed off one.",
    )
    made.add_argument(
        "note",
        help="The note's id, such as `habits-lab--rn-004`, or a report's, such as "
        "`bike-repair--ex-002-battery-failures--01-roadside-repairs`.",
    )
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    note_id = str(args.note)
    files = writes.Files(ctx.root, writes.for_writing(ctx.root))
    held = recording.held(files)
    note = held.notes.get(note_id)
    if note is None:
        what = "report" if ids.read_report(note_id) is not None else "research note"
        raise Refused(f"`{held.location}/` holds no {what} `{note_id}`")
    served = model.served_by(note)
    hit = held.find(served[1]) if served is not None else None
    if served is None or hit is None or hit.kind != served[0]:
        said = f"`{ids.reference(*served)}`" if served is not None else "nothing"
        raise Refused(
            f"the research note `{note_id}` serves {said}, which `{held.location}/` does not "
            f"hold, so it cannot be set aside there"
        )
    rel, research = recording.research_file(held, hit)
    if note_id in notes.set_aside(held.research_of(served[1])):
        ctx.say(f"The research note `{note_id}` is set aside already; nothing changed.")
        return
    entry = {
        "note": ids.reference(ids.NOTE_NAMESPACE, note_id),
        "by": ctx.who,
        "on": ctx.on.isoformat(),
    }
    kept = list(as_list(research.get(notes.SET_ASIDE)))
    written = {**research, notes.SET_ASIDE: [*kept, entry]}
    files.put(rel, written)
    question = as_text(note.data.get("question")) or ""
    what = "report" if served[0] == ids.EXPLORATION_NAMESPACE else "research note"
    done = f"Set aside the {what} `{note_id}`, serving `{served[1]}`: `{rel}`."
    if served[0] == ids.EXPLORATION_NAMESPACE:
        after = held.with_research(served[1], model.Record(rel, written))
        copies.put(files, after, hit.record)
        done += (
            f" Wrote its exploration's Markdown copy again, `{layout.copy_path(hit.record.rel)}`."
        )
    acting.act(
        ctx,
        files,
        done,
        question=f"Set aside the {what} `{note_id}` on the {ids.spoken(served[0])} `{served[1]}`, "
        f'"{question}", so it waits on you no longer? It moves nothing.',
        decided=args.person_decided,
    )


def main() -> int:
    return running.main(parser(), run, date.today())


if __name__ == "__main__":
    sys.exit(main())
