"""`pkit visual series` (visual-communication DEC-085 points 1 and 4, DEC-017 point 7, DEC-002
point 9): a series made, a piece added at a place, moved, taken out and its rename followed,
each run saying what it wrote and the positions it leaves; the file each writes passing the
check, and a file written by hand read and rewritten alike; and each refusal, which writes
nothing. Run in this process, in a project in the test's own folder."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

import pytest

from tests.in_process import load, run_main
from tests.visual_communication_project import (
    RECORDED_DEFAULT,
    bound,
    project,
    write,
    write_piece,
    yaml_text,
)
from tests.visual_communication_writes import FULL, failing

script, checks, series = load("visual-communication", "series.py", "checks", "series")

FILE = "visual/series/story.yaml"


def holding(tmp_path: Path, *pieces: str, final: tuple[str, ...] = ()) -> Path:
    """A project whose location holds `pieces`, and the final pieces `final`."""
    root = project(tmp_path)
    for piece in pieces:
        write_piece(root, piece)
    for piece in final:
        write_piece(root, piece, state="final")
    return root


def declare(root: Path, name: str, *pieces: Any) -> Path:
    """The series `name`, written by hand, listing `pieces`: a name, or `{piece, pin}`."""
    return write(
        root / "visual" / "series" / f"{name}.yaml",
        yaml_text(bound("series", pieces=list(pieces))),
    )


def run(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return run_main(script, *args, cwd=root)


def ran(root: Path, *args: str) -> list[str]:
    """What a run that writes says, the location it records left out."""
    done = run(root, *args)
    assert done.returncode == 0, done.stderr
    return [line for line in done.stdout.splitlines() if line != RECORDED_DEFAULT]


def refused(root: Path, *args: str) -> str:
    """What a refused run says, having written nothing in the series' folder."""
    folder = root / "visual" / "series"
    before = {path: path.read_bytes() for path in folder.glob("*")} if folder.exists() else {}
    done = run(root, *args)
    assert done.returncode == 1, done.stdout
    assert done.stdout == ""
    after = {path: path.read_bytes() for path in folder.glob("*")} if folder.exists() else {}
    assert after == before
    return done.stderr


def listed(root: Path, name: str = "story") -> list[Any]:
    return series.read(root, "visual", name).entries


def order(root: Path, name: str = "story") -> list[tuple[str, int | None]]:
    return [(entry.piece, entry.pin) for entry in listed(root, name)]


def series_findings(root: Path) -> list[str]:
    return [f.code for f, _ in checks.check(root).judged if f.code.startswith("series-")]


# --- make ---------------------------------------------------------------------------------------


def test_make_writes_a_series_in_the_order_given_that_passes_the_check(tmp_path: Path) -> None:
    root = holding(tmp_path, "pkit", "capabilities", "flow")
    said = ran(root, "make", "pkit", "pkit", "capabilities")
    assert said == [
        "wrote visual/series/pkit.yaml: made the series `pkit` with `pkit`, `capabilities`",
        "the series `pkit`, in reading order:",
        "  01 pkit",
        "  02 capabilities",
    ]
    assert (root / "visual" / "series" / "pkit.yaml").read_text(encoding="utf-8") == (
        "pkit_schema: visual-communication:series\nschema_version: 1\npieces:\n"
        "  - pkit\n  - capabilities\n"
    )
    assert series_findings(root) == []
    assert {piece: at.text for piece, at in series.positions(root, "visual").items()} == {
        "pkit": "01",
        "capabilities": "02",
    }


def test_make_refuses_the_name_of_a_piece_outside_the_series(tmp_path: Path) -> None:
    root = holding(tmp_path, "pkit", "capabilities")
    said = refused(root, "make", "pkit", "capabilities")
    assert "the piece `pkit` takes the name `pkit`" in said
    assert "give the piece another name, or give the series another name" in said


@pytest.mark.parametrize(
    ("args", "words"),
    [
        (("make", "01-story", "a"), "a series' name begins with a letter"),
        (("make", "story", "a", "a"), "`a` is named twice"),
        (("make", "story", "gone"), "the location holds no piece `gone`"),
    ],
    ids=["name", "twice", "missing"],
)
def test_make_refuses_what_cannot_be_a_series(
    tmp_path: Path, args: tuple[str, ...], words: str
) -> None:
    root = holding(tmp_path, "a")
    assert words in refused(root, *args)


def test_make_refuses_a_series_that_exists(tmp_path: Path) -> None:
    root = holding(tmp_path, "a", "b")
    declare(root, "story", "a")
    assert "the series `story` exists already" in refused(root, "make", "story", "b")


# --- add ----------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("place", "wanted"),
    [
        ((), ["a", "b", "c"]),
        (("--after", "a"), ["a", "c", "b"]),
        (("--before", "a"), ["c", "a", "b"]),
    ],
    ids=["last", "after", "before"],
)
def test_add_puts_a_piece_at_the_place_named(
    tmp_path: Path, place: tuple[str, ...], wanted: list[str]
) -> None:
    root = holding(tmp_path, "a", "b", "c")
    declare(root, "story", "a", "b")
    said = ran(root, "add", "story", "c", *place)
    assert said[:1] == [f"wrote {FILE}: added `c` to the series `story`"]
    assert said[2:] == [f"  0{number} {piece}" for number, piece in enumerate(wanted, 1)]
    assert [piece for piece, _ in order(root)] == wanted
    assert series_findings(root) == []


