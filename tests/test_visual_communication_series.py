"""A series (visual-communication DEC-085 points 1, 2, 3 and 5, DEC-002 points 3 and 4): each
piece's position derived from the list, around any pins, and its text widened past 99; what
the check finds about the location's series; and a piece's folder whose name breaks a
piece's name's shape, which fails naming the rule. Run in this process, in a project in the
test's own folder."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from tests.in_process import load
from tests.visual_communication_project import bound, project, write, write_piece, yaml_text

checks, pl, series = load("visual-communication", "checks", "pipeline", "series")


def ours(code: str) -> bool:
    """Whether `code` labels a finding on a series, any such label the check may give, or
    on a piece's name."""
    return code.startswith("series-") or code == "piece-name"


def declare(root: Path, name: str, *pieces: Any) -> Path:
    """The series `name`, listing `pieces`: a name, or `{piece, pin}`."""
    return write(
        root / "visual" / "series" / f"{name}.yaml",
        yaml_text(bound("series", pieces=list(pieces))),
    )


def holding(tmp_path: Path, *pieces: str) -> Path:
    """A project whose location holds the pieces `pieces`."""
    root = project(tmp_path)
    for piece in pieces:
        write_piece(root, piece)
    return root


def found(root: Path) -> list[tuple[str, str, str, str]]:
    """The check's findings on series and on a piece's name, as (label, level, file,
    where)."""
    return [
        (f.code, level, f.file, f.where) for f, level in checks.check(root).judged if ours(f.code)
    ]


def positions(root: Path) -> dict[str, tuple[str, int, str]]:
    return {
        piece: (at.series, at.number, at.text)
        for piece, at in series.positions(root, "visual").items()
    }


# --- positions ----------------------------------------------------------------------------------


def test_positions_count_from_1_in_reading_order_and_a_piece_in_no_series_has_none(
    tmp_path: Path,
) -> None:
    root = holding(tmp_path, "pkit", "capabilities", "flow")
    declare(root, "pkit", "pkit", "capabilities")
    assert positions(root) == {"pkit": ("pkit", 1, "01"), "capabilities": ("pkit", 2, "02")}


def test_positions_go_around_a_pin_and_leave_the_gap_it_makes(tmp_path: Path) -> None:
    root = holding(tmp_path, "a", "b", "c", "d")
    declare(root, "story", "a", "b", {"piece": "c", "pin": 4}, "d")
    assert positions(root) == {
        "a": ("story", 1, "01"),
        "b": ("story", 2, "02"),
        "c": ("story", 4, "04"),
        "d": ("story", 5, "05"),
    }


def test_a_later_piece_skips_a_number_a_pin_holds(tmp_path: Path) -> None:
    root = holding(tmp_path, "a", "b", "c")
    declare(root, "story", "a", "b", {"piece": "c", "pin": 2})
    assert positions(root).get("b") == ("story", 3, "03")


@pytest.mark.parametrize(
    ("count", "first", "last"),
    [(99, "01", "99"), (100, "001", "100")],
    ids=["99", "100"],
)
def test_the_text_widens_to_three_digits_at_the_100th_position(
    tmp_path: Path, count: int, first: str, last: str
) -> None:
    root = project(tmp_path)
    names = [f"piece{number}" for number in range(1, count + 1)]
    declare(root, "long", *names)
    texts = {piece: at.text for piece, at in series.positions(root, "visual").items()}
    assert (texts.get(names[0]), texts.get(names[-1])) == (first, last)


def test_a_piece_two_series_name_or_one_names_twice_has_no_position(tmp_path: Path) -> None:
    root = holding(tmp_path, "a", "b", "c")
    declare(root, "one", "a", "b", "b")
    declare(root, "two", "a", "c")
    assert positions(root) == {"c": ("two", 2, "02")}


# --- the check ----------------------------------------------------------------------------------


def test_a_series_whose_pieces_the_location_holds_raises_no_finding(tmp_path: Path) -> None:
    root = holding(tmp_path, "pkit", "capabilities")
    declare(root, "pkit", "pkit", "capabilities")
    assert found(root) == []


def test_a_word_inside_a_longer_name_is_no_yaml_value(tmp_path: Path) -> None:
    root = holding(tmp_path, "turn-on", "no-more")
    declare(root, "on-off", "turn-on", "no-more")
    assert found(root) == []


def test_a_piece_the_location_lacks_fails_and_a_reserved_entry_raises_no_finding(
    tmp_path: Path,
) -> None:
    root = holding(tmp_path, "pkit")
    declare(root, "pkit", "pkit", "gone", {"piece": "history", "pin": 3})
    assert found(root) == [("series-piece-missing", "fails", "visual/series/pkit.yaml", "pieces#2")]


