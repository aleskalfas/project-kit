"""A final piece's pin (visual-communication DEC-085 points 4 and 5, DEC-017 point 2):
`pkit visual mark-final` writes the position its version handed out carries into its series
as its pin, in the change that marks it, and refuses a version made under another position
than the piece takes today, whatever series each lies in; a removed final piece leaves its
number reserved; a copy taken up writes nothing to a series; the check holds each pin to the
final pieces' records of exports, its fixes naming the command that writes them back; and
`pkit visual series write-pins` writes them back from those records, in one change, refusing
the pins the records themselves give out of order, and writing a pair at one number as they
give it. A pair at one number asks for attention, naming keeping both pins or undoing a mark,
until each of its entries says `shared: true`, when it states a fact; a lone `shared: true`
asks for its removal; and every command keeps that word where it stands. Run in this process,
in a project in the test's own folder."""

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
    RECORDED_DEFAULT,
    bound,
    importable,
    project,
    write,
    write_piece,
    yaml_text,
)
from tests.visual_communication_writes import FULL, failing

take_up_script, series_script, checks, series = load(
    "visual-communication", "take-up.py", "series.py", "checks", "series"
)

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
    assert "with `pkit visual series write-pins story`" in fix
    assert "`{piece: fin, pin: 2}`" in fix
    assert "give the piece's folder another name" in fix


def test_a_pin_on_a_piece_that_is_not_final_fails(tmp_path: Path) -> None:
    root = holding(tmp_path, "a", "b")
    declare(root, "story", "a", {"piece": "b", "pin": 2})
    assert series_found(root) == [("series-pin-differs", "fails", FILE, "pieces#2")]
    assert "`b` is not final" in finding(root, "series-pin-differs").message
    assert "take the pin off with `pkit visual series write-pins story`" in (
        finding(root, "series-pin-differs").fix
    )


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
    fix = finding(root, "series-final-unpinned").fix
    assert "with `pkit visual series write-pins story`" in fix
    assert "`{piece: fin, pin: 2}`" in fix


def test_a_final_piece_no_series_lists_fails_at_its_record(tmp_path: Path) -> None:
    root = holding(tmp_path, "a")
    final(root, "fin", 2)
    declare(root, "story", "a")
    record = "visual/pieces/fin/exports.yaml"
    assert series_found(root) == [("series-final-unpinned", "fails", record, "handed-out")]
    fix = finding(root, "series-final-unpinned").fix
    assert "list `fin` by hand in a series" in fix
    assert "such as `story`" in fix
    assert "with `pkit visual series write-pins story`" in fix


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
    assert "with `pkit visual series write-pins story`" in finding(root, "series-pin-shared").fix


def gives_no_pin(root: Path, piece: str, kind: str) -> None:
    """The final piece `piece`, whose record of exports gives no pin to write back: its
    version handed out carries no position, or its record cannot be read."""
    if kind == "no-position":
        final(root, piece)
        return
    write_piece(root, piece, state="final")
    write(root / "visual" / "pieces" / piece / "exports.yaml", "versions: [\n")


GIVES_NO_PIN = pytest.mark.parametrize("kind", ["no-position", "unreadable"])


@GIVES_NO_PIN
def test_a_pin_shared_with_an_entry_writing_back_leaves_names_mending_that_entry(
    tmp_path: Path, kind: str
) -> None:
    """Writing the pins back leaves the entry of a final piece whose record gives no pin as
    it is, so the fix names mending that entry, not the command."""
    root = holding(tmp_path, "a")
    final(root, "fin", 2)
    gives_no_pin(root, "plain", kind)
    declare(root, "story", "a", {"piece": "fin", "pin": 2}, {"piece": "plain", "pin": 2})
    assert ("series-pin-shared", "fails", FILE, "pieces#3") in series_found(root)
    fix = finding(root, "series-pin-shared").fix
    assert "takes the others off" not in fix
    assert fix.startswith("mend the entry of `plain` first")
    assert "`pkit visual series write-pins story` leaves it as it is listed" in fix