@pytest.mark.parametrize(
    ("piece", "words"),
    [
        ("gone", "the location holds no piece `gone`"),
        ("a", "the series `story` lists `a` already"),
        ("x", "the series `other` lists `x` already, and a piece lies in one series at most"),
        ("fin", "`fin` is final (its state says so), so it joins no series"),
    ],
    ids=["missing", "in-this", "in-another", "final"],
)
def test_add_refuses_a_piece_that_cannot_join(tmp_path: Path, piece: str, words: str) -> None:
    root = holding(tmp_path, "a", "x", final=("fin",))
    declare(root, "story", "a")
    declare(root, "other", "x")
    said = refused(root, "add", "story", piece)
    assert words in said
    if piece == "fin":
        assert "`pkit visual take-up fin <name>`" in said


def test_add_between_two_pins_with_no_number_free_names_after_the_later_pin(
    tmp_path: Path,
) -> None:
    root = holding(tmp_path, "z")
    declare(root, "story", {"piece": "one", "pin": 1}, {"piece": "two", "pin": 2})
    assert refused(root, "add", "story", "z", "--after", "one") == (
        "error: in that order, `z` has no free number before the pin of `two` at 2: put `z` "
        "after `two`, with `--after two`\n"
    )
    ran(root, "add", "story", "z", "--after", "two")
    assert order(root) == [("one", 1), ("two", 2), ("z", None)]


# --- move ---------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("place", "wanted"),
    [(("--after", "c"), ["b", "c", "a"]), (("--before", "b"), ["a", "c", "b"])],
    ids=["after", "before"],
)
def test_move_puts_a_piece_it_lists_at_the_place_named(
    tmp_path: Path, place: tuple[str, ...], wanted: list[str]
) -> None:
    root = holding(tmp_path, "a", "b", "c")
    declare(root, "story", "a", "b", "c")
    piece = "a" if place[0] == "--after" else "c"
    said = ran(root, "move", "story", piece, *place)
    assert said[:1] == [f"wrote {FILE}: moved `{piece}` in the series `story`"]
    assert [entry for entry, _ in order(root)] == wanted
    assert series_findings(root) == []


def test_move_refuses_a_final_piece_and_a_pinned_entry(tmp_path: Path) -> None:
    root = holding(tmp_path, "a", final=("fin",))
    declare(root, "story", "a", "fin", {"piece": "gone", "pin": 3})
    assert "`fin` is final (its state says so)" in refused(
        root, "move", "story", "fin", "--before", "a"
    )
    assert "`gone` is pinned at 3, a removed final piece's number" in refused(
        root, "move", "story", "gone", "--before", "a"
    )


def test_move_before_a_pin_with_no_number_free_names_a_place_after_it(tmp_path: Path) -> None:
    root = holding(tmp_path, "a", "b")
    declare(root, "story", "a", {"piece": "kept", "pin": 2}, "b")
    assert refused(root, "move", "story", "b", "--before", "a") == (
        "error: in that order, `a` has no free number before the pin of `kept` at 2: put `b` "
        "after `kept`, with `--after kept`\n"
    )


def test_move_mends_a_series_short_of_numbers_one_piece_at_a_time(tmp_path: Path) -> None:
    root = holding(tmp_path, "a", "b", "d")
    declare(root, "story", "a", "b", "d", {"piece": "c", "pin": 2})
    assert series_findings(root) == ["series-no-free-number"]
    ran(root, "move", "story", "b", "--after", "c")
    assert order(root) == [("a", None), ("d", None), ("c", 2), ("b", None)]
    assert series_findings(root) == ["series-no-free-number"]
    assert refused(root, "move", "story", "a", "--after", "d") == (
        "error: the series `story` fails on its pins already: `d` has no free number before "
        "the pin of `c` at 2. In that order, `a` has no free number before the pin of `c` at 2, "
        "no fewer pieces short of a number: move a piece that is short after its pin, as "
        "`pkit visual check` says\n"
    )
    ran(root, "move", "story", "d", "--after", "c")
    assert order(root) == [("a", None), ("c", 2), ("d", None), ("b", None)]
    assert series_findings(root) == []


def test_move_needs_a_place(tmp_path: Path) -> None:
    root = holding(tmp_path, "a", "b")
    declare(root, "story", "a", "b")
    assert run(root, "move", "story", "a").returncode == 2


# --- take out -----------------------------------------------------------------------------------


@pytest.mark.parametrize("removed", [False, True], ids=["held", "removed"])
def test_take_out_takes_a_piece_out_held_or_removed(tmp_path: Path, removed: bool) -> None:
    root = holding(tmp_path, "a", "c", *(() if removed else ("b",)))
    declare(root, "story", "a", "b", "c")
    said = ran(root, "take-out", "story", "b")
    assert said == [
        f"wrote {FILE}: took `b` out of the series `story`",
        "the series `story`, in reading order:",
        "  01 a",
        "  02 c",
    ]
    assert series_findings(root) == []


