#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — research add, `pkit product research add <id> --from <file>`:
save a researcher's note on a principle or a factor, or a report on a part of a research assignment,
with the evidence records it cites, all or none (DEC-003 points 1 and 2; DEC-005 point 2).

It reads one document, which a researcher wrote in product-development's folder of the agent
workspace, `.agent-workspace/product-development/research/` (`_lib/note_document.py` gives its
shape), and refuses a file anywhere else. The id names the principle, factor or research assignment
the note serves, so the command, never the researcher, finds the folder the note and its records go
in: the folder that holds what it serves. The note goes in that folder's folder of notes,
`notes/<note>.yaml`, its id the next number never given: within the repository's origin for a
principle's note, `<origin>--rn-<NNN>`, and within the product for a factor's,
`<product>--rn-<NNN>`. A report, a note serving a research assignment, names in its document the
slug of the part it answers, and its id is the assignment's, the part's number, the next never
given within the assignment, and that slug, `<assignment>--<NN>-<slug>`; its leads are numbered
in their order, and its pictures carry the honest mark that their address and caption are the
fetching tool's. Its Markdown copy is written beside it, and its assignment's again, since the
assignment's list of reports changes.

It holds the capability's lock, so its id is given once, and within it the scope's lock, the lock
the evidence capability's add takes on the folder, from its check until the note is written. It
starts the folder's own `evidence.yaml` where it is missing, so the folder stays its own scope
whatever evidence file lies above it; writes the records through the evidence capability's add in
one call, each with the note that its quote is the fetching tool's; then the note, dated today,
held to the check and the data validation as every write is. A record the folder holds already
unchanged counts as written, and a note serving the same principle or factor with the same words
counts as saved, so the same document sent again completes a save and writes nothing twice. Where a
step after the evidence file was touched is refused, the evidence file is put back as it was, under
the same locks. Once the save is done it removes the document, and after a refusal it leaves it.

It refuses, writing nothing: a document outside the workspace's folder, or one that is no document;
while no location is recorded, since a save with nobody present records none; an id that names no
principle, factor or research assignment the location holds; where the evidence capability is not
installed (COR-030); a slug the findings or a picture's page cite that is neither among the
document's records nor in the folder's `evidence.yaml`; a principle's note while no origin is
recorded; a report that names no part, and a note on a principle or a factor that holds a part,
leads or pictures, which only a report holds; and each record the evidence capability's add
refuses, as it says.

A note holds no judgement: it asks nothing and records no one as having decided it, so a researcher
saves it with nobody to answer.

Usage:
  pkit product research add <id> --from <file>

Exit codes:
  0  saved, or saved already
  1  refused: nothing was written
  2  usage
