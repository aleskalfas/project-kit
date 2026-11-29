#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""lean-business capability — research add: save a research note on an idea, with the evidence
records it cites, all or none (lean-business DEC-006 point 2).

It reads one document, which a researcher wrote in lean-business's folder of the agent
workspace, `.agent-workspace/lean-business/research/`, and refuses a file anywhere else. The
document holds the note's own name, `note`; its `question`; its `findings`, in prose, each
claim citing an evidence record as `[ev:<slug>]`; and the `records` they cite, each a record
the evidence capability's add takes, with no `note` of its own:

    note: meal-kit-prices
    question: What do meal kits charge households each month today?
    findings: |
      A meal kit for two costs about 60 EUR a week [ev:kit-box-price].
    records:
      - id: kit-box-price
        source_url: https://example.com/prices
        fetched_at: 2026-11-30
        excerpt: |
          Two people, three meals: 59.90 EUR a week.

It holds the research folder's lock, the evidence capability's lock on the folder, from its
check until the note is written. It writes the records through the evidence capability's add
in one call, all or none, each with the note that its quote is the fetching tool's, then the
note, dated today, so a note never cites a record that is missing. A record the folder holds
already unchanged counts as written, so the same document sent again completes a save and
writes nothing twice; a held record that differs is refused, naming its slug. Where the
note's write is refused after the records were written, the evidence file is put back as it
was, under the same lock. Once the save is done it removes the document, and after a refusal
it leaves it, so the researcher can correct it and send it again.

It refuses, writing nothing:
- a document outside lean-business's folder of the agent workspace, or none that reads;
- an idea with no research folder, or a location of ideas no command recorded, naming
  `pkit lean research open`;
- where the evidence capability is not installed, naming its install (COR-030);
- a slug the findings cite that is neither among the document's records nor in the folder's
  `evidence.yaml`;
- a note of that name holding other words;
- each record the evidence capability's add refuses, as it says.

A note is no act of the person's: it records no one, asks nothing and needs no
`--person-decided`, so a researcher saves it with nobody to answer (DEC-006 point 4).

Usage:
  pkit lean research add <idea> --from <file>

Exit codes:
  0  saved, or saved already
  1  refused: nothing was written
  2  usage
