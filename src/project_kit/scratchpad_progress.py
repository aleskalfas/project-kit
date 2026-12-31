"""What an open scratchpad note says of where its thinking stands (COR-086).

A note holds each go of a person (point 2), the one question that comes next
(point 3) and the places that hold its answers (point 4). The commands write
these into an active note only: a reported one is frozen (COR-043 point 4).
`standing` reads them for the listing, and stores nothing.
"""

from __future__ import annotations

import datetime as _dt
import os
import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

import click

from project_kit import scratchpad_moves, scratchpads
from project_kit.document_parts import body_headings

#: Whom the next question is for.
AUDIENCES = ("person", "agent")

_COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)


@dataclass(frozen=True)
class NextQuestion:
    """The one question that comes next, whom it is for, and the day it was first
    asked; None where the note names no day that reads."""

    question: str
    audience: str
    since: _dt.date | None


@dataclass(frozen=True)
class Standing:
    """Where an open note's thinking stands, as the note alone says it.

    `files` counts what the folder beside the note holds, None where there is no
    folder. `fault` says why the front matter does not read, where it does not."""

    words: int
    files: int | None
    next: NextQuestion | None = None
    produced: tuple[str, ...] = ()
    fault: str | None = None

    @property
    def ready_to_retire(self) -> bool:
        """The note names what it produced, and asks nothing more (COR-086 point 4)."""
        return bool(self.produced) and self.next is None and self.fault is None


@dataclass(frozen=True)
class NextChange:
    """What `set_next` did: the note, the question before and the one after."""

    note: Path
    before: NextQuestion | None
    after: NextQuestion


# --- writing -----------------------------------------------------------------


def enter_go(
    target_root: Path,
    slug: str,
    *,
    covers: str,
    said: str,
    by_person: bool,
    today: _dt.date,
    dry_run: bool = False,
) -> tuple[Path, str]:
    """Add a person's go to the note, and return the note and the entry.

    The entry goes last under the heading that holds the goes, which is added at
    the end of a note that lacks it. No entry already there is touched."""
    ideas = _one_line(covers, "what the go covers")
    if not said.strip():
        raise click.ClickException("the person's words are empty. Give them as they were said.")
    note = _active_note(target_root, slug)
    who = "the person at a terminal" if by_person else "an agent"
    words = "\n".join(f"> {line}".rstrip() for line in said.strip().splitlines())
    entry = f"**{today.isoformat()}, entered by {who}.** Covers: {ideas}\n\n{words}\n"
    if not dry_run:
        content = note.read_text(encoding="utf-8")
        scratchpad_moves.write_whole(note, _with_entry(content, entry))
    return note, entry


def set_next(
    target_root: Path,
    slug: str,
    question: str,
    *,
    audience: str,
    today: _dt.date,
    dry_run: bool = False,
) -> NextChange:
    """Set the one question that comes next. The same question keeps its day."""
    asked = _one_line(question, "the question")
    note = _active_note(target_root, slug)
    content = note.read_text(encoding="utf-8")
    before = _held_question(scratchpads.load_front_matter(content))
    kept = before.since if before is not None and before.question == asked else None
    after = NextQuestion(asked, audience, kept or today)

    def write(data: dict[str, Any]) -> None:
        data[scratchpads.NEXT_FIELD] = {
            "question": after.question,
            "for": after.audience,
            "since": after.since,
        }

    if after != before and not dry_run:
        scratchpad_moves.write_whole(note, scratchpads.edit_front_matter(content, write))
    return NextChange(note, before, after)


def clear_next(target_root: Path, slug: str, *, dry_run: bool = False) -> tuple[Path, bool]:
    """Remove the note's next question, and return whether it held one."""
    note = _active_note(target_root, slug)
    content = note.read_text(encoding="utf-8")
    held = scratchpads.NEXT_FIELD in scratchpads.load_front_matter(content)

    def remove(data: dict[str, Any]) -> None:
        del data[scratchpads.NEXT_FIELD]

    if held and not dry_run:
        scratchpad_moves.write_whole(note, scratchpads.edit_front_matter(content, remove))
    return note, held


def name_produced(
    target_root: Path, slug: str, refs: tuple[str, ...], *, dry_run: bool = False
) -> tuple[Path, tuple[str, ...]]:
    """Name in the note each place that now holds an answer, and return those the
    note did not name yet."""
    places = tuple(_one_line(ref, "a place the note produced") for ref in refs)
    note = _active_note(target_root, slug)
    content = note.read_text(encoding="utf-8")
    added: tuple[str, ...] = ()

    def write(data: dict[str, Any]) -> None:
        nonlocal added
        added = scratchpads.add_produced(data, places)

    after = scratchpads.edit_front_matter(content, write)
    if added and not dry_run:
        scratchpad_moves.write_whole(note, after)
    return note, added