def test_take_out_refuses_a_final_piece_and_a_reserved_number(tmp_path: Path) -> None:
    root = holding(tmp_path, "a", final=("fin",))
    declare(root, "story", "a", "fin", {"piece": "gone", "pin": 3})
    assert "`fin` is final" in refused(root, "take-out", "story", "fin")
    assert "`gone` is pinned at 3" in refused(root, "take-out", "story", "gone")


def test_take_out_refuses_the_piece_sharing_the_series_name_while_the_location_holds_it(
    tmp_path: Path,
) -> None:
    root = holding(tmp_path, "pkit", "capabilities")
    declare(root, "pkit", "pkit", "capabilities")
    said = refused(root, "take-out", "pkit", "pkit")
    assert "give the piece another name, or give the series another name, first" in said
    (root / "visual" / "pieces" / "pkit" / "piece.yaml").unlink()
    ran(root, "take-out", "pkit", "pkit")
    assert order(root, "pkit") == [("capabilities", None)]


# --- rename -------------------------------------------------------------------------------------


def test_rename_follows_a_renamed_piece_and_keeps_its_pin(tmp_path: Path) -> None:
    root = holding(tmp_path, "a", "deck")
    declare(root, "story", "a", {"piece": "talk", "pin": 3})
    said = ran(root, "rename", "talk", "deck")
    assert said[:1] == [
        f"wrote {FILE}: followed the rename of `talk` to `deck` in the series `story`"
    ]
    assert said[2:] == ["  01 a", "  03 deck, pinned at 3"]
    assert order(root) == [("a", None), ("deck", 3)]


SHARED_PAIR = (
    {"piece": "one", "pin": 2, "shared": True},
    {"piece": "two", "pin": 2, "shared": True},
)


@pytest.mark.parametrize(
    "args",
    [
        ("add", "story", "c"),
        ("move", "story", "a", "--after", "two"),
        ("take-out", "story", "a"),
        ("rename", "two", "deck"),
    ],
    ids=["add", "move", "take-out", "rename"],
)
def test_every_command_that_rewrites_a_series_keeps_shared_where_it_stands(
    tmp_path: Path, args: tuple[str, ...]
) -> None:
    """Only a person writes `shared: true` on a kept pair's entries, and no command takes it
    off (DEC-085 point 1). The pair's pieces are removed, so their entries are reserved."""
    root = holding(tmp_path, "a", "c", "deck")
    declare(root, "story", "a", *SHARED_PAIR)
    ran(root, *args)
    kept = [(entry.piece, entry.pin) for entry in listed(root) if entry.shared]
    assert kept == [("one", 2), ("deck" if args[0] == "rename" else "two", 2)]


@pytest.mark.parametrize(
    ("args", "words"),
    [
        (("rename", "a", "b"), "the location still holds the piece `a`"),
        (("rename", "gone", "c"), "no series lists `gone`"),
        (("rename", "gone", "b"), "the series `other` lists `b` already"),
        (("rename", "gone", "none"), "the location holds no piece `none`"),
    ],
    ids=["not-renamed", "unlisted", "new-listed", "new-missing"],
)
def test_rename_refuses_what_is_no_rename_to_follow(
    tmp_path: Path, args: tuple[str, ...], words: str
) -> None:
    root = holding(tmp_path, "a", "b", "c")
    declare(root, "story", "a")
    declare(root, "other", "b")
    assert words in refused(root, *args)


# --- the file -----------------------------------------------------------------------------------


def test_a_series_written_by_hand_is_read_and_rewritten_alike_keeping_its_comments(
    tmp_path: Path,
) -> None:
    root = holding(tmp_path, "a", "b", "c")
    text = (
        "# The story, in the order it is read.\n"
        "pkit_schema: visual-communication:series\n"
        "schema_version: 1\n"
        "pieces:\n"
        "- a\n"
        "- {piece: kept, pin: 3}\n"
        "- b\n"
        "# Add new parts at the end.\n"
    )
    write(root / FILE, text)
    assert series_findings(root) == []
    said = ran(root, "add", "story", "c")
    assert said[2:] == ["  01 a", "  03 kept, pinned at 3", "  04 b", "  05 c"]
    written = (root / FILE).read_text(encoding="utf-8")
    assert written.startswith("# The story, in the order it is read.\n")
    assert written.endswith("# Add new parts at the end.\n")
    assert order(root) == [("a", None), ("kept", 3), ("b", None), ("c", None)]
    assert series_findings(root) == []


def test_a_write_that_fails_leaves_the_series_as_it_was(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = holding(tmp_path, "a", "b")
    before = declare(root, "story", "a").read_bytes()
    failing(monkeypatch, write={"story.yaml"})
    done = run(root, "add", "story", "b")
    assert done.returncode == 1
    assert FULL in done.stderr
    assert (root / FILE).read_bytes() == before
