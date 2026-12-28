"""The `pkit delegation` commands (ADR-126 points 4, 6, 7 and 8).

Every start of `pkit` imports this module, so each command imports what it runs itself.
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any, NoReturn

import click

from project_kit.install import find_target_root

_JSON_HELP = "Emit the command's own JSON document."

#: What the person's word may lower the setting to: a level, or a step of the stops.
LOWER_TO = ("ask", "answer", "land", "full", "few", "off")


@click.group("delegation")
def delegation() -> None:
    """How much agents decide in a person's place: the `delegation` setting (COR-072).

    Reference: `.pkit/cli/README.md`, "Delegation commands".
    """


def _no_answer(problem: str, as_json: bool) -> NoReturn:
    from project_kit.decisions_landing import NO_ANSWER_EXIT
    from project_kit.delegation import levels
    from project_kit.friction_check import printable

    if as_json:
        click.echo(levels.render_json(levels.no_answer_document(problem)), nl=False)
    else:
        click.echo(f"No answer: {printable(problem)}", err=True)
    raise SystemExit(NO_ANSWER_EXIT)


def _print(document: Mapping[str, Any], human: str, as_json: bool) -> None:
    from project_kit.delegation import levels

    click.echo(levels.render_json(document) if as_json else human, nl=False)


@delegation.command("levels")
@click.argument("paths", nargs=-1, metavar="[PATH]...")
@click.option("--base", metavar="REF", help="The branch the change would merge into.")
@click.option("--head", metavar="REV", help="The commit that would merge.")
@click.option(
    "--host-tip",
    metavar="COMMIT",
    help="The commit the host holds now as the default branch's tip, in full. Without it no "
    "merge is handed on.",
)
@click.option(
    "--started-in",
    type=click.Path(exists=True, file_okay=False, path_type=Path),
    help="The checkout the run was started in, where that is not this one. A lowering in it, "
    "or in its clone's main checkout, counts.",
)
@click.option(
    "--lower",
    type=click.Choice(LOWER_TO),
    multiple=True,
    help="The person's word for this run: a level or a step of the stops. It counts only "
    "where it is lower than the setting.",
)
@click.option("--json", "as_json", is_flag=True, default=False, help=_JSON_HELP)
def levels_command(
    paths: tuple[str, ...],
    base: str | None,
    head: str | None,
    host_tip: str | None,
    started_in: Path | None,
    lower: tuple[str, ...],
    as_json: bool,
) -> None:
    """Say what agents may decide in a person's place, for files or for a change.

    For each PATH, a file from the project's root: its level, and whether the delegate
    decides an answer on it that no change owes. For a change, named by --base and --head:
    whether its merge is handed on, each reason it is not, and each sign found in it that
    waits for a person or, with the stops at off, is marked for the report.

    The setting is read at the default branch's tip, never from a change, and any fault in
    it reads ask. This command fetches nothing.

    \b
    Examples:
      pkit delegation levels docs/guide.md
      pkit delegation levels --base main --head HEAD --host-tip <commit> --json

    Exits 0 with an answer, whatever it is, 2 on a usage error, and 3 with no answer, as
    where the merge conflicts, which hands nothing on.
    """
    from project_kit.decisions_landing import NoAnswer
    from project_kit.delegation import levels, reading

    of_change = base is not None or head is not None or host_tip is not None
    if of_change and paths:
        raise click.UsageError("name files or a change, not both.")
    if not of_change and not paths:
        raise click.UsageError("name a file, or a change with --base and --head.")
    if of_change and (base is None or head is None):
        raise click.UsageError("a change is named by both --base and --head.")
    root = find_target_root()
    if root is None:
        _no_answer("not in a project tree.", as_json)
    try:
        found = reading.read(root, started_in=started_in, lower=lower)
        if base is not None and head is not None:
            change = levels.change(root, found, base, head, host_tip)
            document = levels.change_document(found, change)
            human = levels.render_change(found, change)
        else:
            placed = levels.paths(root, found, paths)
            document = levels.paths_document(found, placed)
            human = levels.render_paths(found, placed)
    except levels.NotAFile as exc:
        raise click.UsageError(str(exc)) from exc
    except NoAnswer as exc:
        _no_answer(exc.problem, as_json)
    _print(document, human, as_json)


@delegation.command("words")
@click.option(
    "--started-in",
    type=click.Path(exists=True, file_okay=False, path_type=Path),
    help="The checkout the run was started in, where that is not this one. Its clone keeps "
    "the mark.",
)
@click.option("--json", "as_json", is_flag=True, default=False, help=_JSON_HELP)
def words_command(started_in: Path | None, as_json: bool) -> None:
    """Show the setting's words, and leave the mark that this clone showed them.

    An agent runs it before it decides anything in a person's place. The first run in a
    clone shows the words and decides nothing. A later run may decide, until the words
    change. The mark is `pkit-delegation.json` in the clone's common git directory, which
    every checkout of the clone shares.

    Exits 0 where the mark is kept, whether or not this run may decide, which the last
    line says, and 3 where no mark can be kept or the setting's branch cannot be read,
    so nothing is decided in a person's place.
    """
    from project_kit.decisions_landing import NO_ANSWER_EXIT, NoAnswer
    from project_kit.delegation import reading, words

    root = find_target_root()
    if root is None:
        _no_answer("not in a project tree.", as_json)
    try:
        shown = words.show(started_in or root, reading.read(root, started_in=started_in))
    except NoAnswer as exc:
        _no_answer(exc.problem, as_json)
    _print(words.document(shown), words.render_human(shown), as_json)
    if not shown.kept:
        raise SystemExit(NO_ANSWER_EXIT)


@delegation.command("check-diff")
@click.option(
    "--base",
    "base_ref",
    metavar="REF",
    help="Base ref to compare with. Default: $PKIT_CHECK_BASE, else the default branch "
    "(`pkit repository base` shows it).",
)
@click.option(
    "--head",
    "head_rev",
    metavar="REV",
    help="Read what the merge of commit REV into the base would leave, instead of the "
    "working tree.",
)
def check_diff_command(base_ref: str | None, head_rev: str | None) -> None:
    """Check whether a change raises the delegation setting, and whether it may.

    Compares the setting the working tree holds with the one where its branch left the
    base, and names each way it lets agents decide more: a higher level, stops towards
    off, an area added or with other paths, a changed role, or files told otherwise. It
    then prints the raised setting's words, for the person who authorises the change.

    \b
    Examples:
      pkit delegation check-diff
      pkit delegation check-diff --base origin/main --head HEAD

    Exits 0 where nothing is raised, or the raised setting states what its level needs: a
    delegate for answer; for land, a merge reviewer, what its merges publish, its tests
    and its packages. Exits 1 where it lacks one or cannot be read, 2 on a usage error,
    and 3 with no answer, as where the base names no commit.
    """
    from project_kit.decisions_landing import NoAnswer
    from project_kit.delegation import check_diff

    root = find_target_root()
    if root is None:
        _no_answer("not in a project tree.", as_json=False)
    try:
        checked = check_diff.check(root, base_ref, head_rev)
    except NoAnswer as exc:
        _no_answer(exc.problem, as_json=False)
    for warning in checked.warnings:
        click.echo(f"warning: {warning}", err=True)
    click.echo(check_diff.render(checked), nl=False)
    if checked.fails:
        raise SystemExit(1)


@delegation.command("move-plan")
@click.option("--json", "as_json", is_flag=True, default=False, help=_JSON_HELP)
def move_plan_command(as_json: bool) -> None:
    """Plan the upgrade's move of the delegate's name from `friction.delegate` into the
    setting. A reading command: it writes nothing, and the backbone's migration writes the
    plan's text.
    """
    from project_kit.delegation import move

    root = find_target_root()
    if root is None:
        raise click.ClickException("not in a project tree.")
    found = move.plan(root)
    click.echo(move.render_json(found) if as_json else move.render_human(found), nl=False)