"""

from __future__ import annotations

import argparse
import contextlib
import fcntl
import json
import os
import sys
import tempfile
from collections.abc import Iterator, Mapping
from datetime import date
from pathlib import Path
from typing import Any

from ruamel.yaml.scalarstring import LiteralScalarString

_HERE = Path(__file__).parent
sys.path.insert(0, str(_HERE))

from _lib import acting, backbone, editing, ids, layout, research, writes
from _lib import location as locations
from _lib.acting import Context
from _lib.reading import ReadError, read_yaml
from _lib.writes import Refused

#: The methodology's record of the components a project installed.
MANIFEST = ".pkit/manifest.yaml"

#: The capability whose add writes the records.
EVIDENCE = "evidence"


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit lean research add",
        description="Save a research note on an idea, with the evidence records it cites, "
        "all or none, from a document in .agent-workspace/lean-business/research/.",
    )
    made.add_argument("idea", help="The idea's id, which names its folder.")
    made.add_argument(
        "--from",
        dest="source",
        required=True,
        help="The document to save, a file in .agent-workspace/lean-business/research/. It "
        "is removed once the save is done, and left after a refusal.",
    )
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    idea = str(args.idea)
    if not ids.is_segment(idea):
        raise Refused(f"`{idea}` is no idea's id")
    source = _source(ctx.root, Path(args.source))
    location = _location(ctx.root, idea)
    folder = layout.research_folder(location, idea)
    if not (ctx.root / folder / layout.EVIDENCE).is_file():
        raise Refused(
            f"the idea `{idea}` has no research folder, `{folder}/` with its "
            f"`{layout.EVIDENCE}`: `pkit lean research open {idea}` opens it"
        )
    if not _installed(ctx.root, EVIDENCE):
        raise Refused(
            f"the evidence capability, whose add writes the records a note cites, is not "
            f"installed: `pkit capabilities install {EVIDENCE}` installs it (COR-030)"
        )
    shown = _shown(ctx.root, source)
    try:
        document = research.read_document(source.read_text(encoding="utf-8"), shown)
    except (OSError, UnicodeDecodeError) as exc:
        raise Refused(f"`{shown}` cannot be read: {exc}") from exc
    except research.DocumentRefused as exc:
        raise Refused(str(exc)) from exc
    note_id = ids.qualify(idea, document.note)
    note_rel = layout.path_of(location, "research-note", note_id)
    with _lock(ctx.root / folder):
        saved = _save(ctx, location, folder, note_id, note_rel, document)
    source.unlink(missing_ok=True)
    if not saved:
        ctx.say(f"The note `{note_id}` is saved already, as given: nothing was written twice.")
    ctx.say(f"Removed `{shown}`, the document it was saved from.")


def _save(
    ctx: Context,
    location: str,
    folder: str,
    note_id: str,
    note_rel: str,
    document: research.Document,
) -> bool:
    """Save the note under the folder's lock: check it, write its records, then it. Returns
    False where the folder holds the note already, as given. Raises Refused, with nothing
    written, where any step refuses."""
    evidence = ctx.root / folder / layout.EVIDENCE
    try:
        held = research.held(read_yaml(evidence))
    except ReadError as exc:
        raise Refused(f"`{folder}/{layout.EVIDENCE}` cannot be read: {exc}") from exc
    if held is None:
        raise Refused(f"`{folder}/{layout.EVIDENCE}` holds no list of records")
    given = {str(record.get("id")) for record in document.records}
    missing = research.uncited(document.content, held | given)
    if missing:
        named = ", ".join(f"`[ev:{slug}]`" for slug in missing)
        raise Refused(
            f"the findings cite {named}, which neither the document's records nor "
            f"`{folder}/{layout.EVIDENCE}` hold: each claim cites a record that exists"
        )
    already = _held_note(ctx.root, note_rel, document)
    before = evidence.read_bytes()
    _add_records(ctx.root, folder, document)
    if already:
        return False
    note = editing.new(
        layout.SCHEMA["research-note"],
        {
            "id": note_id,
            "question": document.question,
            "findings": _block(document.findings),
            "when": ctx.on,
        },
    )
    files = writes.Files(ctx.root, writes.Target(location, record=False))
    files.put(note_rel, note)
    try:
        acting.content(ctx, files, f"Saved the research note `{note_id}`, at `{note_rel}`.")
    except Refused:
        _put_back(evidence, before)
        raise
    return True


def _source(root: Path, given: Path) -> Path:
    """The document `given`, refused where it is no file in lean-business's folder of the
    agent workspace of `root`, reached through no link."""
    folder = root / research.WORKSPACE
    path = given if given.is_absolute() else Path.cwd() / given
    linked = any(step.is_symlink() for step in (folder.parent.parent, folder.parent, folder, path))
    if linked or not path.resolve().is_relative_to(folder.resolve()):
        raise Refused(
            f"`{given}` lies outside `{research.WORKSPACE}/`, and a document is read only from "
            f"there"
        )
    if not path.is_file():
        raise Refused(f"`{given}` is no file")
    return path


def _location(root: Path, idea: str) -> str:
    """The location of ideas a command recorded. Raises Refused where none is, since a save
    has no person to consent to recording one: `research open` records it."""
    try:
        where = locations.for_reading(root)
    except locations.LocationRefused as exc:
        raise Refused(str(exc)) from exc
    if where is None or not where.recorded:
        raise Refused(
            f"no command recorded where the ideas live yet: `pkit lean research open {idea}` "
            f"records it, and opens the idea's research folder"
        )
    return where.path


def _installed(root: Path, capability: str) -> bool:
    """Whether the project installed `capability`, as its manifest records."""
    try:
        manifest = read_yaml(root / MANIFEST)
    except ReadError:
        return False
    components = manifest.get("components") if isinstance(manifest, Mapping) else None
    return any(
        isinstance(entry, Mapping)
        and entry.get("kind") == "capability"
        and entry.get("name") == capability
        for entry in components or []
    )


def _held_note(root: Path, rel: str, document: research.Document) -> bool:
    """Whether the note `rel` stands already with the document's words. Raises Refused where
    a note of that name holds other words, or cannot be read."""
    path = root / rel
    if not path.is_file():
        return False
    try:
        data = read_yaml(path)
    except ReadError as exc:
        raise Refused(f"a note of that name, `{rel}`, stands and cannot be read: {exc}") from exc
    words = {key: data.get(key) for key in document.content} if isinstance(data, Mapping) else {}
    if words != document.content:
        raise Refused(
            f"a note of that name, `{rel}`, holds other words: a note is written once, so give "
            f"the new one a name of its own"
        )
    return True


def _add_records(root: Path, folder: str, document: research.Document) -> None:
    """Write the document's records through the evidence capability's add, in one call, all
    or none, under the lock the caller holds. Raises Refused with what the add said where it
    refuses."""
    if not document.records:
        return
    records = [{**record, "note": research.QUOTED} for record in document.records]
    with tempfile.TemporaryFile("w+", encoding="utf-8") as given:
        json.dump(records, given, ensure_ascii=False, default=str)
        given.seek(0)
        done = backbone.run(
            ["pkit", EVIDENCE, "add", str(root / folder), "--records", "--lock-held"],
            cwd=root,
            stdin=given,
            capture_output=True,
            text=True,
            check=False,
        )
    if done.returncode != 0:
        said = (str(done.stderr or "") or str(done.stdout or "")).strip()
        raise Refused(f"the evidence capability's add refused the records: {said}")


def _put_back(path: Path, before: bytes) -> None:
    """Put the file `path` back as `before`, whole, as a write would."""
    handle, staged = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(handle, "wb") as out:
            out.write(before)
        os.replace(staged, path)
    except BaseException:
        Path(staged).unlink(missing_ok=True)
        raise


@contextlib.contextmanager
def _lock(folder: Path) -> Iterator[None]:
    """Hold the research folder's lock: an exclusive `flock` on the folder, the lock the
    evidence capability's add takes on the folder that holds a scope's `evidence.yaml`, so
    it takes none of its own (`--lock-held`)."""
    handle = os.open(folder, os.O_RDONLY)
    try:
        fcntl.flock(handle, fcntl.LOCK_EX)
        yield
    finally:
        os.close(handle)


def _block(text: str) -> Any:
    """`text` as the note writes it: a literal block where it holds a line break."""
    return LiteralScalarString(text) if "\n" in text else text


def _shown(root: Path, path: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return str(path)


def main() -> int:
    return acting.main(parser(), run, date.today())


if __name__ == "__main__":
    sys.exit(main())
