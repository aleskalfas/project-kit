"""The `pkit scratchpad` commands (COR-012, COR-043, COR-086).

Every start of `pkit` imports this module, so each command imports what it runs itself.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

import click

from project_kit.install import find_target_root

if TYPE_CHECKING:
    import datetime

    from project_kit import scratchpad_progress, scratchpads

#: Whom a question is for, as a sentence names them.
_ARTICLES = {"person": "a person", "agent": "an agent"}

_NOTE_DRY_RUN = click.option(
    "--dry-run",
    is_flag=True,
    default=False,
    help="Show what would change without moving or writing anything.",
)


@click.group("scratchpad")
def scratchpad() -> None:
    """Manage scratchpad notes (per COR-012, COR-043 + COR-086): enter a person's go,
    set the next question and name what a note produced, retire notes to done or
    dropped, stamp them reported, and list them with live upstream read-back.

    Reference: `.pkit/cli/README.md`, "Scratchpad commands".
    """


def echo_moved(
    verb: str, target_root: Path, src: Path, dst: Path, *, dry_run: bool = False
) -> None:
    """Say where a note moved, and the folder beside it where it has one."""
    from project_kit.scratchpad_moves import folder_of

    click.echo(f"{verb}: {src.relative_to(target_root)} -> {dst.relative_to(target_root)}")
    here, there = folder_of(src), folder_of(dst)
    if (here if dry_run else there).is_dir():
        click.echo(f"{verb}: {here.relative_to(target_root)}/ -> {there.relative_to(target_root)}/")


def _today() -> datetime.date:
    """Today, read in one place so a test can pin it."""
    import datetime

    return datetime.date.today()


def _project_root() -> Path:
    target_root = find_target_root()
    if target_root is None:
        raise click.ClickException("not in a project tree.")
    return target_root


@scratchpad.command("go")
@click.argument("slug")
@click.option(
    "--covers",
    required=True,
    metavar="IDEAS",
    help="The ideas the go covers, named as the note names them.",
)
@click.option("--said", required=True, metavar="WORDS", help="The person's own words.")
@_NOTE_DRY_RUN
def scratchpad_go(slug: str, covers: str, said: str, dry_run: bool) -> None:
    """Enter a person's go in an active note: what may be tried or built (COR-086).

    A go is a person's own words about a text they have read that names the ideas
    side by side, and it covers only what it names. The entry is dated, goes last
    under the note's heading "What may be tried or built", and is never rewritten.
    It says an agent entered it, unless this runs at a terminal and in no session
    of the harness.

    Example: pkit scratchpad go cache-layer --covers "the digest key" --said "yes, try it"
    """
    from project_kit import scratchpad_progress

    target_root = _project_root()
    note, entry = scratchpad_progress.enter_go(
        target_root,
        slug,
        covers=covers,
        said=said,
        by_person=scratchpad_progress.entered_by_person(target_root),
        today=_today(),
        dry_run=dry_run,
    )
    click.echo(f"{'Would enter' if dry_run else 'Entered'} in {note.relative_to(target_root)}:")
    click.echo(f"\n{entry}", nl=False)


@scratchpad.command("next")
@click.argument("slug")
@click.argument("question", required=False)
@click.option(
    "--for",
    "audience",
    type=click.Choice(["person", "agent"]),
    help="Whom the question is for.",
)
@click.option("--none", "clear", is_flag=True, default=False, help="Remove the next question.")
@_NOTE_DRY_RUN
def scratchpad_next(
    slug: str, question: str | None, audience: str | None, clear: bool, dry_run: bool
) -> None:
    """Set the one question that comes next in an active note, or remove it (COR-086).

    It replaces the question the note holds, and keeps the day it was first asked
    where the question is the same.

    Example: pkit scratchpad next cache-layer "Is a way missing?" --for person
    """
    from project_kit import scratchpad_progress

    if clear and (question is not None or audience is not None):
        raise click.UsageError("--none takes no QUESTION and no --for.")
    if not clear and (question is None or audience is None):
        raise click.UsageError("give the QUESTION and --for, or --none to remove the question.")
    target_root = _project_root()
    if question is None or audience is None:
        note, held = scratchpad_progress.clear_next(target_root, slug, dry_run=dry_run)
        rel = note.relative_to(target_root)
        if not held:
            click.echo(f"No next question in {rel} — nothing to do.")
            return
        click.echo(f"{'Would remove' if dry_run else 'Removed'} the next question of {rel}")
        return
    change = scratchpad_progress.set_next(
        target_root,
        slug,
        question,
        audience=audience,
        today=_today(),
        dry_run=dry_run,
    )
    rel = change.note.relative_to(target_root)
    if change.after == change.before:
        click.echo(f"Already the next question of {rel} — nothing to do.")
        return
    click.echo(f"{'Would set' if dry_run else 'Set'} the next question of {rel}")
    if change.before is not None and change.before.question != change.after.question:
        click.echo(f"  before: {change.before.question}")
    click.echo(f"  next, for {_ARTICLES[audience]}: {change.after.question}")


@scratchpad.command("produced")
@click.argument("slug")
@click.argument("refs", nargs=-1, required=True)
@_NOTE_DRY_RUN
def scratchpad_produced(slug: str, refs: tuple[str, ...], dry_run: bool) -> None:
    """Name in an active note the places that now hold an answer of it (COR-086).

    Each of REFS is a record's ID, an issue, a file's path or a URL. The note stays
    open. A place it names already is left as it is.

    Example: pkit scratchpad produced cache-layer PRJ-012 docs/cache.md
    """
    from project_kit import scratchpad_progress

    target_root = _project_root()
    note, added = scratchpad_progress.name_produced(target_root, slug, refs, dry_run=dry_run)
    rel = note.relative_to(target_root)
    if not added:
        click.echo(f"Already named in {rel} — nothing to do.")
        return
    click.echo(f"{'Would name' if dry_run else 'Named'} in {rel}: {', '.join(added)}")


@scratchpad.command("done")
@click.argument("slug")
@click.option(
    "--produced",
    multiple=True,
    metavar="REF",
    help="Artifact reference the note produced (record ID, file path, or URL). Repeatable.",
)
@_NOTE_DRY_RUN
def scratchpad_done(slug: str, produced: tuple[str, ...], dry_run: bool) -> None:
    """Move an active or reported note to done/, with the folder beside it.

    Adds `retired` and each `--produced` to its frontmatter, and removes its next
    question.
    """
    from project_kit import scratchpads

    target_root = _project_root()
    src, dst = scratchpads.transition_to_done(
        target_root, slug=slug, produced=produced, dry_run=dry_run
    )
    verb = "Would move" if dry_run else "Moved"
    echo_moved(verb, target_root, src, dst, dry_run=dry_run)


@scratchpad.command("drop")
@click.argument("slug")
@_NOTE_DRY_RUN
def scratchpad_drop(slug: str, dry_run: bool) -> None:
    """Move an active or reported note to dropped/, with the folder beside it.

    Adds `retired` to its frontmatter, and removes its next question.
    """
    from project_kit import scratchpads

    target_root = _project_root()
    src, dst = scratchpads.transition_to_dropped(target_root, slug=slug, dry_run=dry_run)
    verb = "Would move" if dry_run else "Moved"
    echo_moved(verb, target_root, src, dst, dry_run=dry_run)


@scratchpad.command("reported")
@click.argument("slug")
@click.argument("refs", nargs=-1, required=True)
@_NOTE_DRY_RUN
def scratchpad_reported(slug: str, refs: tuple[str, ...], dry_run: bool) -> None:
    """Manually stamp a note as sent through the report channel (per COR-043).

    Moves an active note, with the folder beside it, to the lazily-created
    reported/ and records the issue REFS (owner/repo#N, or a GitHub issue URL —
    normalised), the date, and a content hash of the note as sent, never of the
    folder. On an already-reported note, appends the refs not yet recorded
    (idempotent for duplicates) and re-anchors the hash.
    Covers URL-path posts (the compose flow ends by naming this exact
    command as the required follow-up, #664) and retroactive marking — the
    automatic stamp happens on a successful `pkit report` API post (direct
    or via `report submit`).
    """
    from project_kit import scratchpads

    target_root = _project_root()
    stamp = scratchpads.stamp_reported(target_root, slug, refs, dry_run=dry_run)
    if not stamp.added:
        click.echo(
            f"Already recorded: {', '.join(stamp.duplicate)} on "
            f"{stamp.dst.relative_to(target_root)} — nothing to do."
        )
        return
    if stamp.src != stamp.dst:
        verb = "Would move" if dry_run else "Moved"
        echo_moved(verb, target_root, stamp.src, stamp.dst, dry_run=dry_run)
    verb = "Would record" if dry_run else "Recorded"
    click.echo(f"{verb}: {', '.join(stamp.added)}")
    if stamp.duplicate:
        click.echo(f"Already recorded: {', '.join(stamp.duplicate)}")


@scratchpad.command("list")
def scratchpad_list() -> None:
    """List scratchpad notes by state (per COR-012, COR-043 + COR-086).

    Each open note shows its length, how many files the folder beside it holds,
    and its next question, with whom it is for and how long it has stood. An
    active note that names what it produced and asks nothing more is shown as
    ready to retire, with the command.

    Reported notes resolve their upstream refs live via gh — pull-only,
    nothing stored; offline degrades to "state unknown" — flag divergence
    from the stamped hash, and prompt retirement when every ref is closed
    (never auto-retired: retirement stays a human gesture).
    """
    from project_kit import scratchpad_progress, scratchpads

    target_root = _project_root()
    entries = scratchpads.list_notes(target_root)
    if not entries:
        click.echo("No scratchpad notes.")
        return
    today = _today()
    for folder in scratchpads.ALL_STATES:
        group = [e for e in entries if e.folder == folder]
        if not group:
            continue
        click.echo(f"{folder}/")
        for entry in group:
            if folder not in ("active", "reported"):
                click.echo(f"  {entry.name}")
                continue
            state = scratchpad_progress.standing(
                target_root / ".pkit" / "scratchpad" / folder / entry.name
            )
            line = f"  {entry.name}  ({_length_text(state)})"
            click.echo(line + (_reported_text(entry) if folder == "reported" else ""))
            _echo_standing(state, today)
            if folder == "reported":
                _echo_reported_retirement(entry)
            elif state.ready_to_retire:
                click.echo(
                    "      names what it produced and asks nothing more — retire with: "
                    f"pkit scratchpad done {scratchpads.note_slug(entry.name)}"
                )


def _length_text(state: scratchpad_progress.Standing) -> str:
    words = _count(state.words, "word")
    return words if state.files is None else f"{words}, {_count(state.files, 'file')} in its folder"


def _count(number: int, noun: str) -> str:
    return f"{number:,} {noun}{'' if number == 1 else 's'}"


def _echo_standing(state: scratchpad_progress.Standing, today: datetime.date) -> None:
    if state.fault is not None:
        click.echo(f"      its front matter does not read: {state.fault}")
    if state.next is None:
        return
    since = state.next.since
    # A day ahead of this clock, as another machine may write it, reads as today.
    days = None if since is None else max(0, (today - since).days)
    asked = "" if days is None else ", asked today" if days == 0 else f", for {_count(days, 'day')}"
    click.echo(f"      next, for {_ARTICLES[state.next.audience]}{asked}: {state.next.question}")


def _reported_text(entry: scratchpads.NoteEntry) -> str:
    refs = ", ".join(_reported_ref_text(r) for r in entry.refs) or "(no refs recorded)"
    return f"  -> {refs}{'  [modified since reported]' if entry.drifted else ''}"


def _echo_reported_retirement(entry: scratchpads.NoteEntry) -> None:
    from project_kit.scratchpads import note_slug

    if entry.refs and all(r.state == "closed" for r in entry.refs):
        produced = " ".join(f"--produced {r.ref}" for r in entry.refs)
        click.echo(
            "      all refs closed — retire with: pkit scratchpad done "
            f"{note_slug(entry.name)} {produced}"
        )


def _reported_ref_text(r: scratchpads.ReportedRefState) -> str:
    """One resolved ref in a `scratchpad list` row (#678): ref + state, plus
    the issue's title and URL when the live read resolved them — so the
    listing says WHAT was reported, matching the report side's rollup rows.
    Offline/unresolved degrades to ref + state exactly as before."""
    state = "state unknown" if r.state == "unknown" else r.state
    if r.title or r.url:
        return f"{r.ref} ({state}) {r.title}  ({r.url})"
    return f"{r.ref} ({state})"