"""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path, PurePosixPath
from typing import Any

from _lib import (
    acting,
    config,
    evidence,
    ids,
    layout,
    model,
    note_document,
    notes,
    numbering,
    recording,
    writes,
)
from _lib import location as locations
from _lib.acting import Context
from _lib.note_document import Document
from _lib.writes import Files, Refused


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product research add",
        description="Save a researcher's note on a principle or a factor, or a report on a part "
        "of a research assignment, with the evidence records it cites, all or none, from a "
        "document in "
        f"{note_document.WORKSPACE}/. Asks nothing, and records no one.",
    )
    made.add_argument(
        "id",
        help="The id of the principle, the factor or the research assignment the note serves, "
        "such as `habits-lab--pri-007`, `habit-app--fa-001` or "
        "`bike-repair--ra-002-battery-failures`.",
    )
    made.add_argument(
        "--from",
        dest="source",
        required=True,
        help=f"The document to save, a file in {note_document.WORKSPACE}/. It is removed once the "
        "save is done, and left after a refusal.",
    )
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    served_id = str(args.id)
    source = note_document.source(ctx.root, Path(args.source))
    shown = _shown(ctx.root, source)
    location = _location(ctx.root)
    if not evidence.installed(ctx.root):
        raise Refused(
            f"the evidence capability, whose add writes the records a note cites, is not "
            f"installed: `pkit capabilities install {evidence.CAPABILITY}` installs it (COR-030)"
        )
    try:
        text = source.read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise Refused(f"`{shown}` cannot be read: {exc}") from exc
    document = note_document.read(text, shown)
    with numbering.locked(ctx.root):
        files = Files(ctx.root, writes.Target(location, record=False))
        held = recording.held(files)
        hit = recording.found(held, served_id, model.NOTES_SERVE)
        _fits(hit.kind, document)
        folder = PurePosixPath(hit.record.rel).parent.as_posix()
        with evidence.scope_locked(ctx.root / folder):
            saved = _save(ctx, files, held, hit, folder, document)
    source.unlink(missing_ok=True)
    if saved is not None:
        ctx.say(f"The note `{saved}` is saved already, as given: nothing was written twice.")
    ctx.say(f"Removed `{shown}`, the document it was saved from.")


def _save(
    ctx: Context,
    files: Files,
    held: model.Holdings,
    hit: model.Found,
    folder: str,
    document: Document,
) -> str | None:
    """Save the note under both locks: check it, start the folder's evidence file where it is
    missing, write its records, then it. Returns the id of the note the folder holds already with
    the document's words, None where it writes a new one. Raises Refused, with nothing written,
    where any step refuses."""
    served_id = str(hit.record.data.get("id"))
    evidence_rel = f"{folder}/{layout.EVIDENCE}"
    missing = _uncited(ctx.root, evidence_rel, document)
    if missing:
        named = ", ".join(f"`[ev:{slug}]`" for slug in missing)
        raise Refused(
            f"the findings cite {named}, which neither the document's records nor "
            f"`{evidence_rel}` hold: each claim cites a record that exists"
        )
    already = _held_note(held, served_id, document)
    put = None if already is not None else _put_note(ctx, files, held, hit, folder, document)
    path = ctx.root / evidence_rel
    before = path.read_bytes() if path.is_file() else None
    try:
        if before is None:
            _start_evidence(path)
        evidence.add(ctx.root, folder, document.marked())
        if put is not None:
            done, note = put
            if hit.kind == ids.ASSIGNMENT_NAMESPACE:
                recording.put_copies(files, held.with_note(note), note, hit.record)
                done += f" Wrote its Markdown copy, `{layout.copy_path(note.rel)}`."
            acting.content(ctx, files, done)
    except Refused:
        _put_back(path, before)
        raise
    return already


def _fits(kind: str, document: Document) -> None:
    """Refuse a report that names no part, and a note on a principle or a factor that holds what
    only a report holds."""
    if kind == ids.ASSIGNMENT_NAMESPACE and document.part is None:
        raise Refused(
            "a report names the `part` of the research assignment it answers, by the slug the "
            "person said yes to, such as `roadside-repairs`"
        )
    if kind != ids.ASSIGNMENT_NAMESPACE and document.reports:
        raise Refused(
            f"a note on a {ids.spoken(kind)} holds no `part`, `leads` or `pictures`: only a report "
            f"on a research assignment holds them"
        )


def _put_note(
    ctx: Context,
    files: Files,
    held: model.Holdings,
    hit: model.Found,
    folder: str,
    document: Document,
) -> tuple[str, model.Record]:
    """Give the note its id and put it, with the number given, into `files`. Returns what to say
    once it is written, and the note as it is written."""
    served_id = str(hit.record.data.get("id"))
    if hit.kind == ids.ASSIGNMENT_NAMESPACE:
        number = numbering.give(files, held, served_id)
        note_id = ids.report_id(served_id, number, str(document.part))
        what = "report"
    else:
        owner = _owner(ctx, hit.kind, served_id)
        number = numbering.give(files, held, ids.numbering_of(owner, ids.NOTE_KIND))
        note_id = ids.numbered_id(owner, ids.NOTE_KIND, number)
        what = "research note"
    note_rel = layout.note_path(folder, note_id)
    data = _note(note_id, hit.kind, served_id, document, ctx.on)
    files.put_new(note_rel, data)
    said = f"Saved the {what} `{note_id}`, serving `{served_id}`, at `{note_rel}`."
    return said, model.Record(note_rel, data)


def _location(root: Path) -> str:
    """The location a command recorded. Raises Refused where none is, since a save has nobody
    present to consent to recording one."""
    try:
        recorded = locations.recorded(root)
    except config.ConfigRefused as exc:
        raise Refused(str(exc)) from exc
    if recorded is None:
        raise Refused(
            "no command recorded where the principles and products live yet, and a researcher's "
            "save records none: a person's first write records it, such as `pkit product "
            "new-principle`, or `pkit product set-location <path>`"
        )
    return recorded


def _uncited(root: Path, evidence_rel: str, document: Document) -> list[str]:
    """Each slug the document's findings cite that neither its records nor the folder's evidence
    file hold, in the order first cited. Raises Refused where the evidence file stands and cannot
    be read."""
    held = model.evidence_slugs(root, evidence_rel)
    if held is None and (root / evidence_rel).is_file():
        raise Refused(f"`{evidence_rel}` cannot be read as an evidence file")
    known = (held or set()) | document.slugs
    return [slug for slug in notes.cited(document.words) if slug not in known]


def _held_note(held: model.Holdings, served_id: str, document: Document) -> str | None:
    """The id of a note serving `served_id` with the document's words, and for a report its part,
    which a save sent before wrote, or None."""
    given = document.words
    wanted = {key: given.get(key) for key in note_document.CONTENT}
    for note_id, note in sorted(held.notes.items()):
        served = model.served_by(note)
        if served is None or served[1] != served_id:
            continue
        report = ids.read_report(note_id)
        if document.part is not None and (report is None or report.slug != document.part):
            continue
        if {key: note.data.get(key) for key in note_document.CONTENT} == wanted:
            return note_id
    return None


def _owner(ctx: Context, kind: str, served_id: str) -> str:
    """Who numbers the note: the repository's origin for a principle's note, the product for a
    factor's. Raises Refused for a principle's note while no origin is recorded."""
    if kind == ids.FACTOR_NAMESPACE:
        named = ids.named(served_id)
        if named is not None and named.product is not None:
            return named.product
    try:
        origin = config.read(ctx.root).origin
    except config.ConfigRefused as exc:
        raise Refused(str(exc)) from exc
    if origin is None:
        raise Refused(
            "no origin of this repository's principles is recorded, and a principle's note is "
            "numbered within it: a person's first principle records it, `pkit product "
            "new-principle --origin <name>`"
        )
    return origin


def _note(note_id: str, kind: str, served_id: str, document: Document, on: date) -> dict[str, Any]:
    """The note as it is written: its id, what it serves, its words and the day."""
    return {
        "pkit_schema": layout.NOTE,
        "schema_version": 1,
        "id": note_id,
        kind: ids.reference(kind, served_id),
        **document.words,
        "on": on.isoformat(),
    }


def _start_evidence(path: Path) -> None:
    """Start the folder's evidence file, so the folder is its own scope before a record is
    added."""
    try:
        writes.write_whole(path, writes.EMPTY_EVIDENCE.encode("utf-8"))
    except OSError as exc:
        raise Refused(f"`{path.name}` could not be started: {exc}") from exc


def _put_back(path: Path, before: bytes | None) -> None:
    """Put the evidence file back as it stood before the save: removed where the save started
    it."""
    if before is None:
        path.unlink(missing_ok=True)
    else:
        writes.write_whole(path, before)


def _shown(root: Path, path: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return str(path)


def main() -> int:
    return acting.main(parser(), run, date.today())


if __name__ == "__main__":
    sys.exit(main())
