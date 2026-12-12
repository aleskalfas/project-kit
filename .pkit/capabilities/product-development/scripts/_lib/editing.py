"""How a command changes the words of a principle, a factor, a quality, a principle use or a product
choice, and what a product choice rests on (DEC-002 points 5, 7 to 9): each field given replaces its
words whole, the records named given replace those it named, its id never changes, and the file is
written only where its content changes. A record that rests on another takes its fingerprints again
as it is written, and a principle or a factor says which verdicts judged it as it stood, since they
now count for nothing. A change to words that are a judgement of the person's, such as a factor's
statement, or to what a record names, is written only on their word, with who gave it and the day
(DEC-002 points 2 and 10); any other change is content, so it asks nothing."""

from __future__ import annotations

import argparse
from collections.abc import Callable
from typing import Any

from _lib import acting, ids, recording, writes
from _lib.acting import Context
from _lib.model import Holdings
from _lib.references import Refs
from _lib.words import Words

#: The kinds whose verdicts judge them, so an edit names those it leaves counting for nothing.
JUDGED = (ids.PRINCIPLE_NAMESPACE, ids.FACTOR_NAMESPACE)

#: How a kind's record takes again what it rests on, given the location's files and its content.
Retake = Callable[[Holdings, dict[str, Any]], dict[str, Any]]


def parser(kind: Words, of: str, example: str, refs: Refs | None = None) -> argparse.ArgumentParser:
    """The parser of the command that changes a record of `kind`, of the kind `of`, and what it
    names where `refs` says."""
    flags = [*kind.judged, *([refs.flag] if refs is not None else [])]
    judged = " and ".join(f"`--{name}`" for name in flags)
    asked = (
        f" A change to {judged} is the person's judgement: asked at a terminal, needed off one."
        if judged
        else ""
    )
    said = ids.spoken(of)
    made = argparse.ArgumentParser(
        prog=f"pkit product edit-{of}",
        description=f"Change a {said}'s words. Its id never changes.{asked}",
    )
    made.add_argument("id", help=f"The {said}'s id, such as `{example}`.")
    kind.add_flags(made, required=False)
    if refs is not None:
        refs.add_flag(made, required=False)
    if flags:
        acting.person_decided(made)
    return made


def edit(
    ctx: Context,
    args: argparse.Namespace,
    kind: Words,
    of: str,
    retake: Retake | None = None,
    refs: Refs | None = None,
) -> None:
    """Change the record `args.id`, of the kind `of`, as `args` asks, and what it names where
    `refs` says."""
    files = writes.Files(ctx.root, writes.for_writing(ctx.root))
    held = recording.held(files)
    record = recording.found(held, args.id, [of]).record
    named = refs.given(args) if refs is not None else None
    changed = kind.changed(record.data, args, more=named is not None)
    if refs is not None and named is not None:
        changed = refs.replaced(changed, recording.referenced(held, _product(args.id), refs, named))
    said = ids.spoken(of)
    if changed == dict(record.data):
        ctx.say(f"The {said} `{args.id}` says that already; nothing changed.")
        return
    reads = [_reads(kind, name, changed) for name in kind.judgement_changed(record.data, changed)]
    if refs is not None and refs.ids(changed) != refs.ids(record.data):
        reads.append(f"resting on {refs.said(changed)}")
    if reads:
        changed = acting.judged(ctx, changed)
    files.put(record.rel, retake(held, changed) if retake is not None else changed)
    done = f"Changed the {said} `{args.id}`: `{record.rel}`."
    if reads:
        question = f"Record that the {said} `{args.id}` now reads, {'; '.join(reads)}?"
        acting.act(ctx, files, done, question=question, decided=args.person_decided)
    else:
        acting.content(ctx, files, done)
    if of in JUDGED:
        stopped = recording.stopped(of, args.id, record, held.research_of(args.id))
        if stopped:
            ctx.say(stopped)


def _product(record_id: str) -> str:
    """The product whose record `record_id` is; empty for a principle's."""
    named = ids.named(record_id)
    if named is None or named.product is None:
        return ""
    return named.product


def _reads(kind: Words, name: str, record: dict[str, Any]) -> str:
    """How the field `name` of `record` reads in a question."""
    label = kind.fields[name].label
    return f'{label} "{record[name]}"' if name in record else f"no {label}"