def entered_by_person(target_root: Path) -> bool:
    """Whether the signs show a person at a terminal of their own (COR-086 point 2).

    Both standard streams are a terminal, and no session of the harness runs this
    command. Where an adapter declares how to find a session and that cannot be
    read, nobody can tell, so it is not shown."""
    from project_kit import harness_session, harness_support, recorded_processes
    from project_kit.upgrade import at_a_terminal

    if not at_a_terminal():
        return False
    session = harness_session.read(target_root, os.environ, recorded_processes.this_system())
    if session.found:
        return False
    unread = session.adapter is None and any(
        harness_session.path(target_root, adapter).is_file()
        for adapter in harness_support.registered_adapters(target_root)
    )
    return not unread


# --- reading -----------------------------------------------------------------


def standing(note: Path) -> Standing:
    """Where the open note `note` stands. A note with none of this has its length
    alone, and one that does not read says so rather than stopping the listing."""
    content = note.read_text(encoding="utf-8", errors="replace")
    words = len(_COMMENT.sub(" ", _body(content)).split())
    folder = scratchpad_moves.folder_of(note)
    files = sum(1 for path in folder.rglob("*") if path.is_file()) if folder.is_dir() else None
    if not content.startswith("---"):
        return Standing(words, files)
    try:
        data = scratchpads.load_front_matter(content)
        question = _held_question(data, strict=True)
        produced = scratchpads.produced_places(data)
    except click.ClickException as exc:
        return Standing(words, files, fault=exc.message)
    return Standing(words, files, question, produced)


def _held_question(data: Mapping[str, Any], *, strict: bool = False) -> NextQuestion | None:
    """The next question a front matter holds. One that does not read is none,
    or refused where `strict`."""
    raw: object = data.get(scratchpads.NEXT_FIELD)
    if raw is None:
        return None
    fields: Mapping[str, object] = (
        cast("Mapping[str, object]", raw) if isinstance(raw, Mapping) else {}
    )
    question, audience = fields.get("question"), fields.get("for")
    if not isinstance(question, str) or audience not in AUDIENCES:
        if strict:
            raise click.ClickException(
                f"`{scratchpads.NEXT_FIELD}` needs a `question`, and a `for` that is "
                f"{' or '.join(AUDIENCES)}"
            )
        return None
    since = fields.get("since")
    if isinstance(since, _dt.datetime):  # a time written by hand; the listing counts days
        since = since.date()
    day = since if isinstance(since, _dt.date) else None
    return NextQuestion(" ".join(question.split()), str(audience), day)


def _body(content: str) -> str:
    """The note without its front matter, or whole where it has none that closes."""
    match = re.match(r"---\s*\n.*?^---\s*$", content, re.DOTALL | re.MULTILINE)
    return content[match.end() :] if match else content


def _active_note(target_root: Path, slug: str) -> Path:
    """The note `slug` finds in `active/`; refused in any other state, naming the way."""
    area = target_root / ".pkit" / "scratchpad"
    note = scratchpads.resolve_note(target_root, slug, states=scratchpads.ALL_STATES)
    if note.parent == area / "active":
        return note
    if note.parent == area / "reported":
        raise click.ClickException(
            f"{note.name} was sent upstream, and a reported note is frozen (COR-043 point 4). "
            "Start a new note that links it, with `pkit new scratchpad <slug>`, and enter "
            "this there."
        )
    if note.parent in (area / "done", area / "dropped"):
        raise click.ClickException(
            f"{note.name} is retired, in {note.parent.name}/. Move it back to active/ first, "
            "as the scratchpad README's 'Commands' says, or start a new note."
        )
    raise click.ClickException(f"{note} is no note of .pkit/scratchpad/active/.")


def _one_line(text: str, what: str) -> str:
    line = " ".join(text.split())
    if not line:
        raise click.ClickException(f"{what} is empty.")
    return line


def _with_entry(content: str, entry: str) -> str:
    """`content` with `entry` last in the section that holds the goes."""
    headings = body_headings(content)
    for index, heading in enumerate(headings):
        if heading.title != scratchpads.GO_HEADING:
            continue
        end = next(
            (after.start for after in headings[index + 1 :] if after.level <= heading.level),
            len(content),
        )
        rest = f"\n{content[end:]}" if end < len(content) else ""
        return f"{content[:end].rstrip()}\n\n{entry}{rest}"
    return f"{content.rstrip()}\n\n## {scratchpads.GO_HEADING}\n\n{entry}"
