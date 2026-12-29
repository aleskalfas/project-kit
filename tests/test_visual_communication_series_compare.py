"""`pkit visual series compare` (visual-communication DEC-085 point 6, DEC-017 points 2 and 5):
a change compared with what the default branch holds, series by series. The first mark to land
keeps its number, so a change fails that brings a second piece's entry to a number the merge
pins, or takes out a pinned entry no other entry the default branch pins there keeps; renames
of a piece or a series on either side pass, and an undone mark, a pin put back and a first mark
pass too. Run in this process, `pkit` answered in this process, in a git repository of the
test's own: the default branch `main`, the change on the branch `change`, its head the working
tree."""

from __future__ import annotations

import shutil
import subprocess
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest

from tests import in_process
from tests.in_process import load, route_pkit, run_main
from tests.visual_communication_project import bound, project, write, write_piece, yaml_text

script, backbone = load("visual-communication", "series.py", "backbone")

PIECES = Path("visual") / "pieces"
SERIES = Path("visual") / "series"


@pytest.fixture(autouse=True)
def pkit(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """`pkit` is answered in this process, for the length of the test."""
    route_pkit(monkeypatch, backbone)
    yield


# --- the repository ------------------------------------------------------------------------------


def git(root: Path, *args: str) -> str:
    done = subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", *args],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    )
    return done.stdout.strip()


def committed(root: Path, message: str) -> None:
    git(root, "add", "-A")
    git(root, "commit", "-q", "--allow-empty", "-m", message)


def started(tmp_path: Path, lay: Callable[[Path], object]) -> Path:
    """A project whose `main` holds what `lay` writes, and a branch `change` cut from it."""
    root = project(tmp_path)
    git(root, "init", "-q", "-b", "main")
    lay(root)
    committed(root, "the base")
    git(root, "checkout", "-q", "-b", "change")
    return root


def on_main(root: Path, edit: Callable[[Path], object]) -> None:
    """`edit` landed on `main` after the change left it, the change's head as it was."""
    committed(root, "the change so far")
    git(root, "checkout", "-q", "main")
    edit(root)
    committed(root, "landed on main")
    git(root, "checkout", "-q", "change")


def compare(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return run_main(script, "compare", *args, cwd=root)


def said(done: subprocess.CompletedProcess[str], word: str) -> list[str]:
    """The lines of a run that begin with `word`, the word left out."""
    return [line[len(word) + 2 :] for line in done.stdout.splitlines() if line.startswith(word)]


def passes(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    done = compare(root, *args)
    assert done.returncode == 0, done.stdout + done.stderr
    assert said(done, "fails") == []
    return done


def fails(root: Path, *args: str) -> list[str]:
    done = compare(root, *args)
    assert done.returncode == 1, done.stdout + done.stderr
    assert done.stdout.splitlines()[-1].startswith("failed: ")
    return said(done, "fails")


# --- the visual work -----------------------------------------------------------------------------


def series(root: Path, name: str, *entries: Any) -> None:
    write(root / SERIES / f"{name}.yaml", yaml_text(bound("series", pieces=list(entries))))


def draft(root: Path, *pieces: str) -> None:
    for piece in pieces:
        write_piece(root, piece)


def final(root: Path, piece: str, position: int, *, name: str | None = None) -> None:
    """The final piece `piece`, its version 1 handed out at `position`: its record of
    exports, and its file in `handed-out/`, named by `name`, or by the piece."""
    write_piece(root, piece, state="final")
    shown = f"{position:02d}-{name or piece}.v1.en.default.svg"
    version = {
        "version": 1,
        "files": {shown: "0" * 64},
        "recorded": {"series": "story", "position": position},
    }
    record = bound("exports", versions=[version])
    record["handed-out"] = 1
    folder = root / PIECES / piece
    write(folder / "exports.yaml", yaml_text(record))
    write(folder / "handed-out" / shown, f"<svg>{name or piece}</svg>")


def undone(root: Path, piece: str) -> None:
    """The mark of `piece` undone, as reverting only the mark leaves it: a draft, no version
    handed out."""
    folder = root / PIECES / piece
    shutil.rmtree(folder)
    write_piece(root, piece)


def pin(piece: str, number: int, **more: Any) -> dict[str, Any]:
    return {"piece": piece, "pin": number, **more}


def three_drafts(root: Path) -> None:
    draft(root, "intro", "setup", "extras")
    series(root, "story", "intro", "setup", "extras")


# --- a first mark, and the race ------------------------------------------------------------------


def test_a_first_mark_at_a_number_passes(tmp_path: Path) -> None:
    root = started(tmp_path, three_drafts)
    final(root, "setup", 2)
    series(root, "story", "intro", pin("setup", 2), "extras")
    done = passes(root)
    assert done.stdout.splitlines()[-1].startswith("passed: compared the series `story` with ")


def test_the_second_mark_to_land_at_a_number_fails_naming_the_first_and_the_way_out(
    tmp_path: Path,
) -> None:
    """Ana's `setup` lands at 2; Ben's `extras`, marked at 2 on his branch, fails."""
    root = started(tmp_path, three_drafts)
    final(root, "extras", 2)
    series(root, "story", "intro", pin("extras", 2), "setup")

    def ana(root: Path) -> None:
        final(root, "setup", 2)
        series(root, "story", "intro", pin("setup", 2), "extras")

    on_main(root, ana)
    [failure] = fails(root)
    assert failure.startswith(
        "the series `story`: this change brings `extras` to 2, where the merge pins `setup`, "
        "which the default branch pins there"
    )
    assert "undo its mark here, reverting only the mark" in failure
    assert "take the default branch into the branch, export `extras` anew" in failure


def test_marking_anew_under_the_next_free_number_after_taking_the_default_branch_in_passes(
    tmp_path: Path,
) -> None:
    root = started(tmp_path, three_drafts)
    git(root, "checkout", "-q", "main")
    final(root, "setup", 2)
    series(root, "story", "intro", pin("setup", 2), "extras")
    committed(root, "ana's mark lands")
    git(root, "checkout", "-q", "change")
    git(root, "merge", "-q", "main")
    final(root, "extras", 3)
    series(root, "story", "intro", pin("setup", 2), pin("extras", 3))
    passes(root)


# --- an entry taken out --------------------------------------------------------------------------


def one_final(root: Path) -> None:
    draft(root, "intro", "other")
    final(root, "fin", 2)
    series(root, "story", "intro", pin("fin", 2), "other")


def test_swapping_a_final_piece_at_its_number_for_another_fails(tmp_path: Path) -> None:
    root = started(tmp_path, one_final)
    final(root, "other", 2)
    series(root, "story", "intro", pin("other", 2))
    [failure] = fails(root)
    assert failure.startswith(
        "the series `story`: this change takes out `fin`, pinned at 2: its head lists `fin` in "
        "that series no more, and no other entry the default branch pins at 2 there keeps the "
        "number"
    )
    assert "Keep the entry in its series, its pin reserved where its piece is gone" in failure
    assert "revert only the mark" in failure


def test_moving_a_final_piece_by_hand_into_another_series_fails(tmp_path: Path) -> None:
    def lay(root: Path) -> None:
        one_final(root)
        draft(root, "x")
        series(root, "tale", "x")

    root = started(tmp_path, lay)
    series(root, "story", "intro", "other")
    series(root, "tale", "x", pin("fin", 2))
    [failure] = fails(root)
    assert failure.startswith("the series `story`: this change takes out `fin`, pinned at 2")


def test_stripping_the_pin_off_a_piece_that_stays_final_fails(tmp_path: Path) -> None:
    root = started(tmp_path, one_final)
    series(root, "story", "intro", "fin", "other")
    [failure] = fails(root)
    assert "its head lists `fin` there with its pin dropped" in failure


def test_deleting_a_reserved_entry_fails(tmp_path: Path) -> None:
    def lay(root: Path) -> None:
        draft(root, "intro")
        series(root, "story", "intro", pin("gone", 2))

    root = started(tmp_path, lay)
    series(root, "story", "intro")
    [failure] = fails(root)
    assert failure.startswith("the series `story`: this change takes out `gone`, pinned at 2")


def test_replacing_a_final_piece_with_a_copy_at_its_number_fails(tmp_path: Path) -> None:
    """A copy exported anew never keeps the version handed out byte for byte, so its old
    entry counts as taken out, though the folder under the old name is gone."""
    root = started(tmp_path, one_final)
    shutil.rmtree(root / PIECES / "fin")
    final(root, "copy", 2)
    series(root, "story", "intro", pin("copy", 2), "other")
    [failure] = fails(root)
    assert failure.startswith("the series `story`: this change takes out `fin`, pinned at 2")


def test_undoing_a_mark_and_writing_the_pins_back_passes(tmp_path: Path) -> None:
    root = started(tmp_path, one_final)
    undone(root, "fin")
    series(root, "story", "intro", "fin", "other")
    passes(root)


def test_taking_out_one_entry_of_a_pair_passes_since_the_other_keeps_the_number(
    tmp_path: Path,
) -> None:
    def lay(root: Path) -> None:
        final(root, "one", 2)
        final(root, "two", 2)
        series(root, "story", pin("one", 2), pin("two", 2))

    root = started(tmp_path, lay)
    undone(root, "two")
    series(root, "story", pin("one", 2))
    passes(root)


# --- what passes ---------------------------------------------------------------------------------


def test_renaming_a_final_piece_and_its_series_passes(tmp_path: Path) -> None:
    root = started(tmp_path, one_final)
    shutil.move(root / PIECES / "fin", root / PIECES / "renamed")
    (root / SERIES / "story.yaml").unlink()
    series(root, "tale", "intro", pin("renamed", 2), "other")
    done = passes(root)
    assert done.stdout.splitlines()[-1].startswith("passed: compared the series `tale` with ")


def test_renaming_a_series_alone_passes(tmp_path: Path) -> None:
    root = started(tmp_path, one_final)
    shutil.move(root / SERIES / "story.yaml", root / SERIES / "tale.yaml")
    passes(root)


def test_putting_a_pin_back_at_a_number_its_piece_owns_passes_beside_another(
    tmp_path: Path,
) -> None:
    """A merge past the gate dropped `fin`'s pin, and `other` was marked at 2 since: putting
    `fin`'s pin back brings nothing, since the number was its own first."""

    def lay(root: Path) -> None:
        draft(root, "intro")
        final(root, "fin", 2)
        final(root, "other", 2)
        series(root, "story", "intro", "fin", pin("other", 2))

    root = started(tmp_path, lay)
    series(root, "story", "intro", pin("fin", 2), pin("other", 2))
    passes(root)


def test_a_change_that_leaves_a_pair_alone_passes_and_one_that_brings_a_third_fails(
    tmp_path: Path,
) -> None:
    def lay(root: Path) -> None:
        draft(root, "intro", "late")
        final(root, "one", 2)
        final(root, "two", 2)
        series(root, "story", "intro", pin("one", 2), pin("two", 2), "late")

    root = started(tmp_path, lay)
    series(root, "story", "intro", pin("one", 2, shared=True), pin("two", 2, shared=True), "late")
    passes(root)
    final(root, "late", 2)
    series(root, "story", "intro", pin("one", 2), pin("late", 2))
    found = fails(root)
    assert any(
        each.startswith("the series `story`: this change brings `late` to 2") for each in found
    )


def test_a_change_that_touches_no_series_file_passes(tmp_path: Path) -> None:
    root = started(tmp_path, one_final)
    draft(root, "more")
    done = passes(root)
    assert done.stdout.splitlines() == [
        "passed: this change touches no series file, so none is compared"
    ]


def test_with_no_series_on_either_side_nothing_is_compared(tmp_path: Path) -> None:
    root = started(tmp_path, lambda root: draft(root, "intro"))
    done = passes(root)
    assert "holds a series, so none is compared" in done.stdout


# --- the base ------------------------------------------------------------------------------------


def test_a_base_named_on_the_command_line_replaces_the_default_branch_and_warns_of_it(
    tmp_path: Path,
) -> None:
    """On an integration branch that lacks Ana's mark, Ben's passes, warned that the default
    branch pins `setup` at 2."""
    root = started(tmp_path, three_drafts)
    git(root, "branch", "integration")
    final(root, "extras", 2)
    series(root, "story", "intro", pin("extras", 2), "setup")

    def ana(root: Path) -> None:
        final(root, "setup", 2)
        series(root, "story", "intro", pin("setup", 2), "extras")

    on_main(root, ana)
    fails(root)
    done = passes(root, "--base", "integration")
    [warning] = said(done, "warning")
    assert warning.startswith("the series `story`: this change brings `extras` to 2, where ")
    assert "pins `setup`" in warning


def test_the_base_a_pipeline_sets_replaces_the_default_branch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = started(tmp_path, three_drafts)
    git(root, "branch", "integration")
    final(root, "extras", 2)
    series(root, "story", "intro", pin("extras", 2), "setup")

    def ana(root: Path) -> None:
        final(root, "setup", 2)
        series(root, "story", "intro", pin("setup", 2), "extras")

    on_main(root, ana)
    environment = {**in_process.QUERY_ENVIRONMENT, "PKIT_CHECK_BASE": "integration"}
    monkeypatch.setattr(in_process, "QUERY_ENVIRONMENT", environment)
    passes(root)


def test_a_base_that_resolves_to_nothing_fails(tmp_path: Path) -> None:
    root = started(tmp_path, one_final)
    [failure] = fails(root, "--base", "no-such-branch")
    assert "the comparison cannot tell whether this change took a series out" in failure


def test_a_base_that_shares_no_history_fails_where_a_series_is_there_to_compare(
    tmp_path: Path,
) -> None:
    root = started(tmp_path, one_final)
    git(root, "checkout", "-q", "--orphan", "unrelated")
    committed(root, "unrelated history")
    git(root, "checkout", "-q", "change")
    [failure] = fails(root, "--base", "unrelated")
    assert "a series is there to compare" in failure


# --- a series file that cannot be read -----------------------------------------------------------


def test_a_series_file_the_head_cannot_read_fails_naming_the_edit(tmp_path: Path) -> None:
    root = started(tmp_path, one_final)
    write(root / SERIES / "story.yaml", "pieces: [\n")
    [failure] = fails(root)
    assert failure == (
        "visual/series/story.yaml cannot be read as a series on this change's head: mend it "
        "with an edit of this change, as `pkit visual check` names it"
    )


def broken_on_main(root: Path) -> None:
    one_final(root)
    write(root / SERIES / "story.yaml", "pieces: [\n")


def test_the_change_that_mends_a_file_the_default_branch_cannot_read_passes(
    tmp_path: Path,
) -> None:
    root = started(tmp_path, broken_on_main)
    series(root, "story", "intro", pin("fin", 2), "other")
    done = passes(root)
    [note] = said(done, "note")
    assert note.startswith("visual/series/story.yaml cannot be read as a series on main at ")
    assert note.endswith(
        "is read in its place, and where this change left the default branch it is read as "
        "holding no entry"
    )


def test_a_mend_whose_head_pins_two_pieces_at_one_number_fails_unless_each_says_shared(
    tmp_path: Path,
) -> None:
    def lay(root: Path) -> None:
        broken_on_main(root)
        final(root, "other", 2)

    root = started(tmp_path, lay)
    series(root, "story", "intro", pin("fin", 2), pin("other", 2))
    assert fails(root) != []
    series(root, "story", "intro", pin("fin", 2, shared=True), pin("other", 2, shared=True))
    passes(root)


def test_a_file_the_default_branch_cannot_read_fails_a_change_behind_its_tip(
    tmp_path: Path,
) -> None:
    root = started(tmp_path, one_final)
    series(root, "story", "intro", pin("fin", 2), "other", "late")
    draft(root, "late")
    on_main(root, lambda root: write(root / SERIES / "story.yaml", "pieces: [\n"))
    [failure] = fails(root)
    assert failure.startswith("visual/series/story.yaml cannot be read as a series on main at ")
    assert failure.endswith(
        "did not leave the default branch at its tip, so the comparison cannot read what it "
        "holds: take the default branch into the branch, after which only this change's own "
        "renames and files are read"
    )


# --- renames it cannot match ---------------------------------------------------------------------


def test_a_piece_renamed_otherwise_on_each_side_fails_naming_both(tmp_path: Path) -> None:
    root = started(tmp_path, one_final)
    shutil.move(root / PIECES / "fin", root / PIECES / "mine")
    series(root, "story", "intro", pin("mine", 2), "other")

    def theirs(root: Path) -> None:
        shutil.move(root / PIECES / "fin", root / PIECES / "theirs")
        series(root, "story", "intro", pin("theirs", 2), "other")

    on_main(root, theirs)
    found = fails(root)
    assert (
        "the piece `fin` is renamed `mine` on this branch and `theirs` on the default branch, so "
        "the comparison cannot tell its entries apart: take the default branch into the branch"
    ) in "\n".join(found)
