"""A final piece's pin (visual-communication DEC-085 points 4 and 5, DEC-017 point 2):
`pkit visual mark-final` writes the position its version handed out carries into its series
as its pin, in the change that marks it, and refuses a version made under another position
than the piece takes today, whatever series each lies in; a removed final piece leaves its
number reserved; a copy taken up writes nothing to a series; and the check holds each pin to
the final pieces' records of exports. Run in this process, in a project in the test's own
folder."""

from __future__ import annotations

import shutil
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from tests.in_process import load, run_main
from tests.test_visual_communication_export import pdf, svg
from tests.test_visual_communication_export import run as export
from tests.test_visual_communication_mark_final import run as mark
from tests.test_visual_communication_pipeline import PIECE, PIECE_FOLDER, every_file
from tests.test_visual_communication_series_exports import (
    HANDED_OUT,
    STORY,
    another,
    declare,
    made,
    names,
    skeleton,
)
from tests.visual_communication_project import (
    bound,
    importable,
    project,
    write,
    write_piece,
    yaml_text,
)
from tests.visual_communication_writes import FULL, failing

take_up_script, checks, series = load("visual-communication", "take-up.py", "checks", "series")

FILE = "visual/series/story.yaml"


@pytest.fixture(autouse=True)
def plugins(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """The renderers stand in for the import a run makes when it draws."""
    importable(monkeypatch, svg, pdf)
    yield


def order(root: Path, name: str = "story") -> list[tuple[str, int | None]]:
    return [(entry.piece, entry.pin) for entry in series.read(root, "visual", name).entries]


def series_found(root: Path) -> list[tuple[str, str, str, str]]:
    """The check's findings on series, as (label, level, file, where)."""
    return [
        (f.code, level, f.file, f.where)
        for f, level in checks.check(root).judged
        if f.code.startswith("series-")
    ]


def exported_in(tmp_path: Path, *pieces: Any, beside: tuple[str, ...] = ("intro",)) -> Path:
    """The skeleton piece, with the pieces `beside` beside it, listed with `pieces` in the
    series `story`, and its first version made there."""
    root = skeleton(tmp_path, released=True)
    for name in beside:
        another(root, name)
    declare(root, "story", *pieces)
    done = export(root, PIECE)
    assert done.returncode == 0, done.stderr
    return root


def marked(root: Path) -> list[str]:
    done = mark(root, PIECE, "1")
    assert done.returncode == 0, done.stderr
    return done.stdout.splitlines()


# --- marking final pins the position ------------------------------------------------------------


def test_marking_a_piece_in_a_series_final_pins_its_position(tmp_path: Path) -> None:
    root = exported_in(tmp_path, "intro", PIECE)
    said = marked(root)
    assert order(root) == [("intro", None), (PIECE, 2)]
    assert f"pinned: wrote {FILE}: pinned `{PIECE}` at 02 in the series `story`" in said
    assert said[-1].endswith(f"commit the piece's folder, which holds its files, and {FILE}")
    assert names(root, HANDED_OUT) == made("02-", 1)
    assert series_found(root) == []


def test_marking_a_piece_in_no_series_writes_no_series(tmp_path: Path) -> None:
    root = exported_in(tmp_path, "intro")
    before = (root / FILE).read_bytes()
    said = marked(root)
    assert (root / FILE).read_bytes() == before
    assert not any(line.startswith("pinned: ") for line in said)


def test_a_version_made_as_05_is_pinned_after_the_series_widened_past_99(tmp_path: Path) -> None:
    root = exported_in(tmp_path, {"piece": "old", "pin": 4}, PIECE)
    assert names(root, STORY) == made("05-", 1)
    declare(root, "story", {"piece": "old", "pin": 4}, PIECE, {"piece": "far", "pin": 100})
    said = marked(root)
    assert order(root) == [("old", 4), (PIECE, 5), ("far", 100)]
    assert f"pinned: wrote {FILE}: pinned `{PIECE}` at 005 in the series `story`" in said
    assert names(root, HANDED_OUT) == made("05-", 1)


@pytest.mark.parametrize(
    ("now", "made_said", "now_said"),
    [
        ({"story": [PIECE, "intro"]}, "at position 2 in the series `story`", "at position 1"),
        ({"story": ["intro"]}, "at position 2 in the series `story`", "in no series"),
    ],
    ids=["moved", "taken-out"],
)
def test_a_version_made_under_another_position_refuses_naming_the_export(
    tmp_path: Path, now: dict[str, list[str]], made_said: str, now_said: str
) -> None:
    root = exported_in(tmp_path, "intro", PIECE)
    (root / FILE).unlink()
    for name, pieces in now.items():
        declare(root, name, *pieces)
    before = every_file(root)
    done = mark(root, PIECE, "1")
    assert done.returncode == 1
    assert made_said in done.stderr
    assert now_said in done.stderr
    assert f"run `pkit visual export {PIECE}`, which makes the version anew" in done.stderr
    assert every_file(root) == before


def test_a_version_made_in_another_series_at_the_same_position_is_pinned(tmp_path: Path) -> None:
    """Only the position compares (DEC-085 point 4): the files carry `02`, and the piece
    stands at 2 in the series it lies in today, so the pin holds."""
    root = exported_in(tmp_path, "intro", PIECE)
    (root / FILE).unlink()
    declare(root, "other", "intro", PIECE)
    said = marked(root)
    other = "visual/series/other.yaml"
    assert order(root, "other") == [("intro", None), (PIECE, 2)]
    assert f"pinned: wrote {other}: pinned `{PIECE}` at 02 in the series `other`" in said
    assert names(root, HANDED_OUT) == made("02-", 1)
    assert series_found(root) == []


def test_a_version_made_in_no_series_refuses_once_the_piece_joins_one(tmp_path: Path) -> None:
    root = exported_in(tmp_path, "intro")
    declare(root, "story", "intro", PIECE)
    before = every_file(root)
    done = mark(root, PIECE, "1")
    assert done.returncode == 1
    assert "was made in no series" in done.stderr
    assert "stands at position 2 in the series `story` today" in done.stderr
    assert every_file(root) == before


def test_marking_refuses_while_its_series_fails_naming_the_finding(tmp_path: Path) -> None:
    root = exported_in(tmp_path, "intro", PIECE)
    declare(root, "story", {"piece": "intro", "pin": 1}, PIECE)
    before = every_file(root)
    done = mark(root, PIECE, "1")
    assert done.returncode == 1
    assert "[series-pin-differs]" in done.stderr
    assert every_file(root) == before


@pytest.mark.parametrize("fails", ["story.yaml", "exports.yaml"], ids=["the-series", "the-record"])
def test_a_write_that_fails_leaves_neither_the_mark_nor_the_pin(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fails: str
) -> None:
    root = exported_in(tmp_path, "intro", PIECE)
    before = every_file(root)
    failing(monkeypatch, write={fails})
    done = mark(root, PIECE, "1")
    assert done.returncode == 1
    assert FULL in done.stderr
    assert every_file(root) == before
    assert not (root / HANDED_OUT).exists()


def test_a_removed_final_piece_leaves_its_number_reserved(tmp_path: Path) -> None:
    root = exported_in(tmp_path, "intro", PIECE, "outro", beside=("intro", "outro"))
    marked(root)
    shutil.rmtree(root / PIECE_FOLDER)
    assert series_found(root) == []
    at = series.positions(root, "visual")
    assert order(root) == [("intro", None), (PIECE, 2), ("outro", None)]
    assert {piece: number.number for piece, number in at.items()} == {
        "intro": 1,
        PIECE: 2,
        "outro": 3,
    }


def test_a_copy_taken_up_writes_nothing_to_a_series(tmp_path: Path) -> None:
    root = exported_in(tmp_path, "intro", PIECE)
    marked(root)
    before = (root / FILE).read_bytes()
    done = run_main(take_up_script, PIECE, "talk", cwd=root)
    assert done.returncode == 0, done.stderr
    assert (root / FILE).read_bytes() == before
    assert series_found(root) == []


def test_an_export_refuses_while_a_pin_of_its_series_fails(tmp_path: Path) -> None:
    root = skeleton(tmp_path)
    another(root, "intro")
    declare(root, "story", {"piece": "intro", "pin": 1}, PIECE)
    done = export(root, PIECE)
    assert done.returncode == 1
    assert "[series-pin-differs]" in done.stderr


# --- the check ----------------------------------------------------------------------------------


def final(root: Path, piece: str, position: int | None = None, series_name: str = "story") -> None:
    """The final piece `piece`, whose version 1, handed out, was made at `position` in the
    series `series_name`, or in no series."""
    write_piece(root, piece, state="final")
    recorded: dict[str, Any] = {"when": "2026-01-01T00:00:00Z"}
    if position is not None:
        recorded.update(series=series_name, position=position)
    record = bound("exports", versions=[{"version": 1, "recorded": recorded}])
    record["handed-out"] = 1
    write(root / "visual" / "pieces" / piece / "exports.yaml", yaml_text(record))


def holding(tmp_path: Path, *pieces: str) -> Path:
    root = project(tmp_path)
    for piece in pieces:
        write_piece(root, piece)
    return root


def finding(root: Path, code: str) -> Any:
    [found] = [f for f, _ in checks.check(root).judged if f.code == code]
    return found


def test_a_final_pieces_pin_at_its_handed_out_position_raises_no_finding(tmp_path: Path) -> None:
    root = holding(tmp_path, "a")
    final(root, "fin", 2)
    declare(root, "story", "a", {"piece": "fin", "pin": 2})
    assert series_found(root) == []


def test_a_final_piece_set_final_by_hand_with_no_pin_raises_no_finding(tmp_path: Path) -> None:
    root = holding(tmp_path, "a")
    write_piece(root, "fin", state="final")
    declare(root, "story", "a", "fin")
    assert series_found(root) == []


def test_a_pin_other_than_the_handed_out_position_fails_naming_the_write_back(
    tmp_path: Path,
) -> None:
    root = holding(tmp_path, "a")
    final(root, "fin", 2)
    declare(root, "story", "a", {"piece": "fin", "pin": 3})
    assert series_found(root) == [("series-pin-differs", "fails", FILE, "pieces#2")]
    fix = finding(root, "series-pin-differs").fix
    assert "write the pin back from the record of exports" in fix
    assert "`{piece: fin, pin: 2}`" in fix
    assert "give the piece's folder another name" in fix


def test_a_pin_on_a_piece_that_is_not_final_fails(tmp_path: Path) -> None:
    root = holding(tmp_path, "a", "b")
    declare(root, "story", "a", {"piece": "b", "pin": 2})
    assert series_found(root) == [("series-pin-differs", "fails", FILE, "pieces#2")]
    assert "`b` is not final" in finding(root, "series-pin-differs").message


def test_a_pin_on_a_final_piece_whose_version_carries_no_position_fails(tmp_path: Path) -> None:
    root = holding(tmp_path, "a")
    final(root, "fin")
    declare(root, "story", "a", {"piece": "fin", "pin": 2})
    assert series_found(root) == [("series-pin-differs", "fails", FILE, "pieces#2")]


def test_a_final_piece_listed_with_no_pin_fails_naming_the_write_back(tmp_path: Path) -> None:
    root = holding(tmp_path, "a")
    final(root, "fin", 2)
    declare(root, "story", "a", "fin")
    assert series_found(root) == [("series-final-unpinned", "fails", FILE, "pieces#2")]
    assert "`{piece: fin, pin: 2}`" in finding(root, "series-final-unpinned").fix


def test_a_final_piece_no_series_lists_fails_at_its_record(tmp_path: Path) -> None:
    root = holding(tmp_path, "a")
    final(root, "fin", 2)
    declare(root, "story", "a")
    record = "visual/pieces/fin/exports.yaml"
    assert series_found(root) == [("series-final-unpinned", "fails", record, "handed-out")]
    fix = finding(root, "series-final-unpinned").fix
    assert "write the pin back from the record of exports" in fix
    assert "such as `story`" in fix


def test_a_final_piece_whose_version_carries_no_position_in_a_series_fails(
    tmp_path: Path,
) -> None:
    root = holding(tmp_path, "a")
    final(root, "fin")
    declare(root, "story", "a", "fin")
    assert series_found(root) == [("series-final-no-position", "fails", FILE, "pieces#2")]


def test_two_pins_at_one_number_fail_where_files_went_out_under_one_alone(
    tmp_path: Path,
) -> None:
    root = holding(tmp_path, "b")
    final(root, "fin", 2)
    declare(root, "story", {"piece": "fin", "pin": 2}, {"piece": "b", "pin": 2})
    assert ("series-pin-shared", "fails", FILE, "pieces#2") in series_found(root)


def test_two_final_pieces_whose_records_give_one_pin_ask_for_attention(tmp_path: Path) -> None:
    root = project(tmp_path)
    final(root, "one", 2)
    final(root, "two", 2)
    declare(root, "story", {"piece": "one", "pin": 2}, {"piece": "two", "pin": 2})
    assert series_found(root) == [("series-pin-shared-handed-out", "attention", FILE, "pieces#2")]


def test_pins_out_of_order_fail(tmp_path: Path) -> None:
    root = project(tmp_path)
    declare(root, "story", {"piece": "gone", "pin": 3}, {"piece": "kept", "pin": 2})
    assert series_found(root) == [("series-pins-out-of-order", "fails", FILE, "pieces#2")]
    assert "in the order of their pins" in finding(root, "series-pins-out-of-order").fix