def test_two_final_pieces_whose_records_give_one_pin_ask_for_attention(tmp_path: Path) -> None:
    root = project(tmp_path)
    final(root, "one", 2)
    final(root, "two", 2)
    declare(root, "story", {"piece": "one", "pin": 2}, {"piece": "two", "pin": 2})
    assert series_found(root) == [("series-pin-shared-handed-out", "attention", FILE, "pieces#2")]
    fix = finding(root, "series-pin-shared-handed-out").fix
    assert fix.startswith("keep both pins, by writing `shared: true` by hand on each")
    assert "undo one of the two marks in a change of its own" in fix
    assert "the default branch's history shows which mark landed second" in fix


def test_a_pair_with_a_removed_piece_names_keeping_both_pins_as_the_way(tmp_path: Path) -> None:
    root = project(tmp_path)
    final(root, "one", 2)
    declare(root, "story", {"piece": "one", "pin": 2}, {"piece": "gone", "pin": 2})
    fix = finding(root, "series-pin-shared-handed-out").fix
    assert "which is the way here, since a piece of the pair was removed" in fix
    assert "undo one of the two marks" not in fix


def test_a_pair_each_of_whose_entries_says_shared_states_a_fact(tmp_path: Path) -> None:
    root = project(tmp_path)
    final(root, "one", 2)
    declare(
        root,
        "story",
        {"piece": "one", "pin": 2, "shared": True},
        {"piece": "gone", "pin": 2, "shared": True},
    )
    assert series_found(root) == [("series-pin-shared-kept", "fact", FILE, "pieces#2")]


def test_a_shared_word_on_an_entry_that_shares_no_pin_asks_for_its_removal(tmp_path: Path) -> None:
    root = holding(tmp_path, "a")
    final(root, "one", 2)
    declare(root, "story", "a", {"piece": "one", "pin": 2, "shared": True})
    assert series_found(root) == [("series-shared-alone", "attention", FILE, "pieces#2")]
    assert finding(root, "series-shared-alone").fix.startswith("take `shared: true` off the entry")


def test_a_pair_listed_apart_fails_on_the_piece_between_them(tmp_path: Path) -> None:
    root = holding(tmp_path, "between")
    final(root, "one", 2)
    final(root, "two", 2)
    declare(root, "story", {"piece": "one", "pin": 2}, "between", {"piece": "two", "pin": 2})
    found = series_found(root)
    assert ("series-no-free-number", "fails", FILE, "pieces#3") in found


def test_pins_out_of_order_fail(tmp_path: Path) -> None:
    root = project(tmp_path)
    declare(root, "story", {"piece": "gone", "pin": 3}, {"piece": "kept", "pin": 2})
    assert series_found(root) == [("series-pins-out-of-order", "fails", FILE, "pieces#2")]
    assert "in the order of their pins" in finding(root, "series-pins-out-of-order").fix


# --- writing the pins back ----------------------------------------------------------------------


def write_pins(root: Path) -> list[str]:
    """What `pkit visual series write-pins story` says, having written, the location it
    records left out."""
    done = run_main(series_script, "write-pins", "story", cwd=root)
    assert done.returncode == 0, done.stderr
    return [line for line in done.stdout.splitlines() if line != RECORDED_DEFAULT]


def write_pins_refused(root: Path) -> str:
    """What a refused `pkit visual series write-pins story` says, having written nothing."""
    before = every_file(root)
    done = run_main(series_script, "write-pins", "story", cwd=root)
    assert done.returncode == 1, done.stdout
    assert done.stdout == ""
    assert every_file(root) == before
    return done.stderr


@pytest.mark.parametrize(
    ("entry", "done"),
    [
        ("fin", "put back the pin of `fin` at 02"),
        ({"piece": "fin", "pin": 3}, "put back the pin of `fin` at 02, in place of 3"),
    ],
    ids=["missing", "wrong"],
)
def test_write_pins_puts_back_a_final_pieces_pin_from_its_record(
    tmp_path: Path, entry: Any, done: str
) -> None:
    root = holding(tmp_path, "a", "b")
    final(root, "fin", 2)
    declare(root, "story", "a", entry, "b")
    assert series_found(root) != []
    assert write_pins(root) == [
        f"wrote {FILE}: wrote back the pins of the series `story` from the records of exports: "
        f"{done}",
        "the series `story`, in reading order:",
        "  01 a",
        "  02 fin, pinned at 2",
        "  03 b",
    ]
    assert order(root) == [("a", None), ("fin", 2), ("b", None)]
    assert series_found(root) == []


