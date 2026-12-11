"""How a command changes the words of a principle, a factor or a quality (DEC-002 points 5, 7 and
8): each field given replaces its words whole, its id never changes, and the file is written only
where its content changes. A record that rests on another takes its fingerprints again as it is
written, and a principle or a factor says which verdicts judged it as it stood, since they now count
for nothing. Content, so it asks nothing."""

from __future__ import annotations

import argparse
from collections.abc import Callable
from typing import Any

from _lib import acting, ids, recording, writes
from _lib.acting import Context
from _lib.model import Holdings
from _lib.words import Words

#: The kinds whose verdicts judge them, so an edit names those it leaves counting for nothing.
JUDGED = (ids.PRINCIPLE_NAMESPACE, ids.FACTOR_NAMESPACE)

#: How a kind's record takes again what it rests on, given the location's files and its content.
Retake = Callable[[Holdings, dict[str, Any]], dict[str, Any]]


def parser(kind: Words, of: str, example: str) -> argparse.ArgumentParser:
    """The parser of the command that changes a record of `kind`, of the kind `of`."""
    made = argparse.ArgumentParser(
        prog=f"pkit product edit-{of}",
        description=f"Change a {of}'s words. Its id never changes.",
    )
    made.add_argument("id", help=f"The {of}'s id, such as `{example}`.")
    kind.add_flags(made, required=False)
    return made


def edit(
    ctx: Context, args: argparse.Namespace, kind: Words, of: str, retake: Retake | None = None
) -> None:
    """Change the record `args.id`, of the kind `of`, as `args` asks."""
    files = writes.Files(ctx.root, writes.for_writing(ctx.root))
    held = recording.held(files)
    record = recording.found(held, args.id, [of]).record
    changed = kind.changed(record.data, args)
    if changed == dict(record.data):
        ctx.say(f"The {of} `{args.id}` says that already; nothing changed.")
        return
    files.put(record.rel, retake(held, changed) if retake is not None else changed)
    acting.content(ctx, files, f"Changed the {of} `{args.id}`: `{record.rel}`.")
    if of in JUDGED:
        said = recording.stopped(of, args.id, record, held.research_of(args.id))
        if said:
            ctx.say(said)