def test_a_reserved_entry_keeps_its_number_from_the_pieces_after_it(tmp_path: Path) -> None:
    root = holding(tmp_path, "a", "b")
    declare(root, "story", "a", {"piece": "history", "pin": 2}, "b")
    assert positions(root).get("b") == ("story", 3, "03")


@pytest.mark.parametrize("elsewhere", [False, True], ids=["in-no-series", "in-another-series"])
def test_a_series_whose_name_a_piece_outside_it_takes_fails(
    tmp_path: Path, elsewhere: bool
) -> None:
    root = holding(tmp_path, "story", "a")
    declare(root, "story", "a")
    if elsewhere:
        declare(root, "other", "story")
    report = [(f, level) for f, level in checks.check(root).judged if ours(f.code)]
    assert [(f.code, level, f.file) for f, level in report] == [
        ("series-name-taken", "fails", "visual/series/story.yaml")
    ]
    assert "give the piece another name, or the series another name" in report[0][0].fix


def test_a_piece_one_series_names_twice_fails(tmp_path: Path) -> None:
    root = holding(tmp_path, "a", "b")
    declare(root, "story", "a", "b", "a")
    assert found(root) == [("series-piece-twice", "fails", "visual/series/story.yaml", "pieces#3")]


def test_a_piece_two_series_name_fails_at_the_second(tmp_path: Path) -> None:
    root = holding(tmp_path, "a", "b")
    declare(root, "one", "a")
    declare(root, "two", "b", "a")
    assert found(root) == [("series-piece-in-two", "fails", "visual/series/two.yaml", "pieces#2")]


def test_an_order_that_leaves_a_piece_no_free_number_before_a_later_pin_fails(
    tmp_path: Path,
) -> None:
    root = holding(tmp_path, "a", "b", "c")
    declare(root, "story", "a", "b", {"piece": "c", "pin": 2})
    report = [
        (f.code, level, f.where, f.message)
        for f, level in checks.check(root).judged
        if ours(f.code)
    ]
    assert report == [
        (
            "series-no-free-number",
            "fails",
            "pieces#3",
            "the series `story` leaves `b` no free number before the pin of `c` at 2",
        )
    ]


def test_a_series_with_no_piece_asks_for_attention(tmp_path: Path) -> None:
    root = project(tmp_path)
    declare(root, "story")
    assert found(root) == [("series-empty", "attention", "visual/series/story.yaml", "pieces")]


def test_a_series_file_with_no_binding_fails(tmp_path: Path) -> None:
    root = holding(tmp_path, "a")
    write(root / "visual" / "series" / "story.yaml", yaml_text({"pieces": ["a"]}))
    bindings = [(f.code, f.file) for f, _ in checks.check(root).judged if f.code == "binding"]
    assert bindings == [("binding", "visual/series/story.yaml")]


@pytest.mark.parametrize(
    ("name", "rule"),
    [("01-x", "begins with a letter"), ("no", "taken whole, is not one YAML reads")],
    ids=["digit", "yaml-word"],
)
def test_a_series_file_whose_name_breaks_a_piece_names_shape_fails_naming_the_rule(
    tmp_path: Path, name: str, rule: str
) -> None:
    root = holding(tmp_path, "a")
    declare(root, name, "a")
    report = [(f, level) for f, level in checks.check(root).judged if ours(f.code)]
    assert [(f.code, level, f.file) for f, level in report] == [
        ("series-name", "fails", f"visual/series/{name}.yaml")
    ]
    assert rule in report[0][0].message


@pytest.mark.parametrize("unbound", [False, True], ids=["bound", "a-file-unbound"])
def test_a_piece_folder_named_with_a_leading_number_fails_naming_the_rule(
    tmp_path: Path, unbound: bool
) -> None:
    root = holding(tmp_path, "01-pkit")
    if unbound:
        write(root / "visual" / "pieces" / "01-pkit" / "content.en.yaml", "title: x\n")
    report = [(f, level) for f, level in checks.check(root).judged if ours(f.code)]
    assert [(f.code, level, f.file) for f, level in report] == [
        ("piece-name", "fails", "visual/pieces/01-pkit")
    ]
    assert "a piece's name begins with a letter" in report[0][0].message


def test_a_command_reading_such_a_piece_refuses_naming_the_rule(tmp_path: Path) -> None:
    root = holding(tmp_path, "01-pkit")
    with pytest.raises(pl.Refused, match="a piece's name begins with a letter"):
        pl.read_piece_file(root, "visual", "01-pkit")