@pytest.mark.parametrize("state", ["draft", "final"], ids=["not-final", "final-by-hand"])
def test_write_pins_takes_off_a_pin_no_record_gives(tmp_path: Path, state: str) -> None:
    """A piece that is not final, and one set final by hand with no version handed out, have
    no position their files carry, so their record gives no pin."""
    root = holding(tmp_path, "a")
    write_piece(root, "b", state=state)
    declare(root, "story", "a", {"piece": "b", "pin": 3})
    said = write_pins(root)
    assert said[0] == (
        f"wrote {FILE}: wrote back the pins of the series `story` from the records of exports: "
        f"took the pin off `b`"
    )
    assert order(root) == [("a", None), ("b", None)]
    assert series_found(root) == []


def test_write_pins_leaves_a_reserved_numbers_pin_alone(tmp_path: Path) -> None:
    root = holding(tmp_path, "a", "b")
    declare(root, "story", "a", {"piece": "gone", "pin": 3}, {"piece": "b", "pin": 5})
    said = write_pins(root)
    assert said[2:] == ["  01 a", "  03 gone, pinned at 3", "  04 b"]
    assert order(root) == [("a", None), ("gone", 3), ("b", None)]
    assert series_found(root) == []


@pytest.mark.parametrize(
    ("records", "listed", "words"),
    [
        (
            {"one": 3, "two": 2},
            ("one", "two"),
            "[series-pins-out-of-order] the pin of `two` at 2 comes after the pin of `one` at 3",
        ),
    ],
    ids=["out-of-order"],
)
def test_write_pins_writes_nothing_where_the_records_give_pins_it_cannot_mend(
    tmp_path: Path, records: dict[str, int], listed: tuple[Any, ...], words: str
) -> None:
    root = project(tmp_path)
    for piece, position in records.items():
        final(root, piece, position)
    declare(root, "story", *listed)
    said = write_pins_refused(root)
    assert "pins that writing them back does not mend, so nothing is written" in said
    assert words in said


def test_write_pins_writes_a_pair_at_one_number_as_the_records_give_it_and_names_it(
    tmp_path: Path,
) -> None:
    root = project(tmp_path)
    final(root, "one", 2)
    final(root, "two", 2)
    declare(root, "story", {"piece": "one", "pin": 2}, "two")
    said = write_pins(root)
    assert said[0].endswith("put back the pin of `two` at 02")
    assert said[-1] == (
        "left: `one` and `two` each take 2, a pair at one number whose files each went out under "
        "it: keep both pins by writing `shared: true` on each of their entries, or undo one of the "
        "two marks in a change of its own, as `pkit visual check` names it"
    )
    assert order(root) == [("one", 2), ("two", 2)]


def test_write_pins_keeps_a_kept_pairs_shared_and_names_nothing_of_it(tmp_path: Path) -> None:
    root = holding(tmp_path, "b")
    final(root, "one", 2)
    final(root, "two", 2)
    declare(
        root,
        "story",
        {"piece": "one", "pin": 2, "shared": True},
        {"piece": "two", "pin": 2, "shared": True},
        {"piece": "b", "pin": 5},
    )
    said = write_pins(root)
    assert not any(line.startswith("left: ") for line in said)
    assert shared(root) == [("one", 2, True), ("two", 2, True), ("b", None, False)]


def test_write_pins_keeps_shared_on_an_entry_whose_pin_it_takes_off(tmp_path: Path) -> None:
    root = holding(tmp_path, "b")
    declare(root, "story", {"piece": "b", "pin": 2, "shared": True})
    write_pins(root)
    assert shared(root) == [("b", None, True)]
    assert series_found(root) == [("series-shared-alone", "attention", FILE, "pieces#1")]


def shared(root: Path) -> list[tuple[str, int | None, bool]]:
    return [
        (entry.piece, entry.pin, entry.shared)
        for entry in series.read(root, "visual", "story").entries
    ]


