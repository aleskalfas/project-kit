#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — research set-aside, `pkit product research set-aside <note>
[--person-decided]`: record that the person set a research note aside, so it waits on them no
longer, in the research file of the principle or factor it serves, which it starts where there is
none, with who set it aside and the day, since the note itself is written once (DEC-002 points 5
and 10; DEC-003 point 3). Setting a note aside moves no support, which only verdicts move. Refused
for a note the location does not hold, or one serving a principle or factor it does not hold. The
person's act: asked at a terminal, needed off one."""

from __future__ import annotations

import argparse
import sys
from datetime import date

from _lib import acting, ids, model, notes, recording, writes
from _lib.acting import Context
from _lib.reading import as_list, as_text
from _lib.writes import Refused


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product research set-aside",
        description="Set a research note aside, so it waits on you no longer. The person's act: "
        "asked at a terminal, needed off one.",
    )
    made.add_argument("note", help="The note's id, such as `habits-lab--rn-004`.")
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    note_id = str(args.note)
    files = writes.Files(ctx.root, writes.for_writing(ctx.root))
    held = recording.held(files)
    note = held.notes.get(note_id)
    if note is None:
        raise Refused(f"`{held.location}/` holds no research note `{note_id}`")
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
    files.put(rel, {**research, notes.SET_ASIDE: [*kept, entry]})
    question = as_text(note.data.get("question")) or ""
    acting.act(
        ctx,
        files,
        f"Set aside the research note `{note_id}`, serving `{served[1]}`: `{rel}`.",
        question=f"Set aside the research note `{note_id}` on the {served[0]} `{served[1]}`, "
        f'"{question}", so it waits on you no longer? It moves no support.',
        decided=args.person_decided,
    )


def main() -> int:
    return acting.main(parser(), run, date.today())


if __name__ == "__main__":
    sys.exit(main())