LEFT_AS_LISTED = {
    "no-position": "left: version 1 of the final `plain`, handed out, carries no position, so "
    "it joins no series: take it out of `pieces` by hand",
    "unreadable": "left: the record of exports of the final `plain` cannot be read, so its "
    "entry stays as it is: `pkit visual check` names what to mend",
}

CLASHES = pytest.mark.parametrize(
    ("listed", "clash"),
    [
        (
            ({"piece": "fin", "pin": 2}, {"piece": "plain", "pin": 2}),
            "left: `fin` and `plain` each take 2: the entry of `plain` stays as it is, so mend "
            "it first, as `pkit visual check` names it",
        ),
        (
            ({"piece": "plain", "pin": 3}, {"piece": "fin", "pin": 2}),
            "left: the pin of `fin` at 2 comes after the pin of `plain` at 3, though positions "
            "grow along the list: the entry of `plain` stays as it is, so mend it first, as "
            "`pkit visual check` names it",
        ),
    ],
    ids=["one-pin", "out-of-order"],
)


@GIVES_NO_PIN
@CLASHES
def test_write_pins_names_a_clash_with_a_pin_it_leaves_and_writes_the_rest(
    tmp_path: Path, kind: str, listed: tuple[Any, ...], clash: str
) -> None:
    """A pin left as it is, on a final piece whose record gives none, is no pin the records
    give: writing back does not refuse over it, and names its clash for a person to mend."""
    root = holding(tmp_path, "a", "b")
    final(root, "fin", 2)
    gives_no_pin(root, "plain", kind)
    declare(root, "story", "a", *listed, {"piece": "b", "pin": 9})
    said = write_pins(root)
    assert said[0].endswith("took the pin off `b`")
    assert said[-2:] == [LEFT_AS_LISTED[kind], clash]
    assert order(root) == [
        ("a", None),
        *((entry["piece"], entry["pin"]) for entry in listed),
        ("b", None),
    ]


@GIVES_NO_PIN
@CLASHES
def test_write_pins_with_nothing_to_write_names_a_clash_with_a_pin_it_leaves(
    tmp_path: Path, kind: str, listed: tuple[Any, ...], clash: str
) -> None:
    root = holding(tmp_path, "a")
    final(root, "fin", 2)
    gives_no_pin(root, "plain", kind)
    declare(root, "story", "a", *listed)
    said = write_pins_refused(root)
    assert "writing back from the records of exports changes no pin of the series `story`" in said
    assert LEFT_AS_LISTED[kind].removeprefix("left: ") in said
    assert clash.removeprefix("left: ") in said
    assert "[series-" not in said


def test_write_pins_refuses_where_the_pins_are_those_the_records_give(tmp_path: Path) -> None:
    root = holding(tmp_path, "a")
    final(root, "fin", 2)
    declare(root, "story", "a", {"piece": "fin", "pin": 2})
    assert "changes no pin of the series `story`, so nothing is written" in write_pins_refused(root)


def test_write_pins_names_what_it_leaves_for_a_person_to_mend(tmp_path: Path) -> None:
    """Pinning a final piece listed after two others leaves one of them no free number
    before the pin, which `move` mends; and a final piece whose version carries no position
    stays as it is listed, for a person to take out."""
    root = holding(tmp_path, "a", "b")
    final(root, "fin", 2)
    final(root, "plain")
    declare(root, "story", "a", "b", "fin", "plain")
    said = write_pins(root)
    assert order(root) == [("a", None), ("b", None), ("fin", 2), ("plain", None)]
    assert said[-2:] == [
        "left: version 1 of the final `plain`, handed out, carries no position, so it joins no "
        "series: take it out of `pieces` by hand",
        "left: in that order, `b` has no free number before the pin of `fin` at 2: move each "
        "piece short of a number after the pin, as `pkit visual check` names it",
    ]


def test_write_pins_writes_the_series_in_one_change(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = holding(tmp_path, "a")
    final(root, "fin", 2)
    declare(root, "story", "a", "fin")
    before = (root / FILE).read_bytes()
    failing(monkeypatch, write={"story.yaml"})
    done = run_main(series_script, "write-pins", "story", cwd=root)
    assert done.returncode == 1
    assert FULL in done.stderr
    assert (root / FILE).read_bytes() == before
